"""Finite, exact state encoding. Costs below count *mutable-state* bit probes.

A cell in 0..7 holds three independent properties. Only state 7 qualifies.
The decoder constants depend on n alone. Python object sizes and scratch
are deliberately NOT the bit-probe model. Use test_codec.py to check it.
"""
from bisect import bisect_right
from math import comb


def sizes(n):
    """Number of distinct histories with k qualifying cells, for each k."""
    assert n >= 1
    v = 7**n
    for k in range(n+1):
        yield v
        v = (v * (n-k)) // (7 * (k+1))


def code_slots(n, storage, probes):
    if not 0 <= probes <= storage:
        raise ValueError("invalid probe budget")
    return sum(1+((v-1) >> (storage-probes)) for v in sizes(n))


def rank(state):
    """Lexicographic mask rank times a power of seven, plus a base-7 rank."""
    n = len(state)
    k = state.count(7)
    masks = comb(n, k)
    left = k
    order = other = 0
    for remaining, v in zip(range(n, 0, -1), state):
        if not 0 <= v < 8:
            raise ValueError("state symbols must be in 0..7")
        zero = masks * (remaining-left) // remaining
        if v == 7:
            order += zero
            masks -= zero
            left -= 1
        else:
            masks = zero
            other = 7*other+v
    return k, order*7**(n-k)+other


def unrank(n, k, number):
    if not 0 <= k <= n or number < 0:
        raise ValueError("invalid count or rank")
    masks = comb(n, k)
    order, other = divmod(number, 7**(n-k))
    if order >= masks:
        raise ValueError("unused payload")
    state = bytearray(n)
    # First decode the binary mask from left to right.
    for i, remaining in enumerate(range(n, 0, -1)):
        zero = masks * (remaining-k) // remaining
        if order >= zero:
            order -= zero
            masks -= zero
            k -= 1
            state[i] = 7
        else:
            masks = zero
    # Fill the other symbols from right to left, using base 7.
    for i in reversed(range(n)):
        if state[i] != 7:
            other, state[i] = divmod(other, 7)
    return bytes(state)


class Code:
    def __init__(self, n):
        if n < 1:
            raise ValueError("need a nonempty population")
        self.n, self.bits = n, 3*n+1
        # The lower bound is not always attainable for non-powers of two.
        for q in range(n.bit_length(), 2+(n-1).bit_length()):
            self.q, self.tail = q, self.bits-q
            self.start = [0]
            for v in sizes(n):
                self.start.append(self.start[-1]+1+((v-1) >> self.tail))
            if self.start[-1] <= 1 << self.q:
                return
        raise ArithmeticError("too many prefixes")

    def encode(self, state):
        if len(state) != self.n:
            raise ValueError("wrong state length")
        k, v = rank(state)
        return self.start[k]+(v >> self.tail), v & ((1 << self.tail)-1)

    def answer(self, prefix):
        """Valid states only. The suffix is not passed to this function."""
        if not 0 <= prefix < self.start[-1]:
            raise ValueError("unassigned prefix")
        return bisect_right(self.start, prefix)-1

    def decode(self, prefix, suffix):
        if not 0 <= suffix < 1 << self.tail:
            raise ValueError("invalid suffix")
        k = self.answer(prefix)
        return unrank(self.n, k, ((prefix-self.start[k]) << self.tail)+suffix)

    def assign(self, record, user, source, value):
        if not (0 <= user < self.n and 0 <= source < 3 and value in (0, 1)):
            raise ValueError("invalid assignment")
        state = bytearray(self.decode(*record))
        state[user] = (state[user] & ~(1 << source)) | (value << source)
        return self.encode(state)
