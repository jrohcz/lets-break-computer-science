"""A four-position code per three people and a seven-position query."""
import json
from itertools import product
from collections import Counter
import sys
from validate import HERE,pair,encode,verify
sys.path.insert(0,str(HERE.parent))
from layout import N,Observer,Medium,gray,inverse
from observer import trace


class Code:
    def __init__(self,table):
        self.table=table
        self.axis=[{} for _ in range(2)]
        self.payload={}
        self.control={tuple(v):i for i,v in enumerate(table['grid'])}
        for t,w,x in product(range(2),range(8),range(8)):
            point=pair(table,t,w,x)
            value=table['grid'][w][t]
            assert self.axis[t].setdefault(point,value)==value
            assert (t,w,point) not in self.payload
            self.payload[t,w,point]=x
        for members in product(range(8),repeat=3):
            assert self.unpack(self.pack(members))==members

    def pack(self,values):
        return encode(self.table,values)

    def unpack(self,digits):
        a,b=tuple(digits[:2]),tuple(digits[2:])
        w=self.control[self.axis[0][a],self.axis[1][b]]
        return (self.payload[0,w,a],self.payload[1,w,b],w)


class Grouped(Observer):
    __slots__=()
    DATA=N//3*4+3
    CODE=Code(json.loads((HERE/'code.json').read_text()))

    def __init__(self,initial):
        assert len(initial)==N and N%3==2 and all(0<=x<8 for x in initial)
        self.mem=Medium()
        for start in range(0,N-2,3):
            self.mem.init(self.CODE.pack(initial[start:start+3]))
        x=initial[-2]+8*initial[-1]
        self.mem.init([x&3,(x>>2)&3,x>>4])
        assert len(self.mem.targets)==self.DATA
        self.mem.init(gray(initial.count(7)))

    def put(self,i,j,v):
        assert 0<=i<N and 0<=j<3 and v in (0,1)
        group,lane=divmod(i,3)
        pos=4*group
        last=i>=N-2
        old=self.read(pos,3 if last else 4)
        if last:
            x=old[0]+old[1]*4+old[2]*16
            members=[x&7,x>>3]
        else:
            members=list(self.CODE.unpack(old))
        was=members[lane]
        now=(was&~(1<<j))|(v<<j)
        members[lane]=now
        if last:
            x=members[0]+8*members[1]
            fresh=(x&3,(x>>2)&3,x>>4)
        else:
            fresh=self.CODE.pack(members)
        self.change(pos,old,fresh)
        if (was==7)!=(now==7):
            code=self.read(self.DATA,7)
            self.change(self.DATA,code,gray(inverse(code)+(1 if now==7 else -1)))

    def inspect(self):
        out=[]
        for pos in range(0,self.DATA-3,4):
            out.extend(self.CODE.unpack(self.read(pos,4)))
        a,b,c=self.read(self.DATA-3,3)
        t=a+b*4+c*16
        return out+[t&7,t>>3]


def replay(kind,fixture):
    start,stream,final=fixture
    model=kind(start)
    assert model.inspect()==start
    reads=writes=0
    dist=Counter()
    for i,j,v,answer in stream:
        r,w=model.mem.reads,model.mem.writes
        model.put(i,j,v)
        nr,nw=model.mem.reads-r,model.mem.writes-w
        assert nr<=11 and nw<=2
        reads+=nr
        writes+=nw
        dist[nw]+=1
        r=model.mem.reads
        assert model.query()==answer
        assert model.mem.reads-r==7
    assert model.inspect()==final and len(stream)-dist[0]==32845
    print(f'{kind.__name__}: frequent 1009 PASS queries={len(stream)} cells={model.DATA}+7 '
          f'edit_probes={reads} changes={writes} per_effective={writes/32845:.6f}')
    print('including counter, distribution of net changes',sorted(dist.items()))


if __name__=='__main__':
    if not __debug__:
        sys.exit('Run without -O')
    verify(Grouped.CODE.table)
    replay(Grouped,trace())
