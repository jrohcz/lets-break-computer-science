"""Nine binary properties in four quinary positions with <=2 changed data digits."""
from collections import Counter
import sys
from layout import N,Observer,Medium,gray,inverse
from observer import trace


def pair(x,flag):
    """Return R(x,flag) if flag is a bit. Use C(x) if flag is None."""
    t=x>>2
    r=(x>>1)&1
    s=x&1
    v=2*r+s
    if not t:
        return (4 if flag is None else 2*r+flag,v)
    return (v,4 if flag is None else 2*(1-r)+flag)


def encode(x):
    u=x&7
    v=(x>>3)&7
    b,c,d=(x>>8)&1,(x>>7)&1,(x>>6)&1
    if not b:
        return pair(u,c)+pair(v,d)
    if not c:
        return pair(u,None)+pair(v,d)
    return pair(u,d)+pair(v,None)


def unpack(pair):
    a,b=pair
    if a==4 and b<4:
        return b,None
    if b==4 and a<4:
        return a+4,None
    if a<4 and b<4:
        if a//2==b//2:
            return b,a&1
        return a+4,b&1
    raise ValueError('invalid pair')


def decode(row):
    u,c=unpack(row[:2])
    v,d=unpack(row[2:])
    if c is None:
        if d is None:
            raise ValueError('two markers')
        high=4+d
    elif d is None:
        high=6+c
    else:
        high=2*c+d
    return u+8*v+64*high


class Marker(Observer):
    __slots__=()
    DATA=(N//3)*4+3  # last two triples need only three digits

    def __init__(self,initial):
        assert len(initial)==N and N%3==2 and all(0<=x<8 for x in initial)
        self.mem=Medium()
        for i in range(0,N-2,3):
            self.mem.init(encode(initial[i]+8*initial[i+1]+64*initial[i+2]))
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
        x=old[0]+old[1]*4+old[2]*16 if last else decode(old)
        was=(x>>(3*lane))&7
        now=(was&~(1<<j))|(v<<j)
        x^=(was^now)<<(3*lane)
        fresh=[x&3,(x>>2)&3,x>>4] if last else encode(x)
        self.change(pos,old,fresh)
        if (was==7)!=(now==7):
            code=self.read(self.DATA,7)
            self.change(self.DATA,code,gray(inverse(code)+(1 if now==7 else -1)))

    def inspect(self):
        out=[]
        for pos in range(0,self.DATA-3,4):
            x=decode(self.read(pos,4))
            out.extend((x&7,x>>3&7,x>>6))
        a,b,c=self.read(self.DATA-3,3)
        t=a+b*4+c*16
        out.extend((t&7,t>>3))
        return out


def exhaustive():
    dist=Counter()
    for x in range(512):
        src=encode(x)
        assert len(src)==4 and all(0<=v<=4 for v in src)
        assert decode(src)==x
        for bit in range(9):
            y=x^(1<<bit)
            d=sum(i!=j for i,j in zip(src,encode(y)))
            assert 1<=d<=2
            m=7<<(3*(bit//3))
            tracked=int((x&m==m)!=(y&m==m))
            dist[d,tracked]+=1
    assert sum(dist.values())==4608
    print('all 512 worlds, 4608 directed bit flips; (data, counter) -> frequency')
    print(sorted(dist.items()))
    print('all codewords unique; worst data changes=2; worst including Gray count=3')


if __name__=='__main__':
    if not __debug__:
        sys.exit('Run without -O')
    exhaustive()
    start,stream,final=trace()
    model=Marker(start)
    assert model.inspect()==start
    r=w=0
    hist=Counter()
    for i,j,v,answer in stream:
        r0,w0=model.mem.reads,model.mem.writes
        model.put(i,j,v)
        nr,nw=model.mem.reads-r0,model.mem.writes-w0
        assert nr<=11 and nw<=3
        r+=nr
        w+=nw
        hist[nw]+=1
        r0=model.mem.reads
        assert model.query()==answer
        assert model.mem.reads==r0+7
    assert model.inspect()==final and len(stream)-hist[0]==32845
    print(f'frequent 1009 PASS queries={len(stream)} cells={model.DATA}+7 '
          f'edit_probes={r} changes={w} per_effective={w/32845:.6f}')
    print('including counter, distribution of net changes',sorted(hist.items()))
