"""Outward-rounded upper sum for reading one pair and five C4 elements.

No floating-point math in the inequalities. Numbers in kernels are integers
in units of 1/B. See PRIMKY.md for the monotonicity and truncation arguments.
"""
import json
from pathlib import Path
from math import isqrt
from fractions import Fraction as F
from line_theorem import PI0,PI1,SQRT0,MEAN

B=10**30
def ceildiv(x,y):return -((-x)//y)
def down(fr):return fr.numerator*B//fr.denominator
def up(fr):return ceildiv(fr.numerator*B,fr.denominator)

def series(lo,hi,start):
    """sin or cos. For z in [lo,hi]/B use alternating bounds ending
    in the negative term j=13 and positive term j=14, respectively.
    All later terms decrease for 0 <= z <= pi/4.
    """
    l,h=(B,B) if start==0 else (lo,hi)
    bot,top=l,h
    ll,hh=lo*lo,hi*hi
    for j in range(1,15):
        k=2*j+start
        denom=k*(k-1)*B*B
        l=l*ll//denom
        h=ceildiv(h*hh,denom)
        if j%2:
            bot-=h
            top-=l
        else:
            if j<14:bot+=l
            top+=h
    return max(0,bot),min(B,top)

def neg_exp(x0,x1):
    """exp(-x). First enclose exp(-x/128) by alternating partial sums
    ending with j=25 and j=26. Then square seven times."""
    assert 0<=x0<=x1<=100*B
    l=h=bot=top=B
    for j in range(1,27):
        denom=j*128*B
        l=l*x0//denom
        h=ceildiv(h*x1,denom)
        if j%2:
            bot-=h
            top-=l
        else:
            if j<26:bot+=l
            top+=h
    assert bot>0 and top>=bot
    for _ in range(7):
        bot=bot*bot//B
        top=ceildiv(top*top,B)
    return bot,top

SQ=down(SQRT0)
def normal_hi(z):
    if z<=0:return B//2 # every true argument is nonnegative
    t=z*z
    e=neg_exp(t//(2*B),ceildiv(t,2*B))[1]
    return min(B//2,ceildiv(e*(t+2*B*B)*B*B,SQ*z*(t+3*B*B)))

def upper_sum(etas=('1','1.007'),order=8192):
    # Positive half of the symmetric thermal position u in [0,1/2].
    p0,p1=down(PI0),up(PI1)
    m=isqrt(MEAN.numerator*B*B//MEAN.denominator)
    amps=[m*B//up(F(x)) for x in etas]
    norm=0
    totals=[0]*len(etas)
    edge=[normal_hi(a) for a in amps]  # saturated side of straight line
    wmax=B
    last=[0]*len(etas)
    for i in range(order+1):
        # x = pi*u/2. Bound exp(-50 sin(pi*u)^2).
        xl=p0*i//(4*order)
        xh=ceildiv(p1*i,4*order)
        s0,s1=series(xl,xh,1)
        c0,c1=series(xl,xh,0)
        if i:
            a0=2*s0*c0//B
            a1=ceildiv(2*s1*c1,B)
            w0,w1=neg_exp(50*a0*a0//B,ceildiv(50*a1*a1,B))
            norm+=w0
        for j,a in enumerate(amps):
            # Receding edge of the C4 decision sector uses the left end.
            far=normal_hi(a*(c0+s0)//B)
            if i:
                near=normal_hi(a*max(0,c0-s1)//B)
                lin=normal_hi(a*(order-i)//order)
                # Factor 2 to keep integer sums. Union bound, including
                # all five sectors, with no independence assumption.
                totals[j]+=wmax*(edge[j]+lin+10*(near+last[j]))
            last[j]=far
        if i:wmax=w1
    return [F(s,2*B*norm) for s in totals]

def main():
    etas=('1','1.007')
    bounds=upper_sum(etas)
    assert bounds[0]<F('7.8e-10')
    assert bounds[1]<F('1e-9')
    out=dict(precision=B,partitions=8192,
        upper=[dict(eta=e,exact_upper=str(v),rounded_up=ceildiv(v.numerator*10**16,v.denominator)*1e-16)
               for e,v in zip(etas,bounds)])
    print(out)
    Path('results/circle_certificate.json').write_text(json.dumps(out,indent=2)+'\n')

if __name__=='__main__':main()
