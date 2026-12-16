"""Exercise a basis of all zero-syndrome loops using ordinary absolute requests."""
from bench22 import *
def loops():
    return [[j&-j,j,0] for j in range(1,64) if j&(j-1)]
def observe():
    c=live()
    word=raw(c)
    require(word==load(OUT/'last.json')['word'],'previous endpoint')
    m=observed()
    def read_row():
        ys=[]
        for q in range(4,2048,2):
            x=read(c,72,q,q+1)
            ys.extend([x&2047,x>>11])
        require(raw(c)==word and ys==m[0],'different read')
        return ys
    with (OUT/'loops.jsonl').open('x') as out:
        write_row(out,kind='previous',word=word,y=read_row())
        initial=[]
        while word:
            d=(word&-word).bit_length()
            word,x=setword(c,word,d,1)
            initial.append([d,word,x])
        write_row(out,kind='zero',path=initial,word=word,y=read_row())
        for i,path in enumerate(loops()):
            seen=[]
            for t in path:
                word,x=setword(c,word,t,0)
                seen.append([t,word,x])
            write_row(out,kind='loop',path=seen,word=word,y=read_row())
            if i%16==15:print(i+1,flush=True)
    c.sock.close()
def verify_loops():
    values=rows(OUT/'loops.jsonl')
    require(len(values)==59,'length')
    ref=observed()[0]
    w=load(OUT/'last.json')['word']
    basis={};visited=set()
    for i,r in enumerate(values):
        require(r['y']==ref,'actual IDs')
        prev=w
        if i>=2:require([x[0] for x in r['path']]==loops()[i-2],'triple')
        for u,v,x in r.get('path',[]):
            check(w,u,int(i==1),v,x)
            w=v
        require(r['word']==w and decode(w)==0,'zero syndrome')
        if i==1:require(w==0,'zero word')
        if i>=1:visited.add(w)
        if i>=2:
            z=prev^w
            require(pop(z)==3,'triangle')
            while z:
                j=z.bit_length()-1
                if j not in basis:basis[j]=z;break
                z^=basis[j]
    require(len(basis)==57 and len(visited)==58,'rank')
    print(len(basis),'independent loops',len(values)*len(ref),'observed answers, label zero')
if __name__=='__main__':
    if '--live' in sys.argv:observe()
    verify_loops()
