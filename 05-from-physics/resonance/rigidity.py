"""Finite controls for the spectral width proof, independent of propagation."""
from itertools import product
import numpy as np


def projection(h):
    x, u = np.linalg.eigh(h)
    v = u[:, x > 0]
    return v @ v.T


def check(n, eps):
    """Independent, generally nonlinear functions of each bank's entire set."""
    m = 1 << n
    rng = np.random.default_rng(413)
    eye = np.eye(n)
    basis = np.linalg.qr(rng.normal(size=(n, n)))[0]
    scale = eps/8
    center = 1+scale
    h0 = -center*eye
    banks = []
    for _ in range(3):
        bank = []
        for mask in range(m):
            # A different perturbation for each set within a bank. Each
            # perturbation has norm at most scale/3 by the triangle inequality.
            p = basis[:, [i for i in range(n) if (mask >> i) & 1]]
            raw = rng.normal(size=(n, n))
            raw = raw+raw.T
            jitter = (raw / np.linalg.norm(raw, 2))*(scale/3) if mask else 0
            bank.append(2*center*(p @ p.T) + jitter)
        banks.append(bank)
    lo, hi, margin = np.inf, -np.inf, np.inf
    obs = np.zeros((m,)*3, dtype=np.int64)
    for a, b, c in product(range(m), repeat=3):
        h = h0+banks[0][a]+banks[1][b]+banks[2][c]
        eig = np.linalg.eigvalsh(h)
        score = np.count_nonzero(eig < 0)
        assert score == n-(a | b | c).bit_count()
        lo, hi = min(lo, eig[0]), max(hi, eig[-1])
        margin = min(margin, np.min(abs(eig)))
        # Retain only the spectral response, indexed by present sets.
        obs[m-1-a, m-1-b, m-1-c] = 2**int(score)
    assert margin >= 1-1e-12 and 6-1e-12 <= hi-lo <= 6+eps+1e-12

    # Apply the integer subset difference on each of the three axes.
    for axis in range(3):
        table = np.moveaxis(obs, axis, 0)
        for i in range(n):
            for mask in range(m):
                if mask >> i & 1:
                    table[mask] -= table[mask ^ (1 << i)]
    target = np.zeros_like(obs)
    ix = np.arange(m)
    target[ix, ix, ix] = 1
    assert np.array_equal(obs, target)

    ps = [[projection(h0+v) for v in bank] for bank in banks]
    for a, b in product(range(3), repeat=2):
        if a == b:
            continue
        for s in range(m):
            assert np.linalg.norm(ps[a][s] @ ps[b][m-1-s], 2) <= 1.5*eps+1e-12
            for i in range(n):
                y = np.linalg.norm(ps[a][s] @ ps[b][1 << i], 2)
                if s >> i & 1:
                    assert y >= 1-1.5*eps-1e-12
                else:
                    assert y <= 1.5*eps+1e-12
    x, y = banks[0][1], banks[1][1]
    commutator = np.linalg.norm(x@y-y@x, 2)
    if eps:
        assert commutator > 1e-6
    else:
        assert commutator < 1e-12
    print(f'width budget {6+eps:.2f} | {m**3} inputs | observed span {hi-lo:.6f}'
          f' | commutator norm {commutator:.6f} | diagonal OK')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    check(4, 0.)
    check(4, .08)
