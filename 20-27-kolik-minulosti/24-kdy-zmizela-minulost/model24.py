"""A short independent check on the loaded E21 model before the E24 experiment."""
from one_more import *
sys.path.insert(0,str(E21))
from silicon import connected, restore, ask_all
from common import CRC

def cases():
    report=load(OUT/'counts.json')
    values={}
    for name in ('high_bit','single_event'):
        pair=report['proof'][name]
        for x in ('a','b'):
            for t in (0,1):values[2*pair[x]+t]=name
    # Also try a complete common suffix from the first observed early merge.
    for row in report['proof']['first_merges']:
        for x in ('a','b'):
            for tail in range(16):values[16*row[x]+tail]='stage14'
    for k in range(14,19):
        row=load(OUT/'one-more.json')['samples'][k]
        for prefix in row['prefixes']:
            for tail in range(1<<(18-k)):values[(prefix<<(18-k))+tail]='price'+str(k)
    return values

def run():
    data=inputs();extra=checked_extra()
    c=connected()
    ensure(c.read(14)==CRC and c.read(60,7)==0,'fresh context needed')
    qs=[(65535,q) for q in QUESTIONS]+[EXTRA]
    dest=OUT/'on-original.jsonl'
    with dest.open('x') as out:
        for code,name in cases().items():
            for fold in (False,True):
                trial=restore(c,code,fold)
                y=ask_all(c,qs)
                ensure(y==list(struct.unpack_from('<62H',data,124*code))+[extra[code]],'model')
                write_row(out,code=code,label=name,fold=fold,got=y,restore=trial)
    c.reset()
    ensure(c.read(60,6)==c.read(60,7)==0,'done')
    c.sock.close()
def verify_original():
    data=inputs();extra=checked_extra()
    work=rows(OUT/'on-original.jsonl')
    c=cases()
    ensure([(r['code'],r['fold']) for r in work]==[(s,m) for s in c for m in (False,True)],'all histories')
    for r in work:
        code=r['code']
        ensure(r['label']==c[code] and r['restore']['result']==19,'load')
        ensure(r['got']==list(struct.unpack_from('<62H',data,124*code))+[extra[code]],'original answers')
    ys={r['code']:r['got'] for r in work}
    a,b=ys[9146],ys[140218]
    ensure(a[:-1]==b[:-1] and [a[-1],b[-1]]==[364,284],'new question')
    a,b=ys[9147],ys[140219]
    ensure([(q,x,y) for q,x,y in zip(QUESTIONS,a,b) if x!=y]==[(459,335,1260)],'single distinction')
    for row in load(OUT/'counts.json')['proof']['first_merges']:
        for t in range(16):
            ensure(ys[16*row['a']+t][:-1]==ys[16*row['b']+t][:-1],'stage 14')
    for k in range(14,19):
        row=load(OUT/'one-more.json')['samples'][k]
        original=set();added=set()
        for a in row['prefixes']:
            table=[ys[(a<<(18-k))+t] for t in range(1<<(18-k))]
            original.add(tuple(tuple(u[:-1]) for u in table))
            added.add(tuple(u[-1] for u in table))
        ensure(len(original)==1 and len(added)==len(row['prefixes']),('new subcases',k))
    print('original E21',len(work),'replays',len(work)*63,'output IDs')
if __name__=='__main__':
    if '--live' in sys.argv:run()
    verify_original()
