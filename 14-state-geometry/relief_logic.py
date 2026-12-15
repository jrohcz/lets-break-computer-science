"""Formally guard all invalid sensor words with a reduced binary decision DAG;
independently simulate all 524288 legal raw command and state pairs.
"""
from functools import lru_cache
import numpy as np
from collections import Counter
import json
from pathlib import Path
from relief import FIELD,label,pattern,move
from check_logic import net,load,table,require
from geometry import export
def symbolic(m,hub=False):
    # Ordered reduced diagrams, terminals 0 and 1. No external solver needed.
    tree=[(100,0,0),(100,1,1)]
    unique={}
    def mk(var,lo,hi):
        if lo==hi:return lo
        t=(var,lo,hi)
        if t not in unique:
            unique[t]=len(tree);tree.append(t)
        return unique[t]
    @lru_cache(None)
    def ite(x,y,z):
        if x==0 or y==z:return z
        if x==1:return y
        if (y,z)==(1,0):return x
        a,b,c=tree[x],tree[y],tree[z]
        k=min(a[0],b[0],c[0])
        def go(j):return ite(a[j] if a[0]==k else x,b[j] if b[0]==k else y,c[j] if c[0]==k else z)
        return mk(k,go(1),go(2))
    def And(a,b):return ite(a,b,0)
    def Not(a):return ite(a,0,1)
    def Or(a,b):return ite(a,1,b)
    def port(k):return m['ports'][k]['bits']
    sense=port('sense')
    seq=sense if hub else sense[7:]+port('edit')+port('slot')+sense[:7]
    n={j:mk(i,0,1) for i,j in enumerate(seq)}
    n.update({'1':1,'0':0})
    invalid=0
    if hub:
        # Independent characterization: OR the sixteen disjoint
        # singleton patterns, then exclude every local conflict.
        one=0
        for i in range(16):
            term=1
            for j in range(16):
                bit=n[sense[j]]
                term=And(term,bit if i==j else Not(bit))
            one=Or(one,term)
        occupied=0
        for j in range(16):
            one=And(one,Not(n[sense[16+j]]))
            occupied=Or(occupied,n[sense[32+j]])
        invalid=Not(one)
    else:
        for start in [7,22]:
            for i in range(start,start+14):
                invalid=Or(invalid,And(n[sense[i+1]],Not(n[sense[i]])))
    todo=list(m['cells'].values())
    while todo:
        deferred=[]
        for c in todo:
            w={k:v[0] for k,v in c['connections'].items()}
            if any(w[k] not in n for k,v in c['port_directions'].items() if v=='input'):
                deferred.append(c);continue
            if c['type']=='SB_LUT4':
                lut=int(c['parameters']['LUT_INIT'],2)
                vals=[(lut>>i)&1 for i in range(16)]
                for i in range(4):
                    vals=[ite(n[w['I'+str(i)]],h,l) for l,h in zip(vals[::2],vals[1::2])]
                n[w['O']]=vals[0]
            elif c['type']=='SB_CARRY':
                x,y,z=(n[w[k]] for k in ['CI','I0','I1'])
                n[w['CO']]=ite(x,Or(y,z),And(y,z))
            else:raise ValueError(c['type'])
        require(len(deferred)<len(todo),'cycle')
        todo=deferred
    require(n[port('fault')[0]]==invalid,'physical guard')
    if hub:
        require(n[port('grant')[0]]==one,'grant')
        require(n[port('busy')[0]]==And(one,occupied),'current answer')
        return len(tree)
    for j in port('plus')+port('minus')+port('busy'):
        require(And(invalid,n[j])==0,'bad observation not inhibited')
    return len(tree)
