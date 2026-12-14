"""Count logical transitions and the substrate edges they must cross."""
from math import comb
from itertools import combinations
from collections import Counter


def calendar(t, m, variants=1):
    """Time replacements only. t discrete endpoints, m ordered meetings."""
    assert m >= 1 and t > m and variants >= 1
    schedules = comb(t+m-1, 2*m)
    if m == 1:
        one = comb(comb(t, 2), 2)
    else:
        def choices():
            for width in range(t-m+1):
                contexts = comb(t+m-3-width, 2*m-3)
                yield contexts, comb(width+1, 2)
        assert sum(c*k for c,k in choices()) == schedules
        one = sum(c*comb(k,2) for c,k in choices())
    result = variants**m*schedules, variants**m*m*one
    assert result == closed(t,m,variants)
    return result


def brute(t,m):
    """Generate legal intervals directly, without counting shifted subsets."""
    intervals = list(combinations(range(t),2))
    def visit(prefix,low):
        if len(prefix)==m:
            yield prefix
        else:
            for a,b in intervals:
                if a>=low:
                    yield from visit(prefix+((a,b),),b)
    schedules=list(visit((),0))
    edges=0
    for i in range(m):
        counts=Counter(s[:i]+s[i+1:] for s in schedules)
        edges+=sum(comb(n,2) for n in counts.values())
    if len(schedules)<=300:
        assert edges == sum(sum(x!=y for x,y in zip(a,b))==1
                            for a,b in combinations(schedules,2))
    return len(schedules),edges


def physical(bits,atomic):
    """Fixed partition of full-width fields and a possible shorter tail."""
    fields,rem = divmod(bits,atomic)
    return ((1<<bits)*(fields*((1<<atomic)-1)+(1<<rem)-1))//2


def required(worlds,edges,atomic=1):
    bits = (worlds-1).bit_length()
    while physical(bits,atomic)<edges:
        bits += 1
    assert (bits==0 or (worlds>1<<(bits-1) or physical(bits-1,atomic)<edges))
    return bits


def main():
    cases=0
    for m in range(1,6):
        for t in range(m+1,14):
            assert brute(t,m)==calendar(t,m)
            cases+=1
    print('independently enumerated small sizes',cases)
    for bits in range(1,9):
        for b in (1,2,3,4,8):
            groups=[((1<<min(b,bits-i))-1)<<i for i in range(0,bits,b)]
            actual=sum(any((x^y)&~mask==0 for mask in groups)
                       for x,y in combinations(range(1<<bits),2))
            assert physical(bits,b)==actual
    print('all physical pairs checked in 40 small partitions')
    print('T=1440, m=3; V states, E undirected time edits only')
    for r in (1,4,5):
        v,e=calendar(1440,3,r)
        print(f'r={r} V={v} E={e} raw={(v-1).bit_length()} crash>={required(v,e)}')
    assert required(v,e)==74
    print('73 and 74 bit edge budgets',physical(73,1),physical(74,1))
    for atom in (1,2,4,8,16,32,64):
        print(f'r=5 maximum field={atom} lower bound={required(v,e,atom)}')
    print('T m=3 r=1 raw lower upper')
    for t in (16,64,256,1440,86400,86400000,86400000000):
        v,e=closed(t,3)
        slot=(comb(t,2)-1).bit_length()
        print(t,(v-1).bit_length(),required(v,e),4*slot+3)
    for t in range(4,257):
        assert closed(t,3)==calendar(t,3)
    assert closed(1440,3)==calendar(1440,3)


def closed(t,m,variants=1):
    """Two distinct intervals have three or four different endpoints.
    Each case admits three unordered pairings. Pascal combines the terms."""
    return variants**m*comb(t+m-1,2*m), variants**m*3*m*comb(t+m,2*m+2)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main()
