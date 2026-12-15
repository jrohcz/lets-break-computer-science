"""Sharp material-count changes in the sinusoidal family.

All bounds use integers or fractions until the output stage. The two
sides fit under the same peak amplitude, pin supply, and maximum drive.
Read and pulse checks on the witnesses are in settle.py.
"""
from functools import lru_cache
import json
from pathlib import Path
from fractions import Fraction as F
from math import isqrt
from line_theorem import PI0,PI1

TAU=F('0.0000008')
ALPHA=1-11*TAU/4
L=F('1e-9')
B=10**30
# (type, multiplicity, pitch^2 in reference units, barrier) in each example.
# The q=4 pitch for six elements is rounded down by less than 2e-15.
def layout(key):
    if key=='B11':return [('P2',11,F(1),F(50))]
    if key=='C4':return [('C4',5,F('1.233700550136169'),F(50)),('P2',1,F(1),F(50))]
    if key=='Mix':
        # Sum 4^3 * x + 8^2 * y <= 11*pi^2.
        u,v,k='0.86197924879','0.83435900763',F('1.00413')
        return [('C4',4,F(u),50*k*F(u)),('C8',1,F(v),50*k*F(v))]
    assert key=='P3'
    x=F('0.69534213088');y=F(11,8)-x
    k=F('1.25109')
    return [('P2',8,x,50*k*x),('P3',2,y,50*k*y)]

def root_up(x):
    return F(isqrt((x.numerator*B**2)//x.denominator)+1,B)

@lru_cache(None)
def bessel(z,order):
    """I0 or I1 by the positive power series and a geometric tail."""
    assert F(0)<=z<=50 and order in (0,1)
    t=F(1) if order==0 else z/2
    total=t
    for j in range(1,81):
        t=t*z*z/(4*j*(j+order))
        total+=t
    r=z*z/(4*81*(81+order))
    assert 0<r<1
    return total,total+t*r/(1-r)

def rate_lower(x,beta):
    # For each direction the base rate is 2 / (tau*x*I0^2).
    return 2/(TAU*x*bessel(beta/2,0)[1]**2)

def lower(bsum):
    # A finite-time lower bound in terms of a lower bound for
    # the sum of rates b_i, counting all active escape directions.
    return ALPHA*bsum/(1+(1+ALPHA)*bsum)

def round_down(v):
    return float((v*10**17).__floor__()/F(10**17))

def round_up(v):
    return float((v*10**17).__ceil__()/F(10**17))

def single(w,cap):
    # Pigeonhole: one active straight pitch has x <= 11/W.
    x=F(11,w)
    return lower(rate_lower(x,50*cap*x))

def tangent(rep,k):
    total=F()
    worst=F()
    for n,degree,x,w in rep:
        z=25*k*x
        i0l,i0h=bessel(z,0);i1l,i1h=bessel(z,1)
        low=2*degree/(TAU*x*i0h**2)
        high=2*degree/(TAU*x*i0l**2)
        # h' = -h(1/x + 50*k*I1/I0).
        dl=-high*(1/x+50*k*i1h/i0l)
        dh=-low*(1/x+50*k*i1l/i0h)
        total+=n*(low-dh*x)
        worst=min(worst,dl/w)
    return lower(total+11*worst)

def five_floor(k,a,b):
    # Lower weights suffice. Larger circumferences only consume more.
    return tangent([(4,2,F(a),16/PI1**2),(1,2,F(b),64/PI1**2)],F(k))

def ten_floor(k):
    # For each of the two three-site axes, there is some state with
    # that site in the middle. At worst use the average of these rows.
    x=F('0.69731298') if F(k)==1 else F('0.69534219361')
    return tangent([(8,1,x,F(1)),(2,F(3,2),F(11,8)-x,F(4))],F(k))

def upper(group):
    # Union bound using the upper estimate for each element. P3 has
    # no joint middle site, and other listed degrees are constant.
    z=F()
    for t,n,x,beta in group:
        use=[1]*n if t=='P2' else [2]*n if t[0]=='C' else [1,2]
        assert len(use)==n
        t0=TAU*x
        i0=bessel(beta/2,0)[0]
        for k in use:
            z+=(1+t0/4)/(t0*(i0**2/(2*k)-F(1,8)))
    return z

def witness(key,k):
    g=layout(key)
    budget=cost=F()
    for t,n,x,b in g:
        q=int(t[1:])
        w=(q/PI0)**2 if t[0]=='C' else F((q-1)**2)
        ell=q if t[0]=='C' else q-1
        budget+=w*n*x
        cost+=n*b*(1+F(ell-1,3))
        assert b<=50*k*x and b*b<=2500*k*k*x and b<=50
        assert x<=F('1.12')**2
    assert budget<=11 and cost<=550 and upper(g)<L
    return dict(design=key,cap=float(k),elements=sum(e[1] for e in g),
                squared_budget_upper=float(budget),pin_kBT=float(cost),
                max_slope_factor=max(float(b/(50*root_up(x))) for t,n,x,b in g),
                hold_upper=round_up(upper(g)),
                types=[dict(medium=t,count=n,pitch2=str(x),beta=str(b)) for t,n,x,b in g])

def calculate():
    # A curvature limit alone is enough for the first four exclusions.
    facts=dict(multilevel_at_1=single(14,F(1)),
               nine_at_1=single(18,F(1)),
               nine_at_133488=single(18,F('1.33488')),
               ten_with_w16_at_1=ten_floor('1'),
               ten_with_w16_at_125108=ten_floor('1.25108'),
               five_at_1=five_floor('1','.86203632','.83430194'),
               five_at_100412=five_floor('1.00412','.86197938642','.83435887001'))
    # Slope alone: for W>=18 even the easiest direction suffices.
    # W=16: Jensen, weights 8*1 + 2*4, each <= 4.
    for w in (16,18):
        x=F(11,w)
        facts['slope_only_'+str(w)]=lower((4 if w==16 else 1)*rate_lower(x,50*root_up(x)))
    assert all(v>L for v in facts.values())
    assert facts['five_at_1']>F('1.1861e-9')
    assert facts['multilevel_at_1']>F('3.36e-9')
    caps=(('B11','1'),('C4','1'),('Mix','1.00413'),('P3','1.25109'))
    return dict(lower={k:round_down(v) for k,v in facts.items()},
                upper=[witness(d,F(k)) for d,k in caps])

if __name__=='__main__':
    data=calculate()
    print(data)
    Path('results/substance.json').write_text(json.dumps(data,indent=2)+'\n')
