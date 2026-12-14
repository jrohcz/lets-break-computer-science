"""Memory is information before it is a choice of physical states.

Prior search uses floating point only to find a candidate. The interval
checks use rational arithmetic and are independent of optimizer convergence.
"""
from fractions import Fraction as F
import json
from math import exp,log,log2,log10
from pathlib import Path
import sys
from certificate import N,counts,load

HERE=Path(__file__).resolve().parent
BITS=40
UNIT=1<<BITS


def prior(rows):
    # Blahut-Arimoto iteration, followed by a fixed positive rational grid.
    pairs=[[(j,v/sum(row)) for j,v in enumerate(row) if v] for row in rows]
    p=[1/len(rows)]*len(rows)
    for it in range(12000):
        q=[0.0]*len(rows[0])
        for a,row in zip(p,pairs):
            for j,b in row:
                q[j]+=a*b
        d=[sum(b*log(b/max(q[j],1e-250)) for j,b in row) for row in pairs]
        if max(d)-sum(x*y for x,y in zip(p,d))<1e-9:
            break
        p=[x*exp(y) for x,y in zip(p,d)]
        t=sum(p)
        p=[x/t for x in p]
    return [max(1,round(x*10**13)) for x in p]


def log_floor(value):
    """Integer lower bound on 2**BITS times log2(value), for a positive rational.

    First normalize exactly, then use a truncated fixed-point mantissa.
    Rounding down after every square can only lower the bound.
    """
    assert value>0
    a,b=value.numerator,value.denominator
    e=a.bit_length()-b.bit_length()
    if e>=0:
        b<<=e
    else:
        a<<=-e
    if a<b:
        e-=1
        a*=2
    assert b<=a<2*b
    scale=1<<112
    m=(a*scale)//b
    for _ in range(BITS):
        m=m*m//scale
        e*=2
        if m>=2*scale:
            e+=1
            m//=2
    return e


def interval(rows,weights):
    assert len(rows)==len(weights) and min(weights)>0
    t=sum(weights)
    p=[F(x,t) for x in weights]
    w=[[F(x,sum(row)) for x in row] for row in rows]
    q=[sum(a*b for a,b in zip(p,c)) for c in zip(*w)]
    assert sum(q)==1
    low=[]
    high=[]
    for row in w:
        low.append(sum(x*log_floor(x/y) for x,y in zip(row,q) if x)/UNIT)
        high.append(-sum(x*log_floor(y/x) for x,y in zip(row,q) if x)/UNIT)
    l=sum(x*d for x,d in zip(p,low))
    u=max(high)
    assert 0<=u-l<F(1,10**6)
    return l,u


def entropy(x):
    return 0 if not x else -x*log2(x)-(1-x)*log2(1-x)


def analog():
    raw=3*N
    for error in (0,0.01,0.02):
        k=raw*(1-entropy(error))
        print(f'per-bit error={error:.2f} information >= {k:.6f} bits')
    k=raw*(1-entropy(.01))
    for dim in [1,32,1024,32768,98304,10**6]:
        v=2*k/dim
        db=10*log10(2)*v if v>100 else 10*log10(2**v-1)
        print(f'modes={dim:7} required average SNR >= {db:.5f} dB (rounded)')
    print(f'normalized squared signal limit >= {2*k*log(2):.5f} noise variances')
    print(f'illustrative capacitive signal energy at 300 K >= {k*log(2)*300*1.380649e-23:.6g} J')


def main():
    data=[counts(load(i)) for i in [1,2]]
    if sys.argv[1:]==['--find']:
        print(json.dumps([prior(r) for r in data]))
        return
    if sys.argv[1:]:
        sys.exit('usage: python3 information.py [--find]')
    for b in range(-32,33):
        x=F(2)**b
        assert log_floor(x)==b*UNIT
    for a in range(1,30):
        for b in range(1,30):
            # Independently check both sides after scaling down to 128ths.
            u=log_floor(F(a,b))//(UNIT//128)
            v=- (log_floor(F(b,a))//(UNIT//128))
            assert F(2)**u<=F(a,b)**128<=F(2)**v
    print('integer logarithm controls pass')
    weights=json.loads((HERE/'weights.json').read_text())
    for i,rows in enumerate(data):
        lo,hi=interval(rows,weights[i])
        unit=10**8
        print(f'chip {i+1} plug-in channel: {int(lo*unit)/unit:.8f} <= C <= '
              f'{-((-hi*unit)//1)/unit:.8f} bits/use')
    analog()


if __name__=='__main__':
    if not __debug__:
        sys.exit('Run without -O')
    main()
