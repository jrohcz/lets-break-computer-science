"""Resetting observations: each question is asked from the SAME frozen prefix."""
import random,sys
from common import *
from questions import adaptive,fixed
from bench import arm,connect

def identify(ask,tree):
    path=[]
    while isinstance(tree,dict):
        q=tree['q']
        y=ask(q)
        path.append([q,y])
        tree=tree['by'][str(y)]
    return tree,path

def run(dest):
    inputs()
    ensure(not dest.exists(),'new path')
    m=arm()
    t=adaptive(m)['tree']
    ids=fixed(m)['ids']
    lookup={tuple(m[s][q-4] for q in ids):s for s in range(64)}
    ensure(len(lookup)==64,'fixed')
    c=connect('one')
    c.read(14,expect=CRC)
    order=list(range(64))
    random.Random(920052).shuffle(order)
    def ask(q):
        # The paired API is asked the same question twice. One observation.
        x=c.read(41,q,q)
        ensure(x>>11==x&2047,'repeat')
        return x&2047
    with dest.open('x') as out:
        for s in order:
            c.read(52,0,0,0,bytes([s])*len(P),expect=len(P))
            c.read(40,6,expect=0)
            guess,path=identify(ask,t)
            observed=tuple(ask(q) for q in ids)
            second=lookup[observed]
            write_row(out,s=s,guess=guess,adaptive=path,fixed=observed,second=second)
            ensure(guess==second==s,'wrong class')
    c.reset()
    c.sock.close()
    print('64/64 fixed and adaptive from one-slot M92p')
if __name__=='__main__':run(OUT/sys.argv[1])
