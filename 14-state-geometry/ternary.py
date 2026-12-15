"""No nine P3 axes, even when the directions have no prescribed meaning.
Six small restrictions of the product grid are refuted by replayable RUP
certificates. Proof of coverage and the final constant case: TROJICE.md.
This module needs no SAT package to verify the archived search.
"""
from itertools import product,combinations
from pathlib import Path
import argparse,hashlib,lzma,os,subprocess,tempfile
from geometry import export

def T(x,n=1):
    return ((x>>n)|(x<<(8-n)))&255

def diff(x):
    return x^T(x,2)

def rep(x):
    return min(y for n in range(8) for y in (T(x,n),255-T(x,n)))

def targets(x):
    return [x^(1<<i) for i in range(8)]+([] if T(x)==x else [T(x)])

REPS=tuple(sorted(set(map(rep,range(256)))))
SMALL=(0,1,5,21,85)
END=(0,1,21,85)
STAGES=('wide3','wide4','narrow3','narrow4','pair','last')
# The three-coordinate refutation need not treat these cases: each is
# covered, with the indicated additional direction, by the next stage.
EXTRA={(3,6,1):0,(3,7,0):1,(9,1,0):2,(9,6,3):0,
       (17,0,6):1,(17,2,0):1,(17,4,2):1,(17,6,4):0,
       (1,4,0):2}

def turns(wide):
    # First two time steps turn from the time axis to edit direction j.
    # Cover all cases where T^2 x is NOT an edit of C_j. Then C_j must
    # itself turn into a third direction k. Check the calendar premises.
    for x in REPS:
        size=diff(x).bit_count()
        if (size>=4 if wide else size==2):
            assert x not in targets(T(x)) and T(x) not in targets(T(x,2))
            for j in range(8):
                y=x^(1<<j)
                if T(x,2) in targets(y):continue
                assert len(targets(y))==9 and y not in targets(T(y))
                assert T(y)!=x
                for k in range(8):
                    if k==j:continue
                    z=x^(1<<k)
                    assert T(y) not in targets(z)
                    assert (set(targets(T(x))[:8])&set(targets(z)))<={T(z)}
                    yield x,j,k

def cases(stage):
    if stage in ('pair','last'):
        # The remaining possibilities for j are exactly the two set
        # positions of x xor T^2(x). No such restriction on period two.
        for x in ([5] if stage=='pair' else [21,1,85]):
            for j in range(8):
                if ((diff(x)>>j)&1) or (x==85 and j==0):
                    yield x,j,None
        return
    for case in turns(stage.startswith('wide')):
        if (case in EXTRA)==stage.endswith('4'):yield case

