"""A base-five observer under the union-of-observed-supports model.

A channel mock holds target window indices. The observer sees one allowed
read index per probe. It does not get the target, address residue or source ID.
"""
from pathlib import Path
from statistics import median
import subprocess as sp
import sys
import tempfile
from support import union,cells,N
from certificate import packing

HERE=Path(__file__).resolve().parent
ROWS=union()
LETTERS=packing(ROWS)
ALLOWED={v:tuple(y for y,n in enumerate(ROWS[v]) if n) for v in LETTERS}
DECODE={y:k for k,t in enumerate(LETTERS) for y in ALLOWED[t]}
assert len(DECODE)==sum(map(len,ALLOWED.values())) and len(LETTERS)==5


def digits(x,width):
    result=[]
    for _ in range(width):
        x,r=divmod(x,5)
        result.append(r)
    if x:
        raise ValueError('overflow')
    return result


def unrank(v):
    value=0
    for d in reversed(v):
        value=5*value+d
    return value


def gray(x):
    code=digits(x,7)
    parity=0
    for j in reversed(range(7)):
        d=code[j]
        code[j]=4-d if parity else d
        parity^=d&1
    return code


def inverse(code):
    value=0
    for d in reversed(code):
        value=value*5+(4-d if value&1 else d)
    return value


class Medium:
    """Test fixture only. Cycling through supports models no probabilities."""
    def __init__(self):
        self.targets=[]
        self.reads=self.writes=0

    def init(self,code):
        self.targets.extend(LETTERS[d] for d in code)

    def read(self,where,size):
        # The cycling index is external test stimulus. It does not depend on
        # any particular probability distribution or provide a decoding hint.
        outcome=[]
        for i in range(where,where+size):
            ys=ALLOWED[self.targets[i]]
            self.reads+=1
            outcome.append(ys[self.reads%len(ys)])
        return outcome

    def write(self,where,idx):
        assert self.targets[where]!=idx
        self.targets[where]=idx
        self.writes+=1


class Observer:
    """No mutable observer state outside the emulated medium."""
    __slots__=('mem',)
    GROUP=113
    FULL=cells(8**GROUP,5)
    DATA=cells(8**N,5)

    def __init__(self,initial):
        assert len(initial)==N and all(0<=x<8 for x in initial)
        self.mem=Medium()
        for start in range(0,N,self.GROUP):
            chunk=initial[start:start+self.GROUP]
            x=sum(v<<(3*i) for i,v in enumerate(chunk))
            self.mem.init(digits(x,cells(8**len(chunk),5)))
        assert len(self.mem.targets)==self.DATA
        self.mem.init(gray(initial.count(7)))

    def read(self,pos,width):
        return [DECODE[v] for v in self.mem.read(pos,width)]

    def change(self,pos,old,new):
        for i,(before,after) in enumerate(zip(old,new,strict=True)):
            if before!=after:
                self.mem.write(pos+i,LETTERS[after])

    def query(self):
        return inverse(self.read(self.DATA,7))

    def put(self,i,j,v):
        assert 0<=i<N and 0<=j<3 and v in (0,1)
        where,lane=divmod(i,self.GROUP)
        pos=where*self.FULL
        width=min(self.FULL,self.DATA-pos)
        prior=self.read(pos,width)
        x=unrank(prior)
        old=x>>(3*lane)&7
        new=(old&~(1<<j))|(v<<j)
        if old!=new:
            x^=(old^new)<<(lane*3)
            self.change(pos,prior,digits(x,width))
        if (old==7)!=(new==7):
            code=self.read(self.DATA,7)
            k=inverse(code)+(1 if new==7 else -1)
            self.change(self.DATA,code,gray(k))

    def inspect(self):
        # Used only as a check of the final memory.
        result=[]
        for pos in range(0,self.DATA,self.FULL):
            width=min(self.FULL,self.DATA-pos)
            x=unrank(self.read(pos,width))
            for _ in range(min(self.GROUP,N-len(result))):
                result.append(x&7)
                x>>=3
            assert x==0
        return result


