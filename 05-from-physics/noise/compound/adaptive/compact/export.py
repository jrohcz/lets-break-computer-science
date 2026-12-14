"""Generate a small text interface for the C++ layout pass."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent))
from memory import Node,SETS,COUNT,load,layouts


def emit(policy,layout):
    print(COUNT,sum(map(len,policy.values())))
    for chip in range(2):
        for x in range(60):
            print(''.join('1' if y in SETS[chip][x] else '0' for y in range(65)))
    nodes=[]
    number=0
    for d in range(1,7):
        assert len(policy[d])==len(layout[d])
        nodes=[Node(t,s,nodes) for t,s in zip(policy[d],layout[d])]
        for node in nodes:
            node.index=number
            number+=1
            print(d,len(node.runs),len(node.branches))
            for slot,n in node.runs:
                print(slot,n)
            mapping={b:j for j,b in enumerate(node.branches)}
            print(*(mapping.get(b,-1) for b in node.routes))
            for b in node.branches:
                print(b.child.index if b.child else -1,len(b.up),*b.up)
    assert len(nodes)==1 and nodes[0].counts==[0,0,COUNT]


if __name__=='__main__':
    if not __debug__: sys.exit('Use assertions')
    if len(sys.argv)==3:
        emit(load(sys.argv[1]),layouts(sys.argv[2]))
    else:
        emit(load(ROOT/'policy.json.gz'),layouts(ROOT/'layout.json.gz'))
