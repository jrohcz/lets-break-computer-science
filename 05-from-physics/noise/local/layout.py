"""A mutable radix-conversion tree. Its shape is fixed before initial data."""
from pathlib import Path
import json
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from observer import N,Observer,Medium,digits,unrank,gray,inverse


class Node:
    def __init__(self,plan):
        self.n,self.d,*children=plan
        assert self.n>0 and self.d>=0 and len(children) in (0,2)
        self.base=5**self.d
        self.children=[Node(v) for v in children]
        self.space=self.d+sum(c.space for c in self.children)
        self.path=self.d+max((c.path for c in self.children),default=0)
        if children:
            a,b=self.children
            assert a.n+b.n==self.n
            span=a.limit*b.limit
        else:
            span=8**self.n
        self.limit=(span+self.base-1)//self.base

    def encode(self,source):
        """Return the residual and digits in parent, left, right order."""
        assert len(source)==self.n
        if self.children:
            a,b=self.children
            al,x=a.encode(source[:a.n])
            bl,y=b.encode(source[a.n:])
            rank=al+a.limit*bl
            low=x+y
        else:
            rank=sum(v<<(3*i) for i,v in enumerate(source))
            low=[]
        high,z=divmod(rank,self.base)
        assert high<self.limit
        return high,digits(z,self.d)+low

    def decode(self,high,encoded):
        assert len(encoded)==self.space
        rank=self.base*high+unrank(encoded[:self.d])
        if not self.children:
            assert rank<8**self.n
            return [(rank>>(3*i))&7 for i in range(self.n)]
        a,b=self.children
        bl,al=divmod(rank,a.limit)
        assert bl<b.limit
        return a.decode(al,encoded[self.d:self.d+a.space])+b.decode(bl,encoded[self.d+a.space:])

    def edit(self,hw,pos,high,i,j,v):
        """Read only one path. Return new residual and qualification delta."""
        old=hw.read(pos,self.d)
        rank=self.base*high+unrank(old)
        if self.children:
            a,b=self.children
            bl,al=divmod(rank,a.limit)
            if i<a.n:
                al,delta=a.edit(hw,pos+self.d,al,i,j,v)
            else:
                bl,delta=b.edit(hw,pos+self.d+a.space,bl,i-a.n,j,v)
            rank=al+a.limit*bl
        else:
            was=(rank>>(3*i))&7
            now=(was&~(1<<j))|(v<<j)
            delta=int(now==7)-int(was==7)
            rank^=(was^now)<<(3*i)
        high,z=divmod(rank,self.base)
        assert high<self.limit
        hw.change(pos,old,digits(z,self.d))
        return high,delta


def load():
    plans=json.loads((HERE/'trees.json').read_text())
    out={}
    for key,p in plans.items():
        t=Node(p['tree'])
        assert t.n==int(key)==p['size'] and t.limit==1
        assert t.space==p['digits'] and t.path==p['path']
        out[t.n]=t
    assert (out[113].space,out[111].space)==(146,144)
    assert (out[113].path,out[111].path)==(30,10)
    return out


class Tree(Observer):
    __slots__=()
    PLANS=load()

    def __init__(self,initial):
        assert len(initial)==N and all(0<=x<8 for x in initial)
        self.mem=Medium()
        for start in range(0,N,self.GROUP):
            chunk=initial[start:start+self.GROUP]
            root=self.PLANS[len(chunk)]
            high,encoded=root.encode(chunk)
            assert high==0
            self.mem.init(encoded)
        assert len(self.mem.targets)==self.DATA
        self.mem.init(gray(initial.count(7)))

    def put(self,i,j,v):
        assert 0<=i<N and 0<=j<3 and v in (0,1)
        group,lane=divmod(i,self.GROUP)
        root=self.PLANS[min(self.GROUP,N-group*self.GROUP)]
        high,delta=root.edit(self,group*self.FULL,0,lane,j,v)
        assert high==0
        if delta:
            code=self.read(self.DATA,7)
            self.change(self.DATA,code,gray(inverse(code)+delta))

    def inspect(self):
        out=[]
        for start in range(0,N,self.GROUP):
            root=self.PLANS[min(self.GROUP,N-start)]
            pos=start//self.GROUP*self.FULL
            out.extend(root.decode(0,self.read(pos,root.space)))
        return out


class Pairs(Observer):
    """Leave a fifth symbol unused in data positions. Keep the same counter."""
    __slots__=()
    DATA=3*N//2

    def __init__(self,initial):
        assert len(initial)==N and all(0<=x<8 for x in initial)
        self.mem=Medium()
        for i in range(0,N,2):
            x=initial[i]|(initial[i+1]<<3)
            self.mem.init([x&3,(x>>2)&3,x>>4])
        assert len(self.mem.targets)==self.DATA
        self.mem.init(gray(initial.count(7)))

    def put(self,i,j,v):
        assert 0<=i<N and 0<=j<3 and v in (0,1)
        pos,offset=divmod(3*i,2)
        old=self.read(pos,2)
        data=old[0]+old[1]*4
        was=(data>>offset)&7
        now=(was&~(1<<j))|(v<<j)
        data^=(was^now)<<offset
        self.change(pos,old,[data&3,data>>2])
        if (was==7)!=(now==7):
            code=self.read(self.DATA,7)
            self.change(self.DATA,code,gray(inverse(code)+(1 if now==7 else -1)))

    def inspect(self):
        out=[]
        for i in range(0,self.DATA,3):
            a,b,c=self.read(i,3)
            value=a+(b<<2)+(c<<4)
            out.extend([value&7,value>>3])
        return out
