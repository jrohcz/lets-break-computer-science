"""Certify a maximum of 131, using only exact integer checks and a witness."""
import gzip
from itertools import permutations,combinations,product
import json
from small import CORE,FREE,HERE,maximum_small,words,reduced_graph,conflict

PERMS=list(permutations(range(3)))


def members(mask):
    while mask:
        yield (mask&-mask).bit_length()-1
        mask&=mask-1


def perm(word,p):
    return tuple(word[i] for i in p)


def verify():
    code=words(3)
    assert len(code)==131 and all(not conflict(x,y) for x,y in combinations(code,2))
    assert len(FREE)==2
    assert [maximum_small(k) for k in range(3)]==[1,3,9]
    # The deletion order can break symmetry. Adding back any permutations
    # of surviving words is safe for proving an upper bound, and restores it.
    reduced,_=reduced_graph(3)
    V=sorted({perm(x,p) for x in reduced for p in PERMS})
    loc={x:i for i,x in enumerate(V)}
    maps=[[loc[perm(x,p)] for x in V] for p in PERMS]
    n=len(V)
    assert all(sorted(v)==list(range(n)) for v in maps)
    E=[sum(1<<j for j,y in enumerate(V) if conflict(x,y)) for x in V]
    print('core words:',len(CORE)**3,'after dominance:',len(reduced),'closure:',n)

    cert=json.loads(gzip.decompress((HERE/'cover.json.gz').read_bytes()))
    scale=cert['denominator']
    assert isinstance(scale,int) and scale>0
    cliques=[int(x,16) for x in cert['cliques']]
    assert len(set(cliques))==len(cliques)
    for mask in cliques:
        assert 0<mask<1<<n
        assert all(mask&~E[i]==0 for i in members(mask))
    print('checked clique masks:',len(cliques),'scale:',scale)
    live=(1<<n)-1
    charged=0
    for j,(choice,weights) in enumerate(cert['steps']):
        final=j+1==len(cert['steps'])
        if final:
            assert choice==-1
            targets=live
            limit=34
        else:
            assert 0<=choice<n and live>>choice&1
            targets=live&~E[choice]
            limit=33
        total=0
        counts=[0]*n
        for k,w in weights:
            assert type(k)==int and 0<=k<len(cliques) and type(w)==int and w>0
            total+=w
            for i in members(cliques[k]):
                counts[i]+=w
        assert total<limit*scale
        charged+=len(weights)
        if final:
            # Average the cover under the six coordinate permutations.
            for i in members(live):
                assert sum(counts[phi[i]] for phi in maps)>=6*scale
            print('remaining words:',live.bit_count(),'final cover numerator:',total,'<',limit*scale)
            live=0
        else:
            # Any code containing the chosen word can contain at most 32
            # further words. Symmetry gives this for its entire live orbit.
            assert all(counts[i]>=scale for i in members(targets))
            orbit=set(phi[choice] for phi in maps)
            assert all(live>>i&1 for i in orbit)
            live &= ~sum(1<<i for i in orbit)
    assert live==0
    other=2**3+3*2**2*3+3*2*9
    assert 33+other==len(code)
    print('branches:',len(cert['steps'])-1,'positive weights checked:',charged)
    print('PASS: three-symbol core optimum 33, plus',other,'gives exactly',len(code),'messages')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    verify()
