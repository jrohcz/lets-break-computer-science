"""Recompute the evidence from all randomized blocks. Standard library only."""
import csv
from itertools import product
from pathlib import Path
from statistics import median, quantiles
import sys

sizes = [1<<p for p in (15,19,23,26,27)]
seeds = [1021,1031,1033]
rounds = range(1,10)
layouts = ['byte','pair','dense','word']
patterns = ['uniform','adjacent','scattered']


def load(path):
    runs = {}
    groups = {}
    desc = {}
    stream = {}
    with open(path, newline='') as f:
        for row in csv.DictReader(f):
            n, seed, r, slot, cap, chunks, ops, total, ns = (
                int(row[x]) for x in ('n','seed','round','slot','state_bytes','chunks64','ops','final','elapsed_ns'))
            m, k = row['mode'], row['layout']
            key = n, seed, r, m, k
            assert key not in runs and ns > 0 and ops == 524288
            runs[key] = ns
            groups.setdefault((n, seed, r),[]).append(slot)
            expected = dict(byte=n, pair=n//2, dense=3*n//8+1, word=8*((n+20)//21))[k]
            assert cap == expected+4 and 0 < chunks <= (expected+63)//64
            assert desc.setdefault((n,seed,m,k),(cap,chunks)) == (cap,chunks)
            trace = n, seed, ('all' if n == 32768 or m=='uniform' else 'hot')
            assert stream.setdefault(trace,(total,row['stream'])) == (total,row['stream'])
    assert set(runs) == set(product(sizes,seeds,rounds,patterns,layouts))
    assert all(sorted(slots) == list(range(1,13)) for slots in groups.values())
    return runs, desc


def distribution(runs,n,left,right):
    m,k = left
    v,j = right
    return [[runs[n,s,t,m,k]/runs[n,s,t,v,j] for t in rounds] for s in seeds]


def main(path):
    runs, desc = load(path)
    print('# Size and address permutation')
    print()
    print('All 1,620 timed streams passed every answer and final image check. '
          'The [plan](PLAN.md) fixes the three tests. Each ratio below pairs times '
          'by seed, size and round. The three seed columns are medians of nine pairs. '
          'The quartiles and threshold counts pool all 27 pairs.')
    print()
    print('| Prediction, ratio | 1021 | 1031 | 1033 | Pooled median [Q1, Q3] | Pairs meeting test | All seed medians meet test |')
    print('|---|---:|---:|---:|---:|---:|---|')
    tests = [
        ('Small uniform, byte / pair < 1', sizes[0], ('uniform','byte'), ('uniform','pair'), lambda x:x<1),
        ('Large uniform, pair / byte < 1', sizes[-1], ('uniform','pair'), ('uniform','byte'), lambda x:x<1),
        ('Large hot, scattered / adjacent byte ≥ 1.5', sizes[-1], ('scattered','byte'), ('adjacent','byte'), lambda x:x>=1.5),
    ]
    for label, n, a, b, good in tests:
        byseed = distribution(runs,n,a,b)
        meds = list(map(median,byseed))
        values = sum(byseed,[])
        q1,q2,q3 = quantiles(values,n=4,method='inclusive')
        print('|',label,'|', ' | '.join(f'{x:.3f}' for x in meds),'|',
              f'{q2:.3f} [{q1:.3f}, {q3:.3f}] | {sum(map(good,values))}/27 |',
              'yes' if all(map(good,meds)) else 'no','|')
    print()
    print('## Median elapsed nanoseconds per assignment including its answer')
    print()
    print('The batch time is divided by 524,288. This is a throughput measure. '
          'Quartiles use linear interpolation at inclusive percentiles. '
          'Different medians in the two tables result from pairing before division above.')
    print()
    print('| Records | Pattern | Byte | Pair | Dense | Word |')
    print('|---:|---|---:|---:|---:|---:|')
    for n, mode in product(sizes, patterns):
        vals = [median(runs[n,s,t,mode,k] for s,t in product(seeds,rounds))/524288 for k in layouts]
        print(f'| {n:,} | {mode} |', ' | '.join(f'{x:.3f}' for x in vals),'|')
    print()
    print('## Distinct aligned 64-byte chunks addressed in the record array')
    print()
    print('Median across three seeds by counting the offsets of the logical loads and stores. '
          'These counts exclude the output stream, input stream, counter, lookup tables, '
          'other program activity and any reset copy. One chunk can have many requests. '
          'This is a description of the address sequence. No cache miss or bus traffic was measured.')
    print()
    print('| Records | Pattern | Byte | Pair | Dense | Word |')
    print('|---:|---|---:|---:|---:|---:|')
    for n, mode in product(sizes, patterns):
        vals = [median(desc[n,s,mode,k][1] for s in seeds) for k in layouts]
        print(f'| {n:,} | {mode} |', ' | '.join(f'{x:,}' for x in vals),'|')
    print()
    print('At the smallest size the active region is the entire array, so uniform and adjacent '
          'are duplicate inputs, separately timed. At other sizes only adjacent and scattered '
          'share the hot trace. The per-row stream hash and final total agree for each shared trace. '
          'All [raw timings](runs.csv) include slow rounds. Repetitions on this VM share the machine '
          'and the synthetic workload family.')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('runs.csv'))
