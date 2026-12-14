"""One fixed switch and a parity digit. No numerical packages."""
from itertools import product
from random import Random
import sys
from check import SETS, HITS

PRIMARY=(0,18,33,44,52,59)
SPARE=(0,19,34,44,51,58)
CHIPS=(0,1)


def options(targets,chips):
    return [tuple(i for i,t in enumerate(targets) if any(y in SETS[s][t] for s in chips))
            for y in range(65)]


def inverse(targets,chips):
    labels=options(targets,chips)
    assert all(len(s)<=1 for s in labels)
    return [s[0] if s else -1 for s in labels]


START=options(PRIMARY,CHIPS)
FOLLOW=inverse(SPARE,[0])
END=[inverse(SPARE[p::2],CHIPS) for p in (0,1)]


def encode(digits,trit):
    if not digits or trit not in range(3) or any(t not in range(6) for t in digits):
        raise ValueError('expected one or more base-six digits and one base-three digit')
    parity=sum(digits)&1
    return bytes([PRIMARY[t] for t in digits]+[SPARE[t] for t in digits[1:]]
                 +[SPARE[2*trit+parity]])


def decode(n,observe):
    """Call observe(position) exactly n+1 times on a valid input."""
    values=[]
    erased=-1
    for i in range(n):
        if erased>=0:
            t=FOLLOW[observe(n+i-1)]
            if t<0: raise ValueError('invalid fallback')
            values.append(t)
        else:
            labels=START[observe(i)]
            if not labels: raise ValueError('invalid primary')
            if len(labels)==2: erased=i
            values.append(labels[0])
    last=observe(2*n-1)
    if erased>=0:
        t=FOLLOW[last]
        if t<0: raise ValueError('invalid parity')
        trit,parity=divmod(t,2)
        values[erased]+=(sum(values)^parity)&1
    else:
        trit=END[sum(values)&1][last]
        if trit<0: raise ValueError('invalid final digit')
    return tuple(values),trit


def local():
    assert all(s & HITS for s in SETS[0])
    amb={y:z for y,z in enumerate(START) if len(z)>1}
    assert amb=={10:(0,1),42:(2,3)}
    assert all(not SETS[1][x].intersection(amb) for x in PRIMARY)
    for i,x in enumerate(PRIMARY):
        for s in CHIPS:
            for y in SETS[s][x]:
                assert i in START[y]
    for i,x in enumerate(SPARE):
        for y in SETS[0][x]:
            assert FOLLOW[y]==i
        for s in CHIPS:
            for y in SETS[s][x]:
                assert END[i%2][y]==i//2
    print('All observed indices covered. Two ambiguous primary readouts:',amb)
    print('Both force device 1. Its six fallback sets are disjoint.')
    print('At either parity, the three final labels are disjoint across both devices.')


def verify(digits,trit):
    n=len(digits)
    word=encode(digits,trit)
    assert len(word)==2*n
    routes=0
    for chip in CHIPS:
        # Group observations that the decoder treats identically. Before the
        # first ambiguity, each produces the true digit or a single erasure.
        safe=[min(y for y in SETS[chip][word[i]] if len(START[y])==1) for i in range(n)]
        rest=[min(SETS[chip][x]) for x in word[n:]]
        choices=[(-1,-1)]+[(i,y) for i in range(n) for y in SETS[chip][word[i]]
                           if len(START[y])==2]
        for exceptional,answer in choices:
            used=[]
            def oracle(j):
                used.append(j)
                if j>=n: return rest[j-n]
                if j==exceptional: return answer
                return safe[j]
            assert decode(n,oracle)==(digits,trit)
            assert len(used)==len(set(used))==n+1
            if exceptional<0:
                assert used[:-1]==list(range(n))
            else:
                assert used[:-1]==list(range(exceptional+1))+list(range(n+exceptional,2*n-1))
            routes+=1
    return routes


def test():
    local()
    for n in range(1,7):
        routes=sum(verify(d,r) for d in product(range(6),repeat=n) for r in range(3))
        print('digits',n,'messages',3*6**n,'positions',2*n,'reads',n+1,'distinct routes by message and device',routes)
    gen=Random(6731)
    for n in (7,31,128,1000):
        verify(tuple(gen.randrange(6) for _ in range(n)),gen.randrange(3))
    print('PASS additional route checks through 1000 digits')


if __name__=='__main__':
    if not __debug__: sys.exit('Run without -O')
    test()
