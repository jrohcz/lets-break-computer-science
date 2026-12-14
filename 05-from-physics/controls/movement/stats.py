"""Summarize timings in pairs from the same run and round."""
import csv, sys
from pathlib import Path
from statistics import median, quantiles
from collections import defaultdict

def summarize(names):
    samples=defaultdict(dict)
    for name in names:
        with open(name) as f:
            for row in csv.DictReader(f):
                key=(row['kind'],int(row['pages']),int(row['read_period']),row['method'])
                r=(name,int(row['round']))
                assert r not in samples[key]
                assert int(row['operations']) == (43200 if key[0]=='read' else 120000)
                samples[key][r]=(int(row['ns'])/int(row['operations']),int(row['checksum']))
    required = {('edit',1440,p,m) for p in (0,1,10,100) for m in ['count','direct']}
    required |= {('read',n,0,m) for n in (1,1440,43200) for m in ['copy','range','views','direct','count','pread']}
    assert set(samples)==required, 'incomplete data'
    cols=('kind','pages','read_period','method','rounds','ns_q1','ns_median','ns_q3',
          'ratio_q1','ratio_median','ratio_q3','faster_rounds','slower_rounds')
    results=[]
    for (kind,pages,period,method),rows in sorted(samples.items()):
        ref=samples[kind,pages,period,'direct']
        assert set(rows)==set(ref)=={(k,i) for k in names for i in range(1,32)}
        for r in rows: assert rows[r][1]==ref[r][1]
        q=quantiles([t for t,_ in rows.values()],method='inclusive')
        ratios=[rows[r][0]/ref[r][0] for r in rows]
        rq=quantiles(ratios,method='inclusive')
        results.append(dict(zip(cols, [kind,pages,period,method,len(rows),
                        *[round(x,4) for x in q], *[round(x,7) for x in rq],
                        sum(t<1 for t in ratios),sum(t>1 for t in ratios)])))
    return cols,results

if __name__=='__main__':
    cols,results=summarize(sys.argv[1:] or sorted(Path('.').glob('raw-*.csv')))
    out=csv.DictWriter(sys.stdout,cols,lineterminator='\n')
    out.writeheader()
    out.writerows(results)
