"""Combinational update and decoder around one word. E20 supplies the reader."""
from law import HERE, BUILD23, E22, require
from generate import MASKS, emit as emit22
from collections import Counter
import json, os, subprocess, sys

def emit():
    lines=[
        '// E23. Generated from the E20 observations and the E23 movement law.',
        'module replace64(input [63:0] stored, input [5:0] target,',
        '    output [5:0] decoded, output [63:0] changed);',
        '    wire [5:0] base;']
    for i,mask in enumerate(MASKS):
        lines.append("    assign base[%d] = ^(stored[62:0] & 63'h%016x);"%(i,mask))
    lines += [
        "    wire upper = stored[63];",
        "    wire [5:0] mul = {base[4:0],1'b0} ^ {4'd0,base[5],base[5]};",
        "    wire [5:0] inv = {target[0],target[5:1]} ^ {5'd0,target[0]};",
        "    wire [5:0] goal = upper ? inv : target;",
        "    wire [5:0] diff = base ^ goal;",
        "    wire [63:0] one = 64'd1 << diff;",
        "    wire pivot = |(stored[62:0] & one[63:1]);",
        "    wire vertical = upper ? (!base && !target) : (|base && target == mul && !pivot);",
        "    assign changed = stored ^ (vertical ? 64'h8000000000000000 : {1'b0,one[63:1]});",
        "    assign decoded = upper ? mul : base;",
        "endmodule", "",
        "module future(input commit, input [5:0] target,",
        "    input [10:0] question, output reg [10:0] answer);",
        "    reg [63:0] stored = 64'd0;",
        "    wire [63:0] changed;",
        "    wire [5:0] decoded;",
        "    replace64 next_state(stored, target, decoded, changed);",
        "    always @(posedge commit) stored <= changed;"]
    body=emit22().splitlines()
    start=next(i for i,s in enumerate(body) if s.startswith('    wire [63:0] q'))
    return '\n'.join(lines+body[start:]+[''])

def synth():
    root=E22/'build'/'eda'
    env=os.environ.copy()
    env.update(PYTHONPATH=str(root),YOWASP_CACHE_DIR=str(E22/'build'/'wasm'),
               RAYON_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    cmd='read_verilog future23.v; synth_ice40 -top future -nobram -json build/net23.json; stat'
    with (BUILD23/'synth.log').open('w') as f:
        subprocess.run([sys.executable,'-B',str(root/'bin'/'yowasp-yosys'),'-p',cmd],cwd=HERE,env=env,
                       stdout=f,stderr=subprocess.STDOUT,check=True)
    data=json.loads((BUILD23/'net23.json').read_text())
    cells=data['modules']['future']['cells']
    print(Counter(c['type'] for c in cells.values()))

if __name__=='__main__':
    BUILD23.mkdir(exist_ok=True)
    (HERE/'future23.v').write_text(emit())
    if '--synth' in sys.argv:synth()
