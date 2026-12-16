"""E26. Ask the original model one promised and one unpromised question
on every possible completion from the two states used in the live relay."""
from together import *
from silicon26 import E24
from choices import QUESTIONS,inputs,E21
from common import rows,write_row
from one_more import EXTRA
import socket
TARGETS=(807,782)
OUTSIDE=1232
MEASURE=RESULT/'merge-model.jsonl'
def plans():
    for x in ('MERGE-PLAN','PASS-PLAN'):
        ensure(digest(ROOT/(x+'.md'))==(ROOT/(x+'.sha256')).read_text().split()[0],x)
    ensure([VOC[v] for v in (*EXTRA,OUTSIDE)]==[' and',' farmer',' Everyone'],'inputs')
    ensure([VOC[v] for v in (284,364,1498,331)]==[' was',' had',' else',' said'],'outputs')

def prefixes():
    ids,_,off,_,_=join()
    ensure([i for i,n in enumerate(ids[10]) if n+off[10]==547]==[128],'singleton')
    return {s:[i for i,n in enumerate(ids[11]) if n+off[11]==s] for s in TARGETS}

def experiments():
    plans()
    ix=ids_for(ORDER)
    groups=prefixes()
    ensure([len(groups[s]) for s in TARGETS]==[4,6],'groups')
    ensure(ix[512<<6]==512 and ix[513<<6]==513,'order')
    data=memoryview(inputs()).cast('H')
    ask=QUESTIONS.index(OUTSIDE)
    promised=words()
    for s,choices in groups.items():
        for p in choices:
            for tail in range(64):
                x=ix[(p<<6)+tail]
                yield (dict(state=s,start=p,last=tail,history=x),[promised[x],data[62*x+ask]])

def observe():
    sys.path.insert(0,str(E21))
    from silicon import connected,restore,ask_all
    work=list(experiments())
    done=rows(MEASURE) if MEASURE.exists() else []
    c=connected()
    try:
        if not done:ensure(c.read(60,7)==0,'precondition')
        with MEASURE.open('a') as log:
            for i,(tag,want) in enumerate(work):
                if i<len(done):
                    ensure(done[i]['case']==tag and done[i]['ids']==want,'resumed observations')
                    continue
                for attempt in range(3):
                    try:
                        r=restore(c,tag['history'],False)
                        y=ask_all(c,[EXTRA,(65535,OUTSIDE)])
                        break
                    except socket.timeout:
                        if attempt==2:raise
                write_row(log,case=tag,ids=y,trial=r,retries=attempt)
                ensure(y==want,'original full replay')
                if (i+1)%128==0:print(i+1,'histories',flush=True)
    finally:
        c.reset()
        ensure(c.read(60,6)==c.read(60,7)==0,'final reset')
        c.sock.close()

def validate_merges(arm_only=False):
    work=list(experiments())
    rec=rows(MEASURE) if not arm_only else [dict(case=t,ids=y) for t,y in work]
    ensure(len(rec)==len(work)==640,'full 10 x 64')
    ensure(len({p['history'] for p,v in work})==640,'disjoint')
    for (tag,ys),r in zip(work,rec):
        ensure(tag==r['case'] and ys==r['ids'],'original model answers')
        if not arm_only:ensure(r['trial']['result']==19,'replay')
    details={}
    for s in TARGETS:
        group=[r for r in rec if r['case']['state']==s]
        split=[group[i:i+64] for i in range(0,len(group),64)]
        responses={tuple(x['ids'][0] for x in block) for block in split}
        ensure(len(responses)==1,'identical allowed behavior')
        v=next(iter(responses))
        other=[x[0]['ids'][1] for x in split]
        ensure(other.count(1498)==1 and other.count(331)==len(other)-1,'extra observation')
        ensure(set(v)=={284,364} and v.count(364)==(17 if s==807 else 49),'open alternatives')
        different=[k for k in range(64) if len({x[k]['ids'][1] for x in split})>1]
        ensure(0 in different,'zero control')
        details[str(s)]=dict(prefixes=[format(x[0]['case']['start'],'012b') for x in split],
            zero_history=[x[0]['case']['history'] for x in split],zero_other=other,
            other_splits=len(different),had=v.count(364),was=v.count(284),
            first_change=next(j for j in range(64) if v[j]!=v[0]))
    return details

if __name__=='__main__':
    if '--live' in sys.argv:observe()
    print('Mac only' if '--mac' in sys.argv else 'Mac + original model on M92p')
    print(validate_merges('--mac' in sys.argv))
