"""Finite two-state channel derived from the bundled measured output sets."""
from itertools import product
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'rram'))
from samples import load,counts

ALPHABET=range(60)
SETS=[[frozenset(y for y,n in enumerate(row) if n) for row in counts(load(s))]
      for s in (1,2)]
assert all(SETS[0][x]&SETS[1][x] for x in ALPHABET)
PAIRS=list(product(range(2),repeat=2))
# Row x, column y. A set bit k means both messages can give a common
# observation with the first on PAIRS[k][0] and the second on PAIRS[k][1].
C=[[sum(1<<k for k,(i,j) in enumerate(PAIRS) if SETS[i][x]&SETS[j][y])
    for y in ALPHABET] for x in ALPHABET]


def conflict(x,y):
    assert len(x)==len(y)
    states=15
    for a,b in zip(x,y):
        states &= C[a][b]
    return states


def alphabet():
    # If y has fewer possible conflicts, replace every occurrence of x
    # by y, with no increase of any risk. A deterministic elimination order.
    left=list(ALPHABET)
    projection=list(ALPHABET)
    while True:
        for x,y in product(left,repeat=2):
            if x!=y and all(C[y][z]&~C[x][z]==0 for z in left):
                projection=[y if t==x else t for t in projection]
                left.remove(x)
                break
        else:
            break
    assert all(not C[projection[i]][projection[j]]&~C[i][j]
               for i,j in product(ALPHABET,repeat=2))
    assert set(left)==set(projection)
    return left,projection
