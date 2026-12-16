"""Post-plan witnesses. Every output is checked against an independent live reply."""
from itertools import combinations
from common import ROOT,UP,RESULTS,PROBES,VOC,save,read_json,ensure,old_decode,connect,close,wipe
from oracle import cmd,batch,inference

def visible(ids):
    return ''.join(VOC[t] for t in ids)

def splits(ids):
    # Split exactly one non-final ID into two. Raw vocabulary keys are ByteLevel symbols.
    v=read_json(UP/'tokenizer.json')['model']['vocab']
    lookup={i:s for s,i in v.items()}
    for j in range(1,len(ids)-1):
        word=lookup[ids[j]]
        for k in range(1,len(word)):
            a,b=word[:k],word[k:]
            if a in v and b in v and min(v[a],v[b])>=4:
                p=ids[:j]+[v[a],v[b]]+ids[j+1:]
                ensure(visible(p)==visible(ids) and visible(p).isascii(),"text equality")
                yield p

def same_text():
    story=old_decode((ROOT/'reference/1-mac.e18').read_bytes())
    for n in [20,19,17,14,12,10,9,8,7,6,5]+list(range(21,46)):
        src=story[:n]
        choices=list(splits(src))
        preds=batch([cmd('G',c,8) for c in choices])
        alts=[list(map(int,p.split())) for p in preds]
        pairs=[(i,j) for i,j in combinations(range(len(choices)),2) if alts[i][0]!=alts[j][0]]
        if pairs:
            i,j=max(pairs,key=lambda pair:sum(len(VOC[alts[ix][0]]) for ix in pair))
            return dict(text=visible(src),original=src,choices=[choices[i],choices[j]],future=[alts[i],alts[j]])
    raise RuntimeError("no text witness")

def late():
    w=read_json(RESULTS/'witness.json')
    xs=w['xs']
    full=[inference('G',[0,x],254) for x in xs]
    ensure(full[0]==full[1] and len(full[0])==254,'common continuation')
    mat=[list(map(int,v.split())) for v in batch([cmd('D',[0,x],len(PROBES),PROBES) for x in xs])]
    ensure(all(len(a)==253*len(PROBES) for a in mat),'depths')
    diff=[i for i,(u,v) in enumerate(zip(*mat)) if u!=v]
    ensure(len(diff)>0,'late witness')
    i=diff[-1]
    t,q=divmod(i,len(PROBES))
    return dict(xs=xs,future=full[0],grid=mat,count=len(diff),last=t,probe=PROBES[q],answers=[a[i] for a in mat])

def run_on(c,ids,count):
    wipe(c)
    c.replay(ids[:-1],4)
    out=[]
    pending=ids[-1]
    while len(out)<count:
        stream=c.burst(pending,min(240,count-len(out)))
        out.extend(r[0] for r in stream)
        pending=out[-1]
        if pending==1:break
    return out

def live():
    w=read_json(RESULTS/'witness.json')
    d=read_json(RESULTS/'depth.json')
    s=read_json(RESULTS/'same_text.json')
    c=connect()
    try:
        replies=[]
        for i,x in enumerate(d['xs']):
            generated=run_on(c,[0,x],254)
            ensure(generated==d['future'],'254 outputs')
            first=run_on(c,[0,x,w['probe']],1)[0]
            ensure(first==w['answers'][i],'early')
            late=run_on(c,[0,x]+generated[:d['last']]+[d['probe']],1)[0]
            ensure(late==d['answers'][i],'late')
            out=run_on(c,s['choices'][i],8)
            ensure(out==s['future'][i],'same visible prompt')
            replies.append(dict(x=x,free=generated,first=first,late=late,text=out))
        save(RESULTS/'physical_witness.json',replies)
    finally:
        close(c)

if __name__=='__main__':
    import sys
    if '--live' in sys.argv:
        live()
        print('Hardware witnesses matched.')
    else:
        s=same_text()
        save(RESULTS/'same_text.json',s)
        print(s['text'],s['choices'],[visible(x) for x in s['future']],flush=True)
        d=late()
        save(RESULTS/'depth.json',d)
        print(d['count'],d['last'],VOC[d['probe']],[VOC[t] for t in d['answers']])
