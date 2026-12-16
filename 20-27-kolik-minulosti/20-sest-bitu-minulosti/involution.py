"""A proof of the byte law. The C checker independently builds its own CNF."""
from collections import defaultdict
from common import PROOF,ensure,digest

def exclude(base,x,n=8):
    return [-(base+i) if (x>>i)&1 else base+i for i in range(n)]
def formula(control=False):
    yield [1]
    for base in [2,10]:
        for x in range(256):
            y=(242-x) if x<=242 else x
            if control and base==10 and x==242:y=1
            for i in range(8):
                out=base+8+i
                yield exclude(base,x)+[out if (y>>i)&1 else -out]
    for i in range(8):
        x,y,z=2+i,18+i,26+i
        yield [x,y,-z]
        yield [-x,-y,-z]
        yield [-x,y,z]
        yield [x,-y,z]
    yield list(range(26,34))
def proof():
    for n in reversed(range(9)):
        for x in range(1<<n):
            yield exclude(2,x,n)
def verify(cnf,rup):
    # Independent occurrence-list unit propagation, no watched literals.
    occ=defaultdict(list)
    units=[]
    def add(c):
        ensure(len(c)==len(set(map(abs,c))) and all(1<=abs(x)<=33 for x in c),'CNF')
        if len(c)==1:units.append(c[0])
        for x in c:occ[x].append(c)
    for c in cnf:add(c)
    for k,c in enumerate(rup):
        q=units+[-x for x in c]
        known=set()
        failed=False
        while q:
            v=q.pop()
            if v in known:continue
            if -v in known:failed=True;break
            known.add(v)
            for clause in occ[-v]:
                if any(x in known for x in clause):continue
                pending=[x for x in clause if -x not in known]
                if not pending:failed=True;break
                if len(pending)==1:q.append(pending[0])
            if failed:break
        if not failed:return k,False
        if not c:return k+1,True
        add(c)
    return 0,False
def encode(clauses):
    return ''.join(' '.join(map(str,c+[0]))+'\n' for c in clauses)
def files():
    for neg in [False,True]:
        cnf=list(formula(neg))
        ensure(len(cnf)==4130,'size')
        yield PROOF/('counterexample.cnf' if neg else 'involution.cnf'),'p cnf 33 4130\n'+encode(cnf)
    yield PROOF/'involution.rup',encode(proof())
def check(write=False):
    PROOF.mkdir(exist_ok=True)
    for p,s in files():
        if write and not p.exists():p.write_text(s)
        ensure(p.read_text()==s,'proof bytes')
    ensure(verify(formula(),proof())==(511,True),'proof failed')
    ensure(verify(formula(True),proof())==(0,False),'false theorem passed')
    print('33 vars, 4130 clauses, 511 RUP steps, control rejected at step 1')
if __name__=='__main__':check(True)
