"""Blockwise witness collection. Order and selection are serialized for independent replay."""
from study import *
from collections import Counter
import math
def unpack(data,n,ids):
    view=memoryview(data).cast('H')
    ensure(len(view)==n*len(ids),'shape')
    return {s:tuple(view[i*n:i*n+n]) for i,s in enumerate(ids)}
def baseline():
    m=unpack((RESULT/'pilot.u16').read_bytes(),len(ALL),pilots())
    return [(END,q) for q in ALL if len(set(y[q-4] for y in m.values()))>1]
def first(batch=4096):
    queries=baseline()
    name='single'
    meta=dict(queries=[list(x) for x in queries],count=MASK+1,rows_per_block=batch)
    path=RESULT/(name+'.json')
    if not path.exists():save(path,meta)
    ensure(load(path)==meta,'changed inputs')
    folder=RESULT/name;folder.mkdir(exist_ok=True)
    t0=time.monotonic()
    for i in range(0,MASK+1,batch):
        dest=folder/('%06x.u16'%i)
        if dest.exists():
            ensure(dest.stat().st_size==2*batch*len(queries),'partial block')
            continue
        data=run(range(i,i+batch),queries)
        unique=len(set(data[j:j+len(queries)*2] for j in range(0,len(data),len(queries)*2)))
        with dest.open('xb') as f:f.write(data)
        print('%6d histories   %4d distinct in block   %.1f s'%(i+batch,unique,time.monotonic()-t0),flush=True)
def pilots2():
    # Keep both extreme histories and all one-bit neighbours plus diverse backgrounds.
    return sorted([s for s in pilots() if bin(s).count('1') in (0,1,17,18)]+
                  random.Random(920022).sample([s for s in pilots() if 1<bin(s).count('1')<17],26))
def second():
    ts=time.monotonic()
    for lead in PROBES:
        path=RESULT/('after-%04d.u16'%lead)
        if path.exists():continue
        codes=pilots2()
        data=run(codes,[(lead,q) for q in ALL],workers=3)
        table=unpack(data,len(ALL),codes)
        with path.open('xb') as out:out.write(data)
        print(lead,len(set(table.values())),sum(len(set(a))>1 for a in zip(*table.values())),round(time.monotonic()-ts,1),flush=True)
if __name__=='__main__':
    check()
    if sys.argv[1]=='first':first()
    elif sys.argv[1]=='second':second()
    else:raise SystemExit('first|second')
