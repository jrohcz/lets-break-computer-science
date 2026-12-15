"""Check the mixed cut certificate independently of the continuous proof."""
from fractions import Fraction
from itertools import combinations, permutations
from math import dist, isqrt, sqrt
from random import Random

ROOT = sqrt(3)
T = ((0., 0.), (1., 0.), (.5, ROOT/2))
ORDERS = tuple(permutations(range(3)))
WEIGHT = (6*ROOT-9)/7
SLOPE = 3*ROOT/8
SIDE = WEIGHT/SLOPE
R = (1-SIDE)/2
H = (1-WEIGHT)/2


def enclosure():
    # Bound both irrational inputs with integers, then round outwards.
    scale = 10**14
    r = isqrt(3 * scale**2)
    power = 2**23
    k = (3**power).bit_length() - 1
    half = Fraction(3, 2)
    ends = []
    for up in (0, 1):
        root = Fraction(r+up, scale)
        log_three = Fraction(k+up, power)
        weight = (6*root-9)/7
        assert 0 < (6*root-9)/16 < weight < 1 and log_three > half
        ends.append(half + weight*(log_three-half))
    return ends


def point(i, j, x, y):
    """Use physical coordinates along side ij and inward from that side."""
    a, b = T[i], T[j]
    dx, dy = b[0]-a[0], b[1]-a[1]
    normal = 1 if (j-i) % 3 == 1 else -1
    return (a[0]+x*dx-normal*y*dy, a[1]+x*dy+normal*y*dx)


def sector(i, j, x, y):
    p, h = [0.]*3, [0.]*3
    p[j] = max(0., x-R)/SIDE
    p[i] = 1-p[j]
    h[i] = max(0., H-dist((0, 0), (x, y)) + WEIGHT*p[j])
    return p, h


def state(z):
    # Barycentric coordinates in the large triangle. Its least coordinate
    # selects the closest edge. The two others select its nearer endpoint.
    x, y = z
    b = (1-x-y/ROOT, x-y/ROOT, 2*y/ROOT)
    i, j, k = sorted(range(3), key=lambda m: -b[m])
    assert b[k] >= -1e-13
    if b[k] >= (1-SIDE)/3:
        p = [(v-(1-SIDE)/3)/SIDE for v in b]
        h = [0.]*3
    else:
        p, h = sector(i, j, b[j]+b[k]/2, b[k]*ROOT/2)
    assert min(p) >= -1e-13 and abs(sum(p)-1) < 1e-13
    return z, p, h


def separate(p, q):
    # Integrate the uniform variable by overlapping equally labeled intervals.
    agreement = 0.
    for order in ORDERS:
        x = y = 0.
        for i in order:
            agreement += max(0., min(x+p[i], y+q[i])-max(x, y))
            x += p[i]
            y += q[i]
    return 1-agreement/6


def check(a, b):
    x, p, h = a
    y, q, g = b
    charged = sum(abs(u-v) for u, v in zip(h, g)) + WEIGHT*separate(p, q)
    assert -1e-13 <= charged <= dist(x, y)+1e-13, (a, b, charged)
    return charged


def main():
    assert abs(H-2*R/ROOT) < 1e-14
    bounds = enclosure()
    for n in (1, 32768):
        lo, hi = [n*v for v in bounds]
        d = 10**(7 if n == 1 else 3)
        print(f'n={n}: {int(lo*d)/d} < certificate < {(int(hi*d)+1)/d}')
    grid = [state(((i+j/2)/32, j*ROOT/64)) for i in range(33) for j in range(33-i)]
    for a, b in combinations(grid, 2):
        check(a, b)
    print('lattice pairs:', len(grid)*(len(grid)-1)//2)
    seams = 0
    for i, j, k in ORDERS:
        assert state(T[i])[2][i] == H
        for t in range(101):
            u = t/100
            # Bisector, start of the strip, inner edge and midpoint normal.
            for x, y in ((u*R, u*R/ROOT), (R, u*R/ROOT),
                         (R+u*SIDE/2, R/ROOT), (.5, u*R/ROOT)):
                a = state(point(i, j, x, y))
                p, h = sector(i, j, x, y)
                assert dist(p, a[1])+dist(h, a[2]) < 1e-13
                seams += 1
            a = state(point(i, j, u, 0))
            assert abs(check(state(T[i]), a)-u) < 1e-13
    print('seam checks:', seams, 'boundary saturation checks:', 6*101)
    rng = Random(1701)

    def sample():
        u, v = sorted((rng.random(), rng.random()))
        return ((u+v)/2, (v-u)*ROOT/2)

    for _ in range(10000):
        a, b = sample(), sample()
        check(state(a), state(b))
        t = 10**(-rng.uniform(1, 9))
        check(state(a), state(tuple(x+t*(y-x) for x, y in zip(a, b))))
    print('long and short random segments: 20000')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    main()