class Restriction:
    def __init__(self,stage):
        self.stage=stage
        self.symbols={}
        self.clauses=[]
        self.arm=stage in ('pair','last')
        self.size=9 if self.arm else int(stage[-1])
        self.cases=list(cases(stage))
        self.allowed=(REPS if stage=='wide3' else
           (*SMALL,3,9,17) if stage=='wide4' else END if stage=='last' else SMALL)
        self.corners=[x for x in range(256) if rep(x) in self.allowed]
        self.mids=[x for x in range(256) if x in (0,255) or set(targets(x))&set(self.corners)]
        # For the last two stages take seven 3D grids sharing coordinates
        # 0 and 1. Every absent neighbor is granted for free.
        self.points=[p for p in product(range(3),repeat=self.size)
                     if not self.arm or sum(a!=0 for a in p[2:])<=1]
        space=set(self.points)
        self.graph={p:[p[:j]+(v,)+p[j+1:] for j,b in enumerate(p) for v in (b-1,b+1)
                       if p[:j]+(v,)+p[j+1:] in space] for p in self.points}
        for p in self.points:
            assert len(self.graph[p])<=9+p.count(1)
            self.vertex(p)
        self.anchor_cases()

    def symbol(self,*key):
        if key not in self.symbols:self.symbols[key]=len(self.symbols)+1
        return self.symbols[key]

    def value(self,p,x):
        n=self.symbol
        return [n('on',p)]+[n('b',p,i)*(1 if x>>i&1 else -1) for i in range(8)]

    def domain(self,p):
        # Redundant unary supports enable short independently checkable
        # proofs. An active midpoint must reach at least one corner unless
        # it is constant. A corner has no free choice on its incident edges
        # for a nonconstant agenda.
        add=self.clauses.append
        n=self.symbol
        neighbors=self.graph[p]
        k=p.count(1)
        dom=self.corners if k==0 else self.mids
        add([-n('on',p)]+[n('X',p,x) for x in dom])
        for i in range(8):
            for value in (0,1):
                add([-n('on',p),n('b',p,i)*(-1 if value else 1)]
                    +[n('X',p,y) for y in dom if y>>i&1==value])
        for x in dom:
            l=n('X',p,x)
            for y in self.value(p,x):add([-l,y])
            add([l]+[-y for y in self.value(p,x)])
            add([-l,n('constant',p)*(1 if x in (0,255) else -1)])
            add([-l,n('period2',p)*(1 if not diff(x) else -1)])
            if k==1:
                if x not in (0,255) and len(set(targets(x))&set(self.corners))<=1:
                    for u in neighbors:
                        if u.count(1)==2:add([-l,n('edge',p,u)])
            else:
                for u in neighbors:
                    for i,y in enumerate(targets(x)):
                        add([-l,-n('act',p,u,i),n('X',u,y)])
                        if x not in (0,255):add([-l,-n('X',u,y),n('act',p,u,i)])

    def vertex(self,p):
        n=self.symbol
        add=self.clauses.append
        neighbors=self.graph[p]
        k=p.count(1)
        on,c=n('on',p),n('constant',p)
        b=lambda u,j:n('b',u,j)
        use=lambda u:n('edge',p,u)
        act=lambda u,j:n('act',p,u,j)
        for i in range(1,8):
            add([-c,-b(p,0),b(p,i)])
            add([-c,b(p,0),-b(p,i)])
        if self.arm:
            add([c]+[b(p,j) for j in range(8)])
            add([c]+[-b(p,j) for j in range(8)])
            for i in range(2,8):
                add([-n('period2',p),-b(p,i%2),b(p,i)])
                add([-n('period2',p),b(p,i%2),-b(p,i)])
            if k<=1:self.domain(p)
        elif not k and self.stage!='wide3':
            for x in range(256):
                if rep(x) not in self.allowed:add([-y for y in self.value(p,x)])
        # In the full graph an active vertex with k interior coordinates
        # can skip at most k neighbors (k+1 on a constant). This remains
        # necessary for any subset of incident edges.
        for us in combinations(neighbors,k+1):
            add([-on,c]+[use(u) for u in us])
        for us in combinations(neighbors,k+2):
            add([-on]+[use(u) for u in us])
        for u in neighbors:
            add([-use(u),on])
            add([-use(u),n('on',u)])
            add([-use(u)]+[act(u,i) for i in range(9)])
            for i in range(9):
                a=act(u,i)
                add([-a,use(u)])
                # If selected both ways, it must be the same edit, or
                # time in both directions. The reverse is never required.
                add([-a,-n('edge',u,p),n('act',u,p,i)])
                for j in range(8):
                    y=b(p,(j+1)%8) if i==8 else b(p,j)*(-1 if j==i else 1)
                    z=b(u,j)
                    add([-a,y,-z]);add([-a,-y,z])
            add([-act(u,8),-c])
            if not self.arm:
                for sign in (1,-1):add([-act(u,8)]+[sign*b(p,j) for j in range(8)])
                continue
            add([-act(u,8),n('period2',p),-n('edge',u,p)])
            if k==0:
                # The first four refutations established this condition
                # for ALL active corners, including those in smaller arms.
                for v in neighbors:
                    if v==u:continue
                    f=tuple(a+d-z for a,d,z in zip(u,v,p))
                    if f not in self.graph:continue
                    a=n('turn',p,u,v)
                    add([-a,n('act',u,f,8)])
                    add([a,n('period2',p),-act(u,8),-n('act',u,f,8)])
                    for x in self.corners:
                        if diff(x).bit_count()==2:
                            add([-n('X',p,x),-a]+[act(v,i) for i in range(8) if diff(x)>>i&1])
            if k==1 and u.count(1)==0:
                for x in self.mids:
                    for i,y in enumerate(targets(x)):
                        add([-n('X',p,x),-act(u,i)]+([n('X',u,y)] if y in self.corners else []))
        for i in range(9):
            if self.arm:
                add([-n('need',p,i)]+[act(u,i) for u in neighbors])
                for u in neighbors:add([-act(u,i),n('need',p,i)])
            for u,v in combinations(neighbors,2):add([-act(u,i),-act(v,i)])
            if self.arm and len(neighbors)==9+k:
                add([-on,n('need',p,i)]+([c] if i==8 else []))

    def point(self,*which):
        return tuple(int(i in which) for i in range(self.size))

    def pattern(self,x,j,k):
        p=self.point
        constraints=self.value(p(),x)
        def step(src,dst,i,y):
            constraints.append(self.symbol('act',src,dst,i))
            constraints.extend(self.value(dst,y))
        step(p(),p(0),8,T(x))
        if diff(x):step(p(0),p(0,1),8,T(x,2))
        if self.arm:order=[j]+[i for i in range(8) if i!=j]
        else:
            order=[j,k]
            if self.size==4:order.append(EXTRA[x,j,k])
            step(p(1),p(1,2),8,T(x^(1<<j)))
            if (x^(1<<k)) not in (0,255):
                step(p(2),p(0,2),8,T(x^(1<<k)))
        assert len(set(order))==len(order)==self.size-1
        for direction,i in enumerate(order,1):
            step(p(),p(direction),i,x^(1<<i))
        return constraints

    def anchor_cases(self):
        add=self.clauses.append
        keys=[]
        for c in self.cases:
            selector=self.symbol('choose',*c)
            keys.append(selector)
            for t in self.pattern(*c):add([-selector,t])
        assert keys
        add(keys)

    def cnf(self):
        count=len(self.symbols)
        return ('p cnf %d %d\n'%(count,len(self.clauses))+
                ''.join(' '.join(map(str,c))+' 0\n' for c in self.clauses)).encode()

