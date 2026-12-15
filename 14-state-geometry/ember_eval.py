"""Transfer of read thresholds only. No raw-data execution or device writes."""
import csv, math, hashlib, json
from pathlib import Path
from statistics import mean
from geometry import export
def raw(chip):
    f=Path('ember/chip%d.csv'%chip)
    assert hashlib.sha256(f.read_bytes()).hexdigest()==['e70d1ada0327b1b341f1d020f87d475f9747bf8337ad62f9059ab5ab95865e2f','4d0262be65431b60a67f74129845a852f897a5bdb178eeb99ef226c8de82d5d0'][chip-1]
    d=[[] for _ in range(60)]
    seen=set()
    with f.open() as src:
        for t,a,h in list(csv.reader(src))[1:]:
            w=int(t)
            assert w==int(a)%60 and a not in seen
            seen.add(a)
            vals=list(bytes.fromhex(h))
            assert len(vals)==16
            d[w].append(vals)
    assert len(seen)==1024
    return d

def flatten(chip,w):return [z for r in chip[w] for z in r]

def plan(chip,q):
    starts=[(2*i*59+(q-1))//(2*(q-1)) for i in range(q)]
    centers=[mean(flatten(chip,w)) for w in starts]
    cuts=[(x+y)/2 for x,y in zip(centers,centers[1:])]
    assert cuts==sorted(cuts)
    return dict(starts=starts,centers=centers,cuts=cuts)

def assess(chip,spec,k):
    cuts=spec['cuts']
    events=[]
    conf=[]
    for i,w in enumerate(spec['starts']):
        counts=[0]*len(spec['starts'])
        affected=[]
        for vals in chip[w]:
            bad=0
            for z in vals:
                pred=sum(z>=c for c in cuts)
                counts[pred]+=1
                bad+=int(pred!=i)
            affected.append(bad)
        conf.append(counts)
        events.append(dict(chip=k,q=len(counts),label=i,start=w,readings=sum(counts),
                           errors=sum(affected),groups=len(affected),hit_groups=sum(c>0 for c in affected),
                           max_errors_in_group=max(affected),rate=sum(affected)/sum(counts)))
    n=sum(d['readings'] for d in events)
    m=sum(d['groups'] for d in events)
    bad=sum(d['errors'] for d in events)
    hits=sum(d['hit_groups'] for d in events)
    return events,conf,dict(chip=k,q=len(conf),errors=bad,n=n,macro=mean(d['rate'] for d in events),
                         worst=max(d['rate'] for d in events),hit_groups=hits,groups=m,
                         iid_group_95_upper_if_zero=1-0.05**(1/m) if not hits else '')
def main():
    one=raw(1)
    spec={q:plan(one,q) for q in (2,3,4,8)}
    Path('results/ember_cuts.json').write_text(json.dumps(spec,indent=2)+'\n')
    rows,summary,counts=[],[],{}
    for k,c in enumerate([one,raw(2)],1):
        for q,p in spec.items():
            detail,m,r=assess(c,p,k)
            counts[str(k)+'_'+str(q)]=m
            rows.extend(detail)
            summary.append(r)
    export(rows,'results/ember_detail.csv')
    export(summary,'results/ember.csv')
    Path('results/ember_confusion.json').write_text(json.dumps(counts,indent=2)+'\n')
    print(Path('results/ember.csv').read_text())
if __name__=='__main__':main()
