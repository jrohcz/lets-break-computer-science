"""E20 bench. Use only with the named image on the dedicated M92p."""
import random,socket,sys,time
from common import *
from wire import Chip
LABELS=['image','arena','slot','rup_workspace','tsc_mhz','esu','active','position','scales','upload_limit','extra_slots']
def connect(mode,wait=0):
    c=Chip()
    until=time.monotonic()+wait
    c.sock.settimeout(1)
    while True:
        try:
            c.read(40,0,expect=0x20300100+int(mode=='audit'))
            c.sock.settimeout(4)
            return c
        except socket.timeout:
            if time.monotonic()>until:raise

def prepare(mode,dest):
    inputs()
    ensure(mode in ('audit','one') and not dest.exists(),'mode or path')
    c=connect(mode,45)
    status={label:c.read(40,i) for i,label in enumerate(LABELS)}
    print('live',status,flush=True)
    ensure(status['slot']==SLOT and status['extra_slots']==64*int(mode=='audit') and status['scales']==48,'status')
    proofs=[c.ask(42,t,expect=expected) for t,expected in [(0,511),(1,7<<24),(0,511)]]
    print('proof',[(x['result'],x['cpu_us']) for x in proofs],flush=True)
    ensure(c.load_weights(WEIGHTS)==CRC,'upload')
    golden=[]
    for ref in load(PRIOR/'golden_eval.json'):
        c.reset()
        for x in ref['prompt_ids'][:-1]:c.step(x,False)
        x=ref['prompt_ids'][-1]
        ids=[]
        for _ in ref['gen_ids']:
            x=c.step(x,True)
            ids.append(x)
        ensure(ids==ref['gen_ids'],'golden')
        golden.append(ids)
    c.reset()
    save(dest,dict(mode=mode,pxe=digest(BUILD/(mode+'.pxe')),status=status,proof=proofs,crc=c.read(14),golden=golden))
    print(mode,'golden',sum(map(len,golden)),flush=True)
    c.sock.close()

def arm():
    ref={s:y for i in range(4) for s,*y in [map(int,l.split()) for l in (OUT/f'arm{i}.txt').read_text().splitlines()]}
    ensure(set(ref)==set(range(64)) and all(len(y)==SIZE for y in ref.values()),'native')
    return ref
def schedule():
    return {(r,d,s):y for r,d,s,*y in [map(int,l.split()) for l in (OUT/'schedule.txt').read_text().splitlines()]}

def benchmark(reps,dest):
    inputs()
    ensure(not dest.exists() and reps>=7,'path or repetitions')
    c=connect('audit')
    c.read(14,expect=CRC)
    native=schedule()
    rng=random.Random(920020)
    t0=time.monotonic()
    with dest.open('x') as out:
        for s in range(64):
            r=c.ask(48,s,expect=64)
            write_row(out,op='traverse',s=s,**r)
        print('4096 transitions x',SLOT,'bytes passed',flush=True)
        for rep in range(-1,reps):
            start=(13+17*(rep+1))%64
            dwells=[1,2,4,8,16,32,64]
            rng.shuffle(dwells)
            for d in dwells:
                modes=[0,1,2]
                rng.shuffle(modes)
                for mode in modes:
                    c.read(43,0,expect=0)
                    r=c.ask(45,mode,d,start,expect=64)
                    ids=[]
                    for k in range(32):
                        packed=c.read(47,k)
                        ids.extend([packed&2047,packed>>11])
                    write_row(out,op='trial',rep=rep,start=start,mode=mode,dwell=d,ids=ids,**r)
                    ensure(ids==native[rep,d,start],(rep,d,start,mode,'ID mismatch'))
            modes=[1,2]
            rng.shuffle(modes)
            for mode in modes:
                n=128 if mode==1 else 8192
                c.read(43,0,expect=0)
                r=c.ask(46,mode,n,expect=0)
                write_row(out,op='move',rep=rep,mode=mode,n=n,**r)
            print('rep',rep,'seconds',round(time.monotonic()-t0,2),flush=True)
    c.read(43,0,expect=0)
    c.reset()
    c.sock.close()
def grid(dest):
    inputs()
    c=connect('one')
    c.read(14,expect=CRC)
    native=arm()
    done=set()
    if dest.exists():
        for row in rows(dest):
            s=row['s']
            ensure(row['y']==native[s] and s not in done,'resume')
            done.add(s)
    order=list(range(64))
    random.Random(920044).shuffle(order)
    start=time.monotonic()
    with dest.open('a') as f:
        for s in order:
            if s in done:continue
            for attempt in range(4):
                try:
                    initial=c.ask(44,s,expect=len(P))
                    c.read(40,6,expect=0)
                    y=[];us=0;pkg=0;pp0=0
                    for a in range(4,2048,2):
                        r=c.ask(41,a,a+1)
                        packed=r['result']
                        y.extend([packed&2047,packed>>11])
                        us+=r['cpu_us'];pkg+=r['pkg_uj'];pp0+=r['pp0_uj']
                    break
                except socket.timeout:
                    if attempt==3:raise
            write_row(f,s=s,y=y,retries=attempt,prefix=initial,us=us,pkg_uj=pkg,pp0_uj=pp0)
            ensure(y==native[s],('Mac vs M92p differences',s,[i+4 for i,(a,b) in enumerate(zip(y,native[s])) if a!=b][:10]))
            done.add(s)
            if len(done)%4==0:print(len(done),'of 64 rows',round(time.monotonic()-start,1),'s',flush=True)
    c.reset()
    c.sock.close()
if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd in ('one','audit'):prepare(cmd,OUT/sys.argv[2])
    elif cmd=='bench':benchmark(11,OUT/sys.argv[2])
    elif cmd=='grid':grid(OUT/sys.argv[2])
    else:raise SystemExit('use audit|bench|one|grid filename')
