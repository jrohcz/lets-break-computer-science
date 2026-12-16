"""Observe stable application words on the dedicated M92p, never infer them from an ACK."""
from generate import *
import random,socket,time
sys.path.insert(0,str(E20))
from common import write_row,rows,save,digest,load
from wire import Chip
ID=0x22003f01
def live(wait=0):
    until=time.monotonic()+wait
    while True:
        c=None
        try:
            c=Chip();c.sock.settimeout(1.0)
            if c.read(70)==ID:
                c.sock.settimeout(2.0);return c
        except (OSError,socket.timeout):pass
        if c:c.sock.close()
        if time.monotonic()>=until:raise RuntimeError('E22 not ready')
        time.sleep(0.25)
def read(c,*args):
    for attempt in range(3):
        try:return c.read(*args)
        except socket.timeout:
            if attempt==2:raise
def raw(c):
    return read(c,73,0)+(read(c,73,1)<<32)
def decode(word):
    v=0
    while word:
        bit=word&-word
        v^=bit.bit_length()
        word^=bit
    return v
def check(before,t,rel,after,ack):
    d=t if rel else decode(before)^t
    require(before<1<<63 and after<1<<63,'63')
    require(ack==pop(before^after)==int(d>0),'distance')
    require((before^after)==(1<<(d-1) if d else 0),'index')
    require(decode(after)==decode(before)^d,'label')
def setword(c,w,t,rel):
    try:
        ack=c.read(71,t,rel)
        v=raw(c)
    except socket.timeout:
        # A relative event must not be sent twice before observing the effect.
        v=raw(c)
        d=t if rel else decode(w)^t
        if v==w and d:
            ack=c.read(71,t,rel);v=raw(c)
        else:ack=pop(v^w)
    check(w,t,rel,v,ack)
    return v,ack
def run():
    c=live(70)
    info=[read(c,70,j) for j in range(6)]
    require(info[:3]==[ID,3999,8],'image')
    word=raw(c)
    print('live',info,word,flush=True)
    require(word==0,'initial')
    save(OUT/'chip.json',dict(status=info,pxe=digest(BUILD/'event.pxe'),initial=word))
    m=observed();rng=random.Random(920063)
    pairs=[(s,t) for s in range(64) for t in range(64)]
    rng.shuffle(pairs)
    with (OUT/'moves.jsonl').open('x') as out:
        for i,(s,t) in enumerate(pairs):
            entered,x=setword(c,word,s,0)
            result,y=setword(c,entered,t,0)
            write_row(out,s=s,t=t,x=x,y=y,entered=entered,result=result)
            word=result
        print('4096 absolute transitions',flush=True)
        for t in list(range(64))+[rng.randrange(64) for _ in range(448)]:
            v,x=setword(c,word,t,1)
            write_row(out,delta=t,x=x,result=v)
            word=v
        print('512 relative transitions',flush=True)
    order=list(range(64));rng.shuffle(order)
    start=time.monotonic()
    with (OUT/'answers.jsonl').open('x') as out:
        for i,s in enumerate(order):
            word,ack=setword(c,word,s,0)
            response=[]
            for q in range(4,2048,2):
                v=read(c,72,q,q+1)
                require(v<1<<22,'answer')
                response.extend([v&2047,v>>11])
            final=raw(c)
            write_row(out,s=s,ack=ack,word=word,y=response,after=final)
            require(word==final and response==m[s],'future')
            if (i+1)%16==0:print((i+1)*2044,round(time.monotonic()-start,1),'s',flush=True)
    # Return to the basic label using an ordinary relative event.
    v,x=setword(c,word,decode(word),1)
    require(decode(v)==0,'final label')
    save(OUT/'last.json',dict(word=v,delta=decode(word),changed=x))
    print('retained bits of value 1 at label zero',pop(v),flush=True)
    c.sock.close()
def verify():
    m=observed()
    info=load(OUT/'chip.json')
    require(info['status'][:3]==[ID,3999,8] and info['initial']==0,'status')
    require(info['pxe']==digest(BUILD/'event.pxe')==(OUT/'pxe-event.txt').read_text().split()[1],'image')
    w=0
    table=rows(OUT/'moves.jsonl');pairs=set();representatives={i:set() for i in range(64)}
    representatives[0].add(w)
    require(len(table)==4608,'trial counts')
    for i,r in enumerate(table):
        if i<4096:
            pairs.add((r['s'],r['t']))
            check(w,r['s'],0,r['entered'],r['x'])
            check(r['entered'],r['t'],0,r['result'],r['y'])
            representatives[r['s']].add(r['entered'])
        else:check(w,r['delta'],1,r['result'],r['x'])
        w=r['result']
        representatives[decode(w)].add(w)
    require(len(pairs)==4096 and {x['delta'] for x in table[4096:]}==set(m),'coverage')
    cases=rows(OUT/'answers.jsonl')
    require(len(cases)==64 and {r['s']:r['y'] for r in cases}==m,'complete')
    for r in cases:
        check(w,r['s'],0,r['word'],r['ack'])
        require(r['after']==r['word'],'stable')
        w=r['after'];representatives[decode(w)].add(w)
    last=load(OUT/'last.json')
    check(w,last['delta'],1,last['word'],last['changed'])
    require(decode(last['word'])==0,'last')
    representatives[0].add(last['word'])
    print('E22 x86, distinct words',sum(map(len,representatives.values())),'of label zero',len(representatives[0]),
          'final label zero, weight',pop(last['word']))
if __name__=='__main__':
    if '--live' in sys.argv:run()
    verify()
