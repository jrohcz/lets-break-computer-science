"""Exact finite partitions of a fixed family of prompts by allowed responses."""
from collections import defaultdict
from itertools import combinations
import json
import re
from common import PROBES, VOC, RESULTS, ensure, save
from oracle import batch,cmd

def table(native,device):
    lines=native.read_text().splitlines()
    rows=[json.loads(line) for line in device.read_text().splitlines()]
    ensure(len(lines)==len(rows)==2044,'matrix size')
    for x,line,row in zip(range(4,2048),lines,rows):
        a,b=line.split('|')
        k,*auto=map(int,a.split())
        forced=list(map(int,b.split()))
        ensure(k==row['x']==x and row['natural']==auto and row['answers']==forced,('different result',x))
        ensure(0<len(auto)<=8 and (len(auto)==8 or auto[-1]==1) and 1 not in auto[:-1],'natural EOS')
        ensure(len(forced)==16 and all(0<=t<2048 for t in auto+forced),'answer range')
    return rows

def partition(keys):
    codes={}
    for key in keys:
        codes.setdefault(key,len(codes))
    # One different past for each different response vector is a lower-bound witness.
    representatives=[None]*len(codes)
    class_id=[]
    for x,key in enumerate(keys,4):
        code=codes[key]
        class_id.append(code)
        if representatives[code] is None: representatives[code]=x
    ensure(all(keys[rep-4]==keys[i] for i,c in enumerate(class_id) for rep in [representatives[c]]),'decoding')
    return dict(classes=len(codes),bits=(len(codes)-1).bit_length(),
                representatives=representatives,code=class_id)

def analyze(rows):
    auto=[tuple(r['natural']) for r in rows]
    grid=[(r['natural'][0],*r['answers']) for r in rows]
    cert={}
    for name,pool,limit in [('auto',auto,8),('choice',grid,17)]:
        cert[name]=[partition([t[:k] for t in pool]) for k in range(1,limit+1)]
    # Post-plan search among subsets with the no-action response always included.
    best=[]
    for k in range(0,5):
        sets=[]
        for subset in combinations(range(1,17),k):
            count=len({(t[0],*(t[i] for i in subset)) for t in grid})
            sets.append((count,subset))
        count,subset=max(sets)
        best.append(dict(extra=k,subsets=len(sets),classes=count,probes=[PROBES[j-1] for j in subset]))
        if count>1024:break
    summary=dict(auto=[(p['classes'],p['bits']) for p in cert['auto']],
                 choice=[(p['classes'],p['bits']) for p in cert['choice']],
                 best=best,matched_ids=sum(len(t)+16 for t in auto),
                 retries=sum(r['repeat'] for r in rows))
    return cert,summary

def candidates(rows):
    groups=defaultdict(list)
    for r in rows:
        x=r['x']
        if re.fullmatch(' ?[A-Za-z]{2,}',VOC[x]) and len(r['natural'])==8:
            groups[tuple(r['natural'])].append(x)
    pairs=[]
    for xs in groups.values():
        for x,y in combinations(xs,2):
            a,b=rows[x-4]['answers'],rows[y-4]['answers']
            diff=[i for i in range(len(PROBES)) if a[i]!=b[i]]
            if not diff:continue
            def word(i):
                t=VOC[i]
                return int(t.startswith(' '))+int(t.strip().istitle())+int(len(t.strip())>=3)
            j=max(diff,key=lambda i:word(a[i])+word(b[i])+word(PROBES[i]))
            score=word(x)+word(y)+word(a[j])+word(b[j])+word(PROBES[j])
            pairs.append((score,x,y,j))
    ensure(bool(pairs),'no readable eight-step witness')
    return sorted(pairs,reverse=True)

def find_witness(rows):
    pairs=candidates(rows)
    generated={}
    seen=set()
    best=None
    for start in range(0,min(160,len(pairs)),16):
        group=pairs[start:start+16]
        xs=sorted({x for _,a,b,_ in group for x in (a,b)}-seen)
        seen.update(xs)
        for x,v in zip(xs,batch([cmd('G',[0,x],240) for x in xs])):
            generated[x]=list(map(int,v.split()))
        for score,x,y,j in group:
            u,v=generated[x],generated[y]
            common=0
            for a,b in zip(u,v):
                if a!=b:break
                common+=1
            done=(u==v and u[-1]==1)
            key=done,common,score
            if best is None or key>best[0]: best=key,x,y,j
        if best[0][0]:break
    key,x,y,j=best
    return dict(xs=[x,y],probe=PROBES[j],full_to_eos=key[0],common_count=key[1],
                future=[generated[x],generated[y]],examined=len(seen),
                answers=[rows[t-4]['answers'][j] for t in (x,y)])

if __name__=='__main__':
    rows=table(RESULTS/'native.txt',RESULTS/'answers.jsonl')
    cert,stats=analyze(rows)
    print(stats,flush=True)
    save(RESULTS/'partitions.json',cert)
    save(RESULTS/'classes.json',stats)
    witness=find_witness(rows)
    save(RESULTS/'witness.json',witness)
    print([VOC[x] for x in witness['xs']],witness['common_count'],witness['full_to_eos'],
          VOC[witness['probe']],[VOC[t] for t in witness['answers']])
