"""E26. Deliver two bytes, issue the next choice separately, then
continue in a new local process with no original path or phase argument.
Only --live uses the dedicated experimental receiver. --local saves nothing."""
from portable import *
from silicon26 import connect,E24,REQ_FMT,REQ_MAGIC,REP_FMT,REP_MAGIC
from merges26 import prefixes,validate_merges,plans
import tempfile,subprocess as sp, socket,shutil

CLI=ROOT/'receiver-cli.js'
FILE='relay.json'
TRACE='relay-all.bin'
START='0010000000'

def carrier(s):return struct.pack('<H',s)
def sensor(x):return x+((x>=1021)<<16)+((x==1022)<<17)

def fresh(data,stream):
    # Name and path do not encode the experiment, state or pair.
    with tempfile.TemporaryDirectory() as t:
        temp=Path(t)
        for src in (PAGE,CLI):shutil.copyfile(src,temp/src.name)
        (temp/'word.e26').write_bytes(data)
        return json.loads(sp.check_output(['node',CLI.name,'word.e26',stream],cwd=t,
                           env={'PATH':str(Path(shutil.which('node')).resolve().parent)}))

def node_check():
    _,edges,off,truth,_=join()
    def run(flag):return sp.check_output(['node',str(CLI),flag])
    ensure(run('--truth')==truth,'all observed outputs in transfer order')
    nums=bytearray()
    for k,layer in enumerate(edges):
        for row in layer:
            for v in row:nums.extend(carrier(off[min(k+1,17)]+v))
    ensure(run('--transitions')==nums,'all embedded receiver transitions')
    print('embedded JavaScript reader verified on 262144 histories and 4092 transitions',flush=True)

def place(c,x):return c.read(91,0,0,0,carrier(x),expect=x)

def single(c,real,op,a=0,b=0,body=b''):
    if not real:return c.read(op,a,b,0,body),None
    seq=c.seq;c.seq+=1
    raw=struct.pack(REQ_FMT,REQ_MAGIC,seq,op,a,b,0)+body
    c.sock.sendto(raw,(c.host,c.port))
    while True:
        response,source=c.sock.recvfrom(2048)
        if source!=(c.host,c.port) or len(response)<48:continue
        parsed=struct.unpack_from(REP_FMT,response)
        if parsed[:3]!=(REP_MAGIC,seq,op):continue
        ensure(len(response)==48,'unexpected reply length')
        return parsed[3],[raw.hex(),response.hex()]

def transfer(c,real,word,b):
    # On a timeout always restart with an explicit placement.
    for attempt in range(3):
        try:
            a,r1=single(c,real,91,body=word)
            ensure(a==547,'placed word')
            v,r2=single(c,real,93)
            ensure(v==547,'waiting')
            # Only now send the choice. This command has no word or phase.
            y,r3=single(c,real,92,0,b)
            z,r4=single(c,real,93)
            ensure(z==sensor(y),'returned word')
            return y,[r1,r2,r3,r4],attempt
        except socket.timeout:
            if attempt==2:raise

def capture(c,dst,real):
    plans()
    st=[c.read(90),c.read(80,2),c.read(80,3)]
    ensure(st==[0x2600080a,0,0],'need E26 before loading E24')
    ensure(not (dst/FILE).exists(),'use a fresh recording directory')
    mail=dst/'messages'
    mail.mkdir(exist_ok=True)
    first=fresh(carrier(0),START)
    v=bytes.fromhex(first['hex'])
    ensure(v==carrier(547),'first 10 choices')
    (mail/'before.e26').write_bytes(v)
    tests=[]
    for b in range(2):
        y,raw,attempt=transfer(c,real,(mail/'before.e26').read_bytes(),b)
        name='after-0%d.e26'%b
        (mail/name).write_bytes(carrier(y))
        data=(mail/name).read_bytes()
        last=fresh(data,'000000')
        all6=fresh(data,'--six')
        tests.append(dict(choice=b,packets=raw,attempt=attempt,reply=y,finish=last,answers=all6))
        print('word',v.hex(),'choice',0,b,'reply',data.hex(),'new process',last,flush=True)
    records=bytearray();timeouts=0
    for x in range(1023):
        for p in range(4):
            for attempt in range(3):
                try:
                    a=place(c,x)
                    y=c.read(92,p>>1,p&1)
                    z=c.read(93)
                    break
                except socket.timeout:
                    timeouts+=1
                    if attempt==2:raise
            records.extend(struct.pack('<HHI',a,y,z))
    place(c,0)
    end=[c.read(93),c.read(80,2),c.read(80,3)]
    ensure(end==[0,0,0],'clean state before E24')
    (dst/TRACE).write_bytes(records)
    save(dst/FILE,dict(live=real,initial=st,first=first,events=tests,last=end,
          trials=len(records)//8,retries=timeouts,table=digest(TABLE),page=digest(PAGE),
          image=digest(E24/'build/event24.pxe') if real else None))

