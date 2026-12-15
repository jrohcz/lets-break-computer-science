"""Price every mapped clock tour. Construct the exact piecewise lower price
envelope when varying a single coefficient. No fitting to Ember or analog data.
"""
import csv,math
from functools import lru_cache
from scipy.optimize import brentq
from focus import wire,VARIANTS,CONFIGS
from focus_cost import cost, META, PRICE, risk, LIMIT, KT
from geometry import export
with open('results/tours.csv') as stream:
    CS=list(csv.DictReader(stream))
assert len(CS)==108
ORIG='0 1 3 2 6 7 5 4'
def directions(key):
    k=wire(key)
    yield dict(design=k,**META[k],tour=-1,positions=ORIG,clock_straight_steps=2 if k[1]=='Q' else '')
    for row in CS:
        if row['design']==k:yield row

@lru_cache(None)
def options(key,lam):
    rows=[]
    for v in directions(key):
        b=cost(key,lam=lam,variant=v)
        rows.append(dict(design=key,lam=lam,tour=int(v['tour']),positions=v['positions'],
                  actuators=int(v['actuators']),lut4=int(v['lut4']),packed=int(v['packed']),
                  avg_loaded=float(v['avg_loaded']),nominal=b['nominal'],ok=b['ok'],
                  logic=b['logic'],motion=b['motion'],thresholds=b['thresholds_used'],
                  references=b['references']/PRICE['phase'],strict_p=b['union']))
    assert len(rows)==13
    return rows

@lru_cache(None)
def best_controller(key,lam):
    r=min(options(key,lam),key=lambda x:x['nominal'])
    return next(v for v in directions(key) if int(v['tour'])==r['tour'])

def best(key,eta=1.,lam=1/3,deg=0.,adaptive=False):
    v=best_controller(key,lam)
    b=cost(key,eta=eta,lam=lam,deg=deg,adaptive=adaptive,variant=v)
    return dict(**b,tour=int(v['tour']),positions=v['positions'],lut4=int(v['lut4']),
                LC=int(v['packed']),actuators=int(v['actuators']),avg_loaded=float(v['avg_loaded']))

def envelope(rows,price):
    field,base={'front':('thresholds',7000.),'phase':('references',1000.),
                'net':('avg_loaded',500.),'direction':('actuators',1000.)}[price]
    # Remove parallel, dominated lines first. Each feasible line already
    # includes every other cost and all 13 controller candidates.
    distinct={}
    for v in rows:
        k=v[field]
        if k not in distinct or v['nominal']<distinct[k]['nominal']:distinct[k]=v
    lines=[(r['nominal']-s*base,s,r) for s,r in distinct.items()]
    out=[]
    for b,a,r in lines:
        lo,hi=0.,math.inf
        for d,c,_ in lines:
            if a<c:lo=max(lo,(b-d)/(c-a))
            elif a>c:hi=min(hi,(d-b)/(a-c))
        if hi<=lo+1e-7:continue
        middle=(lo+hi)/2 if math.isfinite(hi) else lo+10000
        assert all(b+a*middle<=d+c*middle+1e-7 for d,c,_ in lines)
        out.append(dict(parameter=price,lower=lo,upper=hi if math.isfinite(hi) else '',
               design=r['design'],tour=r['tour'],constant=b,slope=a))
    out.sort(key=lambda t:t['lower'])
    assert out[0]['lower']==0 and out[-1]['upper']==''
    for a,b in zip(out,out[1:]):assert abs(a['upper']-b['lower'])<1e-5
    return out

def main():
    allopts=[v for lam in [0.,1/3,1.] for k in VARIANTS for v in options(k,lam)]
    export(allopts,'results/focus_tours.csv')
    cases=[];gaps=[];ranges=[];measure=[]
    for lam in [0.,1/3,1.]:
        for deg in [0.,1.1,4.]:
            for adaptive in [False,True]:
                for eta in [.8,1.,1.02,1.04]:
                    group=[best(k,eta,lam,deg,adaptive) for k in VARIANTS]
                    cases+=group
                    ok=sorted([r for r in group if r['ok']],key=lambda r:r['total'])
                    if eta==1 and not adaptive:
                        from focus_cost import frontier
                        ranges+=frontier(group)
                    if len(ok)>=2:
                        a,z=ok[:2]
                        delta=z['total']-a['total']
                        gaps.append(dict(lam=lam,deg=deg,adaptive=adaptive,eta=eta,winner=a['design'],
                             runner=z['design'],gap_kBT=delta,gap_J=KT*delta,gain=delta/z['total']))
                        if not deg and not adaptive:print(lam,eta,[(y['design'],round(y['total'],3)) for y in ok[:4]])
        for phase in VARIANTS:
            v=best(phase,lam=lam)
            b=v['beta']
            near=lambda angle:max(risk(phase,b,1.,angle))-LIMIT
            angle=brentq(near,0.,45.) if near(0)<0 and near(45.)>0 else None
            event=lambda x:sum(risk(phase,b,x,0.))+v['saddle']+v['pulse']-LIMIT
            ceiling=brentq(event,.1,1.4) if event(.1)<0 else None
            measure.append(dict(design=phase,lam=lam,tour=v['tour'],positions=v['positions'],
                nominal=v['nominal'],angle_at_1=angle,eta_for_one_event=ceiling,eta_for_one_mechanism=v['eta_limit'],
                full_event_at_1=v['union'],max_charge_error_per_temporary_channel=v['one_latch_reserve']))
    export(cases,'results/focus_best.csv')
    export(gaps,'results/focus_best_cross.csv')
    export(ranges,'results/focus_best_ranges.csv')
    export(measure,'results/focus_bounds.csv')
    candidates=[v for v in allopts if v['ok'] and v['lam']==1/3]
    env=[v for key in ('front','phase','net','direction') for v in envelope(candidates,key)]
    export(env,'results/focus_prices.csv')
    for v in env:print(v)
    for k in VARIANTS:
        v=best(k)
        assert v['nominal']<=cost(k)['nominal']+1e-8
        print(k,v['tour'],v['positions'],v['lut4'],v['actuators'],v['total'],v['union'])
if __name__=='__main__':main()
