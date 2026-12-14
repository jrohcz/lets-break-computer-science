"""Exact construction of fixed per-level widths. Standard library only."""
import csv
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'noise'))
from support import cells,N

HEIGHT=N.bit_length()-1


def square(p):
    """Polynomial square via integer multiplication with no coefficient carries."""
    size=((sum(p)**2).bit_length()+7)//8
    word=int.from_bytes(b''.join(v.to_bytes(size,'little') for v in p),'little')
    raw=(word*word).to_bytes((2*len(p)-1)*size,'little')
    return [int.from_bytes(raw[i:i+size],'little') for i in range(0,len(raw),size)]


def fingerprint(seq):
    h=14695981039346656037
    for v in seq:
        h=((h^v)*1099511628211)%(1<<64)
    return h


def construct(base,keep,n=N):
    assert n>1 and not (n & (n-1))
    q=cells(n+1,base)
    s=cells(8**n,base)+(base==2)
    counts=[7,1]
    result=[]
    prev=path=0
    size=1
    while size<n:
        size*=2
        stored=max(0,cells(8**size,base)-keep) if size<n else s-q
        private=stored-2*prev
        assert private>=0
        path+=private
        prev=stored
        ways=square(counts)
        assert sum(ways)==sum(counts)**2
        if size<=256:
            assert ways==[sum(counts[i]*counts[k-i]
                              for i in range(max(0,k-size//2),min(k,size//2)+1))
                          for k in range(size+1)]
        denom=base**private
        counts=[(x+denom-1)//denom for x in ways]
        assert all(v>=1 for v in counts)
        result.append((base,size,private,stored,path,sum(counts),max(counts),
                       max(ways),fingerprint(counts)))
    return result,q


def main():
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow(['radix','people','private','below_header','path','labels',
                     'largest_class','largest_convolution','fingerprint'])
    for b,k in [(2,25),(5,9)]:
        rows,q=construct(b,k)
        other,_=construct(b,k-1)
        assert other[-1][5]>b**q>=rows[-1][5]
        for row in rows:
            assert row[6]<(1<<32) and row[7]<(1<<64)
            writer.writerow(row)
        print(f'radix={b} k={k-1} needs {other[-1][5]} labels (too many); '
              f'k={k} fits {rows[-1][5]}/{b**q} labels; '
              f'storage={rows[-1][3]+q}, query={q}, edit={rows[-1][4]+q}',file=sys.stderr)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main()
