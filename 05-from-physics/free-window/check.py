"""Calendar validation with a linear bytes.find() oracle outside the codec."""
from collections import Counter
import hashlib
from random import Random

from windows import Calendar, design, NONE
from widths import counts

N = 32768
KEEP = {1<<j: (30 if j == 6 else 29) for j in range(1,15)}


def answer(slots):
    return slots.find(b'\x01\x01')


def small():
    for n in (2,4,8,16):
        model = Calendar(n, n)
        codes, classes = set(), Counter()
        changes = 0
        for word in range(1<<n):
            v = bytearray((word>>i)&1 for i in range(n))
            buf = model.encode(v)
            assert len(buf) == (n+8)//8
            tag = int.from_bytes(buf, 'little')
            assert tag < 1<<(n+1)
            codes.add(tag)
            assert v == model.decode(buf)
            key = model.query(buf)
            classes[key] += 1
            assert key == answer(v)
            if n <= 8:
                for i in range(n):
                    for value in (0,1):
                        copy = buf[:]
                        flips = model.edit(copy, i, value)
                        assert flips == (tag ^ int.from_bytes(copy,'little')).bit_count()
                        revised = v[:]
                        revised[i] = value
                        assert model.query(copy) == answer(revised)
                        assert model.decode(copy) == revised and model.encode(revised) == copy
                        changes += 1
        assert len(codes) == 1<<n
        assert len(classes) == n
        print(f'n={n} distinct={len(codes)} no-pair={classes[NONE]} commands={changes}')


def capacities():
    # Fibonacci F_j at old after j steps
    old, new = 0, 1
    for _ in range(N+2):
        old, new = new, old+new
    assert old & 1
    print('no-pair F(n+2) bits', old.bit_length(), 'odd', bool(old&1))
    # Enumerate classes by the position of the first pair.
    # A hit at i contributes F_{i+1} * 2^(N-i-2).
    prefix = 0
    f, g = 1, 1
    total = old
    mask = (1 << (N+1-16))-1
    for i in range(N-1):
        ways = f << (N-i-2)
        total += ways
        prefix += (ways+mask) >> (N+1-16)
        f, g = g, g+f
    prefix += (old+mask) >> (N+1-16)
    assert total == 1<<N and prefix <= 65536
    print('prefix labels unrestricted',prefix,'of 65536')
    failed = design(N, 29)
    assert failed.count == 65537
    print('one short at uniform keep=29, labels', failed.count)


def verify_layout(model):
    p = model.root
    keep = (2,4,8,16,29,30)+(29,)*8+(15,)
    assert p.count == counts(keep, True) == 65536
    assert 3+sum(keep[:-1]) == model.limit == 324
    keys = blocks = 0
    print('size private prefix_labels summaries rectangles')
    while p:
        rectangles = sum(map(len, p.blocks.values()))
        keys += len(p.keys)
        blocks += rectangles
        print(p.size, p.width, p.count, len(p.keys), rectangles)
        if not p.root:
            a, h, budget = counts(keep)
            exp = {(f,NONE,l): a[f][l] for f in (0,1) for l in (0,1) if a[f][l]}
            exp.update({(f,j,0): x for f in (0,1) for j,x in enumerate(h[f]) if x})
            assert exp == {k: b-a for k,(a,b) in p.bounds.items()}
            assert budget == p.budget
        # Both endpoints of every rectangle exercise the inverse,
        # including offsets into a summary with several rectangles.
        for group in p.blocks.values():
            for a,b,c,d,offset in group:
                for pair in [(a,c), (b-1,d-1)]:
                    assert p.split(*p.join(*pair)) == pair
        p = p.prev
        keep = keep[:-1]
    print('fixed entries:', keys,'summaries',blocks,'rectangles')


def large():
    m = Calendar(N, KEEP)
    verify_layout(m)
    rng = Random(12122026)
    midpoint = N//2
    for label, base, steps in [
        ('empty',bytearray(N),[(midpoint,1),(midpoint-1,1),(N-1,1),(N-2,1),
                                (midpoint,0),(N-2,1),(N-2,0),(0,1),(1,1)]),
        ('full',bytearray([1])*N,[(0,0),(1,0),(2,0),(1,1),(0,1),(0,1)]),
        ('alternating',bytearray([0,1])*(N//2),
            [(j,1) for j in range(N-2,-1,-512)] + [(j,0) for j in range(510,N,512)]),
    ]:
        buf = m.encode(base)
        assert m.decode(buf) == base and m.query(buf) == answer(base)
        peak = 0
        for i,b in steps:
            peak = max(peak,m.edit(buf,i,b))
            base[i] = b
            assert m.query(buf) == answer(base)
        assert m.decode(buf) == base and buf == m.encode(base)
        print(label, 'commands',len(steps),'peak changes',peak,'final answer',answer(base))
    # Cover every possible start in reverse order. No other pair exists.
    base = bytearray(N)
    base[-1] = 1
    buf = m.encode(base)
    peak = 0
    for j in range(N-2, -1, -1):
        peak = max(peak, m.edit(buf, j, 1))
        assert m.query(buf) == j
        peak = max(peak, m.edit(buf, j+1, 0))
        assert m.query(buf) == NONE
    assert m.decode(buf) == bytearray([1])+bytearray(N-1)
    print('alternating absence with every start',2*(N-1),'commands, peak changes',peak)
    for divisor in (2,128):
        v = bytearray(rng.randrange(divisor)==0 for _ in range(N))
        buf = m.encode(v)
        assert len(buf) == 4097
        original = buf[:]
        changes = peak = effective = 0
        outputs = set()
        for t in range(65536):
            i, b = rng.randrange(N), int(rng.randrange(divisor)==0)
            changed = v[i] != b
            v[i] = b
            net = m.edit(buf,i,b)
            changes += net
            peak = max(net,peak)
            effective += changed
            assert bool(net) == changed
            result = m.query(buf)
            outputs.add(result)
            assert result == answer(v)
            if (t+1) % 4096 == 0:
                assert m.decode(buf) == v and m.encode(v) == buf
        assert original != buf
        print(f'random 1/{divisor} free, commands=65536 effective={effective} distinct_answers={len(outputs)} '
              f'net={changes} peak={peak} mean_per_effective={changes/effective:.3f}')
        print('  final sha256',hashlib.sha256(buf).hexdigest())


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    small()
    capacities()
    large()
