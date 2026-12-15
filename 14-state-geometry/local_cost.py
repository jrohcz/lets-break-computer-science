"""Price a second protocol which observes the relevant mark, not the whole agenda.
A motor pulse always travels one step, even for an empty agenda. The subsystem
for an angular commutator is hypothetical. The extra response is never free.
"""
from functools import lru_cache
import csv,math,json
from pathlib import Path
import numpy as np
from scipy.special import ndtr
from scipy.optimize import brentq
from geometry import DESIGNS,axes,export,q
from channel import READ,LIMIT,KT,sample,weight,cost,barriers,probes,profiles
from physics import thermal,axis_error,motion_profile,hold,work,drive_error,drive_min
from billing import PRICE,beta_of
from local_read import host,shape,ALL,DIRECT,blind

def load_results():
    with open('results/local_logic.csv') as source:
        return {r['design']:{k:float(v) for k,v in r.items() if k not in ('design','storage')}
                for r in csv.DictReader(source)}

LOGIC=load_results()
# Two extra strobe intervals for orientation and gated mark sensing, each with
# a fixed controller overhead. These settings are assumptions, not device data.
MORE=dict(enable=1000.,two_stage=4000.,launch=2500.)
@lru_cache(None)
def error(name,beta,noise,deg=0.,transmission=1.,gap=0.):
    d=host(name)
    n,b,r=shape(name)
    mark,clock,_=DESIGNS[d]
    snr=math.sqrt(2*READ/weight(d))/noise
    one=axis_error(mark,snr,beta,deg,224)[0]
    clock_err=[axis_error(a,snr,beta,deg,224)[:2] for a in clock]
    if name in DIRECT:
        # Beam/contact in sector j. A shadow of 'gap' degrees on either
        # edge is a loss even if no adjacent pad fired. Mean radial amplitude
        # scales with sqrt(transmitted energy). Include angle error and jitter.
        u,p=thermal(beta,224)
        theta=math.pi/8
        other=theta-math.radians(gap)
        z=2*theta*u+math.radians(deg)
        t=snr*math.sqrt(transmission)/math.sin(theta)
        upper=float(p@np.clip(ndtr(-t*np.sin(other-z))+ndtr(-t*np.sin(other+z)),0.,1.))
        clock_err=[(upper,upper)]
    out=0.
    for pattern,_ in profiles(d):
        parts=[one]+[v[k-1] for v,k in zip(clock_err,pattern[n:])]
        out=max(out,1. if max(parts)>=1 else -math.expm1(sum(math.log1p(-v) for v in parts)))
    return out

@lru_cache(None)
def read_limit(name,beta,deg=0.,transmission=1.,gap=0.):
    f=lambda noise:error(name,beta,noise,deg,transmission,gap)-LIMIT
    if f(.01)>=0:return 0.
    return brentq(f,.01,8.,xtol=1.e-13)

def exposure_counts(name,pads):
    d=host(name)
    angle_not_needed=blind(d)
    m,clk,_=DESIGNS[d]
    # One read of the marked area after an event, another before any edit.
    # An eight-position angle can advance without a pre-tick observation.
    y=17/9
    z=y if angle_not_needed else 2.
    phase_samples=(pads if name in DIRECT else sum(map(sample,clk)))
    phase_thresholds=(pads if name in DIRECT else sum(map(probes,clk)))
    signal=READ*(cost(m)*y+sum(map(cost,clk))*z)/weight(d)
    return y*sample(m)+z*phase_samples,y*probes(m)+z*phase_thresholds,signal

