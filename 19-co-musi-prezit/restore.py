"""Rebuild from file on either ISA. No original transcript enters these decoders."""
from common import ensure,packed
from codec import recipe,from_other
from oracle import inference

def segment_end(r,pos):
    return min(next((i for i in r.corrections if i>pos),r.n),pos+240)

def apply(r,ids,new):
    stop=len(ids)-1+len(new)
    ensure(new and stop<=r.n,'generated range')
    ids.extend(new)
    if stop in r.corrections:
        ids[-1]=from_other(r.corrections[stop],ids[-1])

def on_mac(data):
    r=recipe(data)
    ids=r.literals.copy()
    while len(ids)<=r.n:
        count=segment_end(r,len(ids)-1)-(len(ids)-1)
        apply(r,ids,inference('G',ids,count))
    r.check(ids)
    return ids

def on_node(c,data):
    r=recipe(data)
    ids=r.literals.copy()
    start=c.replay(ids[:-1],4)
    tx=24+len(packed(ids[:-1]))
    rx=48
    cycles=start['cycles']
    pkg_nj=round(start['pkg_uj']*1000)
    calls=1
    while len(ids)<=r.n:
        count=segment_end(r,len(ids)-1)-(len(ids)-1)
        stream=c.burst(ids[-1],count)
        apply(r,ids,[t[0] for t in stream])
        cycles+=sum(t[1] for t in stream)
        pkg_nj+=sum(t[3] for t in stream)
        calls+=1
        tx+=24
        rx+=48*len(stream)
    r.check(ids)
    return ids,dict(tx=tx,rx=rx,calls=calls,cycles=cycles,pkg_nj=pkg_nj)
