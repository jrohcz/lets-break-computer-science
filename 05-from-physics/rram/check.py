"""Small exact controls. Does not read chip 2."""
import random
from collections import Counter
import json
from samples import BASE,counts,load
from design import normalized,oracle,optimize,design,label_decoders,subsets


def refine():
    ok=lambda v:int(v==7)
    words={tuple(ok(v) for v in range(8))}
    for h,k in enumerate([2,5,8]):
        assert len({tuple(p[v] for p in words) for v in range(8)})==k
        print(f'horizon={h} local classes={k} predicates={len(words)}')
        if h<2:
            words |= {tuple(p[v | b if val else v & ~b] for v in range(8))
                      for p in words for b in (1,2,4) for val in (0,1)}
    words.discard((0,)*8)
    assert words=={tuple(int(v&m==m) for v in range(8)) for m in range(1,8)}


def test():
    refine()
    rng=random.Random(920)
    n=0
    for _ in range(90):
        rows=[[rng.randrange(4) for _ in range(5)] for _ in range(6)]
        for row in rows:
            row[rng.randrange(5)]+=1
        _,rows=normalized(rows)
        for k in range(1,5):
            n+=1
            assert optimize(rows,k)==oracle(rows,k)
    print(f'{n} small minimax optimizations match exhaustive search including ties')
    rows=normalized(counts(load(1)))[1]
    d=design()
    assert json.loads(json.dumps(d))==json.loads((BASE/'frozen.json').read_text())
    # Implementation-independent check of the stored objective for every plan.
    allocation=d['codes']['8']['optimized']
    for plan in d['plans'].values():
        assert sorted(plan['label'])==list(range(8))
        for mode in ('interval','symbol','direct'):
            cost=0
            for i,j in enumerate(allocation['starts']):
                for mask,answers in enumerate(plan[mode]['decisions'],1):
                    for y,value in enumerate(rows[j]):
                        cost+=value*(int(answers[y])!=int(plan['label'][i]&mask==mask))
            assert cost==plan[mode]['training_loss']
    a=d['plans']['fit-direct']
    b=d['plans']['fit-symbol']
    assert a['label']==b['label']
    assert a['direct']['decisions']==b['symbol']['decisions']
    print('training repeat exact; primary comparison identical on all 455 index/question pairs')
    h=Counter()
    for y in range(65):
        m=[rows[j][y] for j in allocation['starts']]
        h[sum(v>0 for v in m)]+=1
    print('training index overlap, occupied windows to number of indices:',sorted(h.items()))
    # Construct a synthetic ambiguous read. One label has the most mass, but
    # two others together agree on the relevant predicate and outweigh it.
    raw=[[0]*9 for _ in range(8)]
    for i,p in enumerate([4,3,0,3,0,0,0,0]):
        raw[i][0]=p
        raw[i][i+1]=5-p
    costs,rules=label_decoders(raw,{'cuts':list(range(1,8))})
    predicate=subsets(list(range(8)))[0]
    assert costs['direct'][predicate]<costs['symbol'][predicate]
    assert rules['direct'][predicate][0]=='1' and rules['symbol'][predicate][0]=='0'
    print('positive control: direct predicate rule wins on constructed three-way ambiguity')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    test()
