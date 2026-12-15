"""One-read impossibility for arbitrary calendar realizations on regular lines.

The graph and the two no-go points are certified by integer and rational
arithmetic. See PRIMKY.md for quantifiers, proof, and a separate upper bound
for the four-site circles. No numerical packages or constraint solver here.
"""
from statistics import NormalDist
import json
from fractions import Fraction as F
from pathlib import Path
from functools import lru_cache

N = 8
BUDGET = 11
MEAN = F(520,11)                  # squared reference half-distance
DEG = 10-F(6,256)
TAIL = F(2,10**23)
C = F('1.6')                     # slab half-width in detector standard deviations
KEEP = F('.9999')

def rotate(x):
    return (x>>1) | ((x&1)<<7)

def edit(x,i):
    return x ^ (1<<i)

def deficit(x):
    y=rotate(x)
    return 2 if y==x else int(rotate(y)==x)

def graph():
    # Green function of a point source on the cube, as a function of distance.
    # g(k)-g(k+1) is the potential drop away from the source.
    drop=[F(255,2048)]
    for k in range(1,8):
        drop.append((k*drop[-1]-F(1,256))/(8-k))
    g=[sum(drop[k:],F(0)) for k in range(9)]
    assert min(drop)>0 and max(drop)==drop[0]
    special={x:deficit(x) for x in range(256) if deficit(x)}
    assert special=={0:2,85:1,170:1,255:2}
    h=[sum(d*g[(x^y).bit_count()] for y,d in special.items()) for x in range(256)]
    values=[]
    weights=[]
    for x in range(256):
        a=[1+h[x]-h[edit(x,i)] for i in range(8)]
        weights+=a
        assert min(a)>=0 and max(a)<=2
        for i,k in enumerate(a):
            y=edit(x,i)
            assert k + (1+h[y]-h[x]) == 2
        y=rotate(x)
        assert all(edit(x,i)!=y for i in range(8))
        t=2-deficit(x)
        if x!=y and rotate(y)==x:assert t+(2-deficit(y))==2
        values.append(sum(a)+t)
    assert set(values)=={DEG}
    return dict(special=special,green_drops=list(map(str,drop)),
        charge_min=str(min(weights)),charge_max=str(max(weights)),
        charged_rows=len(values),degree_lower=str(DEG))

def arctan_reciprocal(q,n):
    """Odd n gives an upper partial sum, even n a lower one."""
    return sum(F((-1)**k,(2*k+1)*q**(2*k+1)) for k in range(n))

def pi_bounds():
    a=16*arctan_reciprocal(5,32) - 4*arctan_reciprocal(239,13)
    b=16*arctan_reciprocal(5,33) - 4*arctan_reciprocal(239,12)
    return a,b

PI0,PI1=pi_bounds()
G2LO=4*MEAN/(100*PI1**2)
G2HI=4*MEAN/(100*PI0**2)
# Certified coarse enclosure of sqrt(2*pi).
SQRT0,SQRT1=F('2.50662'),F('2.50664')
assert SQRT0**2<2*PI0<2*PI1<SQRT1**2

@lru_cache(None)
def exp_minus(x):
    """Taylor series of exp(x), geometric remainder, reciprocal. x rational."""
    assert 0<=x<=50
    term=F(1)
    tot=term
    for j in range(1,161):
        term=term*x/j
        tot+=term
    return 1/(tot+term*x/(161-x)),1/tot

def normal_bracket(z):
    """Mills bounds from positive Gaussian integrals of powers 2 and 3."""
    assert 0<z<=10
    lo,hi=exp_minus(z*z/2)
    return lo*z/((1+z*z)*SQRT1),hi*(2+z*z)/(z*(3+z*z)*SQRT0)

def proof(eta,target,z,test_at):
    # All comparisons until output use rational arithmetic.
    eta,target,z,test_at=map(F,(eta,target,z,test_at))
    assert 2*normal_bracket(F(10))[1] < TAIL
    assert normal_bracket(z)[0]-TAIL > target
    assert 100*G2HI < (eta*z)**2
    v0,v1=eta**2+G2LO,eta**2+G2HI
    xmin=z*z*v0/MEAN
    assert 13*xmin > BUDGET
    # Active lines with more than two sites would force W>=13, so n in {11,12}.
    # The worst (highest allowed mean spacing on real edges) uses n=11.
    xbar=xmin+(BUDGET-11*xmin)/DEG
    assert xmin<1 and xbar*MEAN <= test_at**2*v0
    # Outside the chosen slab the tail loses a fraction at most exp(-r(z+r/2)).
    r=F('1.46')
    assert (C*eta)**2>=v1*r*r
    assert exp_minus(r*(z+r/2))[1] < 1-KEEP
    # All other components must be in the right, unambiguous half-lines.
    assert (1-normal_bracket(z-C)[1])**11 > KEEP
    q=normal_bracket(test_at)[0]
    bound=DEG * KEEP * (KEEP*q-TAIL)
    assert bound>target
    return dict(eta=float(eta),excluded_error=float(target),cut=float(z),
                squared_pitch_floor=float(xmin),weight_13_spent=float(13*xmin),
                weighted_pitch_ceiling=float(xbar),normal_argument_ceiling=float(test_at),
                conditional_lower=float(bound),status='excluded')

def main():
    report=graph()
    report['line_exclusions']=[
        proof('0.995','1e-9','5.99','6.359'),
        proof('1','1.2e-9','5.966','6.332')]
    # For 9 or 10 lines, sharper weight bounds use the 11 cuts and
    # squares of integer counts, even when the signal levels are nonuniform.
    report['min_weight']={k:min(sum(a*a for a in counts)
            for counts in compositions(11,k)) for k in (9,10,11)}
    assert list(report['min_weight'].values())==[15,13,11]
    report['energy_min_9_static']=15*NormalDist().inv_cdf(1e-9)**2/2  # illustration only
    for p in report['line_exclusions']:print(p)
    Path('results/lines.json').write_text(json.dumps(report,indent=2)+'\n')

def compositions(total,n):
    if n==1:
        yield (total,)
    else:
        for i in range(1,total-n+2):
            for rest in compositions(total-i,n-1):yield (i,)+rest

if __name__=='__main__':main()
