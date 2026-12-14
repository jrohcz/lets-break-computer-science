"""Rigorous rate brackets from finite integer certificates. Standard library only."""
from fractions import Fraction as F
from functools import lru_cache
from itertools import permutations,product
from pathlib import Path
import json
from channel import alphabet,C

HERE=Path(__file__).resolve().parent
BITS=[1,8,2]                   # (1,1), (2,2), (1,2). Fourth is a transpose.
LO=F('3.651988792425212198')
HI=LO+F(1,10**18)
RATE=F('2.498758604891845609')
EPS=F(1,10**18)


@lru_cache(None)
def series(x):
    # ln(x) = 2 atanh(t), t=(x-1)/(x+1) between 0 and 1/3.
    # Round each term down independently. A geometric tail bounds the rest.
    assert 1<=x<=2
    t=(x-1)/(x+1)
    D=10**30
    lo=0
    p=t
    for j in range(32):
        lo+=int((2*D*p)//(2*j+1))
        p*=t*t
    assert 2*D*p<65*(1-t*t)
    return F(lo,D),F(lo+33,D)


@lru_cache(None)
def log_range(x):
    x=F(x)
    assert x>0
    k=x.numerator.bit_length()-x.denominator.bit_length()
    if x<F(2)**k:
        k-=1
    a,b=series(x/F(2)**k)
    u,v=series(F(2))
    return a+min(k*u,k*v),b+max(k*u,k*v)


def upper(cert,core):
    """Cover every core setting with weighted confusion cliques."""
    S=cert['scale']
    exps=cert['exponents']
    assert len(exps)==len(cert['mixtures'])==3 and min(exps)>0 and sum(exps)==S
    upper_cost={x:F(0) for x in core}
    for bit,exp,mixture in zip(BITS,exps,cert['mixtures']):
        w={x:0 for x in core}
        assert sum(weight for _,weight in mixture)==S
        for group,weight in mixture:
            assert len(set(group))==len(group)>0 and set(group)<=set(core) and weight>0
            assert all(C[x][y]&bit for x,y in product(group,repeat=2))
            for x in group:
                w[x]+=weight
        for x,t in w.items():
            assert 0<t<=S
            upper_cost[x]+=F(exp,S)*log_range(F(S,t))[1]
    worst=max(upper_cost.values())
    assert worst<log_range(HI)[0],(float(worst),float(log_range(HI)[0]))
    print('upper: every weighted clique, exponent and setting passed on',len(core),'settings')


def lower(cert,core):
    """Certify fixed-composition subcodes separately for each ordered pair."""
    S=cert['scale']
    freq={int(x):n for x,n in cert['composition'].items()}
    assert set(freq)<=set(core) and sum(freq.values())==S and min(freq.values())>0
    assert len(cert['parts'])==3
    for bit,parts in zip(BITS,cert['parts']):
        received={x:0 for x in freq}
        rate=F(0)
        for part in parts:
            group={int(x):n for x,n in part.items()}
            assert group and min(group.values())>0
            # Find a ranking where every nontrivial confusable pair increases.
            orders=[q for q in permutations(group)
                    if all(not C[x][y]&bit for i,x in enumerate(q) for y in q[:i])]
            assert orders
            total=sum(group.values())
            for x,n in group.items():
                received[x]+=n
                rate+=F(n,S)*log_range(F(total,n))[0]
        assert received==freq
        assert rate>log_range(LO)[1]
        print('lower: mask',bit,'acyclic groups',len(parts),'same symbol counts, entropy passed')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    cert=json.loads((HERE/'witness.json').read_text())
    assert all(type(v)==int for v in [cert['scale'],*cert['exponents'],*cert['composition'].values(),
               *(n for groups in cert['parts'] for g in groups for n in g.values()),
               *(n for groups in cert['mixtures'] for _,n in groups)])
    keep,_=alphabet()
    core,extra=keep[:-2],keep[-2:]
    assert extra==[52,59]
    assert all(not C[x][y] for x in extra for y in keep if x!=y)
    upper(cert,core)
    lower(cert,core)
    assert RATE*log_range(2)[1] < log_range(LO+2)[0]
    assert (RATE+EPS)*log_range(2)[0] > log_range(HI+2)[1]
    assert 39341*(RATE+EPS)<98304
    assert 131**13977 >= 1<<98304 and 13977*3==41931
    print('5.651988792425212198 < effective alphabet < 5.651988792425212199')
    print('2.498758604891845609 < bits per position < 2.498758604891845610')
    print('PASS')