def price_local(name,eta=.8,lam=0.,deg=0.,pads=8.,transmission=1.,gap=0.,drag=1.,adaptive=False,net_cost=None):
    assert 1<=pads<=8 and 0<transmission<=1 and 0<=gap<22.5 and drag>=1.
    d=host(name)
    if name not in DIRECT:
        transmission=1.;gap=0.;drag=1.
    ax=axes(d)
    n,b,r=shape(name)
    phase=DESIGNS[d][1]
    circuits=LOGIC[name]
    c=PRICE
    beta=beta_of(d,lam)
    threshold=read_limit(name,beta,deg,transmission,gap)
    tune=adaptive and hold(d,beta)[1]<=LIMIT
    exp=(eta/threshold)**2 if tune and threshold else 1.
    obs=error(name,beta,eta/math.sqrt(exp),deg,transmission,gap)
    stay=hold(d,beta)[1]  # conservative when rotor drag is greater
    samples,thresholds,signal=exposure_counts(name,pads)
    # Derive the new motion frequencies by removing the old clock stop.
    # None of the direct media combine C8 payload and an additional drag cost.
    use=dict(motion_profile(d))
    if DESIGNS[d][0]==phase[0] and len(phase)==1:
        assert d=='C8'
        use={('C8',True):1.}
    else:
        key=DESIGNS[d][0],DESIGNS[d][0]!='P2'
        use={z:p*(256/254) if z!=key else 8/9+(p-8/9)*(256/254) for z,p in use.items()}
    assert abs(sum(use.values())-1.)<1e-12
    W=lambda a:work(d,a)*(drag if a=='C8' else 1.)
    scale=max([1.]+[drive_min(beta,inner)/W(a) for a,inner in use]) if tune else 1.
    action=max(drive_error(beta,W(a)*scale,inner) for a,inner in use)
    energy=sum(p*(W(a)*scale+2*beta*(1+lam*(barriers(a)-1))) for (a,inner),p in use.items())
    items=dict(signal=signal*exp,acquisition=samples*c['sample']*exp,
        decisions=thresholds*c['threshold'],
        direction=2*len(ax)*(c['direction']+c['latch']),
        gates=circuits['selector_out']*MORE['enable']+MORE['two_stage'],
        source=(17/9)*MORE['launch'] if name in DIRECT else 0.,
        logic=c['fabric']*circuits['packed']+circuits['avg_loaded']*(c['net'] if net_cost is None else net_cost),
        motion=c['drive']+energy/c['efficiency'],
        support=sum(k[0]=='C' for k in ax)*c['phase']+sum(map(barriers,ax))*c['edge_reserve']+c['common'])
    ok=max(obs,stay,action)<=LIMIT*(1+1e-6)
    return dict(design=name,eta=eta,lam=lam,adaptive=adaptive,pads=pads if name in DIRECT else '',
                transmission=transmission,gap=gap,drag=drag,phase_bias=deg,
                eta_limit=threshold,read=obs,hold=stay,move=action,exposure=exp,force=scale,
                samples=samples,thresholds=thresholds,**items,ok=ok,total=sum(items.values()) if ok else '')

def main():
    out=[]
    for mode,eta,lam in [(False,.8,0.),(False,1.,0.),(True,.8,0.),(True,1.,0.),(True,1.,1.)]:
        for name in ALL:out.append(price_local(name,eta=eta,lam=lam,adaptive=mode))
    export(out,'results/local_bill.csv')
    primary=out[:len(ALL)]
    for item in primary:print(item['design'],item['eta_limit'],item['read'],item['total'])
    pairs=[];frontier=[]
    for name in DIRECT:
        d=host(name)
        for o in ({},dict(transmission=.90,gap=1.,drag=2.),dict(transmission=.80,gap=2.,drag=4.)):
            for pads in [1,2,4,8]:
                for adaptive in [False,True]:
                    pairs.append(price_local(name,pads=pads,adaptive=adaptive,**o))
        for mode,eta in [(False,.8),(True,.8),(True,1.)]:
            def run(x,p=8):return price_local(x,eta=eta,pads=p,adaptive=mode)
            a,b=run(name,1.),run(name)
            assert a['ok'] and b['ok']
            # Remove no controls. Change only the energy taken by idle pads.
            for competitor in dict.fromkeys([d,'B11','C4','Mix']):
                ref=run(competitor)
                slope=(b['total']-a['total'])/7.
                cut=1.+(ref['total']-a['total'])/slope
                if 1<=cut<=8:assert abs(run(name,cut)['total']-ref['total'])<1.e-6
                frontier.append(dict(design=name,peer=competitor,adaptive=mode,eta=eta,
                    pads_at_parity=cut,ideal_pad_gain=1-a['total']/ref['total'],
                    all_pad_gain=1-b['total']/ref['total'],extra_per_pad=slope))
    export(pairs,'results/local_contact.csv')
    export(frontier,'results/local_cross.csv')
    test=[]
    for name in DIRECT:
        d=host(name); beta=beta_of(d,0.)
        fun=lambda e:error(name,beta,.8,e)-LIMIT
        fgap=lambda e:error(name,beta,.8,0.,1.,e)-LIMIT
        test.append(dict(design=name,phase_bias=brentq(fun,0.,10.),pad_gap_deg=brentq(fgap,0.,10.),
            min_transmission=brentq(lambda value:error(name,beta,.8,0.,value)-LIMIT,.25,1.)))
        assert abs(error(name,beta,.8)-error(d,beta,.8))<1e-18
    export(test,'results/local_limits.csv')
    Path('results/local_prices.json').write_text(json.dumps(MORE,indent=2)+'\n')

if __name__=='__main__':main()
