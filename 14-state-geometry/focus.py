"""One initial observation of orientation, temporary hold, read actual
occupancy after the pulse. No information survives in the controller.
Storage order: 8 data marks then a three-sign cyclic orientation.
B = straight. A = arc (same controller as B). Q = pairs on circles.
R = antipodal rings with fixed drive direction.
"""
from pathlib import Path
from itertools import product
WIRES='BQR'
CONFIGS=[''.join(k) for k in product(WIRES,repeat=2)]
VARIANTS=[''.join(k) for k in product('BQRA',repeat=2)]

def wire(key):
    return key.replace('A','B')

def source(key,tour=None):
    mark,orient=key
    assert key in CONFIGS
    n=4 if mark=='Q' else 8
    m=n+(2 if orient=='Q' else 3)
    lines=[]
    add=lines.append
    add('// bits 10:8 are captured BEFORE motion, valid through this command')
    add('// sense[11] selects the post-motion query. All data marks are fresh.')
    add('module top(input [11:0] sense, input edit, input [2:0] slot,')
    add('    output [7:0] chosen, output busy,')
    add(f'    output [{m-1}:0] plus,minus);')
    add('wire post = sense[11];')
    add('wire [2:0] z = sense[10:8];')
    if tour is None:
        add('wire [2:0] now = z ^ (z>>1) ^ (z>>2);')
    else:
        add('wire [2:0] now;')
        for k in range(3):
            add(f'assign now[{k}] = '+' | '.join(f"(z==3'd{g})" for j,g in enumerate(tour) if j>>k&1)+';')
    add('wire [2:0] target = now + (post ? {2\'b00,!edit} : slot);')
    add('wire [7:0] loc = (8\'b1<<target);')
    add('wire [7:0] data = sense[7:0];')
    add('wire act = !post & edit;')
    add('wire tick = !post & !edit;')
    add('assign busy = post & (|(data & loc));')
    if mark=='R':
        add("assign chosen = post ? loc : 8'b0;")
        add("assign plus[7:0] = act ? loc : 8'b0;")
        add("assign minus[7:0] = 8'b0;")
    elif mark=='B':
        add("assign chosen = (post | edit) ? loc : 8'b0;")
        add("assign plus[7:0] = act ? (loc & ~data) : 8'b0;")
        add("assign minus[7:0] = act ? (loc & data) : 8'b0;")
    else:
        for i in range(4):
            add(f'wire h{i} = (|loc[{2*i+1}:{2*i}]);')
            add(f'wire u{i} = ((^data[{2*i+1}:{2*i}])==target[0]);')
            add(f'assign chosen[{2*i+1}:{2*i}] = post ? loc[{2*i+1}:{2*i}] : {{2{{edit & h{i}}}}};')
            add(f'assign plus[{i}] = act & h{i} & u{i};')
            add(f'assign minus[{i}] = act & h{i} & !u{i};')
    if tour is not None:
        contacts={f'{name}[{k}]':[] for k in range(n,m) for name in ('plus','minus')}
        for j,a in enumerate(tour):
            z=tour[(j+1)%8]
            i=(a^z).bit_length()-1
            assert a^z==1<<i
            if orient=='Q' and i<2:
                axis=n
                forward=((z&3)-(a&3) in (1,2,-1,-2)) and (0,1,3,2)[((0,1,3,2).index(a&3)+1)%4]==(z&3)
            else:
                axis=n+i-int(orient=='Q')
                forward=z>a or orient=='R'
            k=('plus' if forward else 'minus')+f'[{axis}]'
            contacts[k].append(f"(z==3'd{a})")
        for k,v in contacts.items():
            value=' | '.join(v) or "1'b0"
            add(f'assign {k} = tick & ({value});')
    elif orient=='Q':
        add(f"assign plus[{n}] = tick & !z[2] & (now!=3);")
        add(f"assign minus[{n}] = tick & z[2] & (now!=7);")
        add(f"assign plus[{n+1}] = tick & (now==3);")
        add(f"assign minus[{n+1}] = tick & (now==7);")
    else:
        add("wire [2:0] next = now + 3'b1;")
        add("wire [2:0] moving = tick ? z ^ next ^ (next>>1) : 0;")
        pos,neg=("moving","3'b0") if orient=='R' else ('moving & ~z','moving & z')
        add(f'assign plus[{n+2}:{n}] = {pos};')
        add(f'assign minus[{n+2}:{n}] = {neg};')
    add('endmodule')
    return '\n'.join(lines)+'\n'

def generate(key):
    Path('rtl/focus_'+key+'.v').write_text(source(key))

if __name__=='__main__':
    for key in CONFIGS:generate(key)
