"""Specification of the 13-byte medium. Independent of the real-mode program."""
from itertools import permutations
from math import isqrt, comb
from random import Random

# Logical record is (first minute, exclusive end minute, schema, room).
DEFAULT = ((540,570,1,0), (795,840,1,0), (1000,1020,1,0))
STALE = (690,710,1,0)
MAGIC = 0xa8
# For each low three-bit value, the ignored slot is the XOR of
# the indices (1, 2, 3) of its set bits.
SPARE = (0,1,2,3,3,2,1,0)
MAX_INTERVALS = comb(1440,2)


def encode(row):
    a,b,v,room = row
    if not (0 <= a < b <= 1439 and 0 <= room < 4):
        raise ValueError('bad interval or room')
    if v == 1 and not room:
        f = a + 2048*b
    elif v == 2:
        f = (4+room)*(1<<20) + comb(b,2) + a
    else:
        raise ValueError('schema')
    return (f | ((f.bit_count() & 1)<<23)).to_bytes(3,'little')


def decode(raw):
    x = int.from_bytes(raw,'little')
    if len(raw) != 3 or x.bit_count() % 2:
        raise ValueError('record parity')
    x &= (1<<23)-1
    if x < 1<<22:
        a, b = x % 2048, x // 2048
        row = (a,b,1,0)
    else:
        r = x%(1<<20)
        b = (isqrt(1+8*r)+1)//2
        a = r-comb(b,2)
        row = (a,b,2,(x>>20)&3)
    if encode(row) != raw:
        raise ValueError('bad encoding')
    return row


def slot(i):
    return slice(1+3*i,4+3*i)


def recover(buf):
    if len(buf)!=13 or buf[0]&0xf8 != MAGIC:
        raise ValueError('header')
    ignored = SPARE[buf[0]&7]
    triples = sorted((decode(buf[slot(i)]),i) for i in range(4) if i!=ignored)
    events, physical = zip(*triples)
    if any(x[1]>y[0] for x,y in zip(events,events[1:])):
        raise ValueError('overlap')
    return events, physical, ignored


def provision(events=DEFAULT, header=3, order=(0,1,2), spare=STALE):
    buf=bytearray([MAGIC|header])+bytearray(12)
    z=SPARE[header]
    buf[slot(z)] = encode(spare)
    for i,rec in zip((i for i in range(4) if i!=z),order):
        buf[slot(i)] = encode(events[rec])
    assert recover(buf)[0]==tuple(events)
    return bytes(buf)


def writes(buf, i, replacement):
    events, loc, spare = recover(buf)
    if (i and replacement[0] < events[i-1][1]) or (i<2 and replacement[1] > events[i+1][0]):
        raise ValueError('illegal order')
    other = loc[i]
    payload = encode(replacement)
    # Choose the bit by trying each neighboring header. The assembly uses XOR.
    directions = [1<<j for j in range(3) if SPARE[(buf[0]&7)^(1<<j)] == other]
    assert len(directions)==1
    return tuple((1+3*spare+j,x) for j,x in enumerate(payload))+((0,buf[0]^directions[0]),)


def installed(buf, i, replacement):
    b = bytearray(buf)
    for p,x in writes(buf, i, replacement):
        b[p]=x
    return bytes(b)


def cut(buf, i, replacement):
    """Enumerate all bitwise tears of the one currently in-flight byte."""
    prev, _, _ = recover(buf)
    new = prev[:i]+(replacement,)+prev[i+1:]
    choices=0
    b=bytearray(buf)
    for j,(p,x) in enumerate(writes(buf,i,replacement)):
        old=b[p]
        diff=x^old
        if j==3:
            assert diff.bit_count()==1
        part=diff
        while True:
            b[p]=old^part
            result=recover(b)[0]
            assert result==(new if j==3 and part else prev)
            choices+=1
            if part==0:
                break
            part=(part-1)&diff
        b[p]=x
    assert recover(b)[0]==new
    return bytes(b),choices


def check():
    for idx,ignore in enumerate(SPARE):
        assert {SPARE[idx^(1<<j)] for j in range(3)} == set(range(4))-{ignore}
    print('all 8 selector states and 24 directed single-bit commits')
    assert MAX_INTERVALS==1036080 and MAX_INTERVALS.bit_length()==20
    # Legal schedules map to strictly increasing six-subsets by shifting
    # the second pair by one and the third by two.
    worlds=comb(1442,6)
    print(f'ordered six-endpoint schedules={worlds}, minimum bits={(worlds-1).bit_length()}')
    print(f'including four rooms per record, minimum bits={(worlds*64-1).bit_length()}')
    total=0
    for b in range(1,1440):
        for a in range(b):
            for schema,room in [(1,0),(2,0),(2,1),(2,2),(2,3)]:
                row=(a,b,schema,room)
                assert decode(encode(row))==row
                total+=1
    print('all interval, schema and room combinations round-trip',total)
    jobs=cases=0
    for tag in range(8):
        for order in permutations(range(3)):
            start=provision(header=tag,order=order)
            for i,(a,b,_,_) in enumerate(DEFAULT):
                for replacement in [(a,b,1,0),(a,b,2,3),(a-11,b+9,1,0),(a-11,b+9,2,0)]:
                    end,steps=cut(start,i,replacement)
                    jobs+=1
                    cases+=steps
                    # A second interruption after a committed role change
                    # exercises the old populated record as the new spare.
                    end,steps=cut(end,(i+1)%3,DEFAULT[(i+1)%3])
                    jobs+=1
                    cases+=steps
    rng=Random(1707)
    buf=provision()
    for _ in range(2048):
        prev, positions, spare=recover(buf)
        i=rng.randrange(3)
        a,b=sorted(rng.sample(range(prev[i-1][1] if i else 0,
                                    (prev[i+1][0] if i<2 else 1439)+1),2))
        row=(a,b,2,rng.randrange(4))
        good,steps=cut(buf,i,row)
        jobs+=1
        cases+=steps
        # Simulate another boot after losing a random subset of any
        # in-progress payload, then continue issuing real updates.
        if rng.randrange(3)==0:
            b=bytearray(buf)
            payload=encode(row)
            for j in range(3):
                addr=1+3*spare+j
                b[addr]^=(b[addr]^payload[j])&rng.randrange(256)
            assert recover(b)[0]==prev
            buf=bytes(b)
        else:
            buf=good
    print(f'{jobs} assignments, {cases} cut outcomes checked, including repeated interruptions')
    buf=provision()
    for i in range(1,10):
        for bit in range(8):
            b=bytearray(buf)
            b[i]^=1<<bit
            try:
                recover(b)
            except ValueError:
                continue
            raise AssertionError('undetected single selected payload bit')
    print('all 72 single selected payload flips rejected in the default image')
    # Negative control: let the selector arrive before the spare contents.
    requested=(720,765,2,3)
    b=bytearray(buf)
    b[0]=writes(buf,1,requested)[-1][1]
    stale=recover(b)[0][1]
    assert stale==STALE and stale not in (DEFAULT[1],requested)
    print('REORDERING breaks guarantee, silent recovered middle event',stale)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    check()
