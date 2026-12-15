"""Attacks on three shortcuts: settled endpoint only, free integration, and
a supposedly free interval between commands. This is simulation, not chip data.
"""
import csv,math
from pathlib import Path
import numpy as np
from scipy.special import ndtr,log_ndtr
from scipy.optimize import brentq
from billing import price,PRICE
from physics import height,thermal,work,motion_profile,hold,risk_move,drive_error
from channel import KT,LIMIT
from geometry import DESIGNS,export

def first_pass(beta,W,both,duration):
    """Reflection-principle union bound for Brownian motion on the unwrapped path.
    Failure if the old site has not been left at capture OR a forbidden
    boundary was ever crossed. Count a backward crossing even at a hard wall.
    """
    u,p=thermal(beta,480)
    t=1.+duration
    mu=t; sigma=math.sqrt(2*t/W)
    def hit(a,b):
        return ndtr((b-a)/sigma)+np.exp(2*b*a/sigma**2+log_ndtr((-b-a)/sigma))
    miss=ndtr((.5-u-mu)/sigma)
    over=hit(1.5-u,mu) if both else 0
    back=hit(.5+u,-mu)
    return float(p@np.clip(miss+over+back,0.,1.))
def first_pass_risk(d,beta,t=0.):
    return max(first_pass(beta,work(d,a),both,dd) for a,both in motion_profile(d) for dd in (-t,t))

def summary():
    ref=price('B11',eta=.8,mode='fixed')
    rows=[]
    for d in DESIGNS:
        e=price(d,eta=.8,mode='fixed')
        b=height(d)
        p=first_pass_risk(d,b)
        assert p>=e['move_p']*.9999999
        v=brentq(lambda dt:first_pass_risk(d,b,dt)-LIMIT,0.,.49) if p<=LIMIT else None
        advantage=ref['total']-e['total'] if e['qualifies'] else None
        pulse=sum(f*work(d,a) for (a,k),f in motion_profile(d).items())
        opt=price(d,eta=.8)
        tuned=price('B11',eta=.8)
        summary=dict(design=d,nominal_motion=pulse,worst_terminal=e['move_p'],
                   worst_first_pass_upper=p,first_pass_tol=v,
                   centered_08_ok=e['qualifies'],fixed_saving_kT=advantage,
                   control_saving_pct=100*advantage/ref['total'] if advantage is not None else None,
                   maximum_extra_J=KT*advantage if advantage is not None else None,
                   integrated_saving=1-opt['total']/tuned['total'],
                   matched_binary_10pct=(1-e['total']/(.9*ref['total'])) if advantage is not None else None)
        rows.append(summary)
    export(rows,'results/challenges.csv')
    print(Path('results/challenges.csv').read_text())
    # Independent cost perturbations. Hold geometry, detector noise and
    # acquisition duration constant. No probability interpretation is intended.
    tests=[]
    for change in ('sample','threshold','direction','fabric','net','latch','drive','common','phase','edge_reserve','efficiency'):
        for multiplier in (.25,4.):
            c={change:PRICE[change]*multiplier}
            alt={d:price(d,eta=.8,mode='fixed',costs=c) for d in DESIGNS}
            best=min((r['total'],r['design']) for r in alt.values() if r['qualifies'])
            tests.append(dict(coefficient=change,multiplier=multiplier,winner=best[1],
                       mix_to_ref=alt['Mix']['total']/alt['B11']['total'],
                       c4_to_ref=alt['C4']['total']/alt['B11']['total']))
    export(tests,'results/prices_stress.csv')
if __name__=='__main__':summary()
