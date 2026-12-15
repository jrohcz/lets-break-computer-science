"""Fair-radius observation model. Full-state error evaluated in stable log form.
Energies are in k_B T. The read channel has independent equal Gaussian noise
per Cartesian component. A phase reference offset is independent of that draw.
"""
import math
from functools import lru_cache
from scipy.special import ndtr
from scipy.integrate import quad
from scipy.optimize import brentq
from geometry import DESIGNS, axes, length, q, export
from collections import Counter
import json
from pathlib import Path
PI=math.pi
READ=260.0
LIMIT=1.e-9  # separate read, retention, move allocations
T_K=300.0
KT=1.380649e-23*T_K
def cost(a):
    if a.startswith('C'):
        if a=='C4':return 2.
        return 1/(math.sin(PI/q(a))**2)
    return float((q(a)-1)**2)
def weight(d):return sum(cost(a) for a in axes(d))
def barriers(a):return q(a) if a.startswith('C') else q(a)-1
def probes(a):return q(a)//2 if a.startswith('C') else q(a)-1
def sample(a):return 2 if a.startswith('C') else 1

@lru_cache(None)
def profiles(d):
    # A clock path need not visit the full Cartesian product.
    A=axes(d)
    m=length(d)
    signatures=Counter()
    for pos in DESIGNS[d][2]:
        shape=tuple([1 if a[0]=='P' else 2 for a in A[:m]]+
                    [2 if a[0]=='C' or j not in (0,q(a)-1) else 1 for a,j in zip(A[m:],pos)])
        signatures[shape]+=1
    return tuple((r,c/len(DESIGNS[d][2])) for r,c in signatures.items())

@lru_cache(None)
def wedge(a,signal,deg=0.):
    """Probability of leaving the angular sector after isotropic additive noise.
    'signal' is distance to the origin / component standard deviation.
    For C8 use the exact intersection integral; outer rejection impossible
    because the projections are taken from the SAME noisy Cartesian sample.
    """
    theta=PI/q(a)
    bias=math.radians(deg)
    x=signal*math.sin(theta+bias)
    y=signal*math.sin(theta-bias)
    if a=='C4':
        u,v=float(ndtr(-x)),float(ndtr(-y))
        return u+v-u*v
    r=-math.cos(2*theta)
    # P(X < -x,Y < -y), X,Y standard normal, correlation r.
    # With r<0 and x,y >=0 it is bounded by the independent product.
    px,py=float(ndtr(-x)),float(ndtr(-y))
    if px*py<1e-27:joint=0.
    else:
        z=math.sqrt(1-r*r)
        joint=quad(lambda u:math.exp(-u*u/2)/math.sqrt(2*PI)*ndtr((-y+r*u)/z),
                   x,math.inf,epsabs=1e-25,epsrel=5.e-12)[0]
    return min(1.,max(0.,px+py-joint))

def allocation(d,kind):
    ax=axes(d)
    if kind=='equal':return [1/len(ax)]*len(ax)
    if kind=='margin':return [cost(a)/weight(d) for a in ax]
    if kind=='risk':return optimize_share(d)
    return kind

def errors(d,energy=READ,noise=1.,kind='margin',degrees=0.):
    # Per-axis radius^2 = 2E_i in unit equivalent noise variance.
    # Price any physical misidentification or rejection as a failure.
    parts=allocation(d,kind)
    terms=[]
    for a,p in zip(axes(d),parts):
        t=math.sqrt(2*energy*p)/noise
        terms.append((float(ndtr(-t/(q(a)-1))),True) if a[0]=='P' else (wedge(a,t,degrees),False))
    by=[]
    for r,f in profiles(d):
        tau=[x*nc if isline else x for nc,(x,isline) in zip(r,terms)]
        pe=-math.expm1(sum(math.log1p(-v) for v in tau)) if max(tau)<1 else 1.
        by.append((pe,f))
    return sum(v*f for v,f in by),max(v for v,f in by)

@lru_cache(None)
def optimize_share(d):
    # Numerical control: redistribute a fixed energy between distinct types
    # to minimize worst physical error. All designs have <=2 different types.
    from scipy.optimize import minimize_scalar
    az=axes(d)
    a=az[0]
    n=az.count(a)
    if n==len(az):return tuple(allocation(d,'margin'))
    def share(p):return tuple(p/n if k==a else (1-p)/(len(az)-n) for k in az)
    def score(p):return math.log(errors(d,kind=share(p))[1])
    fit=minimize_scalar(score,bounds=(1e-5,1-1.e-5),method='bounded',options={'xatol':1.e-11})
    return share(fit.x)

def critical(d,kind='margin',degrees=0.,target=LIMIT):
    f=lambda s: errors(d,READ,s,kind,degrees)[1]-target
    if f(.0001)>=0:return 0.
    return brentq(f,.0001,12.,xtol=1.e-13)

def repetitions(d,noise=1.,rho=0.,deg=0.,kind='margin',target=LIMIT):
    """Repeated sampling before taking thresholds. A common normal component
    of variance fraction rho remains even with infinitely many samples.
    """
    c=critical(d,kind,deg,target)
    v=(c/noise)**2
    if v>=1.-1.e-13:return 1
    if v<=rho:return math.inf
    return math.ceil((1.-rho)/(v-rho)-1.e-12)

def scan():
    rows=[]; drifts=[]; curve=[]
    for d in DESIGNS:
        crit=critical(d)
        same=errors(d,kind='equal')[1]
        pe,pw=errors(d)
        rows.append(dict(design=d,W=weight(d),min_margin=math.sqrt(2*READ/weight(d)),
                         mean_error=pe,worst_error=pw,worst_equal_radius=same,
                         risk_control=errors(d,kind='risk')[1],noise_limit=crit,energy_required=READ/crit**2,
                         signals=sum(map(sample,axes(d))),comparisons=sum(map(probes,axes(d))),
                         barriers=sum(map(barriers,axes(d))),samples=repetitions(d),
                         samples_rho25=repetitions(d,1.,.25),samples_rho50=repetitions(d,1.,.5)))
        for delta in [0,.5,1,2,3,5,8,10,15,20,22.5]:
            drifts.append(dict(design=d,degrees=delta,error=errors(d,degrees=delta)[1],
                               allowed_noise=critical(d,degrees=delta),samples=repetitions(d,deg=delta)))
        for i in range(10,161):
            s=i/100
            m,w=errors(d,noise=s)
            curve.append(dict(design=d,noise=s,mean=m,worst=w))
    export(rows,'results/channel.csv');export(drifts,'results/phase.csv');export(curve,'results/noise.csv')
    Path('results/allocations.json').write_text(json.dumps({d:{kind:allocation(d,kind) for kind in ['margin','risk','equal']} for d in DESIGNS},indent=2)+'\n')
    print(Path('results/channel.csv').read_text())
    for d in DESIGNS:
        c=critical(d)
        assert abs(errors(d,noise=c)[1]/LIMIT-1.)<2e-10
        assert abs(errors(d,READ/c**2)[1]/LIMIT-1.)<2e-10
        assert errors(d,kind='risk')[1]<=errors(d)[1]*(1+1e-9)
        assert sum(probes(a) for a in axes(d))>=11
    for noise in (.25,.5,.75,1,1.5):
        assert abs(errors('C4',noise=noise)[1]/errors('B11',noise=noise)[1]-1)<2e-10

if __name__=='__main__': scan()
