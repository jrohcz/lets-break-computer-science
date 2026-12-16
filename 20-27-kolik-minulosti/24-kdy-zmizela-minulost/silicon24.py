"""Data-only tests on the dedicated M92p, with an independent check of every response.
No model is installed on this image. Do not run --live on a shared node."""
from traces import *
from wire import Chip
from prior.m92p_llm_client import REQ_FMT,REQ_MAGIC,REP_FMT,REP_MAGIC
from common import write_row
import time, socket, random
ID=0x24001201
BAD=(1<<32)-1
SELF=19

def connect(wait=0):
    deadline=time.monotonic()+wait
    while True:
        c=None
        try:
            c=Chip();c.sock.settimeout(1.0)
            if c.read(80)==ID:
                c.sock.settimeout(3.0);return c
        except (OSError,socket.timeout):pass
        if c:c.sock.close()
        if time.monotonic()>=deadline:raise RuntimeError('E24 not ready')
        time.sleep(.25)

def activate():
    c=connect(70)
    st=[c.read(80,k) for k in range(9)]
    blob=RULES.read_bytes()+WIDER.read_bytes()
    info=load(OUT/'layout.json')
    ensure(st[:2]==[ID,len(blob)] and st[6]==4,'identity')
    print('live',st,flush=True)
    cursor=st[3]
    ensure(cursor<=len(blob),'cursor')
    if not st[2]:
        while cursor<len(blob):
            block=blob[cursor:cursor+1024]
            sent=c.rpc(81,cursor,len(block),0,block,retries=3)
            ensure(sent['result']==cursor+len(block),'commit chunk')
            cursor=sent['result']
        c.read(82,expect=zlib.crc32(blob))
    c.read(80,7,expect=info['crc32'])
    ready=[c.read(80,k) for k in range(9)]
    ensure(ready[2:4]==[1,len(blob)],'ready')
    p=OUT/'chip.json'
    if not p.exists():save(p,dict(status=st,after=ready,image=digest(BUILD/'event24.pxe')))
    print('stored',ready,flush=True)
    c.sock.close()

def attached():
    c=connect();c.read(80,7,expect=load(OUT/'layout.json')['crc32'])
    return c

def trace(c,mode,first,count):
    # This is read-only with respect to the tables. Each trace starts
    # from zero regardless of the previous test. Retrying is unambiguous.
    seq=c.seq;c.seq+=1
    request=struct.pack(REQ_FMT,REQ_MAGIC,seq,86,mode,first,count)
    for attempt in range(4):
        try:
            c.sock.sendto(request,(c.host,c.port))
            while True:
                data,origin=c.sock.recvfrom(2048)
                if origin!=(c.host,c.port) or len(data)<48:continue
                head=struct.unpack_from(REP_FMT,data)
                if head[:3]!=(REP_MAGIC,seq,86):continue
                ensure(head[3]==count*width(mode)==len(data)-48,('unexpected trace length',mode,first,len(data),head))
                return data[48:],attempt
        except socket.timeout:
            if attempt==3:raise

def capture():
    ref=predictions();c=attached()
    for m in range(4):
        for i in range(64):
            p=file('x86',m,i)
            if p.exists():
                compare('x86',m,i,zlib.decompress(p.read_bytes()),ref)
                continue
            data=bytearray();tries=0;t=time.monotonic()
            for s in range(i*BLOCK,(i+1)*BLOCK,6):
                b,re=trace(c,m,s,min(6,(i+1)*BLOCK-s))
                tries+=re;data.extend(b)
            dt=time.monotonic()-t
            compare('x86',m,i,bytes(data),ref,True)
            with (OUT/'progress.jsonl').open('a') as log:
                write_row(log,mode=m,block=i,seconds=round(dt,5),retries=tries)
            if (i+1)%16==0:print('mode',m,'checked',(i+1)*BLOCK,'of',1<<18,flush=True)
    c.sock.close()

def starts(labels):
    out=[0]
    for x in labels:out.append(out[-1]+max(x)+1)
    return out

def scenarios():
    base=load(OUT/'counts.json')['proof']
    ext=load(OUT/'one-more.json')['samples']
    todo=[]
    for tag in ['high_bit','single_event']:
        pair=base[tag]
        for x in ('a','b'):
            for t in (0,1):todo.append((tag,17,pair[x],t))
    for k in range(14,19):
        for s in ext[k]['prefixes']:
            for t in range(1<<(18-k)):todo.append(('extra',k,s,t))
    # Transfer at EVERY stage, including the empty and the completed history.
    rng=random.Random(920024)
    for k in range(19):
        for _ in range(3):todo.append(('time',k,rng.randrange(1<<k),rng.randrange(1<<(18-k))))
    return todo

