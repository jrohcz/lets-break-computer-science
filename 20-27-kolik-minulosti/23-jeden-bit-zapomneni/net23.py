"""Proof over all stable assignments of the mapped E23 circuit."""
from law import BUILD23, HERE, OUT23, HI, LOW, f, inv, flip, pop, require
from generate import MASKS, observed
from functools import lru_cache
import sys, json, zlib

def extract():
    d=json.loads((BUILD23/'net23.json').read_text())['modules']['future']
    state=d['netnames']['next_state.stored']['bits']
    keys={k:v['bits'] for k,v in d['ports'].items()}
    regs={}
    lut={}
    for v in d['cells'].values():
        conn=v['connections'];typ=v['type']
        if typ=='SB_LUT4':
            out=conn['O'][0]
            require(out not in lut,'lut driver')
            lut[out]=([conn['I%d'%i][0] for i in range(4)],int(v['parameters']['LUT_INIT'],2))
        elif typ=='SB_DFF':
            require(conn['C']==keys['commit'],'one event')
            require(conn['Q'][0] not in regs,'register')
            regs[conn['Q'][0]]=conn['D'][0]
        else:require(typ=='$scopeinfo',typ)
    require(set(state)==set(regs) and not set(state)&set(lut),'register outputs')
    return dict(state=state,keys=keys,reg=[regs[x] for x in state],lut={str(x):v for x,v in lut.items()})

def split(net):
    lut={int(k):v for k,v in net['lut'].items()}
    state=net['state'];keys=net['keys'];reg=net['reg']
    inputs=state+keys['question']+keys['target']+keys['commit']
    require(len(state)==len(reg)==64 and len(set(inputs))==len(inputs)==82,'registers and pins')
    require(not set(inputs)&set(lut) and len(keys['answer'])==11,'outputs')
    @lru_cache(None)
    def affine(x):
        if x=='0':return 0
        if x=='1':return HI
        if x in state[:-1]:return 1<<state.index(x)
        if x not in lut:return None
        w,table=lut[x]
        a=[affine(i) for i in w]
        if None in a:return None
        zero=table&1
        coeff=sum(1<<j for j in range(4) if ((table>>(1<<j))&1)^zero)
        for v in range(16):
            if any((v>>i)&1 for i,j in enumerate(w) if j=='0'):continue
            if (pop(v&coeff)%2^zero)!=((table>>v)&1):return None
        q=zero*HI
        for i in range(4):
            if coeff>>i&1:q^=a[i]
        return q
    def boundary(roots):
        used=set();forms={}
        def visit(w):
            if type(w)==str or w in used:return
            used.add(w)
            p=affine(w)
            if p is not None:forms[w]=p
            elif w in lut:
                for v in lut[w][0]:visit(v)
            else:require(w in inputs,'undriven')
        for x in roots:visit(x)
        return forms,used
    return state,keys,reg,lut,boundary

