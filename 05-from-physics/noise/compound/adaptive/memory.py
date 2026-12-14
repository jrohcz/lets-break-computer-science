"""Static encoder and adaptive reader for a packed policy. Only the reader sees outputs."""
import gzip
import json
from bisect import bisect_right
from array import array
from itertools import accumulate
import sys
from check import SETS, COUNT, load, verify


def possible(slot,y):
    group,target=divmod(slot,60)
    a=group!=1 and y in SETS[0][target]
    b=group!=0 and y in SETS[1][target]
    return int(a)+2*int(b)


def lookup(available, need):
    """Provide one iterator per kind of message, consuming child slots once."""
    x,y,z=available
    a,b,c=need
    assert a+b+c <= x+y+z
    start=x+y
    free=iter(range(start+c,start+z))
    s=list(range(min(x,a)))+[next(free) for _ in range(max(a-x,0))]
    t=list(range(x,x+min(y,b)))+[next(free) for _ in range(max(b-y,0))]
    assert c<=z
    return iter(s),iter(t),iter(range(start,start+c))


class Branch:
    def __init__(self,node,mask,child,places):
        self.child=child
        self.places=array('I',places)
        assert len(set(places))==len(places)
        assert all(type(p) is int and 0<p<node.width for p in places)
        self.groups={}
        assert type(mask) is int and 0<mask<1<<(2*len(node.runs))
        for i in range(len(node.runs)):
            group=(mask>>(2*i))&3
            if group:
                self.groups[i]=group
        demand=[0,0,0]
        for j,group in self.groups.items():
            demand[group-1]+=node.runs[j][1]
        if child is None:
            assert sum(demand)==1 and not places
            self.up=array('i',[node.offset[next(iter(self.groups))]])
            return
        assert len(places)==child.width
        streams=lookup(child.counts,demand)
        self.up=array('i',[-1])*sum(child.counts)
        for j,group in self.groups.items():
            values=array('I')
            for k in range(node.offset[j],node.offset[j+1]):
                k2=next(streams[group-1])
                assert self.up[k2]==-1
                self.up[k2]=k
                assert child.kinds[k2] & group == group
                values.append(k2)
            node.edges[j].append((self,values))


class Node:
    def __init__(self,template,spec,children):
        self.counts,self.runs=template
        self.width=spec['width']
        assert type(self.width) is int and self.width>0
        self.offset=list(accumulate([n for slot,n in self.runs],initial=0))
        self.kinds=bytearray()
        for slot,n in self.runs:
            self.kinds.extend(bytes([1+slot//60])*n)
        self.edges=[[] for _ in self.runs]
        self.branches=[]
        self.routes=[]
        used=[set() for _ in self.runs]
        for mask,index,places in spec['arcs']:
            assert type(index) is int and -1<=index<len(children)
            b=Branch(self,mask,None if index<0 else children[index],places)
            self.branches.append(b)
            for i in b.groups:
                assert used[i].isdisjoint(b.places), 'one program asked to overlap two subtrees'
                used[i].update(b.places)
        # Rebuild the realized observation sets directly, without pack.py.
        for y in range(65):
            need={i:g for i,(slot,n) in enumerate(self.runs) if (g:=possible(slot,y))}
            match=None
            if need:
                for branch in self.branches:
                    if all(branch.groups.get(i,0)&g==g for i,g in need.items()):
                        match=branch
                        break
                assert match is not None, y
            self.routes.append(match)

    def paint(self,k,word,ancestors):
        # Position zero in this node is mapped through the nested address lists.
        pos=0
        for table in reversed(ancestors):
            pos=table[pos]
        assert word[pos]==255
        j=bisect_right(self.offset,k)-1
        word[pos]=self.runs[j][0]%60
        for arc,down in self.edges[j]:
            ancestors.append(arc.places)
            arc.child.paint(down[k-self.offset[j]],word,ancestors)
            ancestors.pop()

    def encode(self,k):
        if not 0<=k<sum(self.counts):
            raise ValueError('message out of range')
        word=bytearray([255])*self.width
        self.paint(k,word,[])
        # An untouched position has no possible query on this message.
        return bytes(word).replace(b'\xff',b'\0')

    def decode(self,observe):
        node=self
        path=[]
        while node is not None:
            pos=0
            for b in reversed(path):
                pos=b.places[pos]
            y=observe(pos)
            if not 0<=y<65 or node.routes[y] is None: raise ValueError('no branch')
            b=node.routes[y]
            path.append(b)
            node=b.child
        k=0
        for b in reversed(path):
            k=b.up[k]
            if k<0: raise ValueError('unassigned child slot')
        return k


def build(policy,layout):
    children=[]
    assert set(layout)==set(range(7)) and layout[0]==[]
    for d in range(1,7):
        assert len(policy[d])==len(layout[d])
        children=[Node(t,s,children) for t,s in zip(policy[d],layout[d])]
    assert children[0].counts==[0,0,COUNT]
    return children[0]


def layouts(path):
    with gzip.open(path,'rt') as f:
        return {int(i):v for i,v in json.load(f).items()}


def demo(root):
    print('static positions',root.width)
    for k in (0,1,99,16384,32767,32768):
        word=root.encode(k)
        assert len(word)==root.width and max(word)<60
        for chip in range(2):
            seen=[]
            def observe(p):
                y=sorted(SETS[chip][word[p]])[(p+3*len(seen)+k)%len(SETS[chip][word[p]])]
                seen.append((p,y))
                return y
            assert root.decode(observe)==k
            assert 0<len(seen)<=6 and len(set(p for p,y in seen))==len(seen)
            print(k,'chip',chip+1,seen)


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2: sys.exit('usage: python3 memory.py layout.json.gz')
    source=load()
    verify(source)
    model=build(source,layouts(sys.argv[1]))
    demo(model)
