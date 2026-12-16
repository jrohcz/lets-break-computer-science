"""Independent construction for arbitrary powers of two. It uses no polynomial."""
from law import require, flip, pop, OUT23
import random,json

class Family:
    def __init__(self,r):
        require(r>=2,'nontrivial case')
        self.r=r
        self.n=n=1<<r
        self.high=1<<(n-1)
        self.low=self.high-1
        g=[i^(i>>1) for i in range(1,n)]
        require(len(set(g))==n-1 and min(g)==1 and max(g)==n-1 and g[0]==1,'Gray order')
        self.f=[0]*n
        self.inv=[0]*n
        for s,t in zip(g,g[1:]+g[:1]):
            self.f[s]=t;self.inv[t]=s
        self.triangles=[]
        for i in reversed(range(1,n-1)):
            t=g[i];s=g[i-1]
            require(pop(s^t)==1,'one-bit neighbors')
            if pop(t)>1:self.triangles.append((s,t,flip(s)^flip(t)^flip(s^t)))
        self.commands=[0,0]+[v for s,t,_ in self.triangles for v in (s,t,0,0)]
        require(len(self.commands)==2+4*(n-1-r),'length')
        require(all(self.f[self.f[x]]!=x and self.inv[self.f[x]]==x for x in g),'cycle')
        # Byte-wise lookup for direct parity recovery in the exhaustive test.
        self.parts=[[self.parityslow(v<<(8*k)) for v in range(256)]
                    for k in range((n+7)//8)]
    def parityslow(self,w):
        w&=self.low;a=0
        while w:
            x=w&-w;a^=x.bit_length();w^=x
        return a
    def parity(self,w):
        a=0
        for k,table in enumerate(self.parts):a^=table[(w>>(8*k))&255]
        return a
    def step(self,w,t):
        a=self.parity(w)
        if w&self.high:
            if a==0 and not t:return w^self.high
            return w^flip(a^self.inv[t])
        if a and self.f[a]==t and not w&flip(t):return w^self.high
        return w^flip(a^t)
    def run(self,w,seq):
        for t in seq:
            u=self.step(w,t)
            a=self.parity(u)
            require((self.f[a] if u&self.high else a)==t and pop(w^u)<=1,'visible step')
            w=u
        return w
    def prepare(self,w):
        a=self.parity(w)
        rest=(w&self.low)^flip(a)
        seq=[1,self.f[1],0] if w&self.high else []
        idx=self.f if w&self.high else range(self.n)
        for s,t,v in self.triangles:
            if rest&flip(t):
                seq.extend((idx[t],idx[s],0))
                rest^=v
        require(not rest,'spanning')
        if a:seq.append(idx[a])
        return seq
    def check(self):
        seen=set()
        for s,t,v in self.triangles:
            require(pop(v)==3 and self.parity(v)==0 and not seen&{s,s^t,t},'triangular')
            require(self.run(0,[s,t,0,0])==self.run(v,[s,t,0,0])==0,'paths')
            seen.add(t)
        require(len(seen)==self.n-1-self.r,'pivots')
        if self.r<=4:
            starts=range(1<<self.n)
        else:
            rng=random.Random(920023+self.r)
            starts=[0,self.high,self.low,self.high|self.low]+[rng.getrandbits(self.n) for _ in range(12)]
        for w in starts:
            require(self.run(0,self.prepare(w))==w,'reachability')
            require(self.run(w,self.commands)==0,'convergence')
        return dict(r=self.r,labels=self.n,positions=self.n,choices=len(self.commands),
                    tested=len(starts),all_words=self.r<=4)
def family():
    out=[]
    for r in range(2,11):
        row=Family(r).check()
        print(row,flush=True)
        out.append(row)
    return out
if __name__=='__main__':
    data=family()
    p=OUT23/'family.json'
    if not p.exists():p.write_text(json.dumps(data,indent=2)+'\n')
    require(data==json.loads(p.read_text()),'replay')
