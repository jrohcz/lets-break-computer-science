"""Generate one portable, offline Czech laboratory from the checked measurements."""
from collections import defaultdict
import csv
from itertools import product
import json
from pathlib import Path
import re
from statistics import median, quantiles
import sys
import hashlib

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
sys.path[:0]=[str(BASE/'durable-calendar'),str(BASE/'noise')]
from medium import provision, writes, installed, recover
from edges import required
from transactions import count
from support import union, cells
from certificate import packing, cover


def rows(name):
    with (BASE/name).open(encoding='utf-8') as f:
        return list(csv.DictReader(f))


def scale():
    raw=rows('scale/runs.csv')
    timing={}
    chunks=defaultdict(list)
    for r in raw:
        n,seed,j=int(r['n']),int(r['seed']),int(r['round'])
        a,k=r['mode'],r['layout']
        timing[n,k,seed,j,a]=int(r['elapsed_ns'])
        chunks[n,k,a].append(int(r['chunks64']))
    out={}
    for n,k in product([32768,524288,8388608,67108864,134217728],['byte','pair','dense','word']):
        timings=lambda name:[timing[n,k,s,j,name] for s in (1021,1031,1033) for j in range(1,10)]
        x,y=map(timings,('adjacent','scattered'))
        ratios=[v/u for u,v in zip(x,y)]
        out.setdefault(n,{})[k]={
            'chunks':[median(chunks[n,k,a]) for a in ('adjacent','scattered')],
            'ns':[round(median(t)/524288,5) for t in (x,y)],
            'values':[round(x,6) for x in ratios],
            'quartiles':[round(x,6) for x in quantiles(ratios,n=4,method='inclusive')]}
    assert len(timing)==1620 and round(out[1<<27]['byte']['quartiles'][1],3)==7.417
    small=rows('scale/pages/runs.csv')
    page=[]
    for group in 'ABCD':
        samples=[r for r in small if r['layout']==group]
        assert len(samples)==63
        page.append([int(samples[0]['chunks64']),int(samples[0]['regions4096']),
                     round(median(int(x['elapsed_ns']) for x in samples)/(1<<20),3)])
    return out,page


def energy():
    data={}
    for r in rows('energy/traces.csv'):
        if r['workload'].startswith('stream_copy_'):
            t=int(r['workload'].split('_')[-1])
            duration=int(r['ms_1'])/1000
            stats=[float(r['ref_j_1'])/duration,float(r['ram_j_1'])/duration,
                   float(r['whole_ref_j']),float(r['whole_ram_j']),int(r['whole_ms'])/1000]
            data.setdefault(r['config'],{})[t]=[round(v,6) for v in stats]
    assert len(data)==10 and sum(map(len,data.values()))==57
    return data


def calendar():
    first=provision()
    records=recover(first)[0]
    jobs={'time':[(1,(720,765,1,0))],'room':[(1,(795,840,2,1))],
          'migrate':[(i,(a,b,2,0)) for i,(a,b,_,_) in enumerate(records)],
          'early':[(1,(720,765,1,0))]}
    all_states={}
    for scenario,steps in jobs.items():
        data=first
        snapshots=[]
        for i,row in steps:
            stream=list(writes(data,i,row))
            if scenario=='early':
                stream=stream[3:]+stream[:3]
            buf=bytearray(data)
            snapshots.append(data.hex())
            for p,b in stream:
                buf[p]=b
                snapshots.append(buf.hex())
            assert bytes(buf)==installed(data,i,row)
            data=bytes(buf)
        all_states[scenario]=snapshots
    limits={}
    v,x,y,z=count(1440)
    for k,e in enumerate((x,x+y,x+y+z),1):
        limits[k]=[required(125*v,125*e,b) for b in [1,2,4,8,16,32,64]]
    return all_states,limits


def fpga():
    variants={}
    for key in ('flat','banked','2','4','8','16'):
        file=f'packing/width{key}' if key.isdigit() else key
        raw=(BASE/f'fpga/{file}.txt').read_text()
        assert 'hash=0c4647b8b9443ec2' in raw and 'PASS cycles=' in raw
        reads,writes1=map(int,re.search(r'gates.v .*reads=(\d+) writes=(\d+)',raw).groups())
        lut=int(re.search(r"'SB_LUT4': (\d+)",raw).group(1))
        clocks=list(map(float,re.findall(r'estimated_internal_MHz=([.\d]+)',raw)))
        assert len(clocks)==3
        variants[key]=[reads,writes1,lut,min(clocks),max(clocks)]
    return variants


def channel():
    rows=union()
    regular=[[i for i,y in enumerate(row) if y] for row in rows]
    configs=[]
    for delta in range(10):
        adjusted=union(delta)
        low,high=packing(adjusted),cover(adjusted)
        assert len(low)==len(high)
        configs.append([low,high,cells(1<<98304,len(low))])
    grid=json.loads((BASE/'noise/local/grid/code.json').read_text())
    return regular,configs,grid


def render():
    scale1,pages=scale()
    steps,limits=calendar()
    supports,drift,grid=channel()
    data=dict(scale=scale1,pages=pages,energy=energy(),fpga=fpga(),
              cuts=steps,limits=limits,supports=supports,drift=drift,grid=grid)
    src=(HERE/'template.html').read_text()
    for key,val in {'CSS':(HERE/'style.css').read_text(),'LOGIC':(HERE/'lab.js').read_text(),
                    'RESULTS':json.dumps(data,separators=(',',':'),sort_keys=True)}.items():
        assert src.count('{{'+key+'}}')==1
        src=src.replace('{{'+key+'}}',val)
    assert '{{' not in src and len(src.encode())<300000
    return src


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    source=render()
    path=BASE/'laborator.html'
    if sys.argv[1:]==['--check']:
        assert path.read_text()==source
    else:
        path.write_text(source)
    print(path.name,len(source.encode()),'bytes',hashlib.sha256(source.encode()).hexdigest())
