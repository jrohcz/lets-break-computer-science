"""Synthesize a 3-person block. Only the small family in README is searched."""
from itertools import product,combinations
import json
import re
import subprocess as sp
import sys

# Address in the 3 by 3 grid for each possible third triple.
GRID=((0,2),(0,0),(2,0),(1,0),(1,2),(0,1),(2,1),(1,1))


def form(op,*args):
    return '('+op+' '+' '.join(args)+')'


def const(i):
    return f'#b{i:03b}'


def pair(t,w,i):
    return [f'p{t}{w}{i}{j}' for j in range(2)]


def agree(a,b,how='and'):
    return form(how,*(form('=',x,y) for x,y in zip(a,b)))


def bound(t,v,w,lim):
    """Can this pair of digits change in at most lim places for every payload?"""
    if lim==2:
        return 'true'
    if lim==0 and GRID[v][t]!=GRID[w][t]:
        return 'false'
    return form('and',*(agree(pair(t,v,i),pair(t,w,i),'and' if lim==0 else 'or')
                        for i in range(4)))


def problem():
    lines=['(set-logic QF_BV)']

    def require(expr):
        lines.append('(assert '+expr+')')

    for t in range(2):
        for w in range(8):
            for i in range(4):
                x,y=pair(t,w,i)
                for v in [x,y]:
                    lines.append(f'(declare-const {v} (_ BitVec 3))')
                    require(form('bvule',v,const(4)))
                # Leave the 3 by 4 region free for the four near-qualifying states.
                require(form('or',form('bvuge',x,const(3)),form('=',y,const(4))))
            for i,j in combinations(range(4),2):
                require(form('not',agree(pair(t,w,i),pair(t,w,j))))
        for v,w in combinations(range(8),2):
            if GRID[v][t]!=GRID[w][t]:
                for i,j in product(range(4),repeat=2):
                    require(form('not',agree(pair(t,v,i),pair(t,w,j))))
        # Break only a permutation symmetry among the four inactive payloads.
        for i,j in zip(range(3),range(1,4)):
            require(form('bvult',form('concat',*pair(t,7,i)),form('concat',*pair(t,7,j))))
    for v,w in combinations(range(8),2):
        if (v^w).bit_count()!=1:
            continue
        cost=1 if w==7 else 2
        require(form('or',*(form('and',bound(0,v,w,d),bound(1,v,w,cost-d))
                            for d in range(cost+1))))
    lines.append('(check-sat)')
    variables=[q for t,w,i in product(range(2),range(8),range(4)) for q in pair(t,w,i)]
    lines.append('(get-value ('+' '.join(variables)+'))')
    return '\n'.join(lines)+'\n'


def solve():
    ans=sp.run(['z3','-in','-T:180'],input=problem(),text=True,capture_output=True,check=True)
    if ans.stdout.splitlines()[0]!='sat':
        raise RuntimeError(ans.stdout[:120])
    digits={key:int(value,2) for key,value in re.findall(r'(p\d\d\d\d) #b(\d+)',ans.stdout)}
    assert len(digits)==128
    return dict(grid=GRID,extra=[[[[digits[k] for k in pair(t,w,i)]
                                   for i in range(4)] for t in range(2)] for w in range(8)])


if __name__=='__main__':
    if not __debug__:
        sys.exit('Run without -O')
    print(json.dumps(solve(),separators=(',',':')))