def stage(mode,k):return SELF if mode&1 else k

def deposit(c,mode,k,state):
    packed=state.to_bytes(3 if mode&1 else 2,'little')
    c.read(83,stage(mode,k),mode>>1,0,packed,expect=state)
    return c.read(80,4,expect=state)

def ask(c,mode,k,q):
    u,v=q
    return c.read(85,stage(mode,k),mode>>1,(u<<16)|v)

def handoff():
    ref=predictions()
    c=attached()
    dest=OUT/'handoff.jsonl'
    with dest.open('x') as out:
        for mode in range(4):
            wide=mode>>1
            labels=ref[2 if wide else 1]
            off=starts(labels)
            for tag,k,prefix,tail in scenarios():
                x=labels[k][prefix]+(off[k] if mode&1 else 0)
                for attempt in range(3):
                    try:
                        # Transfer contains only x. No prefix, tail or question.
                        start=deposit(c,mode,k,x)
                        readings=[];now=k
                        for j in reversed(range(18-k)):
                            early=ask(c,mode,now,(65535,459))
                            ensure(early==65535,'premature answer')
                            y=c.read(84,stage(mode,now),wide,(tail>>j)&1)
                            readings.append([early,y,c.read(80,4,expect=y)])
                            now+=1
                        replies=[ask(c,mode,18,(65535,459)),ask(c,mode,18,EXTRA)]
                        final=c.read(80,4)
                        break
                    except socket.timeout:
                        # Start over at the transferred word instead of duplicating a choice.
                        if attempt==2:raise
                write_row(out,mode=mode,tag=tag,k=k,prefix=prefix,tail=tail,word=start,
                          trace=readings,answers=replies,end=final,retries=attempt)
    # Negative control. Only drop the high bit of the local transmitted number.
    bad=[]
    for x in (36449,36449&32767):
        deposit(c,0,17,x)
        v=c.read(84,17,0,1)
        y=ask(c,0,18,(65535,459))
        bad.append([x,v,y,c.read(80,4,expect=v)])
    ensure([r[2] for r in bad]==[1260,335],'counterexample')
    deposit(c,3,0,0)
    save(OUT/'drop.json',dict(cases=bad,last=c.read(80,4)))
    c.sock.close()
    print('handoffs',len(scenarios())*4,'drop',bad,flush=True)

def verify_handoffs(ref):
    data,a,b,extra=ref
    rec=rows(OUT/'handoff.jsonl')
    ensure(len(rec)==4*len(scenarios()),'handoff count')
    it=iter(rec)
    for m in range(4):
        group=b if m>=2 else a
        delta=starts(group) if m&1 else [0]*20
        for tag,k,prefix,tail in scenarios():
            h=next(it)
            ensure((h['mode'],h['tag'],h['k'],h['prefix'],h['tail'])==(m,tag,k,prefix,tail),'trial identity')
            ensure(h['word']==group[k][prefix]+delta[k] and len(h['trace'])==18-k,'starting code')
            s=prefix
            for i,step in enumerate(h['trace'],k+1):
                s=2*s+((tail>>(18-i))&1)
                x=group[i][s]+delta[i]
                ensure(step==[65535,x,x],'deferred event')
            y=struct.unpack_from('<H',data,124*s+2*QUESTIONS.index(459))[0]
            ensure(h['answers']==[y,extra[s] if m>=2 else BAD] and h['end']==group[18][s]+delta[18],'allowed query')
    ensure(load(OUT/'drop.json')==dict(cases=[[36449,2217,1260,2217],[3681,3762,335,3762]],last=0),'missing bit')
    return len(rec)

def live():
    activate()
    if not (OUT/'handoff.jsonl').exists():handoff()
    verify_handoffs(predictions())
    capture()
    c=attached()
    deposit(c,3,0,0)
    status=[c.read(80,i) for i in range(9)]
    print('ready, zero state',status)
    if not (OUT/'last.json').exists():save(OUT/'last.json',dict(status=status))
    c.sock.close()
if __name__=='__main__':
    if '--live' in sys.argv:live()
    ref=predictions()
    print('verified handoffs',verify_handoffs(ref))
    replay('x86',ref)
