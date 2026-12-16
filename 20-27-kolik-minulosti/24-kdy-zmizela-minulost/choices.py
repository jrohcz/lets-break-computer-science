"""E24. Exactly the 62 measured single-step continuations, no model evaluation."""
from pathlib import Path
import sys,struct,hashlib,zlib,json
from array import array
from collections import Counter
import itertools
HERE=Path(__file__).resolve().parent
OUT=HERE/'results'
BUILD=HERE/'build'
E21=HERE.parent/'21-ktery-okamzik-zmizel'
E20=HERE.parent/'20-sest-bitu-minulosti'
sys.path.insert(0,str(E20))
from common import load,rows,digest,ensure,P,VOC,save,write_row
WIDTH=124
MAGIC=b'F24\x01'
RULES=HERE/'choices.e24'
QUESTIONS=[q for _,q in load(E21/'results/single.json')['queries']]
def inputs():
    ensure(sys.byteorder=='little' and array('H').itemsize==2,'u16 host')
    ensure(digest(HERE/'PLAN.md')==(HERE/'PLAN.sha256').read_text().split()[0],'plan')
    ensure(len(QUESTIONS)==len(set(QUESTIONS))==62 and QUESTIONS==sorted(QUESTIONS),'q')
    ensure(all(t==65535 for t,q in load(E21/'results/single.json')['queries']),'single')
    data=b''.join((E21/'results/single'/('%06x.u16'%(i<<12))).read_bytes() for i in range(64))
    ensure(len(data)==(1<<18)*WIDTH and max(memoryview(data).cast('H'))<2048,'shape')
    return data

def group(rows):
    # Assign the local number of first encounter, retaining one witness.
    mapping={};representatives=[];number=array('H')
    for i,x in enumerate(rows):
        if x not in mapping:
            mapping[x]=len(mapping)
            representatives.append(i)
        number.append(mapping[x])
    return number,representatives,list(mapping.keys())

def backward(data):
    ids=[None]*19;prefix=[None]*19;acts=[None]*19
    ids[18],prefix[18],acts[18]=group(data[i:i+WIDTH] for i in range(0,len(data),WIDTH))
    for k in reversed(range(18)):
        below=ids[k+1]
        ids[k],prefix[k],acts[k]=group(zip(below[::2],below[1::2]))
    return ids,prefix,acts

def direct(data,ids,acts):
    # Separate independent construction. Compare the ENTIRE ordered set
    # of possible future responses after each prefix as bytes. No digest.
    counts=[]
    for k in range(19):
        width=WIDTH<<(18-k)
        labels={}
        for s in range(1<<k):
            history=data[s*width:(s+1)*width]
            idx=labels.setdefault(history,len(labels))
            ensure(ids[k][s]==idx,('future',k,s))
        ensure(len(labels)==len(acts[k]),('partition',k))
        counts.append(len(labels))
    return counts

def witness_for(a,b,k,data):
    # Complete the same choices on both sides. Prefer ordinary word pieces.
    width=WIDTH<<(18-k)
    left=data[a*width:(a+1)*width]
    right=data[b*width:(b+1)*width]
    if left==right:return None
    options=[]
    for idx,(x,y) in enumerate(zip(memoryview(left).cast('H'),memoryview(right).cast('H'))):
        if x==y:continue
        trail,i=divmod(idx,62)
        q=QUESTIONS[i]
        def good(v):
            word=VOC[v]
            return word.startswith(' ') and word.strip().isalpha() and len(word)>2
        quality=(int(not good(q)),int(not good(x))+int(not good(y)),trail,q)
        options.append((quality,dict(tail=trail,question=q,left_id=x,right_id=y)))
    return min(options,key=lambda item:item[0])[1]

