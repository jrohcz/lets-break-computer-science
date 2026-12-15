"""Generate a combinational transducer from raw sensor outputs to drive requests.
No hidden storage. One of the 2m directed enables may be high. When the sensor
pattern is physically impossible we reject it and suppress movement.
"""
import math
from pathlib import Path
from geometry import DESIGNS, q, axes, length, phase, B

def channels(a): return q(a)//2 if a[0]=='C' else q(a)-1
def probes(a,z):
    n=q(a)
    if a[0]=='P':return (1<<z)-1
    # Half-plane comparisons with n/2 diameters. First site centered halfway
    # between two boundary rays. Probe j changes on crossing j -> j+1.
    return (1<<z)-1 if z<n//2 else (1<<(n//2))-(1<<(z-n//2))

def sense(ax,s):
    return sum(probes(a,z)<<sum(map(channels,ax[:i])) for i,(a,z) in enumerate(zip(ax,s)))

def generate(d):
    ax=axes(d)
    m,n=len(ax),length(d)
    count=sum(map(channels,ax))
    lines=[]
    add=lines.append
    add(f'// {d}: {", ".join(ax)}, read every projection before motion')
    add(f'module top(input [{count-1}:0] sense, input edit, input [2:0] slot,')
    add(f'           output busy, output fault, output [{m-1}:0] plus, minus);')
    start=0
    goods=[]
    for i,a in enumerate(ax):
        c=channels(a)
        add(f'wire [{c-1}:0] v{i} = sense[{start+c-1}:{start}];')
        add(f'wire [{q(a)-1}:0] at{i};')
        for z in range(q(a)):
            add(f"assign at{i}[{z}] = (v{i} == {c}'d{probes(a,z)});")
        start+=c
        goods.append(f'(|at{i})')
    def site(i,zs):
        return '('+' | '.join(f'at{i}[{z}]' for z in zs)+')'
    add('wire [7:0] marks;')
    for i in range(n):
        if ax[i]==B: add(f'assign marks[{i}] = v{i}[0];')
        else:
            for j,labels in enumerate(((1,2),(2,3))):
                add(f'assign marks[{2*i+j}] = '+site(i,[z for z in range(q(ax[i])) if z%4 in labels])+';')
    path=DESIGNS[d][2]
    add(f'wire [{len(path)-1}:0] loc;')
    for k,row in enumerate(path):
        add(f'assign loc[{k}] = '+' & '.join(f'at{n+j}[{z}]' for j,z in enumerate(row))+';')
    add('wire valid = '+' & '.join(goods)+' & (|loc);')
    add('assign fault = !valid;')
    add('wire [2:0] now;')
    for j in range(3):
        add(f'assign now[{j}] = '+' | '.join(f'loc[{k}]' for k in range(len(path)) if (k>>j)&1)+';')
    add('wire [2:0] dest = now + slot;')
    add('assign busy = valid & marks[now];')
    add('wire advance = valid & !edit & (|marks) & !(&marks);')
    for i in range(n):
        if ax[i]==B:
            add(f"wire hit{i} = valid & edit & (dest == 3'd{i});")
            add(f'wire forward{i} = !marks[{i}];')
        else:
            add(f"wire hit{i} = valid & edit & (dest[2:1] == 2'd{i});")
            add(f'wire forward{i} = (dest[0] == '+site(i,range(1,q(ax[i]),2))+');')
        add(f'assign plus[{i}] = hit{i} & forward{i};')
        add(f'assign minus[{i}] = hit{i} & !forward{i};')
    for i in range(n,m):
        for direction,name in ((1,'plus'),(-1,'minus')):
            rows=[]
            for j,row in enumerate(path):
                a=row[i-n]
                b=path[(j+1)%len(path)][i-n]
                delta=b-a
                if ax[i][0]=='C': delta=(delta+1)%q(ax[i])-1
                if delta==direction:rows.append(f'loc[{j}]')
            s=' | '.join(rows) if rows else "1'b0"
            add(f'assign {name}[{i}] = advance & ({s});')
    add('endmodule')
    Path('rtl/'+d+'.v').write_text('\n'.join(lines)+'\n')

if __name__=='__main__':
    from geometry import MAIN
    for name in MAIN:generate(name)
