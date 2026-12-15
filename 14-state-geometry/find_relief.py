"""Rediscover a coupled motion on a 16 by 16 square. Optional python-sat.
There is no calendar program baked into the search, only graph constraints.
The symmetry quotient below breaks search symmetry; it is not a no-go test.
"""
from pathlib import Path
from pysat.solvers import Solver

def adjacent(x,y):
    return [(u,v) for u,v in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)) if 0<=u<16 and 0<=v<16]
def orbit(p):
    for _ in range(4):
        yield p
        i,j=p
        p=j,15-i
def find():
    points=[(x,y) for x in range(16) for y in range(16)]
    reps=sorted({min(orbit(p)) for p in points})
    key={}
    for i,p in enumerate(reps):
        for turn,point in enumerate(orbit(p)):
            for h in range(8):
                key[point,h]=i*8+(h-2*turn)%8+1
    with Solver(name='cadical195') as s:
        for p in reps:
            s.add_clause([key[p,k] for k in range(8)])
            for k in range(8):
                for j in range(k):s.add_clause([-key[p,k],-key[p,j]])
                for dest in (k,(k+1)%8):
                    s.add_clause([-key[p,k]]+[key[v,dest] for v in adjacent(*p)])
        s.add_clause([key[reps[0],0]])
        assert s.solve()
        m=set(s.get_model())
        return ''.join(''.join(str(next(h for h in range(8) if key[(x,y),h] in m))
                       for y in range(16))+'\n' for x in range(16))
if __name__=='__main__':
    text=find()
    print(text)
    print('Matches the stored witness:',text==Path('relief16.txt').read_text())
