"""Optional witness search with NumPy and SciPy. Only check.py decides validity."""
from functools import lru_cache
import gzip
from itertools import product
import json
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import linprog, milp, Bounds, LinearConstraint
from scipy.sparse import csr_matrix
from check import SETS, COUNT, verify, fits

LIMITED=(0,1,16,17,19,21,22,28,31,34,37,44,46,52,59)
ALPHABET=range(60)

# Each column says which readouts can follow one of the 60 write targets.
A,B = (np.array([[int(y in SETS[d][x]) for x in range(60)]
                 for y in range(65)]) for d in (0,1))
P=A*B
A1,A2=A-P,B-P


def children(x):
    aa,bb,cc=np.array(x).reshape(3,60)
    values=np.stack([A@aa+A1@cc,B@bb+A2@cc,P@cc],axis=1)
    return set(map(tuple,values.astype(int).tolist()))


def constraints(facets):
    # One row per child budget and observed outcome.
    a,b,c=facets[:,:3].T
    mat=np.hstack([np.kron(a[:,None],A), np.kron(b[:,None],B),
                   np.kron(a[:,None],A1)+np.kron(b[:,None],A2)+np.kron(c[:,None],P)])
    return mat,np.repeat(facets[:,3],65)


def estimate():
    # The sampled support functions guide the search. No upper bound depends
    # on their accuracy. One-read initial budgets came from a separate search.
    cuts={0:np.array([[1.,1.,1.,1.]]),1:np.array([[1,1,1,6],[1,0,2,10]])}
    points=[0,.25,.5,.75,.875,1]
    for d in range(2,6):
        mat,rhs=constraints(cuts[d-1])
        ids=[i for i in range(180) if i%60 in ALPHABET]
        mat=csr_matrix(mat[:,ids])
        next_level=[]
        for a,b in product(points,repeat=2):
            r=linprog(-np.repeat([a,b,1],60)[ids],A_ub=mat,b_ub=rhs,method='highs-ds')
            if not r.success:
                raise RuntimeError(r.message)
            next_level.append([a,b,1,-r.fun])
        cuts[d]=np.array(next_level)
    return cuts


@lru_cache(None)
def matrix(d,mask):
    mat,rhs=constraints(CUTS[d-1])
    mat=mat/rhs[:,None]
    cols=[i for i in range(180) if mask[i//60] and i%60 in ALPHABET]
    # Discard a target if a cheaper target is available for that message kind.
    cols=[i for i in cols if not any(j!=i and (mat[:,i]>=mat[:,j]).all()
          and (i>j or np.any(mat[:,i]!=mat[:,j])) for j in cols if i//60==j//60)]
    mat=mat[:,cols]
    mat=np.unique(mat[np.any(mat>0,axis=1)],axis=0)
    return np.array(cols),mat,np.kron(np.eye(3),np.ones(60))[:,cols]


def solve(d,v):
    cols,mat,g=matrix(d,tuple(x!=0 for x in v))
    k=len(cols)
    total=np.array(v)

    def finish(u):
        x=np.zeros(180,dtype=int)
        x[cols]=np.rint(u).astype(int)
        assert (x.reshape(3,60).sum(axis=1)==v).all() and min(x)>=0
        return x

    if d>=3:
        # Minimize the maximum fraction of any estimated child budget.
        sol=linprog(np.r_[np.zeros(k),1],A_ub=csr_matrix(np.c_[mat,-np.ones(len(mat))]),
                    b_ub=np.zeros(len(mat)),A_eq=np.c_[g,np.zeros(3)],b_eq=total)
        if not sol.success: raise RuntimeError(sol.message)
        h=sol.fun
        u=np.floor(sol.x[:-1]+1e-6).astype(int)
        for j in [2,0,1]:
            for _ in range(int(total[j]-np.dot(g[j],u))):
                load=mat@u
                cost=np.max(mat+load[:,None],axis=0)
                choice=np.argmin(cost+10*(1-g[j]))
                u[choice]+=1
        bound=np.max(mat@u)
        if bound <= {6:.90,5:.90,4:.923,3:.935}[d]:
            return finish(u)
        limits=[min(.90,h+.02),.92,.94,.96,.98,1.0]
    else:
        h=0.
        limits=[1.]
    for lim in limits:
        if lim+1e-6<h: continue
        r=milp(np.zeros(k),integrality=np.ones(k),bounds=Bounds(np.zeros(k),total[cols//60]),
               constraints=[LinearConstraint(csr_matrix(mat),-np.inf,lim+1e-8),
                            LinearConstraint(g,total,total)],options={'mip_rel_gap':0})
        if r.success: return finish(r.x)
    if d>=3 and bound<=1: return finish(u)
    raise RuntimeError(f'No policy found at {d} for {v}. This is not a proof of infeasibility.')


def maximal(keys):
    def order(v):
        a,b,c=v
        return (a+b+c,a+c,b+c,c)
    out=[]
    for v in sorted(set(keys),key=order,reverse=True):
        if sum(v)>1 and not any(fits(v,w) for w in out):
            out.append(v)
    return out


def search():
    frontier=[(0,0,COUNT)]
    result={}
    for d in range(6,0,-1):
        nextkeys=set()
        templates=[]
        for v in maximal(frontier):
            x=solve(d,v)
            templates.append([list(v),[[i,int(z)] for i,z in enumerate(x) if z]])
            nextkeys.update(children(x))
        print(d,'templates',len(templates),flush=True)
        result[d]=templates
        frontier=nextkeys
    verify(result)
    return result


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[2]=='--limited':
        ALPHABET=LIMITED
    elif len(sys.argv)!=2:
        sys.exit('usage: python3 search.py fresh.json.gz [--limited]')
    if not __debug__:
        raise SystemExit('Run without -O')
    CUTS=estimate()
    raw=json.dumps(search(),separators=(',',':')).encode()
    with Path(sys.argv[1]).open('xb') as f:
        f.write(gzip.compress(raw,mtime=0))
