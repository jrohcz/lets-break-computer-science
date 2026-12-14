"""Count exact membership descriptions independently of any timing model."""
from math import comb,prod
from itertools import product,combinations


def affine(d,r):
    # Number of ordered linearly independent r-tuples, divided by the
    # number of ordered bases of one r-subspace, times its cosets.
    bases=prod(2**d-2**i for i in range(r))
    inside=prod(2**r-2**i for i in range(r))
    assert bases%inside==0
    return bases//inside*2**(d-r)


def minimum(n):
    return (n-1).bit_length()


def check_small():
    for d in range(1,6):
        U=range(1<<d)
        linear={frozenset({0})}
        for r in range(d+1):
            sets={frozenset(i^k for i in x) for k,x in product(U,linear)}
            assert all(len(s)==2**r for s in sets)
            assert len(sets)==affine(d,r)
            assert len(linear)*2**(d-r)==len(sets)
            for x in sets:
                # A rank-r set has some projection to r coordinates that
                # is injective. Once fixed, each nonpivot bit is affine.
                mask=next(sum(1<<j for j in c) for c in combinations(range(d),r)
                          if len({i&sum(1<<j for j in c) for i in x})==2**r)
                rows={i&mask:i for i in x}
                vectors=[(1<<j,rows[1<<j]^rows[0]) for j in range(d) if mask>>j&1]
                for i in x:
                    v=rows[0]
                    for b,u in vectors:
                        if i&b:
                            v^=u
                    assert v==i
            linear={x|frozenset(i^k for i in x) for k,x in product(U,linear) if k not in x}
    print('all affine subsets and projections through dimension 5 verified')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    check_small()
    d,r=27,15
    low=d-r
    choices=[('aligned',2**low),('coordinates',comb(d,r)*2**low),
             ('affine',affine(d,r)),('arbitrary',comb(2**d,2**r))]
    for label,q in choices:
        n=minimum(q)
        print(label,'minimum fixed bits',n,'rounded bytes',(n+7)//8)
    print('explicit affine description in bits',d+low*(r+1))
    print('direct list of hot keys in bits',d*2**r)
