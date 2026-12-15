"""Time-domain probe simulation. The receiver receives only real returns."""
import os
for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'

from functools import lru_cache
import numpy as np
from scipy.special import jv
from certificate import N, DEG, P, GAMMA, NOISE, SLAB, weights, certify

TIMES = np.arange(DEG+1)*np.pi/32
LOSS = np.exp(-float(GAMMA)*TIMES)
W = np.array(list(map(float, weights())))
ORDER = 240


@lru_cache(maxsize=1)
def propagator():
    # Chebyshev expansion of the measured real return at all requested times.
    k = np.arange(ORDER+1)[None, :]
    t = TIMES[:, None]
    coeff = 2*np.cos(24*t+k*np.pi/2)*jv(k, 26*t)
    coeff[:, 0] *= .5
    return coeff * LOSS[:, None]


def receive(real_returns, sizes):
    # No H, eigenvalues, control settings or exact counts reach this function.
    # Row t=0 is supplied by the known unit norm of each preparation.
    return (sizes @ real_returns) @ (W/LOSS)


def medium(controls, disorder=False, seed=1009):
    # Three independent static detunings. No use of the intersection oracle.
    n = controls.shape[1]
    d = sum(16.0*(1-source) for source in controls)
    off = np.ones(n-1)
    if disorder:
        rng = np.random.default_rng(seed)
        d += rng.uniform(-.6, .6, n)
        off = rng.uniform(.25, .7, n-1)
    return d, off


def probe(d, off, p):
    """Propagate each spatial comb. No eigendecomposition of the long chain."""
    n = len(d)
    assert 1 <= p <= n
    assert np.max(np.abs(off)) <= 1
    assert d.min() >= -2 and d.max() <= 50
    diag = (d-24)/26
    edge = off/26
    out = np.empty((p, DEG+1))
    sizes = np.empty(p, dtype=int)
    moments = np.empty(ORDER+1)
    for r in range(p):
        sel = slice(r, n, p)
        sizes[r] = len(d[sel])
        # Use the unnormalized comb internally. Divide its quadratic form
        # by its support size to obtain the unit-input, unit-output signal.
        prev, cur, nxt = np.zeros(n), np.zeros(n), np.empty(n)
        cur[sel] = 1.
        moments[0] = 1.
        for k in range(1, ORDER+1):
            np.multiply(diag, cur, out=nxt)
            nxt[1:] += edge*cur[:-1]
            nxt[:-1] += edge*cur[1:]
            if k > 1:
                nxt *= 2
                nxt -= prev
            moments[k] = nxt[sel].sum()/sizes[r]
            prev, cur, nxt = cur, nxt, prev
        out[r] = propagator() @ moments
    return out, sizes


def check_small():
    worst = 0.
    # All 4^4 detuning patterns, with nonuniform couplings and shifts.
    for i, labels in enumerate(np.ndindex(4, 4, 4, 4)):
        controls = (np.arange(3)[:, None] >= np.array(labels)).astype(int)
        d, off = medium(controls, True, i)
        freq = np.linalg.eigvalsh(np.diag(d)+np.diag(off, 1)+np.diag(off, -1))
        assert np.count_nonzero(freq < 8) == labels.count(0)
    rng = np.random.default_rng(1013)
    for n in (19, 53, 101):
        data = rng.integers(0, 2, (3, n))
        d, off = medium(data, True, n)
        freq, vec = np.linalg.eigh(np.diag(d)+np.diag(off, 1)+np.diag(off, -1))
        for p in (1, 3, min(n, P)):
            signals, sizes = probe(d, off, p)
            for r in range(p):
                exact = ((vec[r::p].sum(axis=0)**2/sizes[r])
                         @ np.cos(np.outer(freq, TIMES)))*LOSS
                worst = max(worst, np.max(np.abs(signals[r]-exact)))
    assert worst < 2e-11
    print('all 256 four-site detunings passed, dense vs propagated returns < 2e-11')


def screen_example():
    s = SLAB
    # Compare one controlled change behind two different slabs on each side.
    left = [0, 2, 1, 0, 0] + [1]*s + [3]*s
    block = slice(len(left)-2*s, len(left)+2*s+1)
    exterior = np.arange(2*len(left)+1)
    exterior = np.delete(exterior, block)
    def spectrum(value):
        d = np.array(left+[value]+left[::-1])*16.
        e = np.ones(len(d)-1)
        vals, vecs = np.linalg.eigh(np.diag(d)+np.diag(e, 1)+np.diag(e, -1))
        return vals, vecs[exterior], vecs
    a, b = spectrum(0), spectrum(1)
    assert (a[0] < 8).sum() == (b[0] < 8).sum()+1
    outside = inside = 0.
    for t in np.linspace(0, 20, 401):
        def response(eig, ix):
            return (eig[ix]*np.exp((-float(GAMMA)-1j*eig[0])*t)) @ eig[ix].T
        outside = max(outside, np.linalg.norm(response(a, 1)-response(b, 1), ord=2))
        inside = max(inside, np.linalg.norm(response(a, 2)-response(b, 2), ord=2))
    # Numerical roundoff can dominate the exterior difference.
    assert outside < 1e-10 and inside > 1
    print('screen finite check: 401 times, exterior < 1e-10, full access > 1')


def cases():
    yield 'all qualified', np.ones((3, N), dtype=int), False
    yield 'all absent', np.zeros((3, N), dtype=int), False
    stripes = np.ones((3, N), dtype=int)
    stripes[0, 1::2] = 0
    yield 'alternating', stripes, False
    data = np.random.default_rng(1019).integers(0, 2, (3, N))
    i = N//2
    data[:, i] = 1
    yield 'mixed', data.copy(), True
    data[2, i] = 0
    yield 'one edit', data.copy(), True


def main():
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    bound = sum(certify())
    check_small()
    screen_example()
    print('case | oracle | distributed estimate | worst signed errors | uniform estimate')
    for name, controls, disorder in cases():
        d, off = medium(controls, disorder)
        clean, size = probe(d, off, P)
        assert np.all(clean[:, 0] == 1.)
        ideal = receive(clean, size)
        worst = np.sign(W)*float(NOISE)
        worst[0] = 0
        lo, hi = receive(clean-worst, size), receive(clean+worst, size)
        uniform = receive(*probe(d, off, 1))
        oracle = int(np.all(controls == 1, axis=0).sum())
        assert oracle-float(bound) <= lo <= ideal <= hi <= oracle+float(bound)
        assert round(lo) == round(hi) == oracle
        if name == 'alternating':
            assert abs(uniform-oracle) > 1
        print(f'{name} | {oracle} | {ideal:.5f} | [{lo:.5f}, {hi:.5f}] | {uniform:.5f}',
              flush=True)


if __name__ == '__main__':
    main()
