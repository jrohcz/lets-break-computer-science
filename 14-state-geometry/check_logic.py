"""Re-evaluate actual Yosys truth functions, including ALL illegal raw readouts.
Reference readouts computed at threshold projections, no RTL generator imports.
"""
from pathlib import Path
from collections import Counter
import json, math
import numpy as np
from geometry import DESIGNS, axes, length, q, space, export

def require(c,what):
    if not c:raise ValueError(what)
def load(p):return json.loads(Path(p).read_text())
def table(d):return load('build/'+d+'.json')['modules']['top']
def physical(a,j):
    n=q(a)
    if a.startswith('P'):
        return sum(1<<k for k in range(n-1) if j>k+0.5)
    return sum(1<<k for k in range(n//2) if math.sin((j-k-0.5)*2*math.pi/n)>0)
def raw(ax,s):
    t=z=0
    for a,l in zip(ax,s):
        z+=physical(a,l)<<t
        t+=(q(a)-1 if a[0]=='P' else q(a)//2)
    return z

def net(m,patterns=None,length=None):
    ports={k:v['bits'] for k,v in m['ports'].items()}
    wire=set(ports['sense']+ports['slot']+ports['edit']+['0','1'])
    pending={}
    refs=Counter()
    for c in m['cells'].values():
        w={k:v[0] for k,v in c['connections'].items()}
        if c['type']=='SB_LUT4':
            vals=tuple(w[f'I{j}'] for j in range(4))
            pending[w['O']]=(vals,int(c['parameters']['LUT_INIT'],2))
        elif c['type']=='SB_CARRY':
            vals=(w['CI'],w['I0'],w['I1'])
            pending[w['CO']]=(vals,None)
        else: raise ValueError(c['type'])
        refs.update(vals)
    order=[]
    while pending:
        add=[j for j,(xx,_) in pending.items() if wire.issuperset(xx)]
        require(add,'undriven input or feedback')
        for j in add:order.append((j,*pending.pop(j)))
        wire.update(add)
    require(len(order)==len(m['cells']),'duplicate driver')
    for k,item in m['ports'].items():
        if item['direction']=='output':refs.update(ports[k])
    count=len(ports['sense'])
    if length is None:length=1<<count
    mask=(1<<length)-1
    if patterns is None:patterns=[(mask//((1<<(1<<k))+1))<<(1<<k) for k in range(count)]
    def sim(u):
        s=dict(zip(ports['sense'],patterns))
        s.update({'0':0,'1':mask,ports['edit'][0]:mask if u<8 else 0})
        s.update({k:mask if u&(1<<i) else 0 for i,k in enumerate(ports['slot'])})
        for o,xx,lut in order:
            if lut is None:
                a,b,c=(s[j] for j in xx)
                s[o]=(a&b)|(c&(a|b))
            else:
                vals=[mask if lut>>i & 1 else 0 for i in range(16)]
                for k in xx:
                    vals=[a^((a^b)&s[k]) for a,b in zip(vals[::2],vals[1::2])]
                s[o]=vals[0]
        return s
    return sim,ports,[o for o,_,_ in order],refs,length

def check_design(d,m,media=None):
    sim,ports,outputs,refs,width=net(m)
    ax=axes(d) if media is None else media
    msize=len(ax)
    n=length(d)
    path=DESIGNS[d][2]
    base=list(space(ax[:n]))
    states=[s+p for s in base for p in path]
    idx=np.array([raw(ax,s) for s in states],dtype=np.int64)
    require(len(np.unique(idx))==len(states),'sensor ambiguity')
    valid=np.zeros(width,dtype=np.uint8)
    valid[idx]=1
    def expand(v):return np.unpackbits(np.frombuffer(v.to_bytes(width//8,'little'),dtype=np.uint8),bitorder='little')
    def at(v):return expand(v)[idx]
    def busy(s,p):
        if n==8:return s[p]
        return [(0,0),(1,0),(1,1),(0,1)][s[p//2]%4][p%2]
    def logical(s,j):
        return sum(busy(s,(j+i)%8)<<i for i in range(8))
    X=np.array([logical(s,k%len(path)) for k,s in enumerate(states)],dtype=np.int64)
    mat=np.array(states,dtype=np.int16)
    logic=[]
    internal=[]
    paid=[]
    # Stable logic change between incoming command and the post-motion state.
    # Each action preserves the uniform state distribution.
    for a in range(16):
        s=sim(a)
        require(np.array_equal(expand(s[ports['fault'][0]]),1-valid),d+' fault mask')
        require(not (expand(s[ports['busy'][0]])[valid==0]).any(),d+' invalid read')
        require(np.array_equal(at(s[ports['busy'][0]]),X&1),d+' current output')
        dest=mat.copy()
        changes=np.zeros(len(X),dtype=np.int8)
        for pol,delta in [('plus',1),('minus',-1)]:
            for k,wire in enumerate(ports[pol]):
                active=expand(s[wire])
                require(not active[valid==0].any(),d+' illegal drive')
                take=active[idx].astype(np.int16)
                changes+=take.astype(np.int8)
                dest[:,k]+=take*delta
                if ax[k][0]=='C':dest[:,k]%=q(ax[k])
                require(dest[:,k].min()>=0 and dest[:,k].max()<q(ax[k]),d+' overrun')
        correct=X^(1<<a) if a<8 else X//2+128*(X%2)
        require(np.array_equal(changes,(X!=correct).astype(np.int8)),d+' one motion')
        # Direct mixed-radix indexing; check the phase against visited positions.
        next_u=np.zeros(len(X),dtype=np.int64)
        for i in range(n):next_u=next_u*q(ax[i])+dest[:,i]
        rank=np.full(len(X),-1,dtype=np.int64)
        for pos,pattern in enumerate(path):rank[np.all(dest[:,n:]==pattern,axis=1)]=pos
        require(rank.min()==0,d+' invalid phase')
        next_u=next_u*len(path)+rank
        require(np.array_equal(X[next_u],correct),d+' wrong successor')
        if a>8:continue
        L=np.stack([at(s[o]) for o in outputs])
        delta=L!=L[:,next_u]
        logic.append(L)
        internal.append(delta.mean(axis=1))
        paid.append(np.array([refs[o] for o in outputs]))
    events=np.stack(logic).sum(axis=0).astype(float)
    inputs=(2*events*(9-events)/81).mean(axis=1)
    rates=inputs+np.mean(internal,axis=0)
    # Activity with slot bus held at zero during a string of ticks.
    return dict(raw_patterns=16*width,checks_valid=16*len(states),sensors=len(ports['sense']),
                actuators=2*msize,avg_comb=round(float(rates.sum()),7),
                avg_loaded=round(float(rates@paid[0]),7),tick_comb=round(float(internal[-1].sum()),7),
                tick_loaded=round(float(internal[-1]@paid[0]),7))

def main():
    rows=[]
    from geometry import MAIN
    for d in MAIN:
        m=table(d)
        physical_counts=Counter(c['type'] for c in m['cells'].values())
        row=dict(design=d,lut4=physical_counts['SB_LUT4'],carry=physical_counts['SB_CARRY'])
        row.update(check_design(d,m))
        lc=[]
        for seed in [19,41,73]:
            data=load(f'reports/{d}-{seed}.json')
            lc.append(data['utilization']['ICESTORM_LC']['used'])
            row['async_ns_'+str(seed)]=round(max(sum(s['delay'] for s in p['path']) for p in data['critical_paths']),3)
        row['packed']=max(lc)
        rows.append(row)
        print(row,flush=True)
    import csv
    with open('results/relief_logic.csv') as f: rows.extend(csv.DictReader(f))
    export(rows,'results/logic.csv')
    ctrl=table('ref13')
    cnt=Counter(c['type'] for c in ctrl['cells'].values())
    require(cnt==Counter({'SB_DFFE':11,'SB_LUT4':31,'SB_CARRY':3}),'reference cells')
    # Negative controls
    for part in ('busy','plus','fault'):
        m=table('P3')
        m['ports'][part]['bits'][0]='0'
        try:check_design('P3',m)
        except ValueError as e:print('Rejected fault:',e)
        else:raise ValueError('mutation undetected')

if __name__=='__main__':main()
