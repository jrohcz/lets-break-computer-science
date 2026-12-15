"""One moving object. The pattern of available paths carries the calendar.
No notion of a time coordinate or editable pair is assumed here.
"""
from pathlib import Path
from collections import Counter
import math
from fractions import Fraction
import json
from scipy.special import ndtr,ndtri,i0
from scipy.optimize import brentq
from scipy.integrate import quad
from geometry import export
from passage import bracket,TAU
from channel import READ,LIMIT

def active(x,j):
    return ((x>>j)&1)==1

def next_site(x,command):
    if command==8:
        return sum(1<<j for j in range(8) if active(x,(j+1)%8))
    return x+(1<<command)*(-1 if active(x,command) else 1)

def graph():
    cases=range(256)
    nbs={x:set() for x in cases}
    pair={}
    edges=[]
    for x in cases:
        for j in range(9):
            y=next_site(x,j)
            if x!=y:
                nbs[x].add(y)
                nbs[y].add(x)
                e=tuple(sorted((x,y)))
                pair.setdefault(e,len(pair))
            edges.append(dict(source=x,command=j,target=y,occupied=int(active(y,0)),
                              passage=pair[e] if x!=y else ''))
    assert len(edges)==2304
    for j in range(9):
        assert sorted(row['target'] for row in edges if row['command']==j)==list(cases)
    deg=Counter(len(v) for v in nbs.values())
    assert deg=={8:2,9:2,10:252}
    occurrences=Counter(row['passage'] for row in edges)
    assert occurrences.pop('')==2
    assert Counter(occurrences.values())=={1:252,2:1025}
    assert len(pair)==1277
    triangles=[(x,y,z) for x in cases for y in nbs[x] if y>x for z in nbs[x]&nbs[y] if z>y]
    suitable=[x for x in cases if (x^next_site(x,8)).bit_count()==2]
    assert len(suitable)==56 and len(triangles)==112
    for a,b,c in triangles:
        assert sum(next_site(i,8) in {a,b,c}-{i} for i in [a,b,c])==1
    # Number of necessary edges in an arbitrary reachable realization
    # follows from the average degree certificate in line_theorem.py.
    deg_min=Fraction(1277,128)
    V=256
    assert deg_min*V==2*len(pair)
    # Planarity E <= 3V-204 and orientable genus E <= 3V-204+4g.
    excess=(deg_min/2-3)*V+204
    assert excess==713 and deg_min/2>3
    return edges,dict(minima=256,directed=2302,passages=len(pair),degrees=dict(deg),
          edit_passages=1024,clock_passages=253,adjacent_shift=len(suitable),
          triangles=len(triangles),excess=int(excess),genus=math.ceil(excess/4))

def thermal_tail(beta):
    # Optimistic one-hot pickup: full amplitude anywhere inside
    # the central half of the trap. Count *all* thermal tails as bad.
    w=lambda u:math.exp(-beta*math.sin(math.pi*u)**2)
    return quad(w,.25,.5,epsabs=1e-25)[0]/quad(w,0,.5)[0]

def observe(eta=1.):
    # At most one sensor reads a positive amount at a time.
    amp=math.sqrt(2*READ)
    sep=-ndtri(LIMIT)*eta
    def ball(d): return (1+amp/sep)**d
    return dict(eta=eta,amplitude=amp,required_half_distance=sep,
                max_centers_3D=math.floor(ball(3)),minimum_window_3D=.5*((256**(1/3)-1)*sep)**2,
                minimum_dimension=math.ceil(math.log(256)/math.log(1+amp/sep)),
                spot_read_upper=256*float(ndtr(-amp/(2*eta))))

def hold(length,lam):
    # Uniform sinusoidal arms. Every arm leaves the stable center.
    # Radial motion up to first saddle is a reflected half-well.
    beta=min(50.,550./(1+1276*lam))
    x=length**2
    _,_,lo,hi=bracket([x],beta,2)
    mean_upper=TAU*x*i0(beta/2)**2/4
    return dict(length=length,lam=lam,beta=beta,mean_s_upper=mean_upper,
                escape_lower=float(max(lo[0],1.-mean_upper)),
                escape_upper=float(hi[0]),read_tail=thermal_tail(beta))

def main():
    edges,data=graph()
    export(edges,'results/junction_edges.csv')
    data.update(observe())
    assert data['max_centers_3D']==110
    rows=[]
    limits=[]
    for a in [1.,math.pi/2]:
        rows.extend(hold(a,l) for l in [0.,1/1276,.005,.009,.0095,.01,.02,1/3,1.])
        def solve(t):
            return brentq(lambda lam:hold(a,lam)[t]-LIMIT,0.,.02,xtol=1.e-16)
        l1=solve('escape_upper')
        l2=solve('escape_lower')
        assert 0<l1<l2<.01 and l2-l1<1.e-8
        limits.append(dict(length=a,lam_sufficient=l1,lam_necessary=l2,
                           beta_sufficient=hold(a,l1)['beta'],beta_necessary=hold(a,l2)['beta']))
    export(rows,'results/junction_thermal.csv')
    data.update(limits=limits)
    print(data)
    Path('results/junction.json').write_text(json.dumps(data,indent=2,sort_keys=True)+'\n')

if __name__=='__main__':main()
