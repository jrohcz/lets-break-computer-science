"""Derive a fixed reader from observation only. The mux network is one
Boolean function with no instruction, address counter or stored intermediate.
Control bits are the physical levers in the chronological order of E24."""
from past import *
import subprocess as sp,os
EDA=HERE.parent/'22-jeden-pohyb'/'build'
def topology():
    y=raw()
    layer=y;edges=[]
    for i in range(18):
        local={};up=[]
        for a,b in zip(layer[::2],layer[1::2]):
            if a==b:up.append(a);continue
            if (a,b) not in local:
                local[a,b]=len(edges)+2
                edges.append((i,a,b))
            up.append(local[a,b])
        layer=up
    ensure(layer==[len(edges)+1] and len(edges)==1677,'readout')
    return edges

def constant():
    links=topology()
    # a and b are two 11-bit wires, i selects one of the stored switches.
    return b''.join(struct.pack('<I',a|(b<<11)|(i<<22)) for i,a,b in links)
def array27():
    data=memoryview(constant()).cast('I')
    return '#define START27 %dU\nstatic const uint32_t selector27[]={\n'%(len(data)+1)+''.join(
        ','.join('%dU'%n for n in data[i:i+10])+',\n' for i in range(0,len(data),10))+'};\n'

def verilog(m):
    ensure(m in (18,19),'physical width')
    edges=topology()
    lines=['// One event is a one-hot mask. Bit 17 is Once. Bit 0 is box.',
        'module change27(input commit, input [17:0] turn, output had);',
        "  reg [17:0] kept=18'd0;",
        "  wire [17:0] target=kept ^ turn;",
        "  always @(posedge commit) kept <= target;",
        "  wire [17:0] sense="+('kept;' if m==18 else 'target;'),
        "  wire [%d:0] q;"%(len(edges)+1),
        "  assign q[0]=1'b0;",
        "  assign q[1]=1'b1;"]
    for k,(i,a,b) in enumerate(edges,2):
        lines.append('  assign q[%d]=sense[%d] ? q[%d] : q[%d];'%(k,i,b,a))
    line='q[%d]'%(len(edges)+1)
    if m==19:lines+=["  reg lamp=1'b0;",'  always @(posedge commit) lamp <= '+line+';','  assign had=lamp;']
    else:lines+=['  assign had='+line+';']
    return '\n'.join(lines+['endmodule',''])

def synth(m):
    root=EDA/'eda'
    env=os.environ.copy()
    env.update(PYTHONPATH=str(root),YOWASP_CACHE_DIR=str(EDA/'wasm'),RAYON_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    cmd=f'read_verilog read{m}.v; synth_ice40 -top change27 -nobram -json build/read{m}.json; stat'
    with (BUILD/f'read{m}.log').open('w') as f:
        sp.run([sys.executable,'-B',str(root/'bin'/'yowasp-yosys'),'-p',cmd],cwd=HERE,env=env,
               stdout=f,stderr=sp.STDOUT,check=True)
    obj=load(BUILD/f'read{m}.json')['modules']['change27']
    print(m,collections.Counter(c['type'] for c in obj['cells'].values()),obj['netnames']['kept']['bits'],flush=True)
if __name__=='__main__':
    BUILD.mkdir(exist_ok=True)
    preserve(HERE/'wires.e27',constant(),'--write' in sys.argv)
    for m in (18,19):
        preserve(HERE/f'read{m}.v',verilog(m).encode(),'--write' in sys.argv)
        if '--synth' in sys.argv:synth(m)
