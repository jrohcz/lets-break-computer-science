"""A short fixed-device code and checks independent of the discovery solver."""
from itertools import product,combinations
from functools import lru_cache
from pathlib import Path
from math import comb
from channel import alphabet,conflict,SETS,C,PAIRS

HERE=Path(__file__).resolve().parent
letters,_=alphabet()
CORE=letters[:-2]
FREE=letters[-2:]
assert FREE==[52,59]
assert all(not C[x][y] for x in FREE for y in letters if x!=y)
SHORT=[0,21,36]
assert set(SHORT)<=set(CORE)
assert all(not C[i][j] for i,j in combinations(SHORT,2))


def words(m):
    if m!=3:
        return list(product(SHORT+FREE,repeat=m))
    core=[tuple(map(int,s.split())) for s in (HERE/'core.txt').read_text().splitlines()]
    assert all(len(s)==3 and set(s)<=set(CORE) for s in core)
    return core+[v for v in product(SHORT+FREE,repeat=3) if set(v)&set(FREE)]


def reduced_graph(m):
    # Closed neighborhoods in the undirected word confusion graph.
    v=list(product(CORE,repeat=m))
    e=[sum(1<<j for j,y in enumerate(v) if conflict(x,y)) for x in v]
    live=(1<<len(v))-1
    order=sorted(range(len(v)),key=lambda i:e[i].bit_count())
    while True:
        prev=live
        for i in order:
            if not (live>>i)&1:
                continue
            adjacent=e[i]&live&~(1<<i)
            while adjacent:
                j=(adjacent&-adjacent).bit_length()-1
                adjacent&=adjacent-1
                if not e[j]&live&~e[i]:
                    # An independent set using i can replace it with j.
                    live^=1<<i
                    break
        if prev==live:
            break
    members=[i for i in range(len(v)) if (live>>i)&1]
    return [v[i] for i in members],[sum(1<<j for j,y in enumerate(members) if e[x]>>y&1) for x in members]


def maximum_small(m):
    assert 0<=m<=2
    v,e=reduced_graph(m)
    @lru_cache(None)
    def f(left):
        if not left:
            return 0
        j=(left&-left).bit_length()-1
        return max(f(left^(1<<j)),1+f(left&~e[j]))
    return f((1<<len(v))-1)


def inspect(code):
    # Enumerate both complete Cartesian output sets, including overlaps.
    decoder={}
    for i,x in enumerate(code):
        for row in SETS:
            for output in product(*(row[j] for j in x)):
                assert decoder.setdefault(output,i)==i
    assert len(set(decoder.values()))==len(code)
    return decoder


def witness(code):
    # Find why the very same code fails if the chip can vary by position.
    for a,b in combinations(code,2):
        if all(C[x][y] for x,y in zip(a,b)):
            def shared(x,y):
                return min((SETS[0][x]|SETS[1][x])&(SETS[0][y]|SETS[1][y]))
            output=tuple(map(shared,a,b))
            choices=[[(s,t) for s,t in PAIRS if v in SETS[s][x] and v in SETS[t][y]]
                     for x,y,v in zip(a,b,output)]
            assert not set.intersection(*map(set,choices))
            return a,b,output,choices
    raise AssertionError('no witness')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    print('Reduced write settings',letters)
    print('Safe replacement of all 60 settings',alphabet()[1])
    opt=[maximum_small(m) for m in range(3)]
    assert opt==[1,3,9]
    for m in range(1,4):
        code=words(m)
        if m<=2:
            assert sum(comb(m,k)*2**(m-k)*opt[k] for k in range(m+1))==len(code)==5**m
        for a,b in combinations(code,2):
            assert conflict(a,b)==conflict(b,a)==0
        decoder=inspect(code)
        print(f'{m} positions, {len(code)} messages, {len(decoder)} distinct model outputs, '
              f'{comb(len(code),2)} pairs, four ordered chip pairs per check')
    assert len(code)>=128
    a,b,y,pairs=witness(code)
    print('Variable-device counterexample:',a,b,'share',y)
    print('Possible chip pairs by position (0-based):',pairs)
    print('PASS')
