"""Full induction over the E21 prefix tree, and a deliberately over-extended splice."""
from events import *
def nodes(start,n):
    # First index of a subtree of depth d is divisible by 2^(18-d).
    return sum((start+n-1)//(1<<j)-(start-1)//(1<<j) for j in range(18))
def checks():
    exe=TEMP/'arm21'
    ts=time.monotonic()
    def task(start):
        n=4096
        line=sp.check_output([exe,WEIGHTS,'audit',str(start),str(n)])
        a,b,seen=map(int,line.split())
        ensure((a,b,seen)==(start,n,nodes(start,n)),'host comparison')
        return line
    with (RESULT/'induction.txt').open('xb') as f,ThreadPoolExecutor(max_workers=2) as pool:
        for i,line in enumerate(pool.map(task,range(0,MASK+1,4096))):
            f.write(line);f.flush()
            if (i+1)%8==0:print((i+1)*4096,round(time.monotonic()-ts,1),'s',flush=True)
def naive():
    records=choose()
    pairs=sorted(set((r[label],r['q']) for r in records for label in ('a','b')))
    pairs.extend((code,q) for code in (0,MASK) for q in [17,284])
    payload=''.join('%d %d\n'%(s,q) for s,q in pairs).encode()
    report=sp.check_output([TEMP/'arm21',WEIGHTS,'naive'],input=payload)
    with (RESULT/'naive.txt').open('xb') as out:out.write(report)
    bad=[]
    for line in report.splitlines():
        code,q,y,guess,fold,*layers=map(int,line.split())
        ensure(y==fold and layers[:2]==[0,0],'cut')
        if y!=guess:bad.append((code,VOC[q],VOC[y],VOC[guess],layers))
    print(len(bad),'wrong of',len(pairs),'in selected witnesses',bad[:2],flush=True)
if __name__=='__main__':
    check()
    naive()
    checks()
