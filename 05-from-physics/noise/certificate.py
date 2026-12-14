"""A finite coding bound for two explicitly hypothetical memoryless channels.

The empirical rows come from real observations. Resetting the error process
for every cell and adding uniform contamination are modeling choices.
"""
from functools import lru_cache
from fractions import Fraction
from math import log2
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'rram'))
from samples import load,counts

N=32768
S=1<<40


def cover(rows):
    # A set of output indices meeting every row support gives an upper
    # bound on any single-use zero-error alphabet. Search for a short one.
    sets=[{y for y,v in enumerate(row) if v} for row in rows]
    hits=[sum(1<<j for j,t in enumerate(sets) if y in t) for y in range(len(rows[0]))]
    @lru_cache(None)
    def solve(left):
        if not left:
            return ()
        options=min((s for j,s in enumerate(sets) if left>>j&1),key=len)
        return min(((y,)+solve(left&~hits[y]) for y in sorted(options)),key=len)
    result=solve((1<<len(rows))-1)
    assert all(t.intersection(result) for t in sets)
    return sorted(result)


def packing(rows):
    # A disjoint set of supports is a matching lower witness.
    support=[sum((v>0)<<y for y,v in enumerate(row)) for row in rows]
    allowed=[sum(1<<j for j,t in enumerate(support) if t&s==0) for s in support]
    @lru_cache(None)
    def solve(candidates):
        if not candidates:
            return ()
        i=(candidates&-candidates).bit_length()-1
        return max((i,)+solve(candidates&allowed[i]),solve(candidates^(1<<i)),key=len)
    result=solve((1<<len(rows))-1)
    assert all(support[i]&support[j]==0 for i in result for j in result if i!=j)
    return list(result)


def upper(p,q,a,b):
    """Smallest integer u with u/S >= (p/q)**(a/b), using only integers."""
    assert p>=0 and q>0 and a>0 and b>0
    if not p:
        return 0
    goal=p**a*S**b
    div=q**a
    lo=0
    hi=1<<((goal.bit_length()+b-1)//b)
    while hi-lo>1:
        mid=(lo+hi)//2
        if mid**b*div<goal:
            lo=mid
        else:
            hi=mid
    assert (hi-1)**b*div<goal<=hi**b*div
    return hi


def moment(rows,delta,r):
    # rho=1/r. All operations round up. Input distribution is uniform.
    u,v=delta.numerator,delta.denominator
    bins=len(rows[0])
    assert len(rows)==60 and bins==65
    weighted=[0]*bins
    for row in rows:
        t=sum(row)
        for y,n in enumerate(row):
            # W = (1-delta) empirical + delta uniform on 0..64.
            weighted[y]+=upper((v-u)*n*bins+u*t,v*t*bins,r,r+1)
    return sum(upper(m,len(rows)*S,r+1,r) for m in weighted)


def bound(z,b,r):
    """Round log2[ (N/b)*8 * 2^((3b+1)/r) * (z/S)^b ] up exactly."""
    assert N%b==0 and z>0
    a=((N//b)*8)**r * (1<<(3*b+1)) * z**(b*r)
    denom_bits=(S.bit_length()-1)*b*r
    power=-((denom_bits-(a-1).bit_length())//r)
    assert (a-1).bit_length()<=power*r+denom_bits
    assert (a-1).bit_length()>(power-1)*r+denom_bits
    return power


def main():
    channels=[counts(load(i)) for i in (1,2)]
    together=[[a+b for a,b in zip(u,v)] for u,v in zip(*channels)]
    for name,rows in zip(('first','second','union'),channels+[together]):
        low=packing(rows)
        high=cover(rows)
        print(name,'disjoint targets',low,'covering read indices',high)
        assert len(low)<=len(high)
    print(f'ceiling unit S={S}; r=1/rho; upper moments are integers in units 1/S')
    for delta,r in [(Fraction(0),3),(Fraction(1,100),8),(Fraction(2,100),8)]:
        moment_upper=[moment(rows,delta,r) for rows in channels]
        z=max(moment_upper)
        print(f'delta={delta} r={r} upper moments {moment_upper} approximate -r log2(max)={-r*log2(z/S):.6f}')
        for b in (512,1024,2048,4096,8192):
            k=bound(z,b,r)
            print(f'  b={b:4} all {N//b:2} blocks failure <= '+(f'2^({k})' if k<0 else '1 (inconclusive)'))
        if delta==Fraction(1,100):
            assert bound(z,2048,r)<=-25
    print('shared 1% contamination on all positions: worst failure >= (1 - 2^(-98304)) / 100')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main()
