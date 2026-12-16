"""All 18-bit histories, fixed ordered pair (268,1777). No adaptive choice of the extension."""
from choices import *
from collections import defaultdict
EXTRA=(268,1777)
NEW=OUT/'and-farmer.u16'
def measure():
    sys.path.insert(0,str(E21))
    from study import run,TEMP
    from residual import compact
    import time
    TEMP.mkdir(exist_ok=True)
    if not (TEMP/'few').exists():compact()
    start=time.monotonic()
    data=bytearray()
    for i in range(64):
        block=run(range(i*4096,(i+1)*4096),[EXTRA],workers=1,compact=True)
        data.extend(block)
        if i%4==3:print(i+1,len(data)//2,round(time.monotonic()-start,1),'s',flush=True)
    ensure(len(data)==2<<18,'size')
    if NEW.exists():ensure(NEW.read_bytes()==data,'new model replay')
    else:
        with NEW.open('xb') as f:f.write(data)

def checked_extra():
    ensure(digest(HERE/'ONE-MORE-PLAN.md')==(HERE/'ONE-MORE-PLAN.sha256').read_text().split()[0],'plan B')
    p=E21/'results'
    qs=load(p/'pairs32.json')['queries']
    i=qs.index(list(EXTRA))
    fresh=NEW.read_bytes()
    ids=memoryview(fresh).cast('H')
    ensure(len(ids)==1<<18 and max(ids)<2048,'shape')
    for j in range(42):
        block=zlib.decompress((p/'pairs32'/('%06x.z'%j)).read_bytes())
        vec=memoryview(block).cast('H')
        ensure(vec[i::32]==ids[j*4096:(j+1)*4096],'independent overlap')
    ensure([ids[x] for x in [9146,140218]]==[364,284],'initial fork')
    return ids

def refine(old,extra):
    labels=[None]*19;prefix=[None]*19;edges=[None]*19
    def number(seq):
        assigned={};unique=[];index=array('I')
        for s,row in enumerate(seq):
            if row not in assigned:assigned[row]=len(assigned);unique.append(s)
            index.append(assigned[row])
        return index,unique,list(assigned)
    labels[18],prefix[18],edges[18]=number(zip(old[18],extra))
    for k in reversed(range(18)):
        below=labels[k+1]
        labels[k],prefix[k],edges[k]=number(zip(below[::2],below[1::2]))
    return labels,prefix,edges

def audit_refinement(old,extra,labels,edges):
    counts=[];per=[];hist=[];examples=[]
    # Independent bytewise check. The first 62 outputs were already
    # completely checked. A pair of entire response arrays is sufficient.
    raw=extra.tobytes()
    for k in range(19):
        members=[{} for _ in range(max(old[k])+1)]
        flat={};width=2<<(18-k)
        for i,(before,after) in enumerate(zip(old[k],labels[k])):
            row=raw[i*width:(i+1)*width]
            canonical=(before,row)
            idx=flat.setdefault(canonical,len(flat))
            ensure(idx==after,('refinement',k,i))
            members[before].setdefault(after,i)
        ensure(len(flat)==len(edges[k]),'width')
        counts.append(len(flat))
        h=Counter(map(len,members))
        per.append((max(h)-1).bit_length())
        hist.append({str(n):h[n] for n in sorted(h)})
        j=max(range(len(members)),key=lambda t:len(members[t]))
        examples.append(dict(k=k,old=j,prefixes=list(members[j].values())))
    profile=Counter(extra)
    return dict(added_query=list(EXTRA),histories=len(extra),overlap=42*4096,
                responses={str(k):v for k,v in sorted(profile.items())},
                counts=counts,widths=[(x-1).bit_length() for x in counts],total=sum(counts),
                with_time=(max(counts)-1).bit_length(),without_time_ready=(sum(counts)-1).bit_length(),
                extra_bits_given_old=per,multiplicities=hist,samples=examples)

def compute():
    data=inputs()
    old,prefix,acts=backward(data)
    extra=checked_extra()
    labels,rep,edges=refine(old,extra)
    report=audit_refinement(old,extra,labels,edges)
    return report,labels,rep,edges,old

def main():
    if '--measure' in sys.argv:measure()
    report,*_=compute()
    p=OUT/'one-more.json'
    if not p.exists():save(p,report)
    ensure(report==load(p),'replay')
    for key in ('responses','counts','widths','total','with_time','without_time_ready','extra_bits_given_old'):
        print(key,report[key])
    for i in range(13,19):print(i,report['multiplicities'][i],str(report['samples'][i])[:180])
if __name__=='__main__':main()
