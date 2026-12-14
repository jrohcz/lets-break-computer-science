"""Recompute all timing decisions and validate both schedule and logical costs."""
from collections import defaultdict
from itertools import product
from pathlib import Path
import csv
import gzip
from statistics import median,quantiles
import sys

SEEDS=(1061,1063,1069)
ROUNDS=range(1,10)
METHODS='direct ahead tag16 tag18 learn told'.split()
SOURCES='adjacent columns linear exceptions switch random uniform'.split()
S,M,L=(1<<15,1<<19,1<<21)
LENGTHS=(S,M,L)
CASES=list(product(SOURCES,LENGTHS))
PREDICTIONS=(
    ('1a','columns',L,'learn','direct','< 0.75'),
    ('1b','linear',L,'learn','direct','< 0.75'),
    ('2a','linear',L,'learn','ahead','< 1'),
    ('2b','linear',L,'learn','tag18','< 1'),
    ('3','linear',S,'learn','direct','> 1'),
    ('4a','exceptions',L,'learn','direct','< 1'),
    ('4b','switch',L,'learn','direct','< 1'),
    ('5a','random',L,'learn','direct','0.85–1.15'),
    ('5b','random',L,'tag18','direct','< 1'),
    ('6','uniform',L,'learn','direct','0.85–1.15'),
)


def read(path):
    t,streams,stats,initial={},{},{},{}
    slots=defaultdict(list)
    opener=gzip.open if str(path).endswith('.gz') else open
    with opener(path,'rt',newline='') as f:
        for x in csv.DictReader(f):
            k,name=x['process'],x['method']
            s,n,j,slot,start,end,ids,lines,pages,ns=(int(x[w]) for w in
                'seed ops round slot initial final ids chunks64 regions4096 elapsed_ns'.split())
            record=tuple(int(x[w]) for w in 'samples accepted imports exports hits tagloads tagwrites'.split())
            p,a,im,ex,hits,loads,writes=record
            key=(k,n,s,j,name)
            assert key not in t and s in SEEDS and j in ROUNDS and (k,n) in CASES
            assert name in METHODS and 1<=slot<=len(METHODS)
            assert 0<ns and 0<=start<=1<<27 and 0<=end<=1<<27 and abs(start-end)<=n
            assert 0<pages<=lines<=ids<=n and lines<=1<<21 and pages<=1<<15
            assert initial.setdefault(s,start)==start
            data=(x['hash'],end,ids,lines,pages)
            assert len(x['hash'])==16 and int(x['hash'],16)>=0
            assert streams.setdefault((k,n,s),data)==data
            assert stats.setdefault((k,n,s,name),record)==record
            assert 0<=hits<=n and all(v>=0 for v in record)
            if name in ('tag16','tag18'):
                assert not any((p,a,im,ex)) and hits+loads==n and loads==writes and loads>=ids
            elif name in ('learn','told'):
                assert p==(n+(1<<17)-1)//(1<<17)
                assert im==ex and im<=a<=p and loads==writes==0 and (im or hits==0)
                if name=='told':
                    if k in ('columns','linear','exceptions'):
                        assert im==1 and p==a
                    if k in ('random','uniform','adjacent'):
                        assert im==0
            else:
                assert not any(record)
            if k in ('columns','linear'):
                assert ids==lines and ids<=1<<15
                if k=='linear':
                    assert pages==ids
            if k=='adjacent':
                assert ids<=1<<15 and lines<=512 and pages<=8
            if k=='random':
                assert ids<=1<<15
            t[key]=ns
            slots[k,n,s,j].append(slot)
    assert set(t)==set(product(SOURCES,LENGTHS,SEEDS,ROUNDS,METHODS))
    assert len(t)==3402 and all(sorted(v)==list(range(1,7)) for v in slots.values())
    assert len(set(z[0] for z in streams.values()))==len(streams)
    return t,streams,stats


