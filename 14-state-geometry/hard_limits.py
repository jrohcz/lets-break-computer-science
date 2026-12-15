"""Numerical cross-check of analytic separation floor and barrier sensitivity."""
from scipy.special import ndtr, ndtri, i0e
from scipy.optimize import brentq
import math
from pathlib import Path
import json
from geometry import DESIGNS, axes, export
from channel import errors, cost, probes, READ, LIMIT
from billing import price, beta_of
from physics import height,hold,barrier_min,read_error,risk_move,max_noise,angle_limit

def calc():
    # An error probability below LIMIT at both ends of a distinguishable
    # edge entails at least this distance to the mid-plane in noise SDs.
    z=-ndtri(LIMIT)
    z11=-ndtri(-math.expm1(math.log1p(-LIMIT)/11))
    eb=11*z11*z11/2
    assert abs(errors('B11',eb)[1]/LIMIT-1)<1e-10
    gaps={k:cost(k)-probes(k) for k in ['P2','P3','P4','P8','C4','C8']}
    assert min(gaps.values())==0 and gaps['P3']==2
    floor={'z':z,'sign11_z':z11,'sign11_required':eb,'power_lower_line':13*z*z/2,
        'power_lower_octagon':(7+cost('C8'))*z*z/2,
        'worst_pair_at_sign_energy':float(ndtr(-math.sqrt(2*eb/13))),
        'line_noise_ceiling':math.sqrt(2*READ/13)/z,
        'octagon_noise_ceiling':math.sqrt(2*READ/(7+cost('C8')))/z,
        'binary_noise_limit':math.sqrt(READ/eb),'projection_gap':gaps}
    assert floor['line_noise_ceiling']<floor['binary_noise_limit']
    Path('results/limits.json').write_text(json.dumps(floor,indent=2)+'\n')
    print(floor)
    rows=[]
    for d in DESIGNS:
        e=price(d,eta=.8,mode='fixed')
        l=price(d,eta=.8)
        m=price(d)
        ref=price('B11')
        ref8=price('B11',eta=.8)
        rb=price('B11',eta=.8,mode='fixed')
        # Continuous cost with independent noise is exactly a+b*eta^2
        diff1=m['total']-ref['total']
        diff08=l['total']-ref8['total']
        slope=(diff1-diff08)/(1-.8**2)
        intercept=diff1-slope
        eta0=math.sqrt(-intercept/slope) if slope*intercept<0 else None
        if eta0 is not None:
            assert abs(price(d,eta=eta0)['total']-price('B11',eta=eta0)['total'])<1e-6
        lam=(550/barrier_min(d)-len(axes(d)))/(sum((int(k[1:]) if k[0]=='C' else int(k[1:])-1) for k in axes(d))-len(axes(d))) if d!='B11' else None
        # Infinite periodic cosine landscape: exact effective diffusivity /
        # the hopping approximation (not the same as first passage on a finite line).
        beta=height(d)
        ratio=1/(math.pi*beta*i0e(beta/2)**2)
        rows.append(dict(design=d,fixed_08=e['total'],fixed_08_read=e['read_p'],
             fixed_08_relative=1-e['total']/rb['total'] if e['qualifies'] else '',
             theta_08=angle_limit(d,beta,.8),crossover_eta=eta0,
             gap_base=intercept,gap_slope=slope,retention_lambda=lam,
             diffusion_to_hopping_ratio=ratio))
    export(rows,'results/limits.csv')
    print(Path('results/limits.csv').read_text())
if __name__=='__main__':calc()
