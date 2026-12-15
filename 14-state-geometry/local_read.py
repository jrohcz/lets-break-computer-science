"""Alternative local query instead of full-state observation. No global
constant-agenda gate. A time command always advances the pointer.
Two optical/contact selector variants receive one of eight pad hits rather
than measured phase. The movable part only supplies geometric permutation.
"""
from pathlib import Path
from geometry import DESIGNS,MAIN,axes,length,q
from interface import channels,probes
DIRECT={'Sektor':'Rotor','Sektor4':'Mix'}
ALL=MAIN+tuple(DIRECT)
def host(name):return DIRECT.get(name,name)
def blind(d):return DESIGNS[d][1]==['C8']
def shape(name):
    d=host(name)
    mark,clock,_=DESIGNS[d]
    n=length(d)
    return n,channels(mark),8 if name in DIRECT else sum(map(channels,clock))

def generate(name):
    d=host(name)
    direct=name in DIRECT
    a,clock,tour=DESIGNS[d]
    n,b,r=shape(name)
    m=n+len(clock)
    count=b*n+r
    L=[]
    out=L.append
    out('// Physical progress through each command is externally strobed.')
    out('// sense[MSB] is 0 for actuation and 1 for the final occupancy query.')
    out(f'module top(input [{count}:0] sense, input edit, input [2:0] slot,')
    out(f'    output busy,fault, output [{m-1}:0] plus,minus,')
    out(f'    output [{n-1}:0] chosen, output [7:0] guide, output orient);')
    out(f'wire post=sense[{count}];')
    out('wire ask=post | edit;')
    out('wire [2:0] offset=post ? 0 : slot;')
    out("assign orient=ask;" if blind(d) else "assign orient=1'b1;")
    if direct:
        out("assign guide = ask ? (8'd1 << offset) : 0;")
        out(f'wire [7:0] pad=sense[{count-1}:{n*b}];')
        out("wire ok=(|pad) & ((pad & (pad-8'd1))==0);")
        out('wire [7:0] hits = (ask & ok) ? pad : 0;')
    else:
        out('assign guide = 0;')
        out(f'wire [{r-1}:0] angle=sense[{count-1}:{n*b}];')
        out(f'wire [{len(tour)-1}:0] loc;')
        for k,rw in enumerate(tour):
            z=sum(probes(w,i)<<sum(map(channels,clock[:j])) for j,(w,i) in enumerate(zip(clock,rw)))
            out(f"assign loc[{k}] = (angle=={r}'d{z});")
        out('wire ok=|loc;')
        out('wire [2:0] now;')
        for j in range(3):
            out(f'assign now[{j}]='+' | '.join(f'loc[{k}]' for k in range(len(tour)) if k&(1<<j))+';')
        out('wire [2:0] dest=now+offset;')
        out("wire [7:0] hits = (ask & ok) ? (8'd1<<dest) : 0;")
    out(f'wire [{n-1}:0] reject, status, up;')
    for i in range(n):
        block=f'sense[{(i+1)*b-1}:{i*b}]'
        out(f'wire [{b-1}:0] m{i}={block};')
        if a=='P2':
            out(f'assign chosen[{i}]=hits[{i}];')
            out(f"assign reject[{i}]=1'b0;")
            out(f'assign status[{i}]=chosen[{i}] & m{i}[0];')
            out(f'assign up[{i}]=!m{i}[0];')
        else:
            def at(valid):
                return '('+' | '.join(f"(m{i}=={b}'d{probes(a,k)})" for k in range(q(a)) if k%4 in valid)+')'
            out(f'assign chosen[{i}]=hits[{2*i}] | hits[{2*i+1}];')
            out(f'assign reject[{i}]=chosen[{i}] & !{at(range(4))};')
            out(f'assign status[{i}]=(hits[{2*i}] & {at((1,2))}) | (hits[{2*i+1}] & {at((2,3))});')
            out(f'assign up[{i}]=(hits[{2*i+1}]=={at((1,3))});')
    out('assign fault=(orient & !ok) | (|reject);')
    out('assign busy=post & !fault & (|status);')
    out('wire writing=!post & !fault;')
    for i in range(n):
        out(f'assign plus[{i}]=writing & chosen[{i}] & up[{i}];')
        out(f'assign minus[{i}]=writing & chosen[{i}] & !up[{i}];')
    for j,c in enumerate(clock):
        for direction,signal in ((1,'plus'),(-1,'minus')):
            if blind(d):
                cond="1'b1" if direction==1 else "1'b0"
            else:
                phases=[]
                for k,rw in enumerate(tour):
                    dx=tour[(k+1)%len(tour)][j]-rw[j]
                    if c.startswith('C'):dx=(dx+1)%q(c)-1
                    if dx==direction:phases.append(f'loc[{k}]')
                cond=' | '.join(phases) if phases else "1'b0"
            out(f'assign {signal}[{n+j}]=writing & !edit & ({cond});')
    out('endmodule')
    Path('rtl/local_'+name+'.v').write_text('\n'.join(L)+'\n')

if __name__=='__main__':
    for name in ALL:generate(name)