def coverage():
    assert sorted(set(rep(x) for x in range(256) if diff(x).bit_count()<=2))==list(SMALL)
    assert sum(diff(x).bit_count()<=2 for x in range(256))==52
    assert {x for x in range(256) if not diff(x)}=={0,85,170,255}
    assert [len(list(cases(s))) for s in STAGES]==[832,8,125,1,2,3+2]
    # The only time step out of a singleton creates another singleton.
    # Its only admissible return to a constant is removal of this mark.
    mid={0,255}|{x for x in range(256) if set(targets(x))&{0,255}}
    assert len(mid)==18
    for x in mid-{0,255}:
        assert set(targets(x))&mid=={T(x),0 if x.bit_count()==1 else 255}
        assert x not in targets(T(x))

def generate(task):
    from pysat.solvers import Solver
    with Solver(name='glucose4',bootstrap_with=task.clauses,with_proof=True) as s:
        if s.solve():raise RuntimeError('No refutation for '+task.stage)
        return ''.join(t+'\n' for t in s.get_proof() if not t.startswith('d')).encode()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--search',action='store_true',help='rerun Glucose in addition to checking')
    args=parser.parse_args()
    coverage()
    with tempfile.TemporaryDirectory() as tmp:
        app=Path(tmp)/'rup'
        subprocess.run([os.environ.get('CXX','c++'),'-O3','-std=c++17','rup.cpp','-o',app],check=True)
        rows=[]
        for stage in STAGES:
            task=Restriction(stage)
            cnf=task.cnf()
            proof=lzma.decompress(Path('certs/'+stage+'.rup.xz').read_bytes())
            assert proof.endswith(b'\n0\n')
            if args.search:assert generate(task)==proof
            assert subprocess.run([app],input=cnf+b'0\n',capture_output=True).returncode==6
            count=int(subprocess.check_output([app],input=cnf+proof))
            assert count==proof.count(b'\n')
            rows.append(dict(stage=stage,positions=len(task.points),cases=len(task.cases),
                  variables=len(task.symbols),clauses=len(task.clauses),verified_rup=count,
                  formula_sha256=hashlib.sha256(cnf).hexdigest(),
                  proof_sha256=hashlib.sha256(proof).hexdigest()))
            print(stage,count,flush=True)
            del cnf,proof,task
        export(rows,'results/ternary.csv')

if __name__=='__main__':main()
