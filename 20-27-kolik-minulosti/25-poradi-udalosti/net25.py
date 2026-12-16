"""Extract the actual mapped logic. For each configuration prove the entire
truth table of a single event and both visible wires. This is a gate audit,
not a claim that the experiments were placed on an FPGA."""
from circuit25 import *
from functools import lru_cache

def extract(name,directory=BUILD,width=None):
    obj=load(directory/(name+'.json'))['modules']['bit25']
    if width is None:width=TYPES[name][1]
    Q=obj['netnames']['retained']['bits']
    ports={k:v['bits'] for k,v in obj['ports'].items()}
    d={};lut={}
    for c in obj['cells'].values():
        t=c['type'];p=c['connections']
        if t=='SB_LUT4':
            o=p['O'][0];ensure(o not in lut,'LUT driver')
            lut[o]=([p['I%d'%i][0] for i in range(4)],int(c['parameters']['LUT_INIT'],2))
        else:
            ensure(t in ('SB_DFF','SB_DFFSR','SB_DFFE') and p['C']==ports['commit'],'register type')
            q=p['Q'][0];ensure(q not in d,'register driver')
            d[q]=(p['D'][0],p['R'][0] if t=='SB_DFFSR' else '0',p['E'][0] if t=='SB_DFFE' else '1')
    ensure(len(Q)==width and set(Q)==set(d) and not set(Q)&set(lut),'Q')
    # The indices of the first pins are fixed. Every LUT only uses earlier pins.
    pins=['0','1',ports['choice'][0]]+Q+ports.get('stage',[])+ports.get('joint',[])
    ensure(len(set(pins))==len(pins) and not set(pins)&set(lut),'pins')
    wire={x:i for i,x in enumerate(pins)}
    nodes=[]
    def visit(x):
        if x not in wire:
            inputs,t=lut[x]
            args=[visit(i) for i in inputs]
            wire[x]=len(pins)+len(nodes)
            nodes.append(args+[t])
        return wire[x]
    ff=[[visit(u),visit(reset),visit(en)] for u,reset,en in (d[q] for q in Q)]
    outputs=[visit(ports['ready'][0]),visit(ports['had'][0])]
    ensure(len(nodes)==len(lut),'all active')
    return dict(pins=len(pins),ff=ff,output=outputs,nodes=nodes)

def evaluate(net,width,marked,joint=False):
    n=1+width+5*marked+int(joint)
    ones=(1<<(1<<n))-1
    vec=[ones//((1<<(1<<i))+1)<<(1<<i) for i in range(n)]
    v=[0,ones]+vec
    ensure(len(v)==net['pins'] and len(net['ff'])==width,'pins')
    for *args,t in net['nodes']:
        ensure(len(args)==4 and min(args)>=0 and max(args)<len(v) and 0<=t<=65535,'logic')
        q=[v[x] for x in args]
        def mux(k,s):
            if not s:return 0
            if s==(1<<(1<<k))-1:return ones
            j=1<<(k-1)
            lo=mux(k-1,s&((1<<j)-1));hi=mux(k-1,s>>j)
            return lo^(q[k-1]&(lo^hi))
        v.append(mux(4,t))
    # SB_DFFSR presents zero on a rising event if R is high.
    return [((v[d]&v[enable])|(v[3+j]&(ones^v[enable])))&(ones^v[reset])
            for j,(d,reset,enable) in enumerate(net['ff'])]+[v[q] for q in net['output']]

def check(name,net):
    task,width=TYPES[name]
    spec=load(OUT/'orders.json')[task]
    _,edge,off,_=layout(spec['order'],words())
    marked=(name=='marked')
    observed=evaluate(net,width,marked)
    n=1+width+5*marked
    bitmaps=[bytearray(1<<(n-3)) for _ in range(width+2)]
    for i in range(1<<n):
        choice=i&1
        state=(i>>1)&((1<<width)-1)
        if marked:
            k=i>>(1+width)
            ready=k==18;had=ready and state&1
            y=edge[k][state][choice] if k<=18 and state<len(edge[k]) else 0
        else:
            k=next((k for k in range(19) if state<off[k+1]),19)
            ready=(k==18);had=state==off[-1]-1
            y=edge[k][state-off[k]][choice]+off[min(k+1,18)] if k<19 else 0
        value=y|(int(ready)<<width)|(int(had)<<(width+1))
        while value:
            z=value&-value
            bitmaps[z.bit_length()-1][i//8]|=1<<(i%8)
            value^=z
    for j,(seen,raw) in enumerate(zip(observed,bitmaps)):
        ensure(seen==int.from_bytes(raw,'little'),(name,'wrong function',j))
    return dict(storage=width,LUT4=len(net['nodes']),DFFSR=sum(r!=0 for d,r,e in net['ff']),
                DFFE=sum(e!=1 for d,r,e in net['ff']),
                tested_rows=1<<n,order=spec['order'],level_sizes=spec['classes'])

def path(name):return OUT/(name+'.json.z')
def read(name):return json.loads(zlib.decompress(path(name).read_bytes()))
def audit_net(capture=False,fresh=False):
    stats={}
    for name in TYPES:
        ensure((HERE/(name+'.v')).read_text()==equations(name),'Verilog emission')
        if capture:
            obj=extract(name)
            check(name,obj)
            path(name).write_bytes(zlib.compress(json.dumps(obj,separators=(',',':')).encode(),9))
        net=read(name)
        stats[name]=check(name,net)
        if fresh:ensure(extract(name)==net or check(name,extract(name))==stats[name],'fresh')
        # Deliberately change a path into Q and an observable output in RAM.
        for point in (net['ff'][0][0],net['output'][1]):
            cell=net['nodes'][point-net['pins']]
            cell[4]^=65535
            try:check(name,net)
            except RuntimeError as err:ensure('wrong function' in str(err),'control')
            else:raise RuntimeError('changed logic accepted')
            finally:cell[4]^=65535
        print(name,stats[name],flush=True)
    file=OUT/'synthesis.json'
    if capture:file.write_text(json.dumps(stats,indent=2)+'\n')
    ensure(load(file)==stats,'synthesis')
if __name__=='__main__':audit_net('--capture' in sys.argv,'--fresh' in sys.argv)
