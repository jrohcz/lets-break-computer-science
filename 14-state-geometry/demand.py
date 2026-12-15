"""Price the same physical tasks for arbitrary stationary tick frequency p.

u=P(two successive ticks). For uniform edits independently chosen and a
uniform initial state independent of the commands, the mean is an affine
function on the triangle max(0,2p-1) <= u <= p. Reliability still has to
hold for every accepted command. No simulated time series needed.
"""
from functools import lru_cache
import math
import json
from pathlib import Path
from best_focus import directions,best
from focus_cost import cost,PRICE,READ,pulse,LIMIT
from focus import VARIANTS
from geometry import export

@lru_cache(None)
def laws(key,lam):
    a,d=key
    result=[]
    for v in directions(key):
        item=cost(key,lam=lam,variant=v)
        beta=item['beta']
        coeff=[float(v['activity_'+str(j)]) for j in range(3)]
        n={'R':0,'Q':2,'B':1,'A':1}[a]
        front=PRICE['sample']+PRICE['threshold']+READ/11
        mark=pulse(a,beta,lam)[0]
        if d=='Q':
            straight=int(v['clock_straight_steps'])/8
            tick=(1-straight)*pulse('Q',beta,lam)[0]+straight*pulse('B',beta,lam)[0]
        else:
            tick=pulse(d,beta,lam)[0]
        c0=(item['temporary']+item['selection']+item['support']+item['directions']+item['references']
            +int(v['packed'])*PRICE['fabric']+coeff[0]*PRICE['net']
            +(4+n)*front+int(a=='Q')*READ/11+mark)
        c1=coeff[1]*PRICE['net']-n*front+tick-mark
        c2=coeff[2]*PRICE['net']
        assert abs(c0+c1/9+c2/81-item['nominal'])<3.e-6
        result.append(dict(design=key,lam=lam,tour=int(v['tour']),positions=v['positions'],
                        actuators=int(v['actuators']),lut4=int(v['lut4']),packed=int(v['packed']),
                        fee0=c0,fee_p=c1,fee_u=c2,edit_thresholds=4+n,tick_thresholds=4,
                        work_edit=mark,work_tick=tick,event_bound=item['union']))
    return result

def calc(row,p,u):
    return row['fee0']+p*row['fee_p']+u*row['fee_u']

def minrow(rows,p,u):
    return min(rows,key=lambda r:calc(r,p,u))

def clip(poly,a,b):
    # Clip by the half-plane price(a) <= price(b).
    out=[]
    for x,y in zip(poly,poly[1:]+poly[:1]):
        s=calc(a,*x)-calc(b,*x)
        t=calc(a,*y)-calc(b,*y)
        if s<=0:out.append(x)
        if (s<0 and t>0) or (s>0 and t<0):
            r=s/(s-t)
            out.append((x[0]+r*(y[0]-x[0]),x[1]+r*(y[1]-x[1])))
    return out

def regions(rows):
    # Remove identical planes, keeping the first by enumeration order.
    seen=set()
    out=[]
    for a in rows:
        k=tuple(a['fee'+suffix] for suffix in ('0','_p','_u'))
        if k in seen:continue
        seen.add(k)
        poly=[(0.,0.),(.5,0.),(1.,1.)]
        for b in rows:
            poly=clip(poly,a,b)
            if not poly:break
        if not poly:continue
        area=abs(sum(x[0]*y[1]-x[1]*y[0] for x,y in zip(poly,poly[1:]+poly[:1]))/2)
        if area<1.e-12:continue
        for p,u in poly:
            assert max(0.,2*p-1.)-1.e-9<=u<=p+1.e-9
            assert calc(a,p,u)<=min(calc(b,p,u) for b in rows)+1.e-7
        out.append(dict(**a,area=area,polygon=poly))
    assert abs(sum(v['area'] for v in out)-.25)<1.e-9
    return out

def roots(a,b,c):
    if abs(a)<1.e-11:
        if abs(b)>1.e-11:yield -c/b
        return
    q=b*b-4*a*c
    if q<0:return
    q=-.5*(b+math.copysign(math.sqrt(q),b))
    yield q/a
    if q:yield c/q

def slice_regions(active,mode):
    if mode=='iid':parts=[(0.,1.,1.,0.,0.)]
    elif mode=='bursts':parts=[(0.,1.,0.,1.,0.)]
    else:parts=[(0.,.5,0.,0.,0.),(.5,1.,0.,2.,-1.)]
    out=[]
    for lo,hi,aa,bb,cc in parts:
        cuts={lo,hi}
        for i,a in enumerate(active):
            for b in active[:i]:
                du=a['fee_u']-b['fee_u']
                for x in roots(du*aa,a['fee_p']-b['fee_p']+du*bb,a['fee0']-b['fee0']+du*cc):
                    if lo<x<hi:cuts.add(x)
        points=sorted(cuts)
        for t,z in zip(points,points[1:]):
            if z-t<1.e-11:continue
            p=.5*(t+z)
            winner=minrow(active,p,aa*p*p+bb*p+cc)
            elem=dict(lam=winner['lam'],mode=mode,lo=t,hi=z,design=winner['design'],tour=winner['tour'])
            if out and all(out[-1][k]==elem[k] for k in ('design','tour')):
                out[-1]['hi']=z
            else:out.append(elem)
    return out

def main():
    allrows=[];cells=[];segments=[];prices=[]
    for lam in [0.,1/3,1.]:
        rows=[v for k in VARIANTS for v in laws(k,lam)]
        allrows+=rows
        ok=[v for v in rows if v['event_bound']<=LIMIT]
        active=regions(ok)
        cells.extend(active)
        for mode,fun in [('iid',lambda p:p*p),('bursts',lambda p:p),('alternating',lambda p:max(0.,2*p-1))]:
            pieces=slice_regions(active,mode)
            segments+=pieces
            for i in range(1001):
                p=i/1000
                u=fun(p)
                bmin=min(calc(v,p,u) for v in ok)
                region=next(v for v in pieces if v['lo']-1.e-10<=p<=v['hi']+1.e-10)
                row=next(v for v in active if v['tour']==region['tour'] and v['design']==region['design'])
                assert abs(calc(row,p,u)-bmin)<1.e-6
            for p in (0.,1/9,.25,.5,.75,.9,1.):
                u=fun(p)
                winners={k:minrow(laws(k,lam),p,u) for k in VARIANTS}
                r=minrow([v for v in winners.values() if v['event_bound']<=LIMIT],p,u)
                fees={k:calc(v,p,u) for k,v in winners.items()}
                prices.append(dict(lam=lam,mode=mode,p=p,u=u,winner=r['design'],tour=r['tour'],
                          gain_vs_BB=1-calc(r,p,u)/fees['BB'],**fees))
            if lam==1/3:print(*pieces,sep='\n')
        for k in VARIANTS:
            least=min(calc(r,1./9,1./81) for r in laws(k,lam))
            assert abs(least-best(k,lam=lam)['nominal'])<3.e-6
    export(allrows,'results/demand.csv')
    export(segments,'results/demand_ranges.csv')
    export(prices,'results/demand_cases.csv')
    Path('results/demand_regions.json').write_text(json.dumps(cells,indent=2)+'\n')

if __name__=='__main__':main()
