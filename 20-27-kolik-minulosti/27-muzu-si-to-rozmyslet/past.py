"""E27. Direct edit outcomes, then an independent partition by first event.
Order: current output, all one-position changes in reading order, then
pairs i<j in lexicographic order. The first outcome occupies bit zero."""
from pathlib import Path
import collections,itertools,struct,json,sys,zlib,hashlib
from array import array
HERE=Path(__file__).resolve().parent
E20=HERE.parent/'20-sest-bitu-minulosti'
E21=HERE.parent/'21-ktery-okamzik-zmizel'
E24=HERE.parent/'24-kdy-zmizela-minulost'
E25=HERE.parent/'25-poradi-udalosti'
E26=HERE.parent/'26-jeden-okamzik'
OUT=HERE/'results';BUILD=HERE/'build'
SOURCE=E24/'results/and-farmer.u16'
ROM=HERE/'answer.e27'
BOOK=HERE/'once.e27'
sys.path.insert(0,str(E20))
from common import load,rows,digest,ensure,P,VOC,save,write_row
N=1<<18
START=range(1,19)
def flip(j):return 1<<(18-j)
ONE=tuple(flip(j) for j in START)
PAIRS=list(itertools.combinations(START,2))
OFF=(0,)+ONE+tuple(flip(i)|flip(j) for i,j in PAIRS)
STRIDE=22
def raw():
    ensure(sys.byteorder=='little' and digest(HERE/'PLAN.md')==(HERE/'PLAN.sha256').read_text().split()[0],'plan')
    ensure(digest(SOURCE)==load(E25/'results/orders.json')['source_sha256'],'source agreement')
    ids=memoryview(SOURCE.read_bytes()).cast('H')
    ensure(len(ids)==N and set(ids)=={284,364},'ID domain')
    return bytes(int(v==364) for v in ids)

def preserve(path,data,write):
    if write and not path.exists():
        with path.open('xb') as f:f.write(data)
    ensure(path.read_bytes()==data,path.name)

def pack_truth(y):
    # A single bit for each of the 262144 possible switch configurations.
    buf=bytearray(N//8)
    for i,b in enumerate(y):buf[i>>3]|=b<<(i&7)
    return bytes(buf)

def direct(y):
    # Exactly compare 172-bit vectors, no threshold or digest equivalence.
    out=bytearray(N*STRIDE)
    for bit,d in enumerate(OFF):
        j=bit>>3;m=1<<(bit&7)
        for x in range(N):
            if y[x^d]:out[x*STRIDE+j]|=m
    return bytes(out)

def classes(data):
    short={};wide={};first=[];second=[]
    tags=array('H');labels=array('I')
    for s,k in enumerate(range(0,len(data),STRIDE)):
        row=data[k:k+STRIDE]
        u=int.from_bytes(row[:3],'little')&0x7ffff
        a=short.setdefault(u,len(short))
        if a==len(first):first.append(s)
        tags.append(a)
        b=wide.setdefault(row,len(wide))
        if b==len(second):second.append(s)
        labels.append(b)
    return list(short),tags,first,labels,second

def refine(previous,expected):
    # Independent first-event criterion. After action j, all the old
    # rights except the one spent still have to be honored.
    group={}
    for i,u in enumerate(previous):
        key=(u,)+tuple(previous[i^d] for d in ONE)
        ensure(group.setdefault(key,len(group))==expected[i],'refinement')
    return len(group)

def proof(y,table,info):
    code,tags,first,two,second=info
    ensure(len(OFF)==172 and len(set(OFF))==172 and len(table)==N*STRIDE,'shape')
    n=refine(y,tags);m=refine(tags,two)
    ensure((n,m)==(10832,134948),'observed equivalence')
    # A one-edit witness whose two history words agree at the edited place.
    a,b=513,2571
    ensure(a&b&1 and [y[a],y[b],y[a^1],y[b^1]]==[1,1,0,1],'box')
    ensure(tags[a]!=tags[b],'one edit')
    # Two histories one bit apart. Both have the same current and
    # single-edit answers, but a common pair of edits will separate them.
    for a in range(N):
        b=a^1
        if tags[a]==tags[b] and two[a]!=two[b]:break
    else:raise RuntimeError('no witness')
    i,j=next((i,j) for i,j in PAIRS if y[a^flip(i)^flip(j)]!=y[b^flip(i)^flip(j)])
    places=[i,j]
    dist=[a,b,a^flip(i),b^flip(i),a^flip(i)^flip(j),b^flip(i)^flip(j)]
    ensure([y[q] for q in dist[:4:2]]==[y[q] for q in dist[1:4:2]] and y[dist[4]]!=y[dist[5]],'fork')
    # Two answer-changing neighbors that require different next actions.
    a0=512
    flips=[j for j in START if y[a0^flip(j)]!=y[a0]]
    d,e=18,16
    u,v=a0^flip(d),a0^flip(e)
    ensure(d in flips and e in flips and tags[u]!=tags[v],'lamp')
    k=next(i for i in START if y[u^flip(i)]!=y[v^flip(i)])
    lamp=dict(start=a0,places=[d,e],after=[u,v],distinguish=k,ends=[u^flip(k),v^flip(k)])
    # One missing high bit, with identical answer before the question.
    for t in range(8192,n):
        if (code[t]^code[t&8191])&1==0:break
    else:raise RuntimeError('no truncated witness')
    j0=next(h for h in START if (code[t]^code[t&8191])>>h&1)
    # If two distinct histories could agree under *every* further edit
    # then the difference would be a nonzero translation period.
    hits=sum(y)
    ensure(hits==138139 and hits%2==1,'odd cardinality')
    # Check every ordered pair as well as the symmetric reduction.
    where={(i,j):19+k for k,(i,j) in enumerate(PAIRS)}
    for i in START:
        for j in START:
            z=0 if i==j else where[tuple(sorted((i,j)))]
            ensure(OFF[z]==flip(i)^flip(j),'commuting edits')
    hist=collections.Counter()
    for x,q in enumerate(tags):
        v=code[q];hist[sum(((v>>j)^v)&1 for j in START)]+=1
        ensure(v&1==y[x],'current')
    return dict(sources=N,had=hits,was=N-hits,answer_ids=[284,364],source_sha256=digest(SOURCE),
        classes=[2,n,m,N],widths=[1,(n-1).bit_length(),(m-1).bit_length(),18],
        one_fork=dict(histories=[513,2571],place=18,after=[512,2570],tags=[tags[513],tags[2571]]),
        two_fork=dict(histories=[a,b],prefix_class=tags[a],places=places,
                      path=dist,bits=[y[z] for z in dist]),
        lamp=lamp,
        cut=dict(tags=[t,t&8191],start=[first[t],first[t&8191]],place=j0),
        max_size=[max(collections.Counter(v).values()) for v in (y,tags,two)],
        changed_answer_neighbors=[hist[k] for k in range(19)],
        payload_bytes=[N//8,3*n],one_table_compatible=all(0<=v<1<<19 for v in code))

def solve(write=False):
    if write:OUT.mkdir(exist_ok=True)
    y=raw();all_rows=direct(y);info=classes(all_rows)
    book=b''.join(u.to_bytes(3,'little') for u in info[0])
    preserve(ROM,pack_truth(y),write)
    preserve(BOOK,book,write)
    report=proof(y,all_rows,info)
    path=OUT/'proof.json'
    if write and not path.exists():save(path,report)
    ensure(load(path)==report,'recorded proof')
    return y,all_rows,info,report
if __name__=='__main__':print(solve('--record' in sys.argv)[3])
