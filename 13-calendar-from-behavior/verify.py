"""Independent, bit-parallel evaluation of mapped iCE40 cells; no RTL imports."""
from pathlib import Path
from collections import Counter
import json

def check(ok, msg):
    if not ok: raise ValueError(msg)

def bits(vec, n):
    return [int.from_bytes(bytes(sum(((vec[k+i]>>b)&1)<<i for i in range(8))
                                     for k in range(0,len(vec),8)),'little') for b in range(n)]

def compile_cells(m):
    def port(k): return m['ports'][k]['bits']
    check(set(m['ports'])=={'clk','edit','slot','busy'},'interface')
    q=m['netnames']['q']['bits']+m['netnames'].get('p',{}).get('bits',[])
    wires=set(q+port('slot')+port('edit')+['0','1'])
    comb,regs={},{}
    cells=Counter()
    for c in m['cells'].values():
        t=c['type']
        cells[t]+=1
        check(all(len(b)==1 for b in c['connections'].values()),'width')
        w={k:v[0] for k,v in c['connections'].items()}
        if t in ('SB_DFF','SB_DFFE'):
            check(w['C']==port('clk')[0] and w['Q'] not in regs,'clock/register')
            regs[w['Q']]=(w['D'],w.get('E','1'))
        elif t=='SB_LUT4':
            table=int(c['parameters']['LUT_INIT'],2)
            comb[w['O']]=(tuple(w['I'+str(j)] for j in range(4)),table)
        elif t=='SB_CARRY':
            comb[w['CO']]=((w['CI'],w['I0'],w['I1']),None)
        else: raise ValueError(t)
    check(set(regs)==set(q) and len(q)==len(regs),'physical state')
    order=[]
    while comb:
        ready=[j for j,(src,_) in comb.items() if wires.issuperset(src)]
        check(ready,'unresolved nets')
        for j in ready: order.append((j,*comb.pop(j)))
        wires.update(ready)
    check(len(order)+len(q)==sum(cells.values()),'cell count')
    def simulate(state,action,mask):
        nets=dict(zip(q,state))
        nets.update({'0':0,'1':mask,port('edit')[0]:mask if action>=8 else 0})
        nets.update({j:mask if action&(1<<i) else 0 for i,j in enumerate(port('slot'))})
        for out,ins,table in order:
            if table is None:
                a,b,c=(nets[j] for j in ins)
                nets[out]=(a&b)|(b&c)|(a&c)
            else:
                level=[mask if table>>i & 1 else 0 for i in range(16)]
                for j in ins:
                    x=nets[j]
                    level=[l^((l^r)&x) for l,r in zip(level[::2],level[1::2])]
                nets[out]=level[0]
        after=[nets[j]^((nets[d]^nets[j])&nets[e]) for j,(d,e) in ((k,regs[k]) for k in q)]
        return nets[port('busy')[0]],after,[nets[j] for j,_,_ in order]
    return simulate,cells,len(q)

def distance(a,b):
    return sum((x^y).bit_count() for x,y in zip(a,b))

def verify(name):
    m=json.loads(Path('build/'+name+'.json').read_text())['modules']['top']
    simulate,cells,width=compile_cells(m)
    cursor=name in ('binary','gray','gated')
    phases=range(8 if cursor else 1)
    codes=list(range(256))
    if Path(name+'.json').exists(): codes=json.loads(Path(name+'.json').read_text())
    check(codes[0]==0 and sorted(codes)==list(range(256)), 'reset/codebook')
    def encode(x,p):
        if not cursor: return codes[x]
        ix=p if name=='binary' else p^(p>>1)
        return (ix<<8) | (((x<<p)|(x>>(8-p)))&255)
    states=[(x,p) for p in phases for x in range(256)]
    n=len(states)
    check(len({encode(*s) for s in states})==n==1<<width,'totality')
    mask=(1<<n)-1
    before=bits([encode(*s) for s in states],width)
    data={'design':name,'cells':dict(cells),'bits':width,'checked':16*n}
    steady=[]
    for a in range(16):
        # Mathematical oracle, independent of graph synthesis.
        if a<8:
            dest=[((x//2)+128*(x%2), ((p+1)%len(phases) if not (name=='gated' and x in (0,255)) else p)) for x,p in states]
        else:
            dest=[(x^(1<<(a-8)),p) for x,p in states]
        y,after,c0=simulate(before,a,mask)
        check(y==2*mask//3,name+' output')
        check(after==bits([encode(*s) for s in dest],width),name+' transition '+str(a))
        steady.append(c0)
        if 0<a<8: continue  # count a tick once, slot bus at 000
        _,_,c1=simulate(after,a,mask)
        op='tick' if not a else 'edit'
        for key,value in [('Q',distance(before,after)),('logic',distance(c0,c1))]:
            k=op+'_'+key
            data[k]=data.get(k,0)+value/(n*(8 if a else 1))
    # Every action permutes the uniform population. The next command is
    # independent: 9 actions equiprobable, each sampled with slot zero on tick.
    legal=[0,*range(8,16)]
    data['inputs_logic']=sum(distance(steady[i],steady[j]) for i in legal for j in legal)/(n*81)
    data['uniform_total']=data['inputs_logic']+sum(data['tick_'+k]/9+8*data['edit_'+k]/9 for k in ('logic','Q'))
    return data

if __name__=='__main__':
    import sys
    for name in sys.argv[1:] or ['shift','binary','gray','orbit','tuned','gated']:
        result=verify(name)
        print(result,flush=True)
        Path('build/'+name+'.check').write_text(json.dumps(result)+'\n')
