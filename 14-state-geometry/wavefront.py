"""One-sided interval challenges for the two spatial harmonics.
No Gaussian fit, Monte Carlo estimate or reliance on a floating-point root.
"""
import json
from pathlib import Path
from fractions import Fraction as F
from wave import A,H,X,N,SPAN,ETA,harmonic_weights
from settle import B,read,weights,convolution,ceildiv,Q,sqfloor,series,down,up
from line_theorem import SQRT1,MEAN,PI0,PI1
from circle_bound import neg_exp
from substance import L,round_up,round_down,layout

def Qlow(z):
    if z<=0:return B//2
    if z>=14*B:return 0
    e=neg_exp(z*z//(2*B),ceildiv(z*z,2*B))[0]
    return e*z*B**2//(up(SQRT1)*(z*z+B*B))

def signal(frac):
    # Return directed bounds on sin(pi*frac). Use a half angle, at
    # most pi/4, also for the farther side of the four-site detector.
    assert 0<=frac<=F(1,2)
    a=down(PI0*frac/2);b=up(PI1*frac/2)
    l,h=series(a,b,1)
    c,d=series(a,b,0)
    return 2*l*c//B,ceildiv(2*h*d,B)

def read_max(w,norm,eta):
    # One half-plane, then symmetry. Union bound on the same pair
    # of projections. No approximation by independent comparators.
    amp=sqfloor(MEAN*X/eta**2)
    pp=up(PI1)
    total=0
    for q,n in [(4,4),(8,1)]:
        for i,v in enumerate(w):
            sn=signal(F(2*(N-i-1),q*N))[0]
            total+=2*n*v*Q(amp*q*sn//pp)
    return F(total,norm*B)

def read_min(w,norm,eta,deg,q):
    # Failure at a SINGLE sector boundary of a SINGLE ring is sufficient.
    amp=sqfloor(MEAN*X/eta**2)+1
    pp=down(PI0)
    total=0
    for i,v in enumerate(w):
        s=max(F(0),F(2*(N-i),q*N)-F(deg,180))
        sn=signal(s)[1]
        total+=v*Qlow(ceildiv(amp*q*sn,pp))
    return F(total,norm*B)

def capture_min(w,norm,delta):
    # At least the forward-wrong part of the virtual terminal recapture.
    # An earlier forbidden excursion on such a path is itself a failure.
    inv=sqfloor(800*X/(2*SPAN*(1+delta)))+1
    total=0
    for j,c in enumerate(convolution(w)):
        dist=F(3,2)-F(j,N)-delta
        total+=c*Qlow(max(0,(inv*dist).__ceil__()))
    return F(total,norm**2*B)

def calculate():
    cases=json.loads(Path('results/wave.json').read_text())['cases']
    certs=json.loads(Path('results/substance.json').read_text())['upper']
    prep=json.loads(Path('results/settle.json').read_text())['cases']
    out=[]
    for d in ('B11','C4'):
        storage=F(str(next(x['hold_upper'] for x in certs if x['design']==d)))
        motion=F(str(next(x['move'] for x in prep if x['design']==d)))
        w,norm=weights(F(50),N)
        obs=sum(n*read(t,x,w,norm,F('.8')) for t,n,x,b in layout(d))
        event=storage+motion+2*obs+F('2e-17')
        assert event<L
        out.append(dict(design=d,eta=.8,read_upper=round_up(obs),union_upper=round_up(event)))
    for perturb,eta in [('0','.8'),('0','.81'),('.01','.79')]:
        h=F(perturb)
        item=next(r for r in cases if r['shape']=='third' and r['fundamental_error']==float(h))
        w,norm,lo,hi=harmonic_weights(A*(1-h),A*(1+h),H*(1-h),H*(1+h),N,True)
        obs=read_max(w,norm,F(eta))
        extra=F(str(item['hold_upper']))+F(str(item['move_upper']))+F('2e-17')
        event=extra+2*obs
        out.append(dict(design='Mix',eta=float(eta),gain_tol=float(h),read_upper=round_up(obs),
                        union_upper=round_up(event)))
        if eta!='.81':assert event<L
        if eta=='.8':
            floors=dict(delay_04=capture_min(lo,hi,F('.04')),
                        angle_5_at_07=read_min(lo,hi,ETA,5,8),
                        eta_1=read_min(lo,hi,F(1),0,4))
    assert min(floors.values())>L
    return dict(cases=out,failures={k:round_down(v) for k,v in floors.items()})
if __name__=='__main__':
    data=calculate()
    print(data)
    Path('results/wavefront.json').write_text(json.dumps(data,indent=2)+'\n')
