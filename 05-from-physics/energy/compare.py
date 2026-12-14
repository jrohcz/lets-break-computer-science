"""Reproduce the decision tests and calibration from the per-trace table."""
from collections import defaultdict
import csv
from itertools import combinations
from pathlib import Path
from statistics import median, mean

ROOT=Path(__file__).resolve().parent
TYPES=('direct','offset','affine','constant')


def read():
    raw=list(csv.DictReader((ROOT/'traces.csv').open()))
    assert len(raw)==187 and len({r['trace'] for r in raw})==187
    groups=defaultdict(list)
    for r in raw:
        assert int(r['max_dt_residual_us'])<=2
        assert int(r['ms_2'])==int(r['ms_1'])-2000==int(r['ms_0'])-4000>0
        assert int(r['ms_0'])%200==0
        assert r['first_ms']=='0'
        groups[r['config'],r['workload']].append(r)
    grouped=defaultdict(dict)
    for (c,w),traces in groups.items():
        def power(which,trim):
            return median(1000*float(row[f'{which}_j_{trim}'])/int(row[f'ms_{trim}']) for row in traces)
        grouped[c][w]=[(power('ref',t),power('ram',t)) for t in (0,1,2)]
    assert len(grouped)==10
    return raw,grouped


def copies(data):
    return sorted([w for w in data if w.startswith('stream_copy_')],key=lambda s:int(s.split('_')[-1]))


def tests(groups):
    def contrast(family,context,first,second,x,y):
        ratios=[(b/a,d/c) for (a,c),(b,d) in zip(x,y)]
        ref,ram=ratios[1]
        opposite=(ref-1)*(ram-1)<0
        stable=opposite and all((s-1)*(ref-1)>0 and (t-1)*(ram-1)>0 for s,t in ratios)
        gap=min(max(ref,1/ref),max(ram,1/ram))-1
        strong=stable and gap>=.05
        return [family,context,first,second,*[round(x,8) for pair in ratios for x in pair],
                int(opposite),int(stable),int(strong)]
    for config,jobs in groups.items():
        for a,b in combinations(copies(jobs),2):
            yield contrast('threads',config,a,b,jobs[a],jobs[b])
    a,b=groups['dram'],groups['optane']
    for w in sorted(a.keys()&b.keys()):
        yield contrast('allocation',w,'dram','optane',a[w],b[w])


def estimates(groups):
    for config,jobs in groups.items():
        order=copies(jobs)
        training=['idle',order[0],order[-1]]
        train=[jobs[w][1] for w in training]
        y,x=zip(*train)
        avgx,avgy=mean(x),mean(y)
        slope=sum((v-avgx)*(u-avgy) for u,v in train)/sum((t-avgx)**2 for t in x)
        intercept=avgy-avgx*slope
        for w,vals in jobs.items():
            ref,ram=vals[1]
            pred=[ram,ram+y[0]-x[0],intercept+slope*ram,median(y)]
            yield [config,w,'fit' if w in training else 'test',ref,*pred]


def losses(table,excluded=()):
    use=[r for r in table if r[2]=='test' and tuple(r[:2]) not in excluded]
    for j,key in enumerate(TYPES):
        abs_error=[abs(r[j+4]-r[3]) for r in use]
        rel=[e/r[3] for e,r in zip(abs_error,use)]
        yield (key,len(use),median(abs_error),max(abs_error),median(rel),max(rel))


def write_results():
    raw,groups=read()
    contrasts=list(tests(groups))
    warnings={(r['config'],r['workload']) for r in raw if int(r['omp_warning'])}
    assert len(warnings)==9 and all(w=='stream_combined' for _,w in warnings)
    assert not any((c,w) in warnings for _,c,a,b,*rest in contrasts for w in (a,b))
    with open('ratios.csv','w',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['kind','context','A','B','ref0','ram0','ref1','ram1','ref2','ram2',
                         'opposite','stable','strong'])
        writer.writerows(contrasts)
    table=list(estimates(groups))
    with open('predictions.csv','w',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['config','workload','use','reference_W',*TYPES])
        for r in table:writer.writerow(r[:3]+[f'{x:.8f}' for x in r[3:]])
    print('# Comparing the two instruments')
    print()
    print('187 paired traces. Each row comes from one configuration and workload. '
          'Power ratios are B/A. A reversal means opposite rankings of average power. '
          'Stable requires each sign to survive trims of zero, one and two seconds. '
          'Strong also requires at least a 5% difference in each direction in the primary window.')
    print()
    print('| Alternatives | All | Reversed | Stable | Strong |')
    print('|---|---:|---:|---:|---:|')
    for family in ['threads','allocation']:
        rows=[r for r in contrasts if r[0]==family]
        print('|',family,'|',len(rows),'|',' | '.join(str(sum(r[i] for r in rows)) for i in (-3,-2,-1)),'|')
    print()
    print('## Calibration on three distinct workloads per configuration')
    print()
    print('All remaining workloads are scored once. The second group omits the nine '
          'combined STREAM runs carrying OpenMP warnings, without changing any fit. '
          'Percentages use the respective external measurement as denominator.')
    print()
    print('| Method | Test cases | Median absolute W | Maximum absolute W | Median absolute % | Maximum absolute % |')
    print('|---|---:|---:|---:|---:|---:|')
    for exclude in [set(),warnings]:
        for name,n,a,b,c,d in losses(table,exclude):
            print(f'| {name} | {n} | {a:.3f} | {b:.3f} | {c*100:.2f} | {d*100:.2f} |')
    print()
    print('## Direct counter discrepancy by configuration')
    print()
    print('All workloads included. Positive values mean higher power at the counter. '
          'Configurations can cover different sockets or modules.')
    print()
    print('| Configuration | N | Median signed % | Range of signed % |')
    print('|---|---:|---:|---:|')
    for c,w in groups.items():
        d=[100*(v[1][1]/v[1][0]-1) for v in w.values()]
        print(f'| {c} | {len(d)} | {median(d):+.2f} | {min(d):+.2f} to {max(d):+.2f} |')
    print()
    print('[Trace integrals](traces.csv) · [Paired ratios](ratios.csv) · [Calibration and test rows](predictions.csv)')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    write_results()
