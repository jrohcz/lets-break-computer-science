"""Small integer-only certificate verifier. Run with Python's assertions on."""
import gzip
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent))
from channel import SETS

COUNT = 32769
HITS = {10,26,38,48,50,60}


def fits(need, available):
    a,b,c = need
    x,y,z = available
    # Assign genuinely common candidates first. Pure candidates take
    # their own slots if possible and spill into vacant common slots.
    return c + max(a-x,0) + max(b-y,0) <= z


def transitions(entry):
    demand, runs = entry
    assert len(demand) == 3 and all(type(n) is int and n >= 0 for n in demand)
    assert sum(demand)>1
    counts=[0,0,0]
    children=[[0,0,0] for _ in range(65)]
    for slot,n in runs:
        assert type(slot) is int and 0 <= slot < 180
        assert type(n) is int and 0 < n <= COUNT
        group,target=divmod(slot,60)
        counts[group]+=n
        for obs in range(65):
            first  = group!=1 and obs in SETS[0][target]
            second = group!=0 and obs in SETS[1][target]
            if first and second:
                children[obs][2]+=n
            elif first:
                children[obs][0]+=n
            elif second:
                children[obs][1]+=n
    assert counts==demand
    return children


def load(file=ROOT/'policy.json.gz'):
    with gzip.open(file,'rt') as f:
        data=json.load(f)
    assert set(data)==set(map(str,range(1,7)))
    return {int(i):data[i] for i in data}


def verify(policy):
    assert all(HITS & s for s in SETS[0])
    assert len(HITS)**5 < COUNT
    assert policy[6][0][0]==[0,0,COUNT]
    print('Five queries have at most',len(HITS)**5,'leaves on the restricted responses of chip 1')
    cases = 0
    for d in range(1,7):
        smaller = [entry[0] for entry in policy.get(d-1,[])]
        seen=set()
        for entry in policy[d]:
            for child in transitions(entry):
                cases+=1
                seen.add(tuple(child))
        for child in sorted(seen):
            assert sum(child)<=1 or any(fits(child,s) for s in smaller), (d,child)
        print(d,'reads remaining, templates',len(policy[d]),'distinct new triples',len(seen))
    print('PASS',cases,'observation branches,',COUNT,'messages, 6 reads sufficient and necessary')


if __name__=='__main__':
    if not __debug__: sys.exit('Run without -O')
    verify(load(*sys.argv[1:]))
