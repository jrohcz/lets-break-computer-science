"""Sharp exclusion for arbitrary symmetric increasing wells on regular pitches.
Elementary interval arithmetic only. M is dominated by the maximal allowed
slope profile, even without limiting the energy spent on barriers. See TVAR.md.
"""
import json
from functools import lru_cache
from fractions import Fraction as F
from pathlib import Path
from circle_bound import B,down,up,neg_exp
from line_theorem import PI0,PI1
from substance import TAU,L,lower,root_up,round_up,round_down

def exponential(v):
    assert 0<=v<=100
    a,b=neg_exp(down(v),up(v))
    return F(a,B),F(b,B)

def constant_grid(x):
    return F(down(x),B),F(up(x),B)

def root_pair(x):
    u=root_up(x)
    return u-F(1,B),u

@lru_cache(None)
def integrals(k):
    """In t=pi*y units, integrate exp(+/-50*k*t^2) from 0 to 1/2.
    The alternating series is bounded by the last two partial sums.
    In the positive series bound the remaining terms by a geometric tail.
    """
    c=F(25,2)*k
    assert 0<c<20
    a=p=t=F(1,2)
    for j in range(1,129):
        t=t*c*(2*j-1)/(j*(2*j+1))
        a+=(-1)**j*t
        p+=t
    tail=t*c/(129-c)
    assert 0<t<F(1,10**40) and 0<tail<F(1,10**40)
    v0,v1=exponential(c)
    slope=50*k
    al=constant_grid(a-t+v0/slope)[0]
    ah=constant_grid(a+v1/slope)[1]
    bl=constant_grid(p-1/(v0*slope))[0]
    bh=constant_grid(p+tail-1/(v1*slope))[1]
    assert 0<al<=ah and 0<bl<=bh
    return al,ah,bl,bh

def peak(x,k):
    lo,hi=root_pair(x)
    assert x>=F(1,2) and F(2,1)<lo*PI0
    return 25*k*(PI0*lo-1),25*k*(PI1*hi-1)

def bounds(x,k):
    """h = rate per side for the maximal profile, dh/dx and 2M/dt.
    x>=1/2 is on the part with a constant force section.
    """
    p0,p1=peak(x,k)
    el,eh=exponential(p1)[0],exponential(p0)[1]
    al,ah,bl,bh=integrals(k)
    alow,ahigh=al+bl*el,ah+bh*eh
    # In y units the partition length is (2/pi)*(A+B*exp(-beta)).
    # The product of the two well averages is (length^2/x)/exp(-beta).
    gl=(2*alow/PI1)**2/(x*eh)
    gh=(2*ahigh/PI0)**2/(x*el)
    hl,hh=2/(TAU*x*gh),2/(TAU*x*gl)
    z0,z1=bl*el/ah,bh*eh/al
    assert 0<z0<=z1<F(1,10)
    r0,r1=(1-z1)/(1+z1),(1-z0)/(1+z0)
    xl,xh=root_pair(x)
    dl=-hh*r1*25*k*PI1/(2*xl)
    dh=-hl*r0*25*k*PI0/(2*xh)
    assert 0<hl<=hh and dl<=dh<0
    return hl,hh,dl,dh,gl

def tangent(parts,k):
    # For smaller x the rate for that single escape direction is too
    # large. On the remaining half-line check the convexity premise.
    assert lower(bounds(F(1,2),k)[0])>L
    constant=slope=F()
    for count,d,x,weight in parts:
        h,_,dl,dh,_=bounds(x,k)
        constant+=count*d*(h-dh*x)
        slope=min(slope,d*dl/weight)
    assert constant+11*slope>0
    return lower(constant+11*slope)

def ten(k):
    x=F('.69769787') if k==1 else F('.69705523')
    return tangent([(8,1,x,F(1)),(2,F(3,2),F('1.375')-x,F(4))],k)

def five(k):
    return tangent([(4,2,F('.86600297'),16/PI1**2),
                    (1,2,F('.83033528'),64/PI1**2)],k)

def setup(d):
    if d=='Mix':
        return [('C4',4,F('.86600297')),('C8',1,F('.83033528'))]
    assert d=='P3'
    return [('P2',8,F('.69705523')),('P3',2,F('.67794477'))]

def witness_values(d,k):
    bill=amount=risk=F()
    for t,n,x in setup(d):
        w=(int(t[1:])/PI0)**2 if t[0]=='C' else (int(t[1:])-1)**2
        amount+=n*w*x
        beta=peak(x,k)[1]
        assert beta<50
        channels=int(t[1:])-(t[0]=='P')
        bill+=n*beta*(1+F(channels-1,3))
        dt=TAU*x
        g=bounds(x,k)[-1]
        sides=[2]*n if t[0]=='C' else [1]*n if t=='P2' else [1,2]
        for direction in sides:
            risk+=(1+dt/4)/(dt*(g/(2*direction)-F(1,8)))
    assert amount<=11 and bill<=550 and risk<L
    return amount,bill,risk

def witness(d,k):
    amount,bill,risk=witness_values(d,k)
    return dict(design=d,kappa=float(k),width=float(amount),pin_upper=float(bill),
        hold_upper=round_up(risk))

def calculate():
    floors=dict(five_at_089763=five(F('.89763')),
                lines_10_single_at_1=lower(bounds(F(11,16),F(1))[0]),
                lines_w16_at_1=ten(F(1)),
                lines_w16_at_106829=ten(F('1.06829')),
                lines_w18_at_1=lower(bounds(F(11,18),F(1))[0]),
                lines_w18_at_111605=lower(bounds(F(11,18),F('1.11605'))[0]))
    assert all(v>L for v in floors.values())
    return dict(lower={s:round_down(v) for s,v in floors.items()},
                upper=[witness('Mix',F('.89764')),witness('P3',F('1.06830'))])

if __name__=='__main__':
    out=calculate()
    print(out)
    Path('results/envelope.json').write_text(json.dumps(out,indent=2)+'\n')
