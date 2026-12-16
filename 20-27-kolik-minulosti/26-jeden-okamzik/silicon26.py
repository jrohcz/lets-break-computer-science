"""Observe both 17-event networks on M92p, with and without the late input."""
from wire26 import *
from silicon25 import connect,REQ_FMT,REQ_MAGIC,REP_FMT,REP_MAGIC,E24
import socket

def pulse26(c,name,j,start,late):
    seq=c.seq;c.seq+=1
    data=struct.pack(REQ_FMT,REQ_MAGIC,seq,89,j,0,0)+pulses(start,late)
    for attempt in range(4):
        try:
            c.sock.sendto(data,(c.host,c.port))
            while True:
                ret,source=c.sock.recvfrom(2048)
                if source!=(c.host,c.port) or len(ret)<48:continue
                head=struct.unpack_from(REP_FMT,ret)
                if head[:3]!=(REP_MAGIC,seq,89):continue
                ensure(head[3]==len(ret)-48==size26(name),('packet',name,start,len(ret),head))
                return ret[48:],attempt
        except socket.timeout:
            if attempt==3:raise

def capture26():
    c=connect()
    status=[c.read(90,i) for i in range(3)]
    before=[c.read(80,j) for j in (2,3)]
    ensure(before==[0,0] and status==[0x2600080a,2065,2027],'initial status')
    print('joint gates',status,before,flush=True)
    records=[]
    for j,name in enumerate(NAMES26):
        for late,want in enumerate(expected(name)):
            length=size26(name)
            t=time.monotonic();raw=bytearray();tries=0
            for start in range(0,1<<18,32):
                result,n=pulse26(c,name,j,start,late)
                tries+=n
                p=start//32*length
                ensure(want[p:p+length]==result,(name,late,start))
                raw.extend(result)
            dt=time.monotonic()-t
            ensure(raw==want,'all replies')
            path=path26('x86',name,late)
            if not path.exists():
                with path.open('xb') as f:f.write(zlib.compress(bytes(raw),7))
            ensure(zlib.decompress(path.read_bytes())==want,'saved')
            records.append(dict(design=name,late=late,seconds=round(dt,4),retries=tries,bytes=len(raw)))
            print(name,late,len(raw),round(dt,2),'s',tries,flush=True)
    after=[c.read(80,j) for j in (2,3)]
    ensure(before==after,'independent of E24')
    save(RESULT/'chip.json',dict(status=status,before=before,after=after,
         image=digest(E24/'build/event24.pxe'),captures=records))
    c.sock.close()

def validate26(devices=('arm','x86')):
    source=words()
    idx=ids_for(ORDER)
    for name in NAMES26:
        stride=size26(name)
        for late,truth in enumerate(expected(name)):
            for device in devices:
                raw=zlib.decompress(path26(device,name,late).read_bytes())
                ensure(raw==truth,(device,name,late,'all Q and outputs'))
                errors=0
                for b in range(8192):
                    ready,v=struct.unpack_from('<II',raw,(b+1)*stride-8)
                    ensure(ready==0xffffffff,'ready')
                    for j in range(32):
                        i=idx[b*32+j]
                        got=364 if v&(1<<j) else 284
                        if got!=source[i]:errors+=1
                        ensure(got==source[i&~1 if late else i],'direct comparison')
                ensure(errors==(5827 if late else 0),'late control')
                print(device,name,'late',late,'different from timely',errors,flush=True)
    if 'x86' in devices:
        rec=load(RESULT/'chip.json')
        ensure(rec['before']==rec['after']==[0,0] and rec['status']==[0x2600080a,2065,2027],'device')
        ensure(rec['image']==digest(E24/'build/event24.pxe')==(E24/'results/pxe-event24.txt').read_text().split()[1],'image')
        ensure(len(rec['captures'])==4,'all designs')
        for d,(name,late) in zip(rec['captures'],((n,b) for n in NAMES26 for b in (0,1))):
            ensure((d['design'],d['late'])==(name,late) and d['bytes']==8192*size26(name) and d['seconds']>0,'amount')
if __name__=='__main__':
    if '--live' in sys.argv:capture26()
    validate26(('arm',) if '--host' in sys.argv else ('arm','x86'))
