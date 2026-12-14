"""Finite consistency checks for the three-cut length certificate, no optimizer."""
from fractions import Fraction
from itertools import permutations, product, combinations
from math import sqrt, isqrt, dist, sin, cos, pi
from random import Random

L = 1 - sqrt(3)/2
T = ((0.,0.), (1.,0.), (0.5,sqrt(3)/2))
M = tuple((.5+L*(x-.5),sqrt(3)/6+L*(y-sqrt(3)/6)) for x,y in T)
ORD = list(permutations(range(3)))
WEIGHT = L * 3*sqrt(3)/8


def explicit_mix():
    """Present two different zero rows to the same transcript and find a violation."""
    pairs=0
    for n in range(1,7):
        full=(1<<n)-1
        zero=[tuple(full ^ sum(1<<j for j,t in enumerate(missing) if t==i)
                    for i in range(3)) for missing in product(range(3),repeat=n)]
        assert len(set(zero))==3**n and all(a&b&c==0 for a,b,c in zero)
        for x,y in combinations(zero,2):
            assert any(a&b&c for a,b,c in product(*zip(x,y)))
            pairs+=1
    print('zero tuples through n=6: mixed positive witness for every pair,',pairs,'pairs')


def floor_bound(n,decimals):
    # Enclose sqrt(3) with integer squares and log2(3) with a power of 3.
    d=10000000000
    lo=isqrt(3*d*d)
    assert lo**2<3*d*d<(lo+1)**2
    roots=[Fraction(q,d) for q in (lo,lo+1)]
    den=1<<20
    b=(3**den).bit_length()
    lower,upper=Fraction(b-1,den),Fraction(b,den)
    # lambda = (6 sqrt(3) - 9)/16 increases in sqrt(3).
    def value(r,k):
        return n*(Fraction(3,2)+(6*r-9)/16*(k-Fraction(3,2)))
    bounds=value(roots[0],lower),value(roots[1],upper)
    assert all(0<(6*x-9)/16<1-x/2 for x in roots)
    print('n =',n,'certificate in open interval',*(f'{float(x):.10f}' for x in bounds))
    assert int(bounds[0]*10**decimals)==int(bounds[1]*10**decimals)
    return int(bounds[0]*10**decimals)


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))


def bary(x):
    # Standard barycentric coordinates on the inner equilateral triangle.
    z=(x[1]-.25)*2/(sqrt(3)*L)
    y=(x[0]-sqrt(3)/4)/L-z/2
    return (1-z-y,y,z)


def project(x):
    b=bary(x)
    if min(b)>=0:
        return b
    opt=[]
    for i,j in combinations(range(3),2):
        v=sub(M[j],M[i])
        t=max(0.,min(1.,dot(sub(x,M[i]),v)/dot(v,v)))
        p=[0.,0.,0.]
        p[i],p[j]=1-t,t
        y=[M[i][d]+v[d]*t for d in range(2)]
        opt.append((dist(x,y),tuple(p)))
    return min(opt)[1]


def cap(x,i):
    a=sub(x,T[i])
    r=dist(x,T[i])
    j=max((k for k in range(3) if k!=i),key=lambda k:dot(a,sub(T[k],T[i])))
    y=dot(a,sub(T[j],T[i]))
    t=r+(y-r)/L
    p=[0.,0.,0.]
    p[i],p[j]=1-t,t
    return tuple(p)


def state(x):
    h=tuple(max(.5-dist(x,t),0) for t in T)
    p=cap(x,h.index(max(h))) if max(h)>0 else project(x)
    assert min(p)>=-2e-14 and abs(sum(p)-1)<1e-14,(x,p)
    return x,h,p


def separate(a,b):
    # Integrate over U analytically for each permutation. Intersect intervals
    # bearing the same label, then take the complement of the total length.
    agreement=0
    for i,j,k in ORD:
        agreement+=min(a[i],b[i])+min(a[k],b[k])+max(0.,1-max(a[k],b[k])-max(a[i],b[i]))
    return 1-agreement/6


def check(x,y):
    a,h,p=x
    b,g,q=y
    d=separate(p,q)
    assert d<=2/3*sum(abs(i-j) for i,j in zip(p,q))+1e-13
    c=(1-WEIGHT)*sum(abs(i-j) for i,j in zip(h,g))+WEIGHT*d
    assert -1e-13<=c<=dist(a,b)+1e-13,(x,y,d,c,dist(a,b))


def probe():
    assert all(abs(dist(a,b)-L)<1e-14 for a,b in combinations(M,2))
    for i,t in enumerate(T):
        assert state(t)[2][i]==1
    for a,b in combinations(T,2):
        assert abs(separate(state(a)[2],state(b)[2])-1)<1e-14
    lattice=[state(((i+j/2)/24,j*sqrt(3)/48)) for i in range(25) for j in range(25-i)]
    for x,y in combinations(lattice,2):
        check(x,y)
    print('segment endpoints on triangular lattice:',len(lattice)*(len(lattice)-1)//2,'pairs')
    # Sample both sides of each circular seam, including the three tangencies
    # and three sector bisectors. Check exact interval agreement at the seam.
    cases=0
    for i,j,k in ORD:
        for index in range(501):
            ang=index*pi/3000
            c=cos(ang)-sin(ang)/sqrt(3)
            d=2*sin(ang)/sqrt(3)
            def point(r):
                return tuple((1-r*(c+d))*T[i][m]+r*(c*T[j][m]+d*T[k][m]) for m in range(2))
            x=point(.5)
            assert dist(cap(x,i),project(x))<3e-14
            for eps in (.00001,1e-8,1e-11):
                check(state(point(.5-eps)),state(point(.5+eps)))
                cases+=1
    print('circle/sector seams:',cases,'two-sided tests, including disk contacts')
    rng=Random(1701)
    def sample():
        u,v=sorted((rng.random(),rng.random()))
        return (u+.5*(v-u),sqrt(3)/2*(v-u))
    for _ in range(10000):
        x,y=sample(),sample()
        check(state(x),state(y))
        t=10**(-rng.uniform(1,9))
        check(state(x),state(tuple(a*(1-t)+b*t for a,b in zip(x,y))))
    print('random long and short links: 20000')
    # A Cartesian numerical scan is a regression test, not the proof.
    print('PASS')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    explicit_mix()
    assert floor_bound(1,6)==1507393
    assert floor_bound(32768,2)==4939426
    probe()
