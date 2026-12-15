"""Rational bounds for the wave model. Standard library only."""
from fractions import Fraction as Q
from math import comb, factorial

N = 32768
P = 48
K = 19
GAMMA = Q(1, 10)
NOISE = Q(1, 10**6)
SLAB = 6
DEG = 3*K
PI_UP = Q(22, 7)


def weights():
    """Return exact cosine coefficients of majority_K(|(1+z+z^2+z^3)/4|^2)."""
    # Arrays indexed from -3 to 3, then centered convolutions.
    b = [4-abs(j) for j in range(-3, 4)]
    complement = [-v for v in b]
    complement[3] += 16
    summed = [0]*(2*DEG+1)
    for k in range(K//2+1, K+1):
        poly = [comb(K, k)]
        for term in [b]*k + [complement]*(K-k):
            nxt = [0]*(len(poly)+6)
            for i, a in enumerate(poly):
                for j, v in enumerate(term):
                    nxt[i+j] += a*v
            poly = nxt
        summed = [a+b for a, b in zip(summed, poly)]
    assert summed == summed[::-1]
    result = [Q(v*(1 if i == 0 else 2), 16**K)
              for i, v in enumerate(summed[DEG:])]
    assert sum(result) == 1
    assert sum((-1)**i*v for i, v in enumerate(result)) == 0
    return result


def spatial_tail(p, time):
    # Sum of all absolute walk weights from hop p onwards.
    z = 2*time
    assert z < p+1
    return z**p / factorial(p) / (1-z/(p+1))


def exp_upper(x):
    assert 0 <= x < 1
    # Compare exp(x) with the geometric series after argument reduction.
    return (1-x/32)**-32


def screen(s):
    # Bound on all complex return differences outside two slabs on each side.
    delta = Q(1, 14*8**(s-1))
    return 16*delta**2/GAMMA**3


def certify():
    assert Q(5, 4)*(PI_UP/16)**2 < Q(1, 20)
    coefs = weights()
    tail = sum(Q(comb(K, j)*19**(K-j), 20**K)
               for j in range(K//2+1, K+1))
    hop = noise = Q(0)
    for j, a in enumerate(coefs):
        t = j*PI_UP/32
        hop += abs(a)*spatial_tail(P, t)
        # t=0 is exactly one, it need not be measured.
        if j:
            noise += abs(a)*NOISE*exp_upper(GAMMA*t)
    assert screen(SLAB) < 2*NOISE
    assert N*(tail+hop+noise) < Q(1, 2)
    return tuple(N*x for x in (tail, hop, noise))


def main():
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    errors = certify()
    print('rational checks passed, displayed values rounded')
    print('unobserved sites', 4*SLAB+1, 'minimum touched', N//(4*SLAB+1))
    print('max exterior difference <= %.10g' % float(screen(SLAB)))
    print('preparations', P, 'nonzero times', DEG, 'samples', P*DEG)
    print('cosine coefficient l1 %.10g' % float(sum(map(abs, weights()))))
    for label, x in zip(('filter', 'spatial alias', 'read error', 'total'),
                        (*errors, sum(errors))):
        print('%s count bound %.10g' % (label, float(x)))


if __name__ == '__main__':
    main()
