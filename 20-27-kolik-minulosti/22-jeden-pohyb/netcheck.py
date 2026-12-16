"""Exact check of the synthesized LUTs, treating every register as a free bit.
First identify the parity trees by deriving affine forms from the LUTs.
Then verify truth bitmaps beyond that cut including all input combinations.
"""
from functools import lru_cache
import zlib
from generate import *
def net():
    obj=json.loads((BUILD/'net.json').read_text())['modules']['future']
    state=obj['netnames']['next_state.stored']['bits']
    keys={p:v['bits'] for p,v in obj['ports'].items()}
    regs={}
    lut={}
    for v in obj['cells'].values():
        conn=v['connections'];typ=v['type']
        if typ=='SB_LUT4':
            lut[conn['O'][0]]=([conn['I%d'%i][0] for i in range(4)],int(v['parameters']['LUT_INIT'],2))
        elif typ=='SB_DFF':
            require(conn['C']==keys['commit'],'all on one event')
            regs[conn['Q'][0]]=conn['D'][0]
        else:require(typ=='$scopeinfo','unexpected logic')
    require(len(state)==len(regs)==63 and set(state)==set(regs),'physical registers')
    return dict(state=state,keys=keys,reg=[regs[x] for x in state],lut={str(x):v for x,v in lut.items()})
def check(net):
    lut={int(k):v for k,v in net['lut'].items()}
    state=net['state'];keys=net['keys'];reg=net['reg']
    high=1<<63
    @lru_cache(None)
    def affine(x):
        if x=='0':return 0
        if x=='1':return high
        if x in state:return 1<<state.index(x)
        if x not in lut:return None
        w,table=lut[x]
        a=[affine(i) for i in w]
        if None in a:return None
        zero=table&1
        coeff=sum(1<<j for j in range(4) if ((table>>(1<<j))&1)^zero)
        for v in range(16):
            if any((v>>i)&1 for i,j in enumerate(w) if j=='0'):continue
            if (pop(v&coeff)%2^zero)!=((table>>v)&1):return None
        q=zero*high
        for i in range(4):
            if coeff>>i&1:q^=a[i]
        return q
    cut={x:affine(x) for x in lut if affine(x) is not None and (affine(x)&(high-1)) in MASKS}
    require({v&(high-1) for v in cut.values()}==set(MASKS),('missing parity cut',cut))
    # ABC also uses two partial parities directly in four reader LUTs.
    # Introduce one unconstrained auxiliary bit for the first half, and
    # express the second as its XOR with the exact sum. Check both choices.
    pairs=set()
    for w,t in lut.values():
        if all(affine(z) is not None for z in w) and (sum(z in cut for z in w)>0):
            for a,b in combinations(w,2):
                if not (a in lut and b in lut) or a in cut or b in cut:continue
                p=affine(a)^affine(b)
                if (p&(high-1)) in MASKS:pairs.add((min(a,b),max(a,b),p))
    require(len(pairs)==1,('expected split parity',pairs))
    wa,wb,wform=next(iter(pairs))
    @lru_cache(None)
    def raw(x):
        if x in cut or x in (wa,wb) or type(x)==str:return frozenset()
        if x in lut:return frozenset().union(*(raw(i) for i in lut[x][0]))
        return frozenset([x])
    for bit,x in enumerate(reg):
        require(raw(x)&set(state)=={state[bit]} and not (raw(x)-set(state+keys['target']+keys['relative'])),('reg dependency',bit))
    require(all(raw(x)<=set(keys['question']) for x in keys['answer']),'reader dependency')
    def word(f,bits):
        data=bytearray(1<<(bits-3))
        for i in range(1<<bits):
            if f(i):data[i//8]|=1<<(i%8)
        return int.from_bytes(data,'little')
    def engine(bits):
        ones=(1<<(1<<bits))-1
        vs=[word(lambda i:i>>j&1,bits) for j in range(bits)]
        inputs={'0':0,'1':ones}
        for x,m in cut.items():inputs[x]=vs[MASKS.index(m&(high-1))]^(ones if m&high else 0)
        inputs[wa]=vs[-1]
        inputs[wb]=vs[-1]^vs[MASKS.index(wform&(high-1))]^(ones if wform&high else 0)
        @lru_cache(None)
        def val(x):
            if x in inputs:return inputs[x]
            wires,t=lut[x]
            args=[val(z)for z in wires]
            def mux(k,s):
                if s==0:return 0
                if s==(1<<(1<<k))-1:return ones
                top=1<<(k-1);mask=(1<<top)-1
                lo=mux(k-1,s&mask);hi=mux(k-1,s>>top)
                return lo^(args[k-1]&(lo^hi))
            return mux(4,t)
        return inputs,vs,val
    pins,vs,f=engine(15)
    pins.update(zip(keys['target'],vs[6:12]));pins[keys['relative'][0]]=vs[12]
    for x in state:pins[x]=vs[13]
    for j,x in enumerate(reg):
        expected=word(lambda i:((i>>13)&1)^((((i>>6)&63)^(0 if i>>12&1 else i&63))==j+1),15)
        require(f(x)==expected,('next value',j))
    m=observed()
    pins,vs,f=engine(18)
    pins.update(zip(keys['question'],vs[6:]))
    for j,x in enumerate(keys['answer']):
        expected=word(lambda i:((m[i&63][((i>>6)&2047)-4] if ((i>>6)&2047)>=4 else 0)>>j)&1,18)
        require(f(x)==expected,('read',j))
    return dict(SB_DFF=len(reg),SB_LUT4=len(lut),parity_forms=len(cut),raw_inputs_per_parity=32,
                combinations_checked_per_D=1<<15,combinations_checked_per_output=1<<18,
                event_domain='2**63 stored patterns x 64 commands x 2 modes',matrix=64*2044)
def record():
    target=OUT/'lut.json.z'
    if '--capture' in sys.argv:
        data=net()
        result=check(data)
        target.write_bytes(zlib.compress(json.dumps(data,separators=(',',':'),sort_keys=True).encode(),9))
        (OUT/'synthesis.json').write_text(json.dumps(result,indent=2)+'\n')
    result=check(json.loads(zlib.decompress(target.read_bytes())))
    require(result==json.loads((OUT/'synthesis.json').read_text()),'synthesis record')
    if '--fresh' in sys.argv:require(check(net())==result,'new netlist')
    print(result)
if __name__=='__main__':record()
