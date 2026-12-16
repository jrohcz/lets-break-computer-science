"""Offline verification. No socket is created. All evidence is checked
against the original measured truth vector or the independently built
response rows. --pending never signs off a hardware result."""
from reader import Receiver
from silicon27 import *
from check_wires import verify_nets
from readback import check_log
from wires import constant

def portable(y,info):
    code,tags,first,two,second=info
    ensure((HERE/'wires.e27').read_bytes()==constant(),'fixed reader')
    r=Receiver(18,0);d=Receiver(19,0)
    for x,b in enumerate(y):
        r.word=x
        ensure(r.sense()==b,'portable sensor')
        d.word=d.load(x)
        ensure(d.sense()==b,'direct lamp')
    r=Receiver(14,0)
    for k,x in enumerate(first):
        r.word=k
        ensure(r.sense()==y[x],'tag reading')
        for j in START:
            r.word=k
            ensure(r.change(j)==y[x^flip(j)] and r.word in (7,31),'tag event')
    for m in (14,18,19):
        for label,mode,v,buttons in scenarios(tags):
            if mode!=m:continue
            u=Receiver(m,v)
            x=first[v] if m==14 else v
            for j in buttons:
                x^=flip(j)
                ensure(u.change(j)==y[x],'portable sequence')

def checks(y,table,info,report):
    code,tags,first,two,second=info
    ensure([len(first),len(second)]==[10832,134948],'witness sets')
    ensure(len({table[x*STRIDE:(x+1)*STRIDE] for x in second})==134948,'full lower bound')
    ensure(len(set(code))==10832,'distinct one edit vectors')
    ensure([report['classes'][k] for k in range(4)]==[2,10832,134948,262144],'class counts')
    ensure(report['widths']==[1,14,18,18] and report['had']%2==1,'odd truth count')
    ensure([tags[t] for t in (8,9)]==[7,7] and two[8]!=two[9],'change of obligation')
    ensure([tags[t] for t in (513,2571)]==[90,416],'box')
    ensure([tags[t] for t in (175938,1)]==[8193,1],'tag structure')
    ensure(y[175938]==y[1] and y[44866]!=y[131073],'missing bit')
    ensure(y[4]!=y[131076],'18th')
    lamp=report['lamp']
    a,b=lamp['after']
    ensure([a,b]==[513,516] and y[a]==y[b]!=y[512] and lamp['ends']==[a^flip(1),b^flip(1)]
           and y[a^flip(1)]!=y[b^flip(1)],'impossible single stored lamp')
    # The physical 18-bit solution is also a permutation of all 2^18
    # switch settings. For each edit touching one bit there is a direct
    # observation in which it matters.
    ensure(all(any(y[x]!=y[x^d] for x in range(N)) for d in ONE),'all levers')
    ensure(sum(report['changed_answer_neighbors'])==N,'sensitivity')
    ensure(report['two_fork']['path']==[8,9,1032,1033,1024,1025],'two step paths')
    # E26 supplies two identical words for the examples. The edit is at a
    # position already consumed in that smaller receiver.
    sys.path.insert(0,str(E26))
    from together import join,ORDER,ids_for
    ids,edges,offset,_,_=join()
    order=ids_for(ORDER)
    pre=[i for i in range(1<<12) if order[i<<6] in (513,2571)]
    ensure(len(pre)==2 and all(offset[11]+ids[11][p]==782 for p in pre),'merge')
    ensure([y[i] for i in (513,2571,512,2570)]==[1,1,0,1],'new question')

def validate(pending):
    y,data,info,summary=solve()
    checks(y,data,info,summary)
    portable(y,info)
    hardware=verify_nets()
    pred=predicted(info)
    for core in (('arm',) if pending else ('arm','x86')):
        for m in MODES:
            p=path(core,m)
            actual=zlib.decompress(p.read_bytes())
            check(core,m,actual,pred[m],False)
            for i in (0,len(actual)//2,len(actual)-1):
                damaged=bytearray(actual);damaged[i]^=1
                try:check(core,m,damaged,pred[m],False)
                except RuntimeError as err:ensure('answer mismatch' in str(err),'control')
                else:raise RuntimeError('alteration not rejected')
            print(core,m,len(actual),'B verified',flush=True)
    if pending:return
    original=validate_original()
    check_log()
    x86=load(OUT/'chip.json')
    image=BUILD/'change.pxe'
    ensure(x86['image']==digest(image)==(OUT/'pxe-change.txt').read_text().split()[1],'identity')
    ensure(x86['before']==x86['after']==STATUS,'node')
    ensure(len(x86['tests'])==3,'all cases')
    for t,m in zip(x86['tests'],MODES):
        ensure(t['mode']==m and t['bytes']==len(pred[m]) and t['seconds']>0,'wave')
    blob=image.read_bytes()
    ensure(ROM.read_bytes() not in blob and BOOK.read_bytes() in blob and constant() in blob,'embedded rules')
    ensure((E26/'results/messages/after-01.e26').read_bytes()==struct.pack('<H',782),'transferred word')
    rec=load(OUT/'exchange.json')
    moves=verify_exchange(rec,y,info)
    return dict(widths=summary['widths'],classes=summary['classes'],original_replays=original,
        responses_per_cpu=10832*19+2*343*N,application_readers=[32496,6708],
        circuit=hardware,handovers=len(rec),edits_and_max_changes=moves,
        program_bytes=len(blob),sha256=digest(image))
if __name__=='__main__':
    pending='--pending' in sys.argv
    ensure(not(pending and '--record' in sys.argv),'pending')
    r=validate(pending)
    if pending:print('interim check only')
    else:
        dst=OUT/'summary.json'
        if '--record' in sys.argv and not dst.exists():save(dst,r)
        ensure(load(dst)==r,'summary')
        print('E27 OK',r)
