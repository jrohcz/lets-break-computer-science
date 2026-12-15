"""Numerical cross-check and nominal bill for a two-harmonic spatial field.
Interval results in wave.py/wavefront.py remain separate from this calculation.
"""
import csv,json,math
from pathlib import Path
from functools import lru_cache
import numpy as np
from scipy.special import roots_legendre,ndtr,log_ndtr
from scipy.optimize import brentq
from wave import A,H,X,SPAN
from channel import READ,KT,barriers,LIMIT
from geometry import export
from physics import motion_profile
from billing import LOGIC,PRICE
from envelope import setup,bounds
from fractions import Fraction as F

a,h,x,span=map(float,(A,H,X,SPAN))
W=800*x/span
TAU=800*x*1e-9
R=math.sqrt(x*2*READ/11)
@lru_cache(None)
def thermal(n):
    v,w=roots_legendre(n)
    u=v/2
    p=w*np.exp(h*np.sin(3*np.pi*u)**2-a*np.sin(np.pi*u)**2)/2
    return u,p/p.sum(),float(p.sum())

def observation(eta,angle=0.,n=192):
    u,p,_=thermal(n)
    values=[]
    for q in (4,8):
        theta=math.pi/q
        z=R/(eta*theta)
        offset=2*theta*u+math.radians(angle)
        left=ndtr(-z*np.sin(theta-offset))
        right=ndtr(-z*np.sin(theta+offset))
        values.append(float(p@(left+right)))
    return 4*values[0]+values[1]

def motion(t=0.,n=192):
    u,p,z=thermal(n)
    b=a-h
    g=z**2*math.exp(b)
    hold=5*(1+TAU/4)/(TAU*(g/4-.125))
    mu=1+t
    sigma=math.sqrt(2*mu/W)
    v=u[:,None]+u[None,:]-.5
    cap=float(p@((ndtr((v+t)/sigma)+ndtr((v-t)/sigma))@p))
    def hit(c,f):
        return ndtr((f-c)/sigma)+np.exp(2*f*c/sigma**2+log_ndtr((-f-c)/sigma))
    miss=ndtr((.5-u-mu)/sigma)
    over=hit(1.5-u,mu)
    back=hit(.5+u,-mu)
    extra=float(p@(miss+over+back))
    return hold,cap,extra+2**-40

def stiffness(phi):
    # The maximum has cos(t)>0 and |sin(t)|<=27*h/a.
    v=math.asin(27*h/a)+1.e-12
    assert a*math.cos(v)>81*h
    d=math.radians(phi)
    z=brentq(lambda t:a*math.sin(t)-27*h*math.sin(3*t+d),-v,v)
    return (a*math.cos(z)-9*h*math.cos(3*z+d))/(50*x)

def bill():
    table=list(csv.DictReader(Path('results/transition.csv').open()))
    ref,circle=[float(t['total']) for t in table[:2]]
    assert [t['design'] for t in table[:2]]==['B11','C4']
    c=PRICE
    log=LOGIC['Mix']
    movement=sum(motion_profile('Mix').values())
    assert abs(movement-1151/1152)<1e-12
    release=sum(f*2*(a+h)*(1+(barriers(axis)-1)/3) for (axis,_),f in motion_profile('Mix').items())
    core=dict(signal=2*READ,sensors=2*10*c['sample'],thresholds=2*12*c['threshold'],
              control=log['packed']*c['fabric']+log['avg_loaded']*c['net'],
              directions=10*(c['direction']+c['latch']),references=5*c['phase'],
              support=24*c['edge_reserve']+c['common'],
              motion=movement*c['drive']+(movement*W+release)/c['efficiency'])
    # Two distinct components of a single switched trapping potential.
    # Split the existing drive edge. Reserve one extra calibrated source
    # per rotor, one extra load per +/- edge, and one extra support per saddle.
    addon=dict(second_references=5*c['phase'],second_driver=movement*c['drive'],
               extra_load=2*movement*c['net'],second_support=24*c['edge_reserve'])
    # If two separately controlled directions per rotor are needed, count
    # a duplicate latch and selection path, in addition to the switched source.
    separate=10*(c['direction']+c['latch'])
    base=sum(core.values())
    total=base+sum(addon.values())
    return dict(B11=ref,C4=circle,unchanged_control=core,second_field=addon,
        independent_enable=separate,shared_total=total,independent_total=total+separate,
        margin_to_B11=ref-total,margin_to_C4=circle-total,
        additional_J_to_B11=(ref-total)*KT,additional_J_to_C4=(circle-total)*KT,
        extra_allowed_vs_B11=ref-base,extra_allowed_vs_C4=circle-base,
        share_saved_vs_B11=1-total/ref,share_saved_vs_C4=1-total/circle,
        B11_credit_for_31_vs_47=(47-31)*c['fabric'])

def check_ramps():
    # Integrate at every break point with separate Gauss rules for each
    # smooth interval. Neither the closed form nor its derivatives enter.
    errs=[]
    v,w=roots_legendre(64)
    for d,cap in [('P3','1.06830'),('Mix','.89764'),('P3','1.08'),('Mix','.902')]:
        for medium,n,s in setup(d):
            k=float(cap)
            r=math.pi*float(s)**.5
            half=r/2
            sums=np.zeros(2)
            for l,b in [(0,.5),(.5,half-.5),(half-.5,half)]:
                t=l+(b-l)*(1+v)/2
                energy=50*k*np.where(t<=.5,t**2,np.where(t<=half-.5,t-.25,half-.5-(half-t)**2))
                sums+=(b-l)/r*np.array([w@np.exp(-energy),w@np.exp(energy)])
            observed=sums.prod()
            exact=float(bounds(s,F(cap))[-1])
            errs.append(abs(observed/exact-1))
    assert max(errs)<1e-10
    return max(errs)

def main():
    report=bill()
    report['ramp_integral_max_relative']=check_ramps()
    report['phase_limit_deg']=brentq(lambda t:stiffness(t)-1,0.,90.)
    report['stiffness_45']=stiffness(45.)
    risks=motion()
    report['thermal_hold'],report['capture'],report['excursion_and_time']=risks
    for p,q in zip(risks,motion(n=388)):assert abs(p/q-1)<1e-9
    for eta in (.7,.8,1.):
        assert abs(observation(eta)/observation(eta,n=388)-1.)<1e-9
    # Numeric sums here conservatively count overlapping events twice.
    env=sum(risks)
    report['read_only_eta']=brentq(lambda s:observation(s)-LIMIT,.4,1.1)
    report['whole_eta']=brentq(lambda s:2*observation(s)+env-LIMIT,.4,1.1)
    angular=[]
    for eta in [.7,.75,.79,.8,.81,1.]:
        def root(offset,mult):
            def f(d):return offset+mult*observation(eta,d)-LIMIT
            return brentq(f,0.,15.) if f(0.)<=0 else None
        def timing(sign):
            def f(z):return 2*observation(eta)+sum(motion(sign*z))-LIMIT
            return brentq(f,0.,.2) if f(0.)<0 else None
        angular.append(dict(eta=eta,read=observation(eta),union=2*observation(eta)+env,
            angle_read_deg=root(0.,1),angle_union_deg=root(env,2),
            shorter=timing(-1),longer=timing(1)))
    export(angular,'results/wave_limits.csv')
    cert=json.loads(Path('results/wavefront.json').read_text())
    for item in cert['cases'][2:]:
        assert 2*observation(item['eta'])+env<item['union_upper']
    assert report['capture']<1e-10 and motion(.04)[1]>cert['failures']['delay_04']
    print(report)
    Path('results/wave_cost.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
