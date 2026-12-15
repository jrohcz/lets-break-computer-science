"""Cross-check data for an independent implementation in the offline lab."""
import json,math
from pathlib import Path
import numpy as np
from scipy.special import ndtr,log_ndtr,roots_legendre
from wave_cost import observation,motion,x,W,a,h,TAU,R

def inspect(percent,eta,angle,delay):
    b=h*percent/100.
    g=min(44+b,50*x+9*b,50*math.sqrt(x)-3*b)
    assert g>81*b
    v,w=roots_legendre(240)
    u=v/2.
    p=w*np.exp(-g*np.sin(np.pi*u)**2+b*np.sin(3*np.pi*u)**2)/2.
    z=p.sum()
    p/=z
    hold=5*(1+TAU/4)/(TAU*(z*z*math.exp(g-b)/4-.125))
    t=delay/100.
    mu=1+t
    sigma=math.sqrt(2*mu/W)
    v=u[:,None]-u[None,:]-.5
    cap=float(p@((ndtr((v+t)/sigma)+ndtr((v-t)/sigma))@p))
    def hit(c,f):
        return ndtr((f-c)/sigma)+np.exp(2*f*c/sigma**2+log_ndtr((-f-c)/sigma))
    extra=float(p@(ndtr((.5-u-mu)/sigma)+hit(1.5-u,mu)+hit(.5+u,-mu)))+2**-40
    obs=0.
    for q,n in [(4,4),(8,1)]:
        alpha=np.pi/q
        for sign in (-1,1):
            arg=alpha*(1-2*u)+sign*math.radians(angle)
            obs+=n*float(p@ndtr(-R*np.sin(arg)/(alpha*eta)))
    if percent==100:
        assert abs(observation(eta,angle)/obs-1)<1e-10
        assert abs((cap+extra+hold)/sum(motion(t))-1)<1e-10
    return dict(beta=g-b,hold=hold,pulse=cap+extra,read=obs,event=hold+cap+extra+2*obs,
                curvature=(g-9*b)/(50*x),slope=(g+3*b)/(50*math.sqrt(x)))

def main():
    rows=[]
    for p in (0,25,55,80,100,127,135):
        for eta,angle,t in ((.7,0.,0.),(.8,0.,0.),(.8,.85,0.),(.7,5.,0.),(1.,0.,0.),
                            (.7,0.,4.),(.8,1.3,-4.5),(.93,3.8,5.6)):
            args=[p,eta,angle,t]
            rows.append(dict(args=args,ref=inspect(*args)))
    assert len(rows)==56
    Path('results/web_wave.json').write_text(json.dumps(rows,indent=2)+'\n')
    print('Wave control cases:',len(rows))
if __name__=='__main__':main()
