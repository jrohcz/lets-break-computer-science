"""Recount all primary and stress errors without the design or score modules."""
from fractions import Fraction as F
import csv
import json
from pathlib import Path
from collections import Counter

ROOT=Path(__file__).resolve().parent


def sample(chip):
    points=[[] for _ in range(60)]
    seen=set()
    with (ROOT/f'chip{chip}.csv').open() as f:
        for t,address,s in list(csv.reader(f))[1:]:
            a=int(address)
            assert int(t)==a%60 and a not in seen and len(s)==32
            seen.add(a)
            points[int(t)].extend((a,v) for v in bytes.fromhex(s))
    assert len(seen)==1024
    return points


def correct_results(tr):
    d=json.loads((ROOT/'frozen.json').read_text())
    for k,c in d['codes'].items():
        for method,s in c.items():
            decisions=[[sum(y>=b for b in s['cuts']) for y in range(65)]]
            yield ('primary',k,method),s['starts'],decisions,[list(range(int(k)))]
    for key,v in d['plans'].items():
        goal=[[int(all(x>>b&1 for b in range(3) if m>>b&1))
               for x in v['label']] for m in range(1,8)]
        for method in ('direct','interval','symbol'):
            dec=[list(map(int,values)) for values in v[method]['decisions']]
            yield ('primary',key,method),d['codes']['8']['optimized']['starts'],dec,goal

    # Derive the secondary rules directly using rational posterior weights.
    for begin in range(53):
        ids=list(range(begin,begin+8))
        hist=[Counter(y for a,y in tr[i]) for i in ids]
        label=[0,1,3,2,6,7,5,4]
        goal=[[int((x&m)==m) for x in label] for m in range(1,8)]
        via=[[] for _ in range(7)]
        raw=[[] for _ in range(7)]
        for y in range(65):
            obs=[F(h[y],sum(h.values())) for h in hist]
            i=obs.index(max(obs)) if any(obs) else min(range(8),key=lambda j:(abs(y-ids[j]-2),-j))
            for q,target in enumerate(goal):
                via[q].append(target[i])
                vote=sum(p if z else -p for p,z in zip(obs,target))
                raw[q].append(int(vote>0) if vote else target[i])
        yield ('crowded',str(begin),'symbol'),ids,via,goal
        yield ('crowded',str(begin),'direct'),ids,raw,goal


def audit(chip):
    obs=sample(chip)
    with (ROOT/f'scores{chip}.csv').open() as f:
        table=list(csv.DictReader(f))
    index={(r['kind'],r['plan'],r['method']):r for r in table}
    assert len(table)==len(index)==127
    for key,ids,rules,goals in correct_results(sample(1)):
        line=index.pop(key)
        affected=set()
        incorrect=0
        addresses=set()
        rows=[]
        for i,j in enumerate(ids):
            errors=[0]*len(rules)
            for address,v in obs[j]:
                addresses.add(address)
                for k,decoder in enumerate(rules):
                    if decoder[v]!=goals[k][i]:
                        errors[k]+=1
                        affected.add(address)
                        incorrect+=1
            rows.append([F(e,len(obs[j])) for e in errors])
        assert incorrect==int(line['errors'])
        assert len(affected)==int(line['affected_addresses'])
        assert len(addresses)==int(line['addresses'])
        assert sum(map(sum,rows))/(len(rows)*len(rules))==F(line['mean'])
        assert max(map(sum,rows))/len(rules)==F(line['worst_target'])
        if len(rules)>1:
            for k,loss in enumerate(zip(*rows),1):
                assert sum(loss)/len(loss)==F(line[f'predicate_{k}'])
    assert not index
    print(f'chip {chip}: all 127 rows match; 1024 distinct addresses, tmin=address mod 60')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    audit(1)
    audit(2)