def profile(k):
    """x_i is the truth vector of bit i of a k-bit row index."""
    ones=(1<<(1<<k))-1
    vec=[ones//((1<<(1<<i))+1)<<(1<<i) for i in range(k)]
    return ones,vec

def bitengine(lut,pins,ones):
    pins.update({'0':0,'1':ones})
    @lru_cache(None)
    def value(w):
        if w in pins:return pins[w]
        args,table=lut[w]
        v=[value(x) for x in args]
        def part(n,t):
            if t==0:return 0
            if t==(1<<(1<<n))-1:return ones
            h=1<<(n-1)
            lo=part(n-1,t&((1<<h)-1));hi=part(n-1,t>>h)
            return lo^(v[n-1]&(lo^hi))
        return part(4,table)
    return value

def check_read(net):
    state,keys,reg,lut,boundary=split(net)
    forms,used=boundary(keys['answer'])
    require(not used&set(keys['target']+keys['commit']),'reader independent')
    # Span the affine boundary with the syndrome first, then independent
    # partial parities. No assumption that the latter are functions of a.
    span={0:0};basis=[]
    for m in MASKS+[p&LOW for p in forms.values()]:
        if m not in span:
            span.update({x^m:y|(1<<len(basis)) for x,y in span.items()})
            basis.append(m)
    require(basis[:6]==MASKS and len(basis)<=14,'reader parity rank')
    @lru_cache(None)
    def deps(w):
        if type(w)==str:return 0
        if w in state:return 1
        if w in keys['question']:return 2
        d=0
        for i in lut[w][0]:d|=deps(i)
        return d
    cut={v for o in used if deps(o)==3 for v in lut[o][0] if deps(v)==1}
    small,vec=profile(len(basis)+1)
    pins={state[-1]:vec[6]}
    for x,p in forms.items():
        value=small if p&HI else 0
        for j in range(len(basis)):
            if span[p&LOW]>>j&1:value^=vec[j+(j>=6)]
        pins[x]=value
    left=bitengine(lut,pins,small)
    big,vec=profile(18)
    pins=dict(zip(keys['question'],vec[7:]))
    for x in cut:
        word=left(x)
        # Index a + 64*z + 128*aux, all assignments of aux must agree.
        base=word&((1<<128)-1)
        require(word==base*(small//((1<<128)-1)),('reader leaks a partial parity',x))
        pins[x]=base*(big//((1<<128)-1))
    right=bitengine(lut,pins,big)
    m=observed()
    for j,x in enumerate(keys['answer']):
        chunks=[]
        for q in range(2048):
            if q<4:chunks.append(bytes(16));continue
            bits=sum(((m[f(a) if z else a][q-4]>>j)&1)<<(a+64*z) for z in range(2) for a in range(64))
            chunks.append(bits.to_bytes(16,'little'))
        require(right(x)==int.from_bytes(b''.join(chunks),'little'),('answer',j))
    return dict(affine_rank=len(basis),cut=len(cut),cut_rows=1<<(len(basis)+1),rows_per_output=1<<18)

def check_write(net):
    state,keys,reg,lut,boundary=split(net)
    forms,used=boundary(reg)
    require(not used&set(keys['question']+keys['commit']),'update independent')
    # Reduced ordered binary decision diagrams. Fixed variable order.
    # 0 and 1 are terminals. Equal branches disappear. Intern every node.
    nodes=[(64,0,0),(64,1,1)]
    @lru_cache(None)
    def node(j,lo,hi):
        if lo==hi:return lo
        require(j<min(nodes[lo][0],nodes[hi][0]),'variable order')
        nodes.append((j,lo,hi))
        return len(nodes)-1
    @lru_cache(None)
    def apply(t,c):
        if max(c)<=1:return (t>>(c[0]+2*c[1]+4*c[2]+8*c[3]))&1
        j=min(nodes[w][0] for w in c)
        def branch(side):
            return apply(t,tuple(nodes[w][side] if nodes[w][0]==j else w for w in c))
        return node(j,branch(1),branch(2))
    # All raw bits are free even after a has been fixed. This is a
    # superset of the physical assignments. The cut is justified by affine().
    raw=[node(i,0,1) for i in range(63)]
    rev=[node(i,1,0) for i in range(63)]
    linear={0:0}
    for j,m in enumerate(MASKS):
        linear.update({x^m:y|(1<<j) for x,y in linear.items()})
    base={'0':0,'1':1};parities={}
    for x,p in forms.items():
        v=p&LOW
        if pop(v)==1:base[x]=(rev if p&HI else raw)[v.bit_length()-1]
        else:parities[x]=(linear[v],int(bool(p&HI)))
    order=[]
    seen=set(base)|set(parities)|set(keys['target'])|{state[-1]}
    def visit(w):
        if w in seen:return
        inputs,t=lut[w]
        for v in inputs:visit(v)
        order.append((w,t,*inputs))
        seen.add(w)
    for w in reg:visit(w)
    for a in range(64):
        base.update({x:((pop(p&a)&1)^b) for x,(p,b) in parities.items()})
        for up in (0,1):
            base[state[-1]]=up
            for t in range(64):
                pins=base.copy()
                for j,u in enumerate(keys['target']):pins[u]=(t>>j)&1
                for w,table,i,j,k,l in order:
                    pins[w]=apply(table,(pins[i],pins[j],pins[k],pins[l]))
                want=raw+[up]
                d=a^(inv(t) if up else t)
                if up and a==t==0:want[-1]=0
                elif not up and a and t==f(a):
                    # old pivot zero -> vertical, one -> horizontal clears it.
                    want[d-1]=0
                    want[-1]=rev[d-1]
                elif d:want[d-1]=rev[d-1]
                require([pins[w] for w in reg]==want,('D',up,a,t))
    return dict(commands=8192,free_bits_per_case=63,affine_outputs=len(parities),nodes=len(nodes))

def check(net):
    return dict(SB_DFF=len(net['reg']),SB_LUT4=len(net['lut']),update=check_write(net),answer=check_read(net))

def saved():
    return json.loads(zlib.decompress((OUT23/'lut.json.z').read_bytes()))

if __name__=='__main__':
    if '--capture' in sys.argv:
        net=extract()
        result=check(net)
        (OUT23/'lut.json.z').write_bytes(zlib.compress(json.dumps(net,separators=(',',':'),sort_keys=True).encode(),9))
        (OUT23/'synthesis.json').write_text(json.dumps(result,indent=2)+'\n')
    result=check(saved())
    require(result==json.loads((OUT23/'synthesis.json').read_text()),'synthesis')
    if '--fresh' in sys.argv:require(extract()==saved() or check(extract())==result,'new netlist')
    print(result)
