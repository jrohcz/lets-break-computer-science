"""Numerical challenges to the physical model. No claim of laboratory measurements."""
from pathlib import Path
import math
import numpy as np
from scipy.special import i0e
from scipy.optimize import brentq
from channel import READ,LIMIT,weight
from geometry import DESIGNS,export
from physics import (read_error,hold,risk_move,motion_profile,drive_error,
                     work,PI,height,axis_error,max_noise)

def direct_is(seed,a,b,snr,deg=0.,drive=0.,bias=0.,N=500000):
    """Importance sampling, independent of quadrature. Propose a uniform position
    between the saddles, and a shifted Cartesian Gaussian toward one boundary.
    Compare one-sided crossing. Exponential tilting affects variance, not mean.
    """
    g=np.random.default_rng(seed)
    u=g.uniform(-.5,.5,N)
    w=np.exp(-b*np.sin(np.pi*u)**2)/i0e(b/2)
    if drive:
        # Project noise toward failing to move far enough. Start at offset u.
        gap=(.5+u+bias)*math.sqrt(drive/2)
    elif a=='P2':
        gap=snr*(1-2*np.maximum(u,0))
    else:
        theta=np.pi/int(a[1:])
        angle=np.deg2rad(deg)+2*theta*u
        gap=snr/np.sin(theta)*np.sin(theta-angle)
    t=np.maximum(0.,gap)
    sample=t+g.normal(size=N)
    weights=w*(sample>=gap)*np.exp(t*(.5*t-sample))
    return float(weights.mean()),float(weights.std(ddof=1)/math.sqrt(N))

def numerical():
    rows=[]
    for j,(d,a,eta,deg) in enumerate([('B11','P2',1.,0),('C4','C4',1.,0),
                                      ('C4','C4',1.,3.),('Mix','C8',.8,0),
                                      ('Mix','C8',.8,3.5),('C8','C8',1.,0)]):
        b=height(d)
        snr=math.sqrt(2*READ/weight(d))/eta
        ref=axis_error(a,snr,b,deg,480)
        # One boundary on the line. Two in the angle, with separately bounded overlap.
        obs,se=direct_is(127+j,a,b,snr,deg)
        if a!='P2':
            obs2,se2=direct_is(527+j,a,b,snr,-deg)
            obs+=obs2
            se=math.hypot(se,se2)
        analytic=ref[0]
        if a=='C4':
            # direct IS above counts each crossed half-plane. Subtract the much
            # smaller intersection by an upper bound: both crossings imply a
            # negative radial projection or a fluctuation larger than the radius
            # for a site inside its sector. Compare only in this low-noise range.
            assert abs(deg)<=3.
        assert abs(analytic-obs)<6.*se+ref[2]
        rows.append(dict(mode='read',design=d,a=a,eta=eta,degrees=deg,
                         analytic=analytic,estimate=obs,se=se,z=(obs-analytic)/se))
        W=work(d,a)
        p=drive_error(b,W,False,order=480)
        obs,se=direct_is(1127+j,a,b,snr,drive=W)
        assert abs(obs-p)<6.*se
        rows.append(dict(mode='short_pulse',design=d,a=a,eta='',degrees='',
                         analytic=p,estimate=obs,se=se,z=(obs-p)/se))
    export(rows,'results/importance.csv')
    print(Path('results/importance.csv').read_text())
def temp(d,T,base=.8):
    # Fixed dimensions, potentials, mobility and sensor capacitance. If D~T,
    # beta and W scale as 1/T, attempt frequency is temperature independent.
    b=height(d)*300/T
    # hold() takes beta as if D were unchanged, so scale elapsed time by T/300.
    return (hold(d,b,T/300)[1],read_error(d,b,base*math.sqrt(T/300))[1],
            risk_move(d,b,scale=300/T)[1])
def thermal_stress():
    rows=[]
    for d in DESIGNS:
        crossover=brentq(lambda T:max(temp(d,T))-LIMIT,1.,750.)
        for T in (260,280,300,310,320,330,350,380):
            h,r,w=temp(d,T)
            rows.append(dict(design=d,T=T,T_limit=crossover,hold=h,read=r,move=w,
                             worst=max(h,r,w)))
        print(d,'T_limit',crossover)
    export(rows,'results/temperature.csv')
def async_failure():
    rows=[]
    for mu in [.01,.1,.25,.5,.75,1,1.25,1.5,2,3,5,8,16]:
        one=mu*math.exp(-mu)
        # A full extra winding succeeds only under a weaker final-phase
        # criterion. It violates the single physical step restriction.
        rows.append(dict(mean_attempts=mu,missed=math.exp(-mu),exactly_one=one,
                         more_than_one=1-math.exp(-mu)-one))
    export(rows,'results/passive.csv')
if __name__=='__main__':
    numerical()
    thermal_stress()
    async_failure()
