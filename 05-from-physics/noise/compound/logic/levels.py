"""Upper and lower bounds on the number of labels for one shared scalar readout."""
from pathlib import Path
from itertools import combinations,product
from collections import defaultdict
from bisect import bisect_right
from functools import lru_cache
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from small import words,SETS,PAIRS

CUTS={
    125:(11,31,43,54),
    128:(9,10,11,28,30,34,42,43,50,58),
    131:(9,10,11,27,28,30,34,42,43,50,58),
}
# The first code uses the direct product from the union support model.
# The other two retain the order of the certified length-three code.
BOOK={125:list(product([0,21,36,47,56],repeat=3)),
      128:[w for i,w in enumerate(words(3)) if i not in (8,9,10)],
      131:words(3)}
INVALID=255


@lru_cache(None)
def tables(n):
    code=BOOK[n]
    assert len(set(code))==len(code)==n
    levels=[bisect_right(CUTS[n],y) for y in range(65)]
    indices={}
    labels={}
    for i,word in enumerate(code):
        for chip in SETS:
            for y in product(*(chip[v] for v in word)):
                key=tuple(levels[t] for t in y)
                assert indices.setdefault(y,i)==i
                assert labels.setdefault(key,i)==i
    assert len(set(labels.values()))==n
    return levels,labels,indices


def demand(code):
    # If two coordinates can agree exactly, then the remaining two possible
    # raw values must receive different labels, or the messages collide.
    pairs=defaultdict(set)
    for i,j in combinations(range(len(code)),2):
        for s,t in PAIRS:
            differences=[h for h,(a,b) in enumerate(zip(code[i],code[j])) if not SETS[s][a]&SETS[t][b]]
            assert differences
            if len(differences)==1:
                h=differences[0]
                for x,y in product(SETS[s][code[i][h]],SETS[t][code[j][h]]):
                    pairs[tuple(sorted((x,y)))].add((i,j))
    return pairs


def erase(edges,remaining):
    # Can deleting <= remaining endpoints remove *all* these conflicts?
    if not edges:
        return True
    if not remaining:
        return False
    return any(erase([e for e in edges if j not in e],remaining-1) for j in min(edges))


def check():
    for n in CUTS:
        levels,labels,indices=tables(n)
        assert len(set(levels))==len(CUTS[n])+1
        accepted=sum(tuple(levels[v] for v in y) in labels for y in product(range(65),repeat=3))
        print(n,'labels',len(set(levels)),'observed-support products',len(indices),
              'used tuples',len(labels),'admitted after coarsening',accepted,'added',accepted-len(indices))
    # For 125, even 4**3 is too small. Five suffice by the table above.
    assert 4**3<125
    fixed=(2,9,10,30,34,42,44,50,58)
    trio=(12,27,28)
    graph=demand(BOOK[131])
    vulnerable=[]
    for a,b in combinations(sorted(fixed+trio),2):
        edges=graph[a,b]
        assert edges
        if erase(edges,3):
            vulnerable.append((a,b))
    assert set(vulnerable)==set(combinations(trio,2))
    jointly=set.union(*(graph[e] for e in vulnerable))
    assert not erase(jointly,3)
    print('12-label clique:',sorted(fixed+trio))
    print('after any three deletions all but these pairs must persist:',vulnerable)
    print('for the three remaining pairs together, three deletions never suffice')
    print('PASS: minimum labels 5, 11 (best 128-subset), 12, for these readers')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    check()
