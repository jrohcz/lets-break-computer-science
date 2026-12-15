from pathlib import Path
import json,csv
def read(path):
    return json.loads(Path('build/'+path).read_text())
rows=[]
for name in ('shift','binary','gray','orbit','tuned','gated'):
    r=read(name+'.check')
    cells=r.pop('cells')
    r.update(lut4=cells['SB_LUT4'],carry=cells.get('SB_CARRY',0))
    lc=set()
    for seed in (19,41,73):
        run=read(f'{name}-{seed}.json')
        lc.add(run['utilization']['ICESTORM_LC']['used'])
        assert len(run['fmax'])==1
        r['MHz_'+str(seed)]=round(next(iter(run['fmax'].values()))['achieved'],2)
    assert len(lc)==1
    r['LC']=lc.pop()
    rows.append(r)
with open('results.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
print(Path('results.csv').read_text())
