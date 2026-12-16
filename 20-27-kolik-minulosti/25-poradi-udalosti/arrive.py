"""Build a serial receiver from the observed bit alone. Each machine uses
one fixed public schedule, and one of two forms of persistent state."""
from orders import *
SCHEDULES=('natural','best_sum_at_best_peak','smallest_sum')
def ids_for(order):
    ensure(sorted(order)==NATURAL,'permutation')
    idx=[0]
    for i in reversed(order):
        d=bit(i)
        idx.extend([a|d for a in idx])
    return idx

def pack(s,order):
    result=0
    for i in order:result=(result<<1)|int(bool(s&bit(i)))
    return result

def layout(order,signal):
    idx=ids_for(order)
    truth=bytes(int(signal[i]==364) for i in idx)
    ids=[None]*19;edges=[None]*19
    ids[18]=array('H',iter(truth))
    edges[18]=[(0,0),(1,1)]
    for k in reversed(range(18)):
        below=ids[k+1]
        rows={};v=array('H')
        for pair in zip(below[::2],below[1::2]):v.append(rows.setdefault(pair,len(rows)))
        ids[k]=v;edges[k]=list(rows)
    starts=[0]
    for a in edges:starts.append(starts[-1]+len(a))
    return ids,edges,starts,truth

def plain(order,signal,counts):
    labels,edges,start,truth=layout(order,signal)
    # Independent bytewise check, no transition-based equality.
    s=0
    for k in range(19):
        width=1<<(18-k)
        h={}
        if k==18:h={b'\0':0,b'\1':1}
        for i in range(1<<k):
            row=truth[width*i:width*(i+1)]
            ensure(labels[k][i]==h.setdefault(row,len(h)),'full remaining behavior')
        ensure(counts[s]==len(h)==len(edges[k]),('cut',s,k))
        if k<18:s|=bit(order[k])
    return labels,edges,start,truth

def store_rom(order,edges,off):
    raw=bytearray(struct.pack('<4s18B20H',b'R25\x01',*order,*off))
    for k,layer in enumerate(edges):
        for a,b in layer:
            base=off[min(k+1,18)]
            raw.extend(struct.pack('<HH',a+base,b+base))
    ensure(len(raw)==62+4*off[-1],'size')
    return bytes(raw)

def example_change(truth,base):
    different=[i for i,(a,b) in enumerate(zip(truth,base)) if a!=b]
    if not different:return dict(errors=0)
    i=min(different,key=lambda v:(bin(v).count('1'),v))
    return dict(errors=len(different),sequence_int=i,right=364 if truth[i] else 284,wrong=364 if base[i] else 284)

def audit(write=False):
    data=words()
    report=load(OUT/'orders.json')
    counts=memoryview((OUT/'cuts.u16').read_bytes()).cast('H')
    variants=[];base=None
    for name in SCHEDULES:
        order=report[name]['order']
        labels,edges,off,truth=plain(order,data,counts)
        ensure(off[-1]==report[name]['total'],'width')
        raw=store_rom(order,edges,off)
        if base is None:base=truth
        neg=example_change(truth,base)
        if name!='natural':ensure(neg['errors']>0,'wrong order control')
        f=HERE/(name+'.e25')
        if write and not f.exists():
            with f.open('xb') as out:out.write(raw)
        ensure(raw==f.read_bytes(),'ROM')
        variants.append(dict(name=name,bytes=len(raw),states=off[-1],sha256=hashlib.sha256(raw).hexdigest(),
                             full_replays=len(truth),negative=neg))
    dst=OUT/'serial.json'
    if write and not dst.exists():save(dst,variants)
    ensure(load(dst)==variants,'serial')
    print(variants)

if __name__=='__main__':audit(True)