def ratios(t,k,n,a,b):
    return [[t[k,n,s,j,a]/t[k,n,s,j,b] for j in ROUNDS] for s in SEEDS]


def summary(rows):
    a,m,b=quantiles(sum(rows,[]),method='inclusive')
    return f'{m:.3f} [{a:.3f}, {b:.3f}]'


def decision(test,z):
    return {'< 0.75':z<0.75,'< 1':z<1,'> 1':z>1,'0.85–1.15':0.85<=z<=1.15}[test]


def report(path):
    t,streams,stats=read(path)
    print('# Online address changes including learning and restoration')
    print()
    print(f'All {len(t):,} measured batches complete. {sum(k[1] for k in t):,} timed replies checked, '
          'plus complete final arrays. Seeds have nine paired rounds each. '
          'Ratios below one favor the numerator. Intervals are pooled inclusive quartiles. '
          'A prediction requires **all three seed medians** to pass its stated test.')
    print()
    print('## Frozen decisions')
    print()
    print('| Test | Input | Ratio | Required | 1061 | 1063 | 1069 | Pooled median [Q1, Q3] | Pairs meeting rule | Result |')
    print('|---|---|---|---|---:|---:|---:|---:|---:|---|')
    for num,k,n,a,b,test in PREDICTIONS:
        sample=ratios(t,k,n,a,b)
        meds=list(map(median,sample))
        met=all(decision(test,x) for x in meds)
        passed=sum(decision(test,x) for x in sum(sample,[]))
        print(f'| {num} | {k} {n:,} | {a}/{b} | {test} |',' | '.join(f'{x:.3f}' for x in meds),
              '|',summary(sample),f'| {passed}/27 |','met' if met else 'failed','|')
    print()
    print('## Nanoseconds per command, median of the 27 batch averages')
    print()
    print('| Input | Commands |',' | '.join(METHODS),'|')
    print('|---|---:|'+'---:|'*len(METHODS))
    for k,n in CASES:
        values=[median(t[k,n,s,j,a]/n for s,j in product(SEEDS,ROUNDS)) for a in METHODS]
        print(f'| {k} | {n:,} |',' | '.join(f'{z:.3f}' for z in values),'|')
    print()
    print('## Paired ratios')
    print()
    print('| Input | Commands | Learn/direct | Learn/told | Learn/ahead | Learn/tag16 | Learn/tag18 |')
    print('|---|---:|---:|---:|---:|---:|---:|')
    for k,n in CASES:
        print(f'| {k} | {n:,} |',' | '.join(summary(ratios(t,k,n,'learn',name))
                             for name in ('direct','told','ahead','tag16','tag18')),'|')
    print()
    print('## Logical work, independent of elapsed times')
    print()
    print('Entries are per-seed ranges. An import copies 32,768 individual bytes from the array and '
          'has one matching export. A tag load brings a single record into the software cache and has '
          'one matching eventual write. Hits are commands served by the learned group. '
          'All of these counters come from a separate untimed replay.')
    print()
    print('| Input | Commands | Distinct IDs | 64 B chunks | 4 KiB regions | Learn imports | Told imports | Learn hits | Tag16 loads | Tag18 loads |')
    print('|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
    def span(values):
        return f'{min(values):,}' if len(set(values))==1 else f'{min(values):,}–{max(values):,}'
    for k,n in CASES:
        geom=[span([streams[k,n,s][i] for s in SEEDS]) for i in (2,3,4)]
        costs=[span([stats[k,n,s,m][i] for s in SEEDS])
               for m,i in [('learn',2),('told',2),('learn',4),('tag16',5),('tag18',5)]]
        print(f'| {k} | {n:,} |',' | '.join(geom+costs),'|')
    print()
    print('[Plan](PLAN.md) · [Data](runs.csv.gz) · [Analysis](report.py) · [Audit](validation.txt)')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    report(sys.argv[1] if len(sys.argv)>1 else Path(__file__).with_name('runs.csv.gz'))