def trace():
    header=(HERE.parent/'machine'/'experiment.cpp').read_text().split('int main(')[0]
    with tempfile.TemporaryDirectory() as work:
        source=Path(work)/'fixture.cpp'
        source.write_text(header+r'''
int main(){
    Trace t(1009,"frequent");
    std::printf("%016llx\n",(unsigned long long)t.signature);
    for(auto x:t.start)std::putchar('0'+x);
    std::putchar('\n');
    for(unsigned i=0;i<OPS;++i)
        std::printf("%u %u %u %u\n",unsigned(t.changes[i].i),
            t.changes[i].op/2,t.changes[i].op%2,unsigned(t.answers[i]));
    for(auto x:t.finish)std::putchar('0'+x);
    std::putchar('\n');
}
''')
        sp.run(['g++','-std=c++20','-O2',str(source),'-o','fixture'],cwd=work,check=True)
        rows=sp.check_output(['./fixture'],cwd=work,text=True).splitlines()
    assert rows[0]=='0c4647b8b9443ec2' and len(rows)==65539
    return list(map(int,rows[1])),[tuple(map(int,x.split())) for x in rows[2:-1]],list(map(int,rows[-1]))


def test():
    # The per-cell decode assertion covers every allowed output at every
    # position. There is no need to draw independent samples.
    assert all(DECODE[y]==i for i,t in enumerate(LETTERS) for y in ALLOWED[t])
    print('observed supports:',len(DECODE),'distinct positions in read alphabet;',
          sum(sum(ROWS[t]) for t in LETTERS),'recorded points')
    assert all(inverse(gray(k))==k for k in range(N+1))
    assert all(sum(x!=y for x,y in zip(gray(k),gray(k+1)))==1 for k in range(N))
    print('all 32769 counter values and all 32768 adjacent transitions pass')
    # Extremes and both sides of the short last group.
    for init in (0,7):
        raw=[init]*N
        fixture=Observer(raw)
        for i in [0,112,113,N-112,N-111,N-1]:
            for v in (1,0,1):
                for j in range(3):
                    fixture.put(i,j,v)
                    raw[i]=(raw[i]&~(1<<j))|v<<j
                    assert fixture.query()==raw.count(7)
        assert fixture.inspect()==raw
    print('boundary tests pass at both extremes of the count')
    initial,stream,final=trace()
    model=Observer(initial)
    assert len(model.mem.targets)==42345
    puts=[]
    reads=[]
    for i,j,v,answer in stream:
        r,w=model.mem.reads,model.mem.writes
        model.put(i,j,v)
        reads.append(model.mem.reads-r)
        puts.append(model.mem.writes-w)
        r=model.mem.reads
        assert model.query()==answer
        assert model.mem.reads-r==7
    assert max(reads)<=153 and max(puts)<=147
    assert model.inspect()==final
    print('frequent 1009 0c4647b8b9443ec2: 65536 answers and 32768 final triples pass')
    print('data cells=42338, counter cells=7, query probes=7')
    for label,seq in [('edit probes',reads),('changed target cells',puts)]:
        print(f'{label}: total={sum(seq)} mean={sum(seq)/len(seq):.6f} '
              f'median={median(seq)} max={max(seq)}')
    changed=[x for x in puts if x]
    print(f'effective assignments={len(changed)}, mean changes per effective assignment='
          f'{sum(changed)/len(changed):.6f}')
    # Construct the ambiguity if one extra index of drift is admitted.
    assert 10 in ALLOWED[0] and 12 in ALLOWED[21]
    assert 11 not in DECODE
    print('outside contract: 10+1 = 12-1 = 11 can come from targets 0 and 21')


if __name__=='__main__':
    if not __debug__:
        sys.exit('Run without -O')
    test()
