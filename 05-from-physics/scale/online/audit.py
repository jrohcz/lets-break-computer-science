"""Cross-check raw schedule and answer counts without the main report reader."""
import csv
from collections import Counter
import gzip
from itertools import groupby, product
from pathlib import Path
from statistics import median
import sys

K = ('adjacent','columns','linear','exceptions','switch','random','uniform')
N = (32768, 524288, 2097152)
S = (1061,1063,1069)
M = {'direct','learn','tag16','tag18','told','ahead'}


def audit(data, log):
    with (gzip.open if data.suffix=='.gz' else open)(data,'rt') as f:
        rows = list(csv.DictReader(f))
    phases, total, physical = [], 0, []
    diagnostic = {}
    seen = set()
    for key, records in groupby(rows,lambda r:(int(r['seed']),r['process'],int(r['ops']))):
        seed,k,n=key
        assert key not in seen
        seen.add(key)
        phases.append(f'verified {seed} {k} {n}')
        if len(phases)%22==21:
            phases.append('canonical array: KernelPageSize 4 KiB, AnonHugePages 0 KiB')
        batch=list(records)
        assert len(batch)==54
        total+=54*n
        common={tuple(r[s] for s in 'hash initial final ids chunks64 regions4096'.split()) for r in batch}
        assert len(common)==1
        for j in range(9):
            z=batch[6*j:6*j+6]
            assert all(int(r['round'])==j+1 and int(r['slot'])==p+1 for p,r in enumerate(z))
            q={r['method']:r for r in z}
            assert q.keys()==M
            learned=q['learn']
            h,arrive,depart=map(int,(learned['hits'],learned['imports'],learned['exports']))
            assert arrive==depart
            if k in ('columns','linear'):
                assert h==n-256 and arrive==1
            if k in ('random','uniform','adjacent'):
                assert h==arrive==0
            if k in ('linear','columns','exceptions','switch'):
                assert tuple(learned[a] for a in ('imports','exports','hits'))==tuple(
                    q['told'][a] for a in ('imports','exports','hits'))
            for tag in ('tag16','tag18'):
                r=q[tag]
                assert int(r['hits'])+int(r['tagwrites'])==n
            direct, adaptive=map(int,(q['direct']['elapsed_ns'],learned['elapsed_ns']))
            before=int(learned['slot'])<int(q['direct']['slot'])
            if n==N[-1]:
                diagnostic.setdefault((k,before),[]).append(adaptive/direct)
        physical.append((seed,k,n,int(batch[0]['ids'])))
    assert seen==set(product(S,K,N))
    assert phases==log.read_text().splitlines()
    assert total==len(S)*len(K)*54*sum(N)
    sets=Counter(x[-1] for x in physical if x[2]==N[-1] and x[1] in K[:3]+('random',))
    assert sets=={32768:12}
    print('PASS all raw rows match the completion log, 63 workloads and',total,'timed replies')
    print('Post hoc sensitivity to within-round order on the longest traces')
    print('Learn/direct median [pairs], learn before direct, learn after direct')
    for k in K:
        print(k, *(f'{median(v):.4f} [{len(v)}]' for v in (diagnostic[k,True],diagnostic[k,False])))


if __name__=='__main__':
    root=Path(__file__).resolve().parent
    if not __debug__: raise SystemExit('Run with assertions')
    if len(sys.argv)==3:
        audit(*map(Path,sys.argv[1:]))
    elif len(sys.argv)==1:
        audit(root/'runs.csv.gz',root/'validation.txt')
    else:
        raise SystemExit('usage: audit.py [data.csv[.gz] log.txt]')
