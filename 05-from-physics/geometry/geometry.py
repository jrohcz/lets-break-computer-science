"""Finite checks for the tensor bridge and geometry. No third-party packages."""
from itertools import product,combinations
from math import hypot,sqrt,isclose,pi,cos,sin
from random import Random


def tensor_checks():
    # J - 2*e111 is an invertible local transformation of the size-2
    # three-site diagonal. Expand both terms independently in each coordinate.
    for n in range(1,5):
        d=1<<n
        for a,b,c in product(range(d),repeat=3):
            by_network=sum((-2)**s.bit_count()*(a&s==s)*(b&s==s)*(c&s==s)
                           for s in range(d))
            by_parity=(-1)**((a&b&c).bit_count())
            assert by_parity==by_network
    for n in range(1,8):
        d=1<<n
        H=[[(-1)**((a&b).bit_count()) for b in range(d)] for a in range(d)]
        for a,b in product(range(d),repeat=2):
            assert sum(x*y for x,y in zip(H[a],H[b]))==d*(a==b)
    print("integer checks: full phase tensor through n=4; cut orthogonality through n=7")


def length(p,q):
    return hypot(p[0]-q[0],p[1]-q[1])


def semi(points):
    return sum(length(p,q) for p,q in combinations(points,2))/2


def projected_width(points,angle):
    v=[x*cos(angle)+y*sin(angle) for x,y in points]
    return max(v)-min(v)


def triangle(name,p,n=32768):
    # The only candidate junction of a shortest three-terminal tree is
    # a terminal with angle >=120 degrees, or the interior Fermat point.
    a,b,c=sorted(length(u,v) for u,v in combinations(p,2))
    twice_area=abs((p[1][0]-p[0][0])*(p[2][1]-p[0][1])-
                   (p[1][1]-p[0][1])*(p[2][0]-p[0][0]))
    tree=a+b if c*c>=a*a+b*b+a*b else sqrt((a*a+b*b+c*c+2*sqrt(3)*twice_area)/2)
    direct=sum(length(u,p[2]) for u in p[:2])
    lower=semi(p)
    assert lower<=tree+1e-10 and tree<=direct+1e-10
    # Independent quadrature of the width integral. Only illustrative;
    # all mathematical bounds use the exact identity.
    steps=32768
    approx=pi/steps*sum(projected_width(p,pi*(i+0.5)/steps) for i in range(steps))/2
    assert isclose(approx,lower,rel_tol=1e-7)
    print(name,*(f"{v*n:.4f}" for v in (lower,tree,direct)),sep=',')


def sample_protocol():
    # A and B send sampled condition bits to C. On a relay tree, one can
    # intersect projections along the path and count at C.
    rng=Random(124)
    n=32768
    A,B,C=[rng.getrandbits(n) for _ in range(3)]
    def select(mask,index):
        return int.from_bytes(bytes(sum(((mask>>idx)&1)<<offset for offset,idx in
                enumerate(index[start:start+8])) for start in range(0,len(index),8)), 'little')
    for m in (675,11264,n):
        order=rng.sample(range(n),m)
        a,b,c=[select(mask,order) for mask in (A,B,C)]
        successes=(a&b&c).bit_count()
        assert successes==sum(((A&B&C)>>j)&1 for j in order)
        answer=(2*n*successes+m)//(2*m)
        if m==n: assert answer==(A&B&C).bit_count()
    print("fixed-seed demonstration: direct and projected intersections agree")


if __name__=="__main__":
    if not __debug__: raise RuntimeError("run without -O")
    tensor_checks()
    sample_protocol()
    print("layout,cut_bound,shortest_tree,two_sources_to_third")
    triangle("line-output-at-end",[(0,0),(.5,0),(1,0)])
    triangle("line-output-in-middle",[(0,0),(1,0),(.5,0)])
    triangle("equilateral",[(0,0),(1,0),(.5,sqrt(3)/2)])
    triangle("right",[(0,0),(1,0),(0,1)])
