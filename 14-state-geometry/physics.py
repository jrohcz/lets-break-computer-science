"""One specified, falsifiable physical family. Parameters are scenarios, not measurements.
Energies in k_B T. Work for a pulse is dissipated on the unfolded arc/line.
All quadrature is over a finite pinned well, including preparation noise.
"""
from functools import lru_cache
import math
from pathlib import Path
import numpy as np
from scipy.special import ndtr
from scipy.optimize import brentq
from scipy.special import roots_legendre
from geometry import DESIGNS, axes, length, q, export
from channel import READ,LIMIT,barriers,cost,sample,weight,profiles,probes
PI=math.pi
HORIZON=1.0
DURATION=1.e-9
TOTAL_B=550.
BASE_WORK=800.  # a0^2/(D*tau)
# 'pin' pays the height once per element. 'edge' pays it per saddle.
def height(d,rule='pin',pool=TOTAL_B):
    ax=axes(d)
    return pool/(len(ax) if rule=='pin' else sum(map(barriers,ax)))
def pitch2(d,a):
    # The same linear transduction gain for all media. Step in units
    # of the distance a0 between the reference's two sites.
    theta=PI/q(a)
    return 11/weight(d)*((theta/math.sin(theta))**2 if a[0]=='C' else 1.)
def work(d,a):
    return BASE_WORK*pitch2(d,a)
def frequency(d,a,b):
    # Overdamped Kramers prefactor for U/kT=b*sin^2(pi*x/a).
    return PI*b/(DURATION*work(d,a))

