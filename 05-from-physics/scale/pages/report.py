"""Reproduce the paired tests in PLAN.md. No third-party dependencies."""
import csv, sys
from pathlib import Path
from statistics import median, quantiles
from itertools import product

SEEDS = (1039,1049,1051)
ROUNDS = range(1,22)
COUNTS = {'A':(512,8),'B':(512,512),'C':(32768,512),'D':(32768,32768)}


def main(path):
    t,slots,streams = {},{},{}
    with open(path,newline='') as f:
        for x in csv.DictReader(f):
            s,r,j,c,p,n,end,tm = (int(x[k]) for k in ('seed','round','slot','chunks64','regions4096',
                                                       'ops','final','elapsed_ns'))
            k=x['layout']
            assert n==1<<20 and (c,p)==COUNTS[k] and tm>0
            assert streams.setdefault(s,(x['stream'],end))==(x['stream'],end)
            assert (s,r,k) not in t
            t[s,r,k]=tm
            slots.setdefault((s,r),[]).append(j)
    assert set(t)==set(product(SEEDS,ROUNDS,COUNTS))
    assert all(sorted(v)==[1,2,3,4] for v in slots.values())
    print('# Chunk and region comparisons')
    print()
    print('All 252 batches checked. Medians of paired elapsed-time ratios. '
          'Inclusive Q1 and Q3 from all 63 pairs. The last column requires each of '
          'the three seed medians to exceed 1.2.')
    print()
    print('| Ratio | 1039 | 1049 | 1051 | Pooled median [Q1, Q3] | > 1.2 | Prediction |')
    print('|---|---:|---:|---:|---:|---:|---|')
    for a,b in zip('BCD','ABC'):
        values=[[t[s,r,a]/t[s,r,b] for r in ROUNDS] for s in SEEDS]
        meds=list(map(median,values))
        pooled=sum(values,[])
        x,y,z=quantiles(pooled,method='inclusive')
        print(f'| {a}/{b} |',' | '.join(f'{v:.3f}' for v in meds),
              f'| {y:.3f} [{x:.3f}, {z:.3f}] | {sum(v>1.2 for v in pooled)}/63 |',
              'met' if min(meds)>1.2 else 'failed','|')
    print()
    print('Median batch time per command, including an output for every command.')
    print()
    print('| Layout | 64-byte chunks | 4 KiB regions | ns/command |')
    print('|---|---:|---:|---:|')
    for name,(chunks,pages) in COUNTS.items():
        v=[t[s,r,name]/(1<<20) for s,r in product(SEEDS, ROUNDS)]
        print(f'| {name} | {chunks:,} | {pages:,} | {median(v):.3f} |')
    print()
    print('[Rows](runs.csv) · [Mapping checks](mapping.txt) · [Prediction contract](PLAN.md)')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('runs.csv'))
