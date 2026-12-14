"""Exact controls for the restricted synthesis and for every position of the code."""
from functools import lru_cache
import random
from layout import Node,Tree,Pairs,N
from marker import Marker,exhaustive
from observer import LETTERS,gray
from search import cells,synthesize


@lru_cache(None)
def direct(n,d,p):
    """Minimum residual cardinality with d digits and path budget p.
    This version directly enumerates every nonnegative split. No logarithmic
    state variables, inherited slack or child capacity pruning are used.
    """
    options=[(8**n+5**d-1)//(5**d)] if d<=p else []
    for a in range(1,n):
        b=n-a
        for private in range(min(p,d)+1):
            space=5**private
            for left in range(d-private+1):
                right=d-private-left
                r=direct(a,left,p-private)
                s=direct(b,right,p-private)
                if r and s:
                    options.append((r*s+space-1)//space)
    return min(options,default=0)


def test_solver():
    for n in range(1,13):
        d=cells(8**n,5)
        p=next(k for k in range(d+1) if direct(n,d,k)==1)
        plan=synthesize(n)
        root=Node(plan['tree'])
        assert p==root.path==plan['path'] and d==root.space and root.limit==1
    print('pruned solver matches unpruned recurrence at group sizes 1..12')


def test_models():
    rng=random.Random(44)
    # Check every input bit in both group types and at the final short pair.
    for model in (Tree,Pairs,Marker):
        flips=0
        for initial in ([0]*N,[7]*N,[rng.randrange(8) for _ in range(N)]):
            state=model(initial)
            before=list(state.mem.targets)
            k=initial.count(7)
            for i in [*range(113),*range(N-112,N)]:
                for j in range(3):
                    x=initial[i]
                    y=x^(1<<j)
                    v=(y>>j)&1
                    state.put(i,j,v)
                    expected=k+(y==7)-(x==7)
                    assert state.query()==expected
                    # Second identical assignment is idempotent.
                    writes=state.mem.writes
                    state.put(i,j,v)
                    assert writes==state.mem.writes and state.query()==expected
                    assert state.mem.targets[-7:]==[LETTERS[d] for d in gray(expected)]
                    if model is Tree:
                        a=i//113*113
                        data=initial[a:a+113]
                        data[i-a]=y
                        high,check=Tree.PLANS[len(data)].encode(data)
                        assert high==0
                        p=a//113*146
                        assert state.mem.targets[p:p+len(check)]==[LETTERS[d] for d in check]
                    state.put(i,j,1-v)
                    assert state.mem.targets==before
                    flips+=1
        print(model.__name__,flips,'flip / repeat / reverse sequences correct')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    test_solver()
    test_models()
    exhaustive()