@lru_cache(None)
def thermal(beta,order=160):
    r,w=roots_legendre(order//2)
    u=np.concatenate((-.25*(r+1),.25*(r+1)))
    w=np.concatenate((w,w))
    p=w*np.exp(-beta*np.sin(PI*u)**2)
    return u,p/p.sum()

def hold(d,beta,t=HORIZON):
    # Return both time-average over uniformly visited states and worst-state
    # survival failure. Even a hidden jump which later reverses counts as a loss.
    rows=[]
    for r,f in profiles(d):
        h=sum(n*frequency(d,a,beta)*math.exp(-beta) for n,a in zip(r,axes(d)))
        rows.append((-math.expm1(-t*h),f))
    return sum(v*f for v,f in rows),max(v for v,f in rows)
def barrier_min(d):
    return brentq(lambda b: hold(d,b)[1]-LIMIT,15,100)

@lru_cache(maxsize=16384)
def axis_error(a,snr,beta,bias,order):
    """Output at endpoint, and at interior if any. Clamp transducer to its range.
    Ring: intersection of two positive half-planes, rotated together with u.
    For C8 the overlap subtracted from the union is bounded separately.
    """
    if snr>1000:order=max(2048,order)
    u,p=thermal(beta,order)
    if a.startswith('P'):
        end=p@ndtr(-snr*(1-2*np.maximum(u,0)))
        interior=2*(p@ndtr(-snr*(1-2*u)))
        return float(end),float(interior),0.
    theta=PI/q(a)
    z=2*theta*u+math.radians(bias)
    scale=snr/math.sin(theta)
    v=ndtr(-scale*np.sin(theta-z))
    w=ndtr(-scale*np.sin(theta+z))
    # C4 projections are orthogonal. C8 projected noises have negative
    # correlation, so 0 <= overlap <= product of the two tail probabilities.
    if a=='C4':
        err=float(p@(v+w-v*w))
        return err,err,0.
    upper=float(p@np.minimum(1.,v+w))
    return upper,upper,float(p@(v*w))

def read_error(d,beta,noise=1.,bias=0.,order=160):
    snr=math.sqrt(2*READ/weight(d))/noise if noise else 1.e15
    errs=[axis_error(a,snr,beta,bias,order) for a in axes(d)]
    out=[]
    for r,f in profiles(d):
        values=[e[n-1] for n,e in zip(r,errs)]
        total=-math.expm1(sum(math.log1p(-v) for v in values)) if max(values)<1 else 1.
        out.append((total,f))
    return sum(v*f for v,f in out),max(v for v,f in out),sum(e[2] for e in errs)

@lru_cache(maxsize=None)
def max_noise(d,beta,bias=0.,target=LIMIT):
    f=lambda eta:read_error(d,beta,eta,bias)[1]-target
    if f(0.)>=0:return 0.
    return brentq(f,0.,10.,xtol=1.e-13)

def reads(d,beta,eta=1.,bias=0.,rho=0.,target=LIMIT):
    # Non-averaging displacement in the trap and phase bias. Repeated
    # sensor noise has a common *variance* fraction rho.
    r=(max_noise(d,beta,bias,target)/eta)**2
    if r>=1-1.e-13:return 1
    if r<=rho:return math.inf
    return math.ceil((1.-rho)/(r-rho)-1.e-12)
def angle_limit(d,beta,eta=1.):
    if all(a[0]=='P' for a in axes(d)):return None
    f=lambda b:read_error(d,beta,eta,b)[1]-LIMIT
    if f(0)>0:return -1.
    return brentq(f,0.,35.)

def drive_error(beta,W,two_sides=True,tdrift=0.,gain=0.,order=160):
    # Release the wells for tau'=(1+tdrift)*tau. The force is fixed.
    # A full step at nominal duration uses mean work W. If the receiver
    # has a hard end, there is no further stable position to overshoot into.
    if not math.isfinite(W): raise ValueError("no finite drive supplied")
    if W>2.e5:order=max(1024,order)
    u,p=thermal(beta,order)
    shift=(1.+gain)*(1.+tdrift)-1.
    s=math.sqrt(2*(1.+tdrift)/W)
    miss=p@ndtr((-0.5-u-shift)/s)
    skip=p@ndtr((u+shift-0.5)/s) if two_sides else 0.
    return float(miss+skip)

def drive_min(beta,two_sides,drift=0.):
    def f(w):
        return max(drive_error(beta,w,two_sides,t) for t in (drift,-drift))-LIMIT
    if f(1.e7)>0:return math.inf
    return brentq(f,1,1.e7,xtol=1.e-10)

@lru_cache(None)
def motion_profile(d):
    if d=='Relief':
        return {('P2',False):7/9,('P16',False):relief_fractions()[0],('P16',True):relief_fractions()[1]}
    # Unconditional probabilities of each medium and endpoint category over
    # nine equiprobable events. Both orientations of an edit are represented.
    ax=axes(d)
    path=DESIGNS[d][2]
    items={}
    data=DESIGNS[d][0]
    items[data,data!='P2']=8./9
    for j,pos in enumerate(path):
        dest=path[(j+1)%len(path)]
        k=next(i for i in range(len(pos)) if pos[i]!=dest[i])
        a=ax[length(d)+k]
        interior=a[0]=='C' or dest[k] not in [0,q(a)-1]
        key=a,interior
        items[key]=items.get(key,0.)+254/256/9/len(path)
    assert abs(sum(items.values())-1151/1152)<1.e-12
    return items

@lru_cache(None)
def relief_fractions():
    from relief import label,select
    todo=[0]
    for k in todo:
        for tick in (False,True):
            t=select(k,tick)
            if t not in todo:todo.append(t)
    count=np.zeros(256,dtype=int)
    parts=np.zeros((256,2))
    for k in todo:
        p,b=label(k)
        for z in range(128):
            a=z+128*b
            x=((a>>p)|(a<<(8-p)))&255
            count[x]+=1
            for tick in ([False,True] if x not in (0,255) else [False]):
                v=select(k,tick)
                step=v%16 if v//16==k//16 else v//16
                parts[x,int(0<step<15)]+=1
    assert count.sum()==32640
    rates=(parts/count[:,None]).mean(axis=0)/9
    assert abs(rates.sum()+7/9-1151/1152)<1e-12
    return tuple(map(float,rates))

def risk_move(d,beta,drift=0.,scale=1.,order=160):
    probs=[]
    for (a,interior),fraction in motion_profile(d).items():
        p=max(drive_error(beta,work(d,a)*scale,interior,t,order=order) for t in (-drift,drift))
        probs.append((p,fraction))
    return sum(p*f for p,f in probs),max(p for p,f in probs)
def tolerated(d,beta):
    f=lambda t:risk_move(d,beta,t)[1]-LIMIT
    if f(0)>0:return -1.
    return brentq(f,0.,.49)
@lru_cache(None)
def rescale(d,beta,drift=0.):
    return max(1.,max(drive_min(beta,k,drift)/work(d,a) for a,k in motion_profile(d)))

def main():
    rows=[]; stress=[]; per=[]
    for rule in ['pin','edge']:
        for d in DESIGNS:
            b=height(d,rule)
            h=hold(d,b)[1]
            rr=read_error(d,b)
            mm=risk_move(d,b)[1]
            s=rescale(d,b)
            v=tolerated(d,b)
            assert abs(rr[1]-read_error(d,b,order=320)[1])<max(1e-19,rr[1]*1e-8)
            assert abs(mm-risk_move(d,b,order=320)[1])<max(1e-19,mm*1e-8)
            threshold=max_noise(d,b)
            assert abs(read_error(d,b,threshold,order=3072 if threshold<.01 else 480)[1]/LIMIT-1.)<2e-6
            r=reads(d,b)
            upper=read_error(d,b,1./math.sqrt(r))[1]
            angle=angle_limit(d,b)
            bmin=barrier_min(d)
            rows.append(dict(rule=rule,design=d,beta=b,hold=h,required_beta=bmin,
                     required_pool=bmin*(TOTAL_B/b),read=rr[1],overlap_bound=rr[2],
                     signal_noise_limit=max_noise(d,b),angle_limit_deg=angle,reads=r,
                     reads_rho25=reads(d,b,rho=.25),reads_rho50=reads(d,b,rho=.5),
                     move=mm,time_tol=v,min_force_ratio=s,read_after=upper,
                     move_after=(risk_move(d,b,scale=s)[1] if math.isfinite(s) else ''),
                     single_pass=bool(max(h,rr[1],mm)<=LIMIT),
                     after=bool(math.isfinite(s) and max(h,upper,risk_move(d,b,scale=s)[1])<=LIMIT*1.00001)))
            for (a,two),fraction in sorted(motion_profile(d).items()):
                per.append(dict(rule=rule,design=d,medium=a,two_sided=two,frequency=fraction,
                                a_over_a0=math.sqrt(pitch2(d,a)),W=work(d,a),
                                attempt_Hz=frequency(d,a,b),loss=drive_error(b,work(d,a),two)))
            for test,param in [('rotation',1.),('rotation',3.),('rotation',5.),('duration',.05),
                               ('duration',.1),('duration',.2),('duration',.3),('softening',.1),
                               ('softening',.2),('softening',.3),('softening',.4)]:
                beta=b*(1-param) if test=='softening' else b
                bias=param if test=='rotation' else 0
                dt=param if test=='duration' else 0
                stress.append(dict(rule=rule,design=d,perturbation=test,value=param,loss_hold=hold(d,beta)[1],
                                   loss_read=read_error(d,beta,bias=bias)[1],
                                   loss_move=risk_move(d,beta,dt)[1]))
            print(rule,d,'hold %.3g read %.3g move %.3g limit %.4f, samples %s, force %.3g'%(h,rr[1],mm,max_noise(d,b),r,s))
    export(rows,'results/physics.csv');export(per,'results/pulses.csv');export(stress,'results/stress.csv')

if __name__=='__main__':main()
