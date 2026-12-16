"""Only talks to an already booted, dedicated, single-client M92p."""
from pathlib import Path
import time, json, math, sys, os, struct, random, socket
from upstream.m92p_llm_client import M92pLLMClient, REQ_MAGIC, REP_MAGIC, REQ_FMT, REP_FMT
BASE=Path(__file__).resolve().parent
os.chdir(BASE)
UP=BASE/"upstream"
RESULTS=BASE/"results"
ID=0x183a0001
CRC=0x2a9820a4
MODEL=UP/"m92p_bitnet_v1.bin"
def ensure(ok, why):
    if not ok: raise RuntimeError(why)
def packed(ids):
    if len(ids)>255 or not all(isinstance(t,int) and 0<=t<2048 for t in ids):
        raise ValueError("ID or length")
    return sum(t<<(i*11) for i,t in enumerate(ids)).to_bytes((11*len(ids)+7)//8,"little")
def unpacked(b,n):
    x=int.from_bytes(b,"little")
    ensure(len(b)==(11*n+7)//8 and not (x>>(11*n)),"packing")
    return [(x>>(11*i))&2047 for i in range(n)]
class Chip(M92pLLMClient):
    def __init__(self):
        super().__init__()
        self.seq=random.SystemRandom().randrange(1,1<<29)
    def call(self,op,a=0,b=0,c=0,payload=b"",expect=None):
        r=self.rpc(op,a,b,c,payload,retries=1)
        if expect is not None: ensure(r["result"]==expect,(op,a,b,r))
        ensure(r["result"]!=0xffffffff,("invalid result",op,r))
        return r
    def ready(self):
        self.call(24,expect=ID)
        self.call(14,expect=CRC)
    def replay(self,ids,mode):
        data=packed(ids)
        return self.call(20,len(ids),mode,len(data),data,len(ids))
    def tune(self):
        t=self.call(22,expect=ID)
        timings={str(p*192):{str(w):[self.call(23,p,w,i)["result"] for i in range(1,w+1)] for w in (1,4,8)} for p in (0,1)}
        return {"cost":t,"ticks":timings}
    def plan(self):
        x=self.call(25)["result"]
        return [(x>>k)&255 for k in (0,8,16)]
    def signature(self):
        return [self.call(26,l,b)["result"] for b in (0,1) for l in range(6)]
    def burst(self,start,count):
        ensure(0<count<=240,"burst length")
        seq=self.seq; self.seq+=count+2
        pkt=struct.pack(REQ_FMT,REQ_MAGIC,seq,15,start,count,1)
        t0=time.perf_counter_ns()
        self.sock.sendto(pkt,(self.host,self.port))
        records=[]
        for j in range(count):
            data,addr=self.sock.recvfrom(2048)
            ensure(addr==(self.host,self.port),"burst peer")
            dt=time.perf_counter_ns()-t0
            magic,rseq,op,tid,cycles,ns,pkg,pp=struct.unpack(REP_FMT,data[:48])
            ensure((magic,rseq,op)==(REP_MAGIC,seq+j,15) and tid<2048,"burst order")
            records.append([tid,cycles,ns,pkg,pp,dt])
            if tid==1:break
        return records
if __name__=="__main__":
    c=Chip()
    c.sock.settimeout(0.7)
    for k in range(16):
        try:
            r=c.call(24,expect=ID)
            break
        except (OSError,socket.timeout):
            if k==15: raise
            time.sleep(0.9)
    print("New E18 service",hex(r["result"]),r['rtt_us'],"us")
    c.sock.settimeout(3)
    current=c.call(14)["result"]
    if current==0 and "--load" in sys.argv:
        ensure(c.load_weights(MODEL)==CRC,"weight CRC")
    c.ready()
    print("Model confirmed",hex(CRC),flush=True)
    if "--load" in sys.argv:
        import stock
        # A reproduction never replaces the archived measurements.
        out=RESULTS/f"rebooted-{time.time_ns()}.json"
        out.write_text(json.dumps(stock.check(c),indent=2)+"\n")
        print(out.name)
        print("OK",flush=True)
