"""Self-contained verification of the information model and construction."""
from itertools import product
from math import comb
from random import Random
from codec import Code, code_slots, sizes, rank, unrank


def distinguish(n):
    # Derive the number of observable classes by partition refinement.
    # States initially have no labels beyond their answers.
    width = 3*n
    values = range(1 << width)
    edits = [(i, v) for i in range(width) for v in (0, 1)]
    obs = [sum((x >> (3*j)) & 7 == 7 for j in range(n)) for x in values]
    classes = obs
    path = [len(set(classes))]
    while path[-1] < len(values):
        d = {}
        new = []
        for x in values:
            key = (classes[x], *(classes[(x & ~(1 << i)) | (v << i)] for i, v in edits))
            new.append(d.setdefault(key, len(d)))
        assert len(d) > path[-1]
        classes = new
        path.append(len(d))
    return path


def test_small(n):
    codec = Code(n)
    used = set()
    for symbols in product(range(8),repeat=n):
        s = bytes(symbols)
        r = codec.encode(s)
        assert r not in used
        used.add(r)
        assert codec.answer(r[0]) == s.count(7)
        assert codec.decode(*r) == s
        if n<=4:
            for j,b,v in product(range(n),range(3),range(2)):
                t = bytearray(s)
                t[j] ^= (((t[j] >> b) & 1) ^ v) << b
                moved = codec.assign(r,j,b,v)
                assert codec.decode(*moved) == t
                assert codec.answer(moved[0]) == t.count(7)
    assert len(used) == 1<<(3*n)
    # Also enumerate the whole code space including invalid suffixes.
    ok = 0
    for x in range(1<<codec.bits):
        pair = x>>codec.tail, x & ((1<<codec.tail)-1)
        try:
            t = codec.decode(*pair)
        except ValueError:
            assert pair not in used
        else:
            assert codec.encode(t)==pair
            ok += 1
    assert ok == len(used)
    for b in (3*n,3*n+1):
        first = next(q for q in range(b+1) if code_slots(n,b,q) <= 1<<q)
        assert first == (3*n if b==3*n else codec.q)


def test_large(n):
    c = Code(n)
    rng = Random(n+1019)
    for k in sorted({0,1,n//8,n//2,n-1,n}):
        for v in {0,comb(n,k)*7**(n-k)-1}:
            t = unrank(n,k,v)
            assert rank(t)==(k,v)
            code = c.encode(t)
            assert c.answer(code[0]) == k
        s = bytearray([7]*k + [rng.randrange(7) for _ in range(n-k)])
        rng.shuffle(s)
        code = c.encode(s)
        assert c.decode(*code)==s and c.answer(code[0])==k
    # Cross a count boundary in both directions, including idempotence.
    s = bytearray([7]*n)
    code = c.encode(s)
    for i,v in [(0,0),(0,0),(n-1,0),(0,1),(n-1,1)]:
        code = c.assign(code, i, 1, v)
        s[i] = 5 + v*2
        assert c.answer(code[0]) == s.count(7) and c.decode(*code)==s


if __name__=="__main__":
    if not __debug__: raise RuntimeError("run without -O")
    for n in range(1,6):
        test_small(n)
        print(n, "cells | observable partitions",distinguish(n),"| exhaustive OK")
    for n in [7,11,32,63,256,1024,32768]:
        test_large(n)
        print(n, "cells | extremes, mixed inputs and writes OK")
    print("n,storage_bits,minimum_prefix_bits,used_prefixes,unused_prefixes,extra_bits_if_literal_count")
    for n in [1,2,3,4,5,7,8,16,32,64,128,1024,32768]:
        c = Code(n)
        largest = max(sizes(n))
        print(n,c.bits,c.q,c.start[-1],(1<<c.q)-c.start[-1],
              c.q+(largest-1).bit_length()-3*n,sep=',')
