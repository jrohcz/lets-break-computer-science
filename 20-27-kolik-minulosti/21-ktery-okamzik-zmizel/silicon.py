"""Versioned, dedicated E21 lab receiver. All checks use the measured result."""
import socket
from cross import *
from common import CRC,PRIOR
from wire import Chip
ID=0x21001201
def live(wait=0):
    until=time.monotonic()+wait
    while True:
        c=None
        try:
            c=Chip()
            c.sock.settimeout(1.0)
            if c.read(60)==ID:
                c.sock.settimeout(5.0)
                return c
        except (OSError,socket.timeout):
            pass
        if c:c.sock.close()
        if time.monotonic()>=until:raise RuntimeError('E21 not ready')
        time.sleep(0.25)

def activate(dest):
    check()
    ensure(not dest.exists(),'destination')
    c=live(70)
    status=[c.read(60,k) for k in range(9)]
    ensure(status[0]==ID and status[2:4]==[172032,6144] and status[6]==0,'identity')
    print('live',status,flush=True)
    ensure(c.load_weights(WEIGHTS)==CRC,'weights')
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
    init=c.ask(61,expect=172032)
    c.read(60,8,expect=1)
    c.read(63,1,0,0,b'\x00\x00\x04',expect=0xffffffff)
    r=c.ask(62,0,16,expect=nodes(0,16))
    save(dest,dict(status=status,sha=digest(TEMP/'cut.pxe'),crc=c.read(14),seed=init,small_tree=r,golden=golden))
    print(sum(map(len,golden)),'reference IDs, 2 paths prepared',init['cpu_us'],'us',r['result'],'nodes',r['cpu_us'],'us',flush=True)
    c.sock.close()
def connected():
    c=live()
    c.read(14,expect=CRC)
    c.read(60,8,expect=1)
    return c
def restore(c,code,fold=True):
    ensure(0<=code<=MASK,'18 bits')
    return c.ask(63,int(fold),0,0,code.to_bytes(3,'little'),expect=19)
def ask_all(c,seq):
    ensure(1<=len(seq)<=128,'query size')
    if len(seq)==1:
        a,b=seq[0]
        v=c.read(64,a,b,b)
        ensure(v>>11==(v&2047),'repeat')
        return [v&2047]
    n=len(seq)
    if n&1:seq=list(seq)+[seq[-1]]
    data=b''.join(struct.pack('<HH',*q) for q in seq)
    c.read(66,len(seq),0,0,data,expect=len(seq))
    ids=[]
    for j in range(0,len(seq),2):
        v=c.read(67,j)
        ensure(v<1<<22,'IDs')
        ids.extend((v&2047,v>>11))
    if n&1:ensure(ids[-2]==ids[-1],'paired')
    return ids[:n]
def events(dest):
    c=connected()
    rng=random.Random(92121)
    records=choose()
    other=sorted(RESULT.glob('after-*.u16'))
    tabs={int(f.stem.split('-')[1]):unpack(f.read_bytes(),len(ALL),pilots2()) for f in other}
    ensure(len(tabs)==16,'pilot 2')
    with dest.open('x') as out:
        for record in records:
            for label in ('a','b'):
                code=record[label]
                for fold in [False,True]:
                    trial=restore(c,code,fold)
                    c.read(60,6,expect=0)
                    y=ask_all(c,[(END,record['q'])])[0]
                    ensure(y==record['y'+label],'event')
                    write_row(out,kind='one',i=record['position'],label=label,fold=fold,code=code,q=record['q'],y=y,trial=trial)
        for code in pilots2():
            qs=[(lead,rng.choice(ALL)) for lead in PROBES for _ in range(2)]
            ys=[tabs[lead][code][q-4] for lead,q in qs]
            trial=restore(c,code)
            answers=ask_all(c,qs)
            ensure(answers==ys,'two-token response')
            write_row(out,kind='two',code=code,qs=qs,ys=answers,trial=trial)
    c.reset();c.sock.close()
    print('72 single-token and 2048 two-token tests passed',flush=True)
def timed(dest):
    rng=random.Random(921222)
    c=connected()
    order=[(0,0),(1,0)]
    with dest.open('x') as out:
        for rep in range(-1,21):
            a=rng.randrange(MASK+1)
            modes=[0,1];rng.shuffle(modes)
            for mode in modes:
                trial=restore(c,a,mode)
                answer=ask_all(c,[(END,q) for q in [284,1057]])
                write_row(out,rep=rep,a=a,mode=mode,trial=trial,y=answer)
    c.reset();c.sock.close()
def induction(dest,block=256):
    c=connected()
    done=rows(dest) if dest.exists() else []
    seen=0
    for j,r in enumerate(done):
        ensure(r['i']==j*block and r['n']==block and r['measurement']['result']==nodes(r['i'],block),'resume')
        seen+=r['measurement']['result']
    start=time.monotonic()
    with dest.open('a') as out:
        for i in range(len(done)*block,MASK+1,block):
            for attempt in range(3):
                try:
                    r=c.ask(62,i,block)
                    break
                except socket.timeout:
                    if attempt>=2:raise
            write_row(out,i=i,n=block,measurement=r,retries=attempt)
            ensure(r['result']==nodes(i,block),('first differing state',i,hex(r['result'])))
            seen+=r['result']
            if i==0 or (i+block)%16384==0:print(i+block,'leaves',seen,'nodes',round(time.monotonic()-start,1),'s',flush=True)
    ensure(seen==(1<<19)-2,'total nodes')
    c.read(60,6,expect=0);c.read(60,7,expect=0);c.sock.close()
if __name__=='__main__':
    check()
    cmd=sys.argv[1]
    if cmd=='boot':activate(RESULT/'chip.json')
    elif cmd=='cases':events(RESULT/'observed.jsonl');timed(RESULT/'time.jsonl')
    elif cmd=='tree':induction(RESULT/'tree.jsonl')
    else:raise SystemExit('boot|cases|tree')