def examples(data,ids,prefix,acts):
    def pair(k,a,b):
        x=ids[k][a];y=ids[k][b]
        return dict(k=k,a=a,b=b,left=x,right=y,
                    next_left=list(acts[k][x]),next_right=list(acts[k][y]),
                    distinction=witness_for(a,b,k,data))
    def score(p):
        r=p['distinction']
        def token(v):return VOC[v].startswith(' ') and VOC[v].strip().isalpha() and len(VOC[v])>2
        return (int(not token(r['question'])),sum(not token(r[v]) for v in ['left_id','right_id']),
                bin(p['a']^p['b']).count('1'),bin(p['a']).count('1'),p['a'],p['b'])
    # Two distinct local numbers alias when the highest bit is removed.
    k=17
    options=[]
    for x in range(len(acts[k])-(1<<15)):
        y=x+(1<<15)
        if any(s==t for s,t in zip(acts[k][x],acts[k][y])):
            options.append(pair(k,prefix[k][x],prefix[k][y]))
    if not options:options.append(pair(k,prefix[k][0],prefix[k][1<<15]))
    lost=min(options,key=score)
    # A single past decision matters for one future choice but not the other.
    # Look at earlier decisions first, with same public text on every path.
    candidates=[]
    for size in range(4):
        for bits in itertools.combinations(range(k),size):
            a=sum(1<<i for i in bits)
            for i in range(k):
                b=a^(1<<i)
                if a>b:continue
                l=acts[k][ids[k][a]];r=acts[k][ids[k][b]]
                if (l[0]==r[0])!=(l[1]==r[1]):candidates.append(pair(k,a,b))
        if candidates:break
    ensure(candidates,'no fork')
    fork=min(candidates,key=score)
    j=next(i for i,t in enumerate(acts) if len(t)<1<<i)
    first=[]
    for s,x in enumerate(ids[j]):
        t=prefix[j][x]
        if t!=s:first.append(pair(j,t,s))
    end=pair(17,prefix[17][0],prefix[17][len(acts[17])-1])
    return dict(high_bit=lost,single_event=fork,first_merges=first,sample=end)

def table(acts):
    ends=[memoryview(y).cast('H') for y in acts[18]]
    choices=[sorted(set(v)) for v in zip(*ends)]
    ensure([len(q) for q in choices]==[3]+[2]*61,'alphabet')
    starts=[0]
    for layer in acts:starts.append(starts[-1]+len(layer))
    ensure(starts[13]==8191 and starts[18]==173957 and starts[19]==201684,'state counts')
    raw=bytearray(struct.pack('<4sI20I',MAGIC,62,*starts))
    for q,yy in zip(QUESTIONS,choices):
        raw.extend(struct.pack('<4H',q,*yy,*([65535]*(3-len(yy)))))
    ensure(len(raw)==584,'header')
    for k in range(13,18):
        for y in acts[k]:raw.extend(struct.pack('<HH',*y))
    ensure(len(raw)%8==0,'aligned exit words')
    for row in ends:
        value=choices[0].index(row[0])
        for j in range(1,62):value|=choices[j].index(row[j])<<(j+1)
        raw.extend(struct.pack('<Q',value))
    return bytes(raw)

def compile24():
    data=inputs()
    ids,prefix,acts=backward(data)
    counts=direct(data,ids,acts)
    cases=examples(data,ids,prefix,acts)
    blob=table(acts)
    report=dict(counts=counts,widths=[(n-1).bit_length() for n in counts],
        with_time=(max(counts)-1).bit_length(),without_time_ready=(sum(counts)-1).bit_length(),
        total=sum(counts),inputs=1<<18,outputs=len(data)//2,proof=cases,
        rules=dict(bytes=len(blob),header=584,transitions=4*sum(counts[13:18]),exit_words=8*counts[18],
                   sha256=hashlib.sha256(blob).hexdigest(),crc32=zlib.crc32(blob)))
    return report,blob,ids,prefix,acts

def describe(report):
    print(report['counts'],report['total'])
    print(report['widths'],report['with_time'],report['without_time_ready'])
    print(report['rules'])
    for name in ('high_bit','single_event'):
        r=report['proof'][name];w=r['distinction']
        print(name,r,tuple(VOC[w[k]] for k in ('question','left_id','right_id')))
    print('first merges',report['proof']['first_merges'])

def main():
    report,blob,*_=compile24()
    p=OUT/'counts.json'
    if not p.exists():save(p,report)
    if not RULES.exists():
        with RULES.open('xb') as f:f.write(blob)
    ensure(load(p)==report and RULES.read_bytes()==blob,'repeat')
    describe(report)
if __name__=='__main__':main()
