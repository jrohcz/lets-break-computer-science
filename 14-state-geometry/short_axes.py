"""Finite local charts with m-1 absolute marks and eight phases on m short lines.
The sites used may be any nonempty subset. No reversibility or symmetry of
the solution is assumed. The checker only needs the stored exclusions.
"""
from itertools import product,combinations
import sys
import hashlib,lzma,subprocess,tempfile,os,argparse
from pathlib import Path
from geometry import export
CASES=((8,2),(4,3),(3,4))
def formula(q,m):
    points=list(product(range(q),repeat=m))
    labels=range(8<<(m-1))
    steps={y:[(y&~7)+((y+1)&7)]+[y^(8<<i) for i in range(m-1)] for y in labels}
    edges={p:[p[:i]+(p[i]+d,)+p[i+1:] for i in range(m) for d in (-1,1) if 0<=p[i]+d<q] for p in points}
    # Smallest recurrent component suffices. Normalize the lattice parity
    # by a cyclic shift and complementing marks (both graph automorphisms).
    X={}
    for p in points:
        for y in labels:
            if (y+(y>>3).bit_count()-sum(p))%2==0:X[p,y]=len(X)+1
    live={p:i+len(X)+1 for i,p in enumerate(points)}
    clauses=[]
    add=clauses.append
    for p in points:
        colors=[y for y in labels if (p,y) in X]
        sites=[X[p,y] for y in colors]
        add([-live[p]]+sites)
        for u,v in combinations(sites,2):add([-u,-v])
        for y,z in zip(colors,sites):
            add([-z,live[p]])
            for t in steps[y]:add([-z]+[X[v,t] for v in edges[p]])
            # In a sink component every used site has at least one predecessor.
            previous=steps[y][1:]+[(y&~7)+((y-1)&7)]
            add([-z]+[X[v,t] for v in edges[p] for t in previous])
    # Translate each axis to touch zero, with no gaps in a connected component.
    for i in range(m):
        layers=[[live[p] for p in points if p[i]==k] for k in range(q)]
        add(layers[0])
        for j in range(1,q):
            for z in layers[j]:add([-z]+layers[j-1])
    # Use a phase shift and flag complements to anchor the first live site.
    prev=[]
    for p in points:
        if p[0]:continue
        add(prev+[-live[p],X[p,sum(p)%2]])
        prev.append(live[p])
    return len(X)+len(live),clauses
def encode(q,m):
    n,cs=formula(q,m)
    return ('p cnf %d %d\n'%(n,len(cs))+''.join(' '.join(map(str,c))+' 0\n' for c in cs)).encode()
def digest(data):
    return hashlib.sha256(data).hexdigest()

def generate(q,m):
    from pysat.solvers import Solver
    n,clauses=formula(q,m)
    with Solver(name='glucose4',bootstrap_with=clauses,with_proof=True) as s:
        if s.solve():
            raise ValueError(f'Unexpected satisfying assignment for {(q,m)}')
        # All clauses were RUP. Keeping learned clauses makes the check
        # independent of the order in which the solver removed them.
        return ''.join(line+'\n' for line in s.get_proof() if not line.startswith('d')).encode()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--search',action='store_true',help='also regenerate with python-sat')
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        app=Path(tmp)/'rup'
        subprocess.run([os.environ.get('CXX','c++'),'-O3','-std=c++17','rup.cpp','-o',app],check=True)
        rows=[]
        for q,m in CASES:
            cnf=encode(q,m)
            n,c=map(int,cnf.splitlines()[0].split()[2:])
            proof=lzma.decompress(Path(f'certs/P{q}_{m}.rup.xz').read_bytes())
            assert proof.endswith(b'\n0\n')
            if args.search:
                fresh=generate(q,m)
                assert fresh==proof, 'different search path, verify your version of Glucose'
            # The input alone does not immediately propagate a contradiction.
            assert subprocess.run([app],input=cnf+b'0\n',capture_output=True).returncode==6
            count=int(subprocess.check_output([app],input=cnf+proof))
            assert count==proof.count(b'\n')
            row=dict(levels=q,axes=m,shared_marks=m-1,variables=n,clauses=c,
                     verified_rup=count,formula_sha256=digest(cnf),proof_sha256=digest(proof))
            print(row,flush=True)
            rows.append(row)
        export(rows,'results/short_axes.csv')

if __name__=='__main__':main()
