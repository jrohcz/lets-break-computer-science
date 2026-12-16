"""A replay file for a known greedy rule. The last visible ID is still pending."""
import math
import struct
import zlib
from dataclasses import dataclass
from common import CRC, ensure

MAGIC=b'E19\x01'
HEADER=struct.Struct('<4sI4B')
TAIL=struct.Struct('<I')
BASE=2047

def rank_subset(indices):
    # Subsets of {0,...,m-1} ordered by their largest differing member.
    return sum(math.comb(x,i) for i,x in enumerate(indices,1))

def unrank_subset(m,k,rank):
    ensure(0<=k<=m and 0<=rank<math.comb(m,k),'subset rank')
    out=[]
    x=m-1
    for i in range(k,0,-1):
        while math.comb(x,i)>rank:
            x-=1
        out.append(x)
        rank-=math.comb(x,i)
        x-=1
    ensure(rank==0,'unrank remainder')
    return out[::-1]

def choices(n,j,k,end):
    ensure(0<=j<=n<=255 and 0<=k<=n-j,'lengths')
    if not k:
        ensure(end==j,'empty corrections')
        return 1
    ensure(j+k<=end<=n,'end position')
    return math.comb(end-j-1,k-1)*BASE**k

def history_bytes(history):
    return struct.pack('<%dH'%len(history),*history)

def as_other(actual,guess):
    ensure(actual!=guess,'not an exception')
    return actual-int(actual>guess)

def from_other(symbol,guess):
    ensure(0<=symbol<BASE and 0<=guess<2048,'token range')
    return symbol+int(symbol>=guess)

def compress(ids,predictions,j):
    n=len(ids)-1
    ensure(n>=0 and ids[0]==0 and len(predictions)==n,'source')
    ensure(all(0<=i<2048 for i in ids) and all(0<=i<2048 for i in predictions),'vocabulary')
    ensure(0<=j<=n<=255,'split')
    events=[i for i in range(j+1,n+1) if ids[i]!=predictions[i-1]]
    end=events[-1] if events else j
    k=len(events)
    radix=choices(n,j,k,end)
    rank=rank_subset([i-j-1 for i in events[:-1]])
    for i in events:
        rank=rank*BASE+as_other(ids[i],predictions[i-1])
    ensure(rank<radix,'rank overflow')
    literals=sum(ids[i]<<(11*(i-1)) for i in range(1,j+1))
    value=literals | (rank<<(11*j))
    bits=11*j+(radix-1).bit_length()
    body=HEADER.pack(MAGIC,CRC,n,j,k,end)+value.to_bytes((bits+7)//8,'little')
    # Both the encoded file and the recovered ID sequence must agree.
    return body+TAIL.pack(zlib.crc32(body+history_bytes(ids)))

@dataclass
class Recipe:
    n:int
    j:int
    literals:list
    corrections:dict
    bits:int
    data:bytes

    def check(self,history):
        ensure(len(history)==self.n+1,'recovered length')
        checksum=zlib.crc32(self.data[:-4]+history_bytes(history))
        ensure(TAIL.unpack(self.data[-4:])[0]==checksum,'recovered transcript checksum')

def recipe(data):
    ensure(len(data)>=16,'header')
    magic,crc,n,j,k,end=HEADER.unpack_from(data)
    ensure((magic,crc)==(MAGIC,CRC),'version or model')
    radix=choices(n,j,k,end)
    bits=11*j+(radix-1).bit_length()
    ensure(len(data)==16+(bits+7)//8,'file length')
    value=int.from_bytes(data[HEADER.size:-4],'little')
    literals=[0]+[(value>>(11*i))&2047 for i in range(j)]
    rank=value>>(11*j)
    ensure(rank<radix,'noncanonical code')
    reverse=[]
    for _ in range(k):
        rank,d=divmod(rank,BASE)
        reverse.append(d)
    events=[]
    if k:
        events=[j+1+x for x in unrank_subset(end-j-1,k-1,rank)]+[end]
    return Recipe(n,j,literals,dict(zip(events,reversed(reverse))),bits,data)

def variants(ids,pred):
    return [compress(ids,pred,j) for j in range(len(ids))]

def best_split(blobs):
    return min(range(len(blobs)),key=lambda j:(len(blobs[j]),-j))
