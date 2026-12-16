"""Observe a real choice made after receiving the carried word; then
exercise all single and ordered pair changes on the bare M92p."""
from build27 import *
from model27 import validate_original
from wire import Chip
from prior.m92p_llm_client import REQ_FMT,REQ_MAGIC,REP_FMT,REP_MAGIC
import time,socket
ID=0x27001201
STATUS=[ID,6708,32496,4,0]

def connect(wait=0):
    until=time.monotonic()+wait
    while True:
        c=None
        try:
            c=Chip();c.sock.settimeout(1.0)
            if c.read(94)==ID:
                c.sock.settimeout(3.0);return c
        except (OSError,socket.timeout):pass
        if c:c.sock.close()
        if time.monotonic()>=until:raise RuntimeError('E27 not ready')
        time.sleep(.25)

def wave(c,m,i,n):
    seq=c.seq;c.seq+=1
    request=struct.pack(REQ_FMT,REQ_MAGIC,seq,98,m,i,n)
    for attempt in range(4):
        try:
            c.sock.sendto(request,(c.host,c.port))
            while True:
                data,origin=c.sock.recvfrom(2048)
                if origin!=(c.host,c.port) or len(data)<48:continue
                head=struct.unpack_from(REP_FMT,data)
                if head[:3]!=(REP_MAGIC,seq,98):continue
                ensure(head[3]==n*stride(m)==len(data)-48,'trace')
                return data[48:],attempt
        except socket.timeout:
            if attempt==3:raise

def capture(c,ref):
    cases=[]
    for m in MODES:
        obs=bytearray();tries=0;t=time.monotonic()
        for start,count in plan(m):
            data,num=wave(c,m,start,count)
            a=start*stride(m)
            ensure(data==ref[m][a:a+len(data)],(m,start,'first different block'))
            obs.extend(data);tries+=num
        dt=time.monotonic()-t
        check('x86',m,obs,ref[m],True)
        cases.append(dict(mode=m,bytes=len(obs),seconds=round(dt,5),retries=tries))
        print('M92p',m,len(obs),round(dt,2),'s',tries,flush=True)
    return cases

def scenarios(tags):
    # For 14 transmit the tag only, never x. A separate command asks
    # a question. Even in the test harness there is no event number.
    for x in (8,9,513,2571,512,516,175938,1):
        for j in START:yield ('single',14,tags[x],[j])
    for m in (18,19):
        for x in (8,9):yield ('pair',m,x,[8,15,15,8])
        for x in (513,2571):yield ('box',m,x,[18,18])
        for j in (18,16):yield ('lamp',m,512,[j,1,1,j])
        for x in (131076,4):yield ('drop18',m,x,[1,1])
        yield ('long',m,0,[i for i in START]+[i for i in reversed(START)])
    for tag in (8193,1):yield ('drop14',14,tag,[1])

def deposit(c,m,v):
    word=v.to_bytes(2 if m==14 else 3,'little')
    return c.read(95,m,0,0,word)

def exchange(c,tags):
    out=[]
    for label,m,v,actions in scenarios(tags):
        for attempt in range(3):
            try:
                first=deposit(c,m,v)
                seen=[[first,c.read(94,4,expect=first),c.read(97,m)]]
                for i in actions:
                    last=c.read(96,m,i)
                    seen.append([last,c.read(94,4,expect=last),c.read(97,m)])
                break
            except socket.timeout:
                if attempt==2:raise
        out.append(dict(label=label,mode=m,word=v,actions=actions,readings=seen,retries=attempt))
    ensure(deposit(c,18,0)==c.read(94,4)==0,'zero')
    return out

def verify_exchange(records,y,info):
    code,tags,first,two,second=info
    cases=list(scenarios(tags))
    ensure(len(records)==len(cases),'handovers')
    counts={14:[0,0],18:[0,0],19:[0,0]}
    for r,(label,m,v,actions) in zip(records,cases):
        ensure((r['label'],r['mode'],r['word'],r['actions'])==(label,m,v,actions),'scenario')
        x=first[v] if m==14 else v
        seq=r['readings']
        ensure(len(seq)==1+len(actions),'length')
        for k,t in enumerate([0]+actions):
            if k:x^=flip(t)
            if m==14:
                w=v if not k else [7,31][y[x]]
                ensure(len(actions)==1 and (code[v]>>t)&1==y[x],'tag')
            else:
                w=x if m==18 else x|(y[x]<<18)
            ensure(seq[k]==[w,w,y[x]],'register and stable answer')
            if k:
                cost=bin(seq[k-1][0]^w).count('1')
                counts[m][0]+=1
                counts[m][1]=max(counts[m][1],cost)
                if m==18:ensure(cost==1,'one movement')
                if m==19:ensure(cost==1+(seq[k-1][-1]!=seq[k][-1]),'direct lamp')
    ensure(counts[18][1]==1 and counts[19][1]==2,'observed prices')
    return {str(k):v for k,v in counts.items()}

def live():
    validate_original()
    y,_,info,_=solve()
    expected=predicted(info)
    c=connect(70)
    try:
        initial=[c.read(94,j) for j in range(5)]
        ensure(initial==STATUS,'identity')
        print('ready',initial,flush=True)
        record=OUT/'exchange.json'
        if not record.exists():
            observed=exchange(c,info[1])
            print('exchanges',verify_exchange(observed,y,info),flush=True)
            save(record,observed)
        verify_exchange(load(record),y,info)
        runs=capture(c,expected)
        deposit(c,18,0)
        final=[c.read(94,j) for j in range(5)]
        ensure(final==STATUS,'clean')
        save(OUT/'chip.json',dict(before=initial,after=final,tests=runs,image=digest(BUILD/'change.pxe')))
    finally:c.sock.close()

def local():
    # The same C application interface, with no network or CPU registers.
    import ctypes as ct
    class Test:
        def __init__(self):
            BUILD.mkdir(exist_ok=True)
            src=BUILD/'dry.c';lib=BUILD/'dry.dylib'
            src.write_text('#include <stdint.h>\n'+logic()+"""
unsigned test(unsigned op,unsigned a,unsigned b,unsigned c,const uint8_t *d,unsigned n){
    return dispatch27(op,a,b,c,d,n);
}
""")
            sp.run(['clang','-Wall','-Wextra','-Werror','-O3','-fPIC','-shared',str(src),'-o',str(lib)],check=True)
            self.lib=ct.CDLL(str(lib))
            self.fn=self.lib.test
            self.fn.argtypes=[ct.c_uint32]*4+[ct.c_char_p,ct.c_uint32]
            self.fn.restype=ct.c_uint32
        def read(self,op,a=0,b=0,c=0,payload=b'',expect=None):
            v=self.fn(op,a,b,c,payload,len(payload))
            if expect is not None:ensure(v==expect,'fixture')
            return v
    c=Test()
    ensure([c.read(94,j) for j in range(5)]==STATUS,'initial')
    y,_,info,_=solve()
    data=exchange(c,info[1])
    print('local test only',len(data),verify_exchange(data,y,info))

if __name__=='__main__':
    if '--live' in sys.argv:live()
    elif '--local' in sys.argv:local()
    else:print('Use --local for the isolated local trial or --live on the dedicated M92p.')