def main():
    m=table('Relief')
    dag=symbolic(m)
    print('Guard verified on all 2^41 inputs, DAG nodes',dag)
    # Independent simulation over all valid projection patterns. Half of a
    # thermometer switches at each cut. The generator is never invoked here.
    count=1<<15
    all_idx=np.arange(count,dtype=np.int64)
    k=all_idx>>7
    z=all_idx&127
    row=k//16;column=k%16
    packed=[(z>>j)&1 for j in range(7)]+[p>j for p in (row,column) for j in range(15)]
    def compressed(vec):return int.from_bytes(np.packbits(vec.astype(np.uint8),bitorder='little').tobytes(),'little')
    def uncompress(word):return np.unpackbits(np.frombuffer(word.to_bytes(count//8,'little'),dtype=np.uint8),bitorder='little')
    sim,ports,out,refs,_=net(m,patterns=[compressed(v) for v in packed],length=count)
    phases=np.array(FIELD)[k]
    values=z|(((row+column+phases)&1)<<7)
    masks=((values>>phases)|(values<<(8-phases)))&255
    logic=[];ed=[];next_state=[]
    for a in range(16):
        s=sim(a)
        require(not s[ports['fault'][0]],'legal pattern rejected')
        require(np.array_equal(uncompress(s[ports['busy'][0]]),masks&1),'busy')
        changes=np.zeros(count,dtype=np.int64)
        dest=all_idx.copy()
        for key,direction in [('plus',1),('minus',-1)]:
            for i,j in enumerate(ports[key]):
                use=uncompress(s[j]).astype(np.int64)
                val=packed[i] if i<7 else [row,column][i-7]
                require(not np.any(use&(val==(0 if direction<0 else (1 if i<7 else 15)))),'edge overrun')
                dest+=direction*use*((1<<i) if i<7 else [2048,128][i-7])
                changes+=use
        expected=(masks//2+128*(masks&1)) if a>=8 else masks^(1<<a)
        require(np.array_equal(masks[dest],expected),'wrong transition')
        require(np.array_equal(changes,expected!=masks),'elementary movement')
        if a>8:continue
        L=np.stack([uncompress(s[o]) for o in out])
        logic.append(L);ed.append(dest)
    # Transient/hidden representations have unequal numbers of preimages.
    # Price isolated events on uniform agendas, then uniform reachable
    # representatives. Compare an independent previous bus value at that state.
    todo=[0];seen={0}
    for i in todo:
        for dest in ed:
            if dest[i] not in seen:
                todo.append(dest[i]);seen.add(dest[i])
    require(len(seen)==32640,'reachability')
    mass=np.zeros(count)
    hist=np.bincount(masks[todo],minlength=256)
    mass[todo]=1/(256*hist[masks[todo]])
    require(abs(mass.sum()-1)<1e-12,'normalization')
    instantaneous=np.zeros(len(out))
    for L,dest in zip(logic,ed):
        change=(L!=L[:,dest])@mass
        instantaneous+=change/9
    duty=np.stack(logic).sum(axis=0,dtype=np.float64)
    inputs=(2*duty*(9-duty)/81)@mass
    fan=np.array([refs[j] for j in out])
    cnt=Counter(c['type'] for c in m['cells'].values())
    r=dict(design='Relief',lut4=cnt['SB_LUT4'],carry=cnt['SB_CARRY'],raw_patterns=2**41,
           checks_valid=count*16,sensors=37,actuators=18,
           avg_comb=round(float((inputs+instantaneous).sum()),7),
           avg_loaded=round(float((inputs+instantaneous)@fan),7),
           tick_comb=round(float(change.sum()),7),tick_loaded=round(float(change@fan),7))
    lc=[]
    for seed in [19,41,73]:
        data=load(f'reports/Relief-{seed}.json')
        lc.append(data['utilization']['ICESTORM_LC']['used'])
        r['async_ns_'+str(seed)]=round(max(sum(s['delay'] for s in p['path']) for p in data['critical_paths']),3)
    r['packed']=max(lc)
    print(r)
    export([r],'results/relief_logic.csv')
    Path('results/relief_guard.json').write_text(json.dumps(dict(dag_nodes=dag,invalid=2**41-count*16,legal=count*16),indent=2)+'\n')
if __name__=='__main__':main()
