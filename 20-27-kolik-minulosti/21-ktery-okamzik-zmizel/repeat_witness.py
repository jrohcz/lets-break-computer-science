"""Observe a separating path for each selected history on the independent x86.
The device receives a three-byte history, then question IDs. It never receives
the expected answers. Returned IDs are archived in the order of the proof.
"""
from witness import *
from silicon import connected,restore,ask_all
import socket
FOLDER=RESULT/'leaves'
BLOCK=512
def blocks(tree):
    it=walk(tree)
    while True:
        work=list(itertools.islice(it,BLOCK))
        if not work:break
        yield work
def paths(i):return FOLDER/('%04d.z'%i)
def verify_chunk(batch,p):
    # Raw non-timing file: 3 bytes history, 1 byte count, then returned
    # little-endian uint16 IDs. Columns are reconstructed from the proof.
    data=zlib.decompress(p.read_bytes())
    off=0
    for code,cols,ys in batch:
        a=int.from_bytes(data[off:off+3],'little')
        k=data[off+3]
        off+=4
        recovered=data[off:off+2*k]
        ensure(code==a and len(cols)==k and recovered==ys,('x86 witness',code))
        off+=2*k
    ensure(off==len(data),'batch end')
def observe():
    check()
    FOLDER.mkdir(exist_ok=True)
    c=connected()
    tree=zlib.decompress(TREE.read_bytes())
    rows_used=0;observations=0
    started=time.monotonic()
    qs=queries()
    for i,batch in enumerate(blocks(tree)):
        destination=paths(i)
        rows_used+=len(batch)
        observations+=sum(len(path) for _,path,_ in batch)
        if destination.exists():
            verify_chunk(batch,destination)
            continue
        retries=0;payload=bytearray();dt=time.monotonic()
        for code,cols,ys in batch:
            for attempt in range(4):
                try:
                    restore(c,code)
                    predicted=ask_all(c,[qs[j] for j in cols])
                    break
                except socket.timeout:
                    retries+=1
                    if attempt==3:raise
                    c.sock.close();c=connected()
            observed=array('H',predicted).tobytes()
            if observed!=ys:
                save(FOLDER/('differing-%d.json'%code),dict(code=code,cols=list(cols),y=predicted))
                raise RuntimeError(('x86 differs',i,code))
            payload.extend(code.to_bytes(3,'little'))
            payload.append(len(cols))
            payload.extend(observed)
        tmp=destination.with_suffix('.partial')
        tmp.write_bytes(zlib.compress(payload))
        verify_chunk(batch,tmp)
        tmp.replace(destination)
        with (RESULT/'x86-progress.jsonl').open('a') as f:
            write_row(f,block=i,n=len(batch),sec=round(time.monotonic()-dt,4),retries=retries)
        if i%8==0 or rows_used==TARGET:
            print(rows_used,observations,'observations',round(time.monotonic()-started,1),'s',flush=True)
    ensure(rows_used==TARGET,'target')
    c.reset()
    c.read(60,6,expect=0);c.read(60,7,expect=0);c.sock.close()
def verify_live():
    tree=zlib.decompress(TREE.read_bytes())
    measured=0;obs=0
    for i,b in enumerate(blocks(tree)):
        verify_chunk(b,paths(i))
        measured+=len(b);obs+=sum(len(cols) for _,cols,_ in b)
    ensure(measured==TARGET and load(RESULT/'separate.json')['observations']==obs,'all x86 witnesses')
    return dict(leaves=measured,probes=obs)
if __name__=='__main__':
    if '--live' in sys.argv:observe()
    print(verify_live())
