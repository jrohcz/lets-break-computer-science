"""Observe the three post-map networks separately on the M92p. The only
application input is a bit at each of eighteen events (32 paths together).
Each diagnostic reply captures Q, ready and answer at every stage."""
from wire25 import *
sys.path.insert(0,str(E24))
from silicon24 import connect,REQ_FMT,REQ_MAGIC,REP_FMT,REP_MAGIC
import socket

def pulse(c,name,j,start):
    seq=c.seq;c.seq+=1
    data=struct.pack(REQ_FMT,REQ_MAGIC,seq,87,j,0,0)+planes(start)
    for attempt in range(4):
        try:
            c.sock.sendto(data,(c.host,c.port))
            while True:
                ret,source=c.sock.recvfrom(2048)
                if source!=(c.host,c.port) or len(ret)<48:continue
                head=struct.unpack_from(REP_FMT,ret)
                if head[:3]!=(REP_MAGIC,seq,87):continue
                ensure(head[3]==len(ret)-48==size(name),('packet',name,start,len(ret),head))
                return ret[48:],attempt
        except socket.timeout:
            if attempt==3:raise

def capture():
    c=connect(70)
    status=[c.read(88,i) for i in range(5)]
    before=[c.read(80,j) for j in (2,3)]
    ensure(before==[0,0] and status==[0x2500090b,10400,2521,1869,2453],'fresh joint image required')
    print('gates only',status,before,flush=True)
    records=[]
    for j,name in enumerate(NAMES):
        want=all_wires(name);length=size(name)
        t=time.monotonic();raw=bytearray();tries=0
        for start in range(0,1<<18,32):
            result,n=pulse(c,name,j,start)
            tries+=n
            p=start//32*length
            ensure(want[p:p+length]==result,(name,start))
            raw.extend(result)
        dt=time.monotonic()-t
        ensure(raw==want,'all replies')
        path=OUT/('x86-'+name+'.z')
        if not path.exists():
            with path.open('xb') as f:f.write(zlib.compress(bytes(raw),7))
        ensure(zlib.decompress(path.read_bytes())==want,'saved')
        records.append(dict(design=name,seconds=round(dt,4),retries=tries,bytes=len(raw)))
        print(name,len(raw),round(dt,2),'s',tries,flush=True)
    after=[c.read(80,j) for j in (2,3)]
    ensure(before==after,'independent of E24')
    save(OUT/'chip.json',dict(status=status,before=before,after=after,
         image=digest(E24/'build/event24.pxe'),captures=records))
    c.sock.close()

def validate(devices=('arm','x86')):
    visible={}
    for name in NAMES:
        expected=all_wires(name);stride=size(name)
        for device in devices:
            f=OUT/(device+'-'+name+'.z')
            raw=zlib.decompress(f.read_bytes())
            ensure(raw==expected,(device,name,'traces'))
        # Recover natural order by the public assignment of bits to positions.
        outputs=bytearray()
        for i in range(8192):
            ready,bits=struct.unpack_from('<II',raw,stride*(i+1)-8)
            ensure(ready==0xffffffff,'ready')
            outputs.extend(((bits>>j)&1 for j in range(32)))
        visible[name]=bytes(outputs)
        ids=ids_for(load(OUT/'orders.json')[TYPES[name][0]]['order'])
        measured=words()
        ensure(all((364 if y else 284)==measured[ids[s]] for s,y in enumerate(outputs)),('answer',name))
    neg={name:sum(a!=b for a,b in zip(row,visible['natural'])) for name,row in visible.items()}
    ensure(neg==dict(marked=113684,own=116280,natural=0),'misordered')
    if 'x86' in devices:
        rec=load(OUT/'chip.json')
        ensure(rec['before']==rec['after']==[0,0] and rec['status']==[0x2500090b,10400,2521,1869,2453],'device')
        ensure(rec['image']==digest(E24/'build/event24.pxe')==(E24/'results/pxe-event24.txt').read_text().split()[1],'image')
        ensure(len(rec['captures'])==3,'all designs')
        for d,name in zip(rec['captures'],NAMES):
            ensure(d['design']==name and d['bytes']==8192*size(name) and d['seconds']>0,'amount')
    print(devices,'verified all 3 x 262144 sequences, ordering controls',neg,flush=True)
    return neg

if __name__=='__main__':
    if '--live' in sys.argv:capture()
    validate(('arm',) if '--host' in sys.argv else ('arm','x86'))
