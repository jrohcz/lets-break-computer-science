"""Small integer checks of the count-to-diagonal map and both residuals."""
from fractions import Fraction
from itertools import product


def difference(values, n, sign=-1):
    """Subset differences in the three n-bit coordinates. +1 inverts."""
    out = values.copy()
    for bit in range(3*n):
        step = 1 << bit
        for start in range(0, len(out), 2*step):
            for i in range(start+step, start+2*step):
                out[i] += sign*out[i-step]
    return out


def main():
    for n in range(1, 6):
        d = 2**n
        counts = [(a & b & c).bit_count() for a, b, c in product(range(d), repeat=3)]
        target = [2**f for f in counts]
        diag = [int(a == b == c) for a, b, c in product(range(d), repeat=3)]
        assert difference(target, n) == diag
        assert difference(diag, n, 1) == target
        assert [x % 2 for x in difference([x % 2 for x in target], n)] == diag
        assert set((-1)**f % 2 for f in counts) == {1}
    print('2^count -> diagonal over Z and modulo 2 through n=5')
    print('negative control: (-1)^count collapses to a constant modulo 2')

    # Use twice every tensor entry, so the dyadic grid is exact.
    twice_g = [32*((i % 7)-3) for i in range(d**3)]
    twice_e = [0]*(d**3)
    twice_e[-1] = 1
    twice_z = [2*t-g-e for t, g, e in zip(target, twice_g, twice_e)]
    z, g, e = (difference(v, n) for v in (twice_z, twice_g, twice_e))
    assert all(v % 32 == 0 for v in g) and any(g)
    assert any(v % 2 for v in z)
    assert [a+b+c for a, b, c in zip(z, g, e)] == [2*t for t in diag]
    ratio_sq = Fraction(sum(x*x for x in e), 4*d)
    assert 0 < ratio_sq <= Fraction(1, 16)
    print('b=1, q=4, squared relative residual after differences:', ratio_sq)
    # The same entrywise error at the opposite corner goes to all entries.
    twice_e[0], twice_e[-1] = 1, 0
    bad = difference(twice_e, n)
    assert Fraction(sum(x*x for x in bad), 4*d) == Fraction(d*d, 4)
    print('negative control: moving the half-unit error gives squared ratio', d*d//4)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    main()
