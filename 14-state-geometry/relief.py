"""Exact nine-axis witness. Read the stored relief with NO solver required."""
from pathlib import Path
from itertools import product
from collections import Counter
import json
from geometry import rotate,export
FIELD=tuple(int(c) for c in Path('relief16.txt').read_text() if c.isdigit())
assert len(FIELD)==256 and set(FIELD)==set(range(8))
def label(index):
    phase=FIELD[index]
    row,column=divmod(index,16)
    return phase,(phase+row+column)%2
def adjacent(k):
    x,y=divmod(k,16)
    return [16*u+v for u,v in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)) if 0<=u<16 and 0<=v<16]
def select(k,tick):
    p,b=label(k)
    return next(v for v in adjacent(k) if label(v)==((p+int(tick))%8,b^int(not tick)))
def pattern(s):
    k,z=s
    p,b=label(k)
    return rotate(z+128*b,p)
def move(s,a):
    k,z=s
    if a==8:return (select(k,True),z) if pattern(s) not in [0,255] else s
    h=(a+label(k)[0])%8
    return (k,z^(1<<h)) if h<7 else (select(k,False),z)
def main():
    report=[]
    for k in range(256):
        p,b=label(k)
        assert FIELD[16*(k%16)+15-k//16]==(p+2)%8
        report.append(dict(row=k//16,column=k%16,phase=p,mark=b,edit=select(k,False),tick=select(k,True)))
    export(report,'results/relief.csv')
    dist=Counter()
    for s in product(range(256),range(128)):
        x=pattern(s);dist[x]+=1
        for a in range(9):
            u,v=move(s,a)
            c,h=s
            expected=(x>>1)|((x&1)<<7) if a==8 else x^(1<<a)
            assert pattern((u,v))==expected
            assert abs(u//16-c//16)+abs(u%16-c%16)+(h^v).bit_count()==int(x!=expected)
    assert len(dist)==256 and set(dist.values())=={128}
    queue=[(0,0)]
    seen=set(queue)
    for s in queue:
        for a in range(9):
            nxt=move(s,a)
            if nxt not in seen:
                queue.append(nxt);seen.add(nxt)
    assert len({pattern(x) for x in queue})==256
    print('P16 all physical states: 32768, all 294912 semantic transitions verified. Reachable:',len(seen))
    Path('results/relief_proof.json').write_text(json.dumps(dict(checked=294912,reachable=len(seen),positions=len(set(s[0] for s in seen)),futures=256),indent=2)+'\n')

def generate():
    lines=[]
    add=lines.append
    add('module top(input [36:0] sense, input edit, input [2:0] slot, output busy,fault, output [8:0] plus, minus);')
    add('wire [14:0] x=sense[21:7], y=sense[36:22];')
    add("wire valid = ((x & (x + 15'd1))==0) & ((y & (y + 15'd1))==0);")
    add('assign fault = !valid;')
    for axis in ['x','y']:
        add(f'wire [3:0] {axis}code;')
        for b in range(4):
            add(f'assign {axis}code[{b}] = '+' ^ '.join(f'{axis}[{j}]' for j in range(15) if (j+1)%(1<<b)==0)+';')
    add('reg [7:0] r;')
    add('always @* case ({xcode,ycode})')
    for k in range(256):
        p,h=label(k)
        op=lambda tick:[16,-16,1,-1].index(select(k,tick)-k)
        add(f"8'd{k}: r=8'd{p+8*h+16*op(False)+64*op(True)};")
    add('endcase')
    add('wire [7:0] marks={r[3],sense[6:0]};')
    add('wire [2:0] u = r[2:0] + slot;')
    add('assign busy=valid & marks[r[2:0]];')
    for i in range(7):
        add(f"assign plus[{i}]=valid & edit & (u==3'd{i}) & !marks[{i}];")
        add(f"assign minus[{i}]=valid & edit & (u==3'd{i}) & marks[{i}];")
    add("wire action=valid & (edit ? u==3'd7 : ((|marks) & !(&marks)));")
    add('wire [1:0] sel=edit ? r[5:4] : r[7:6];')
    for i,c in enumerate(['plus[7]','minus[7]','plus[8]','minus[8]']):
        add(f'assign {c} = action & (sel=={i});')
    add('endmodule')
    Path('rtl/Relief.v').write_text('\n'.join(lines)+'\n')
if __name__=='__main__':main();generate()
