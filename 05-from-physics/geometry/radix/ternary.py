"""Generate and run circuits over F_3 for the exact intersection observer.

Python implements the simulator. The emitted straight-line gates only add and
multiply single trits. Binary masks occur in the compiler and test oracle.
"""
from itertools import product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'noise'))
from support import packing, cover, union, cells

N = 32768
TRITS = range(3)


def pair(value):
    return value % 3, value // 3


def mask(x, y):
    raw = x + 3*y
    return raw if raw < 8 else 0  # totalize the unused input at compile time


def merge(a, b, c, d):
    return pair(mask(a, b) & mask(c, d))


def count(a, b):
    return pair(mask(a, b).bit_count())


def adder(a, b, carry):
    return pair(a+b+carry)


class Circuit:
    """Interpolate a truth table, folding constants and sharing subexpressions."""

    def __init__(self, arity, table):
        self.arity = arity
        self.gates = []
        seen = {}

        def emit(op, a, b):
            a, b = sorted((a, b))
            if a == 0:
                return b if op == '+' else 0
            if op == '*' and a == 1:
                return b
            if b <= 2:
                return (a+b if op == '+' else a*b) % 3
            key = op, a, b
            if key not in seen:
                seen[key] = 3+arity+len(self.gates)
                self.gates.append(key)
            return seen[key]

        def plus(a, b):
            return emit('+', a, b)

        def times(a, b):
            return emit('*', a, b)

        def build(values, x):
            if len(values) == 1:
                return values[0]
            m = len(values)//3
            a, b, c = values[:m], values[m:2*m], values[2*m:]
            # f(x) = a + x*((c-b) + x*(-a-b-c)) for x in {0,1,2}.
            linear = [(w-v) % 3 for v, w in zip(b, c)]
            quadratic = [(-u-v-w) % 3 for u, v, w in zip(a, b, c)]
            c0, c1, c2 = (build(v, x+1) for v in (a, linear, quadratic))
            return plus(c0, times(x, plus(c1, times(x, c2))))

        rows = [table(*z) for z in product(TRITS, repeat=arity)]
        self.out = tuple(build(v, 3) for v in zip(*rows))

    def run(self, args, restore):
        assert len(args) == self.arity
        v = [0, 1, 2, *args]
        for op, a, b in self.gates:
            value = (v[a]+v[b] if op == '+' else v[a]*v[b]) % 3
            v.append(restore(value))
        return tuple(v[i] for i in self.out)

    def report(self, name):
        depth = [0]*(3+self.arity)
        uses = [0]*(len(depth)+len(self.gates))
        for _, a, b in self.gates:
            depth.append(1+max(depth[a], depth[b]))
            uses[a] += 1
            uses[b] += 1
        print(name, 'gates', len(self.gates), 'depth', max(depth),
              'max operand uses per nonconstant node', max(uses[3:]))


def small_converse():
    # Allow every scalar map on three input flags, including unused outputs.
    # A gate exists iff each pair of labels determines its output label.
    valid = best = 0
    for labels in product(TRITS, repeat=8):
        gate = {}
        for a, b in product(range(8), repeat=2):
            key = labels[a], labels[b]
            if gate.setdefault(key, labels[a & b]) != labels[a & b]:
                break
        else:
            valid += 1
            protected = sum(labels[1 << i] != labels[0] for i in range(3))
            best = max(best, protected)
    assert best == 1
    print('scalar maps on three flags:', 3**8, 'closed:', valid, 'max protected:', best)


def supports():
    print('drift q isolated paired unrestricted (positions per mask)')
    for radius in range(10):
        rows = union(radius)
        targets, hits = packing(rows), cover(rows)
        allowed = [set(i for i, v in enumerate(row) if v) for row in rows]
        q = len(targets)
        assert len(hits) == q and all(s.intersection(hits) for s in allowed)
        assert len(set.union(*(allowed[t] for t in targets))) == sum(
            len(allowed[t]) for t in targets)
        one, two = q.bit_length()-1, (q*q).bit_length()-1
        # Pairs plus an optional singleton.
        def capacity(length):
            return length//2*two + length%2*one
        pos = 2*(N//two)
        while capacity(pos) < N:
            pos += 1
        assert capacity(pos-1) < N <= capacity(pos)
        low = cells(2**N, q)
        assert q**(low-1) < 2**N <= q**low
        print(radius, q, (N+one-1)//one, pos, low)
        if radius == 8:
            assert targets == [0, 34, 59]
            levels = [sorted(allowed[t]) for t in targets]
    assert levels == [list(range(19)), list(range(19, 50)), list(range(50, 65))]
    return levels


def read(index):
    return int(index >= 19) + int(index >= 50)


def main():
    small_converse()
    levels = supports()
    for trit, values in enumerate(levels):
        assert all(read(y) == trit for y in values)
    # Negative control: target 0 can return 19 under the next drift radius.
    assert union(9)[0][19] and read(19) != 0
    print('restoration: all 65 allowed indices at drift 8, counterexample at drift 9')

    def restore(trit):
        # Cycle through the full supports without a probabilistic model.
        nonlocal events
        y = levels[trit][events % len(levels[trit])]
        events += 1
        return read(y)

    events = 0
    join, pop, add = Circuit(4, merge), Circuit(2, count), Circuit(3, adder)
    for name, circuit, oracle in (('merge', join, merge), ('count', pop, count),
                                  ('add', add, adder)):
        circuit.report(name)
        for args in product(TRITS, repeat=circuit.arity):
            assert circuit.run(args, restore) == oracle(*args)
    for a, b, c in product(range(8), repeat=3):
        ab = join.run(pair(a)+pair(b), restore)
        bc = join.run(pair(b)+pair(c), restore)
        assert join.run(ab+pair(c), restore) == pair(a & b & c)
        assert join.run(pair(a)+bc, restore) == pair(a & b & c)
    print('tables: 81 + 9 + 27 rows, both associations on 512 valid triples')
    rng = Random(1701)
    for i in range(256):
        a = i % 8
        state = pair(a)
        for step in range(32):
            # Include chains that stay nonzero until the final step.
            b = 7 if step < i % 33 else rng.randrange(8)
            state = join.run(state+pair(b), restore)
            a &= b
            assert state == pair(a)
    print('256 chains of 32 intersections, every intermediate state checked')

    width = cells(N+1, 3)

    def evaluate(a, b, c):
        total = [0]*width
        for offset in range(0, N, 3):
            x, y, z = (pair((v >> offset) & 7) for v in (a, b, c))
            ab = join.run(x+y, restore)
            abc = join.run(ab+z, restore)
            digits = pop.run(abc, restore)
            carry = 0
            for j in range(width):
                v = digits[j] if j < 2 else 0
                total[j], carry = add.run((total[j], v, carry), restore)
            assert carry == 0
        # Convert only the final answer to compare with the binary oracle.
        answer = sum(v*3**i for i, v in enumerate(total))
        assert answer == (a & b & c).bit_count()
        return answer

    ones = 2**N-1
    print('full counts:', evaluate(ones, ones, ones), evaluate(ones, 0, ones),
          evaluate(*(rng.getrandbits(N) for _ in range(3))))
    print('simulated scalar gate restorations:', events)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    main()
