"""Integer checks for GENERAL.md. Supports a different binary predicate per leaf."""
from dataclasses import dataclass
from functools import lru_cache
from itertools import product
from math import prod
from random import Random


def digits(x, d):
    assert x >= 1 and d >= 2
    if d == 2:
        return (x - 1).bit_length()
    lo, hi = -1, x.bit_length()
    while hi - lo > 1:
        m = (lo + hi) // 2
        if d**m >= x:
            hi = m
        else:
            lo = m
    return hi


def convolve(left, right):
    # A carry cannot reach another coefficient. Independently checked below.
    total = sum(left) * sum(right)
    size = (total.bit_length() + 7) // 8
    def pack(row):
        return int.from_bytes(b''.join(v.to_bytes(size, 'little') for v in row), 'little')
    p = pack(left)
    raw = (p * (p if left is right else pack(right))).to_bytes(
        size * (len(left) + len(right) - 1), 'little')
    values = tuple(int.from_bytes(raw[i:i+size], 'little') for i in range(0, len(raw), size))
    assert sum(values) == total
    return values


def direct(p, q):
    out = [0] * (len(p) + len(q) - 1)
    for i, x in enumerate(p):
        for j, y in enumerate(q):
            out[i+j] += x * y
    return tuple(out)


@dataclass
class Node:
    m: int
    worlds: int
    budget: int
    path: int
    d: int
    labels: tuple
    left: object = None
    right: object = None


def build(leaves, radix, spare=1):
    """Each input pair gives the number of no and yes states. Return None
    for a no-spare design outside the corollary, regardless of attainability."""
    n, D = len(leaves), radix
    assert n >= 2 and D >= 2 and spare in (0, 1)
    assert all(len(t) == 2 and min(t) >= 1 for t in leaves)
    a = max(map(sum, leaves))
    A = prod(map(sum, leaves))
    C, h = digits(A, D), digits(n, D)
    H, k = digits(n, 2), 4*h + digits(a, D) + 5
    b = h if spare else digits(n+1, D)
    q = b + spare
    if not spare and A > (D**q - n - 1) * D**(C-q):
        return None

    @lru_cache(None)
    def visit(items):
        m = len(items)
        if m == 1:
            return Node(m, sum(items[0]), 0, 0, 0, items[0])
        l = visit(items[:m//2])
        r = visit(items[m//2:])
        worlds = l.worlds * r.worlds
        t = C - b if m == n else max(0, digits(worlds, D) - k)
        d = t - l.budget - r.budget
        assert 0 <= d <= (2*k-b if m == n else k)
        pairs = convolve(l.labels, r.labels)
        if m <= 32:
            assert pairs == direct(l.labels, r.labels)
        base = D**d
        counts = tuple((x+base-1)//base for x in pairs)
        assert all(counts) and len(counts) == m+1
        assert worlds <= sum(counts)*D**t
        if m == n:
            extra = sum(pairs)*D**(t-d) - A
            assert extra >= 0
            if spare:
                assert 4*a*n*extra <= D**t
            else:
                assert extra < D**t
            if n <= 256:
                # A completely separate unrounded world count by extending
                # every record in order, not by using the code tree.
                exact = (1,)
                for x, y in items:
                    exact = tuple(x*i + y*j for i, j in zip(exact+(0,), (0,)+exact))
                assert sum(exact) == A
                assert all(x * D**(t-d) >= y for x, y in zip(pairs, exact))
                if spare and D == 2 and n == D**h and A+extra >= n*D**t:
                    assert any(extra < v and 2*v <= D**t for v in exact)
        return Node(m, worlds, t, d+max(l.path, r.path), d, counts, l, r)

    root = visit(tuple(leaves))
    visit.cache_clear()
    assert root.worlds == A and root.budget + q == C + spare
    assert sum(root.labels) <= D**q and root.path + q <= (H+1)*k + spare
    return root, q, k


def check():
    rng = Random(12122026)
    count = exact = power = 0
    for n in list(range(2, 70)) + [100, 127, 128, 129, 199, 255, 256]:
        tests = [[pair]*n for pair in [(1, 1), (7, 1), (1, 7), (3, 5), (1, 256), (999, 1)]]
        tests.append([(1, 511) if i % 2 else (511, 1) for i in range(n)])
        tests.append([(rng.randrange(1, 31), rng.randrange(1, 31)) for _ in range(n)])
        for rows, radix in product(tests, (2, 3, 4, 5, 7, 10, 64)):
            root, q, k = build(rows, radix)
            count += 1
            if radix == 2 and (n & (n-1)) == 0:
                power += 1
            if build(rows, radix, 0):
                exact += 1
    print(f'{count} plans passed including {power} binary power-of-two cases')
    print(f'{exact} additional plans checked without a spare digit')
    for n, radix, spare in [(32767, 2, 1), (32768, 2, 1), (32769, 2, 1),
                             (32768, 5, 1), (32768, 5, 0)]:
        root, q, k = build([(7, 1)] * n, radix, spare)
        print(f'n={n} radix={radix} spare={spare} k={k} total={root.budget+q} '
              f'query={q} path={root.path+q} labels={sum(root.labels)}/{radix**q}')
    assert build([(7, 1)]*32768, 2, 0) is None


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    check()