def check_packets(pairs,b,y):
    desc=[(91,0,carrier(547),547),(93,0,b'',547),(92,b,b'',y),(93,0,b'',sensor(y))]
    ensure(len(pairs)==4,'all packets')
    last=None
    for (req,reply),(op,arg,payload,result) in zip(pairs,desc):
        r=bytes.fromhex(req);ans=bytes.fromhex(reply)
        seq=struct.unpack_from(REQ_FMT,r)[1]
        ensure(r==struct.pack(REQ_FMT,REQ_MAGIC,seq,op,0,arg,0)+payload,'request content')
        ensure(last is None or seq==last+1,'separate consecutive commands')
        ensure(struct.unpack(REP_FMT,ans)[:4]==(REP_MAGIC,seq,op,result),'reply')
        last=seq

def verify_relay(dst=RESULT,node=False,real=True):
    generate()
    if node:node_check()
    original=validate_merges(not real)
    record=load(dst/FILE)
    ensure(record['live']==real and record['initial']==[0x2600080a,0,0] and record['last']==[0,0,0],'device states')
    ensure(record['table']==digest(TABLE) and record['page']==digest(PAGE),'local rule set')
    if real:ensure(record['image']==digest(E24/'build/event24.pxe'),'joint image')
    mail=dst/'messages'
    data=(mail/'before.e26').read_bytes()
    ids,edges,offset,truth,_=join()
    ensure(data==carrier(547) and ids[10][int(START,2)]+offset[10]==547,'before')
    ensure(record['first']==dict(word=547,hex=data.hex(),answer=None),'first process')
    if node:ensure(fresh(carrier(0),START)==record['first'],'first replay')
    ensure(len(record['events'])==2,'two branches')
    for b,entry in enumerate(record['events']):
        y=[807,782][b];s=carrier(y)
        check=(mail/('after-0%d.e26'%b)).read_bytes()
        ensure(check==s and entry['choice']==b and entry['reply']==y,'messages')
        if real:check_packets(entry['packets'],b,y)
        last=dict(word=1021+b,hex=carrier(1021+b).hex(),answer=('was','had')[b])
        ensure(entry['finish']==last,'last six')
        ensure(edges[10][547-offset[10]][b]+offset[11]==y,'pair')
        if node:
            ensure(fresh(check,'000000')==last,'fresh process')
            ensure(fresh(check,'--six')==entry['answers'],'all 64 new endings')
        for prefix in original[str(y)]['prefixes']:
            start=int(prefix,2)<<6
            expect=['had' if t else 'was' for t in truth[start:start+64]]
            ensure(len(expect)==64 and expect==entry['answers'],'all continuations')
            if node:ensure(fresh(carrier(0),prefix)==dict(word=y,hex=s.hex(),answer=None),'same message')
    traces=(dst/TRACE).read_bytes()
    ensure(len(traces)==8*4092 and record['trials']==4092,'record count')
    for k,layer in enumerate(edges):
        for i,row in enumerate(layer):
            x=offset[k]+i
            for n,v in enumerate(row):
                y=offset[min(k+1,17)]+v
                ensure(struct.unpack_from('<HHI',traces,(4*x+n)*8)==(x,y,sensor(y)),('live edge',x,n))
    return dict(words=[547,807,782],visible=['was','had'],states=1023,transitions=4092,
                original_captures=640 if real else 0,merged=original,table_bytes=TABLE.stat().st_size)

def main():
    if '--local' in sys.argv:
        ensure('--live' not in sys.argv,'mode')
        from dry24 import Local
        with tempfile.TemporaryDirectory() as t:
            capture(Local(),Path(t),False)
            print('LOCAL ONLY',verify_relay(Path(t),True,False))
        return
    if '--live' in sys.argv:
        generate();validate_merges()
        c=connect()
        try:capture(c,RESULT,True)
        finally:c.sock.close()
    print('E26 transfer',verify_relay(node='--node' in sys.argv or '--live' in sys.argv))

if __name__=='__main__':main()
