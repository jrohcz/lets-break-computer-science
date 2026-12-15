"""Model-wide switches, not just crossings against one reference. For independent
noise the tuned bill is intercept + slope*eta**2. The fixed bill stops at a hard
reliability cutoff. Take the lower envelope of ALL feasible candidates.
"""
from itertools import combinations
from functools import lru_cache
import math
from billing import price,beta_of
from physics import max_noise
from geometry import DESIGNS,export
from local_cost import price_local,ALL,DIRECT
from local_read import host

@lru_cache(None)
def query(scope,name,mode,lam,eta,pads):
    if scope=='full':
        return price(name,lam=lam,eta=eta,mode=mode)
    return price_local(name,eta=eta,lam=lam,pads=pads,adaptive=mode=='continuous')

def envelope(scope,mode,lam,pads=8):
    lines=[]
    for name in (DESIGNS if scope=='full' else ALL):
        v=query(scope,name,mode,lam,.05 if mode=='fixed' else 1.,pads)
        if v['total']=='':continue
        slope=0.
        cap=math.inf
        if mode=='fixed':
            cap=max_noise(name,beta_of(name,lam)) if scope=='full' else v['eta_limit']
        else:
            slope=v['read_signal']+v['read_support'] if scope=='full' else v['signal']+v['acquisition']
        lines.append((name,v['total']-slope,slope,cap))
    cuts={0.,math.inf}
    cuts.update(v[3] for v in lines)
    for (n,x,y,_),(m,a,b,_) in combinations(lines,2):
        if b!=y and (x-a)/(b-y)>0:cuts.add(math.sqrt((x-a)/(b-y)))
    bounds=sorted(cuts)
    rows=[]
    for lo,hi in zip(bounds,bounds[1:]):
        if hi-lo<1e-10:continue
        mid=lo+.25 if math.isinf(hi) else .5*(lo+hi)
        eligible=[(x+y*mid**2,n,x,y) for n,x,y,cap in lines if mid<=cap]
        _,owner,c0,c1=min(eligible,default=(None,'none',None,None))
        if eligible:
            bill=query(scope,owner,mode,lam,mid,pads)
            assert math.isclose(bill['total'],c0+c1*mid**2,rel_tol=1e-10)
        if rows and rows[-1]['winner']==owner:rows[-1]['eta_hi']=hi
        else:rows.append(dict(scope=scope,mode=mode,lam=lam,pads=pads if scope=='local' else '',
                 eta_lo=lo,eta_hi=hi,winner=owner,fixed_part=c0,eta_squared_coefficient=c1))
    return rows

def main():
    out=[]
    for lam in [0.,.25,.4,.45,.5,.75,1.]:
        for mode in ('fixed','continuous'):
            out+=envelope('full',mode,lam)
            for pads in [8,1]:out+=envelope('local',mode,lam,pads)
    export(out,'results/frontiers.csv')
    for r in out:
        if r['lam'] in (0.,1.) and r['pads']!=1:
            print(r['scope'],r['mode'],r['lam'],r['winner'],r['eta_lo'],r['eta_hi'])
    comparisons=[]
    for d in DIRECT:
        for pads in [1,8]:
            v=price_local(d,pads=pads)
            competitors={k:x['total'] for k in ALL if k not in DIRECT and (x:=price_local(k))['ok']}
            peer=min(competitors,key=competitors.get)
            c=price_local(d,pads=1)['total']
            slope=(price_local(d,pads=8)['total']-c)/7
            cut=1+(competitors[peer]-c)/slope
            t=price_local(d,pads=cut)['total']
            assert math.isclose(t,competitors[peer],rel_tol=1e-12)
            comparisons.append(dict(design=d,pads=pads,best_peer=peer,pads_at_parity=cut,
                            passive_fraction=(cut-1)/7,
                            saving_vs_best=1-v['total']/competitors[peer]))
    export(comparisons,'results/local_direct.csv')

if __name__=='__main__':main()
