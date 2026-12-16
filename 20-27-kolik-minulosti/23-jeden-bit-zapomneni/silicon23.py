"""Observe ordinary absolute requests, without an externally writable physical register."""
from old import *
from common import write_row,rows,digest
import bench22
import random,time
ID=0x23004001
def starting():
    a,b=load(OUT23/'before.json')
    rng=random.Random(920023)
    return [a['initial'],b['initial'],0,HI,LOW,HI|LOW]+[rng.getrandbits(64) for _ in range(10)]
def run():
    bench22.ID=ID
    c=live(40)
    info=[read(c,70,k) for k in range(6)]
    require(info[:3]==[ID,3999,8] and not raw(c),'fresh')
    print('live',info,flush=True)
    save(OUT23/'chip.json',dict(status=info,pxe=digest(BUILD23/'event23.pxe')))
    m=observed()
    def step(w,t):
        u=event(w,t)
        n=c.read(71,t,0)
        v=raw(c)
        require(n==pop(v^w) and n<=1 and u==v and read23(v)==t,(w,t,n,v,u))
        return v
    def series(w,sequence):
        trace=[]
        for t in sequence:
            w=step(w,t)
            pair=read(c,72,17,284)
            require(pair==m[t][13]+(m[t][280]<<11),'outputs')
            trace.append([w,pair])
        return trace
    with (OUT23/'merge.jsonl').open('x') as out:
        for i,w in enumerate(starting()):
            before=series(0,prepare(w))
            require(raw(c)==w,'prepare')
            trail=series(w,CLEAR)
            require(raw(c)==0,'merged')
            write_row(out,initial=w,pre=before,trail=trail)
            print('input',i,'weight',pop(w),'before last',trail[-2][0],'last',trail[-1][0],flush=True)
    rng=random.Random(920024)
    w=0
    order=[(s,t) for s in range(64) for t in range(64)];rng.shuffle(order)
    with (OUT23/'moves.jsonl').open('x') as out:
        for s,t in order:
            mid=step(w,s)
            w=step(mid,t)
            write_row(out,s=s,t=t,mid=mid,w=w)
    goals=list(range(64));rng.shuffle(goals)
    with (OUT23/'answers.jsonl').open('x') as out:
        for t in goals:
            w=step(w,t)
            y=[]
            for q in range(4,2048,2):
                v=read(c,72,q,q+1)
                y.extend([v&2047,v>>11])
            final=raw(c)
            write_row(out,t=t,w=w,y=y,after=final)
            require(y==m[t] and w==final,'matrix')
    last=series(w,CLEAR)
    require(not raw(c),'final')
    save(OUT23/'last.json',dict(start=w,trail=last))
    c.sock.close()
def verify():
    verify_old()
    data=load(OUT23/'chip.json')
    require(data['status'][:3]==[ID,3999,8] and data['pxe']==digest(BUILD23/'event23.pxe')==(OUT23/'pxe-event23.txt').read_text().split()[1],'image')
    require(load(OUT23/'proof.json')==evidence(),'algebra')
    m=observed()
    def track(w,seq,log):
        require(len(seq)==len(log),'trace')
        for t,(v,pair) in zip(seq,log):
            require(event(w,t)==v and pop(w^v)<=1 and read23(v)==t,'movement')
            require(pair==m[t][13]+(m[t][280]<<11),'response')
            w=v
        return w
    trials=rows(OUT23/'merge.jsonl')
    require([r['initial'] for r in trials]==starting(),'starts')
    for r in trials:
        s=r['initial']
        require(track(0,prepare(s),r['pre'])==s and track(s,CLEAR,r['trail'])==0,'all merged')
    for r,old in zip(trials[:2],load(OUT23/'before.json')):
        require([v[1] for v in r['trail']]==old['ids'],'same externally')
    require({r['trail'][-2][0] for r in trials}=={0,HI},'stop early')
    distances=[pop(a[0]^b[0]) for a,b in zip(trials[0]['trail'],trials[1]['trail'])]
    w=0
    movements=rows(OUT23/'moves.jsonl')
    require(len(movements)==len(set((r['s'],r['t']) for r in movements))==4096,'all pairs')
    for r in movements:
        require(event(w,r['s'])==r['mid'] and event(r['mid'],r['t'])==r['w'],'transition')
        w=r['w']
    cells=rows(OUT23/'answers.jsonl')
    require(len(cells)==64 and {r['t']:r['y'] for r in cells}==m,'complete')
    for r in cells:
        require(event(w,r['t'])==r['w']==r['after'],'reads')
        w=r['w']
    final=load(OUT23/'last.json')
    require(final['start']==w and track(w,CLEAR,final['trail'])==0,'final word')
    print('E23',len(trials),'starts, agreement from command',1+distances.index(0),', last',distances[-1],'end of replay',0)
    print('anchors',[(i,distances[i-1]) for i in [2,42,82,122,162,202,226,229,230]])
if __name__=='__main__':
    if '--live' in sys.argv:run()
    verify()
