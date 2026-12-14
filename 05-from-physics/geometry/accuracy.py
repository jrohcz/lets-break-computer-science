"""Exact finite-population risk certificate, using integers only for decisions.

Select m uniformly random distinct indices independent of the three inputs.
For true count k, the number x of selected successes is hypergeometric.
Return n*x/m rounded to nearest integer (ties upward). We certify the
slightly stronger statement for the rational value before rounding.
"""
from math import comb
from fractions import Fraction


def upper(n, m, d):
    """For every k, count size-m subsets with n*x/m > k+d.

    Advance k by switching one failure to a success. The least successful
    x causing overestimation, t, either stays put or increases by 1. Maintain
    the boundary layer exactly. No floating point or subtracted CDFs.
    """
    assert 0 < m <= n and 0 <= d <= n
    t = m*d//n + 1
    layer = 0  # subsets with k=0 and exactly t successes
    tail = 0   # subsets with k=0 and at least t successes
    counts = [0]
    for k in range(n):
        nxt = m*(k+1+d)//n + 1
        assert t <= nxt <= t+1
        if nxt > m or nxt > k+1 or m-nxt > n-k-1:
            w = 0
        elif layer == 0:
            w = comb(k+1,nxt)*comb(n-k-1,m-nxt)
        elif nxt == t:
            w, rem = divmod(layer*(k+1)*(n-k-m+t), (k+1-t)*(n-k))
            assert rem == 0
        else:
            w, rem = divmod(layer*(k+1)*(m-t), (t+1)*(n-k))
            assert rem == 0
        if nxt == t:
            # Added subsets have x'=t and include the switched item.
            gain,rem = divmod(w*t,k+1)
            assert rem == 0
            tail += gain
        else:
            # Removed subsets used to have x=t and omit the switched item.
            loss,rem = divmod(layer*(n-k-m+t),n-k)
            assert rem == 0
            tail -= loss
        assert tail >= 0
        counts.append(tail)
        t,layer=nxt,w
    assert counts[-1]==0
    return counts


def certificate(n,m,d):
    tails=upper(n,m,d)
    all_subsets=comb(n,m)
    worst,where=max((tails[k]+tails[n-k],k) for k in range(n+1))
    assert 0 <= worst <= all_subsets
    return where,Fraction(worst,all_subsets)


def check_small():
    from itertools import combinations
    for n in range(1,13):
        for m in range(1,n+1):
            values=[[sum(a<k for a in selection) for selection in combinations(range(n),m)]
                    for k in range(n+1)]
            for d in range(n+1):
                expected=[sum(n*x>m*(k+d) for x in values[k]) for k in range(n+1)]
                assert upper(n,m,d)==expected
                case=max((Fraction(sum(abs(n*x-m*k)>m*d for x in values[k]),comb(n,m)),k)
                         for k in range(n+1))
                assert certificate(n,m,d)==case[::-1]


if __name__=="__main__":
    if not __debug__: raise RuntimeError("run without -O")
    check_small()
    print("All subsets, counts and integer tolerances through n=12 agree with direct enumeration.")
    n=32768
    print("n,sample,tolerance,worst_k,upper_error_percent,meets_1_percent")
    for d, m in [(327,10000),(327,11000),(327,11264),(327,12000),(1638,675),(1638,704),(1638,768)]:
        k,v=certificate(n,m,d)
        print(n,m,d,k,f"{float(v)*100:.9f}",v<=Fraction(1,100),sep=",")
    for d,m in [(327,12000),(1638,768)]:
        assert certificate(n,m,d)[1] <= Fraction(1,100)
