"""Symbolically evaluate all the observable rows of each mapped network.
A full 262144-bit vector acts as one signal. Iterate over each permitted
single edit plus zero. There is no assumption of a binary-encoded button."""
from wires import *
def archive(m):return OUT/('read%d.json.z'%m)
def logic(net,m):
    ports={k:v['bits'] for k,v in net['ports'].items()}
    kept=net['netnames']['kept']['bits']
    ensure(set(ports)=={'commit','turn','had'} and len(kept)==len(ports['turn'])==18,'interface')
    ensure(len(ports['commit'])==len(ports['had'])==1,'one observation')
    out=ports['had'][0]
    lut={};ff={}
    for c in net['cells'].values():
        t=c['type'];p=c['connections']
        if t=='SB_LUT4':
            y=p['O'][0];ensure(y not in lut,'multiple drivers')
            lut[y]=([p[f'I{i}'][0] for i in range(4)],int(c['parameters']['LUT_INIT'],2))
        else:
            ensure(t=='SB_DFF' and p['C']==ports['commit'],'clock and cell type')
            q=p['Q'][0];ensure(q not in ff,'register')
            ff[q]=p['D'][0]
    ensure(len(ff)==m and set(ff)==set(kept+([out] if m==19 else [])),'all persistent outputs')
    pins=['0','1']+kept+ports['turn']
    ensure(len(set(pins))==len(pins) and not set(lut)&set(pins+[ports['commit'][0]]) and not set(lut)&set(ff),'pins')
    lines={v:j for j,v in enumerate(pins)}
    nodes=[]
    def visit(w):
        if w not in lines:
            # No output depends on the old lamp, the clock or any other
            # input besides turn and kept. A missing pin is an error.
            args,t=lut[w]
            sources=[visit(u) for u in args]
            lines[w]=len(lines)
            nodes.append(sources+[t])
        return lines[w]
    nxt=[visit(ff[q]) for q in kept]
    sensor=visit(out if m==18 else ff[out])
    ensure(len(nodes)==len(lut),'every active gate')
    return nodes,nxt,sensor

def trial(nodes,nxt,sensor,m,controls):
    full=(1<<N)-1
    bits=[full//((1<<(1<<k))+1)<<(1<<k) for k in range(18)]
    truth=int.from_bytes(ROM.read_bytes(),'little')
    ensure((truth&1)==0,'initial lamp')
    for mask in controls:
        v=[0,full]+bits+[full if mask>>j&1 else 0 for j in range(18)]
        for *pins,t in nodes:
            a=[v[i] for i in pins]
            def mux(k,s):
                if not s:return 0
                if s==(1<<(1<<k))-1:return full
                h=1<<(k-1);lo=mux(k-1,s&((1<<h)-1));hi=mux(k-1,s>>h)
                return lo^(a[k-1]&(lo^hi))
            v.append(mux(4,t))
        for j,w in enumerate(nxt):
            ensure(v[w]==(bits[j]^(full if mask>>j&1 else 0)),'wrong state function')
        answer=truth
        if m==19 and mask:
            z=bits[mask.bit_length()-1]
            answer=((truth&z)>>mask)|((truth&(full^z))<<mask)
        ensure(v[sensor]==answer,'wrong visible function')
        del v

def tests(m,obj):
    net=obj['modules']['change27']
    nodes,nxt,sensor=logic(net,m)
    controls=[0]+list(ONE)
    trial(nodes,nxt,sensor,m,controls)
    for pin in (nxt[0],sensor):
        unit=nodes[pin-38]
        unit[-1]^=65535
        try:trial(nodes,nxt,sensor,m,[0])
        except RuntimeError as err:ensure('wrong' in str(err),'control failed at incorrect layer')
        else:raise RuntimeError('altered gate accepted')
        finally:unit[-1]^=65535
    return dict(storage=m,selectors=len(topology()),lut4=len(nodes),checks=len(controls)*N,alterations_rejected=2)

def verify_nets(report=False,fresh=False):
    details=[]
    for m in (18,19):
        ensure((HERE/f'read{m}.v').read_text()==verilog(m),'source net')
        if report and not archive(m).exists():
            net=(BUILD/f'read{m}.json').read_bytes()
            preserve(archive(m),zlib.compress(net,9),True)
        saved=json.loads(zlib.decompress(archive(m).read_bytes()))
        result=tests(m,saved)
        if fresh:ensure(tests(m,load(BUILD/f'read{m}.json'))==result,'new synthesis')
        details.append(result);print(result,flush=True)
    file=OUT/'gates.json'
    if report and not file.exists():save(file,details)
    ensure(load(file)==details,'recorded net counts')
    return details
if __name__=='__main__':verify_nets('--record' in sys.argv,'--fresh' in sys.argv)
