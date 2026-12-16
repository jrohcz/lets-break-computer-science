"""Use additional observations only until the 18-bit lower bound has a witness."""
from residual import *
def selected(k=32):
    return sorted(ranking()[0][:k])
def load_block(i,cols):
    f=RESULT/'single'/('%06x.u16'%(i*4096))
    raw=f.read_bytes()
    ensure(len(raw)==4096*2*cols,'block size')
    return raw
def chunks(raw,width):
    ensure(len(raw)%width==0,'aligned raw rows')
    return [raw[i:i+width] for i in range(0,len(raw),width)]
def extend(k=32,workers=2,start=0,end=64):
    t0=time.monotonic()
    qs=selected(k)
    file=RESULT/('pairs%d.json'%k)
    meta=dict(queries=[list(x) for x in qs],rows_per_block=4096)
    if not file.exists():save(file,meta)
    ensure(load(file)==meta,'changed probes')
    directory=RESULT/('pairs%d'%k)
    directory.mkdir(exist_ok=True)
    family=set()
    n=len(baseline())
    for i in range(64):
        if i>=end:break
        prefix=RESULT/'single'/('%06x.u16'%(4096*i))
        if not prefix.exists():print('stopped at available block',i);break
        first=load_block(i,n)
        dest=directory/('%06x.z'%i)
        if dest.exists():raw=zlib.decompress(dest.read_bytes())
        else:
            if i<start:raise RuntimeError('missing earlier part')
            raw=run(range(i*4096,(i+1)*4096),qs,workers=workers,compact=True)
            with dest.open('xb') as f:f.write(zlib.compress(raw))
        ensure(len(raw)==4096*k*2,'shape')
        family.update(a+b for a,b in zip(chunks(first,n*2),chunks(raw,k*2)))
        print((i+1)*4096,len(family),'distinct',round(time.monotonic()-t0,1),'s',flush=True)
        if len(family)>1<<17:break
if __name__=='__main__':
    check()
    extend(workers=int(sys.argv[1]) if len(sys.argv)>1 else 2)
