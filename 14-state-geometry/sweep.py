"""Enumerate all directed cyclic traversals of the three clock observations
starting at 000. Synthesise without the closed-form Gray inverse. The nine
controllers combine data and orientation with different physical paths.
"""
from pathlib import Path
from itertools import permutations
from collections import Counter
import argparse, tempfile, subprocess, hashlib, lzma, json, os
from concurrent.futures import ThreadPoolExecutor
from geometry import export
from focus import source, CONFIGS
from check_focus import check

def tours():
    candidates=[(0,)+s for s in permutations(range(1,8))]
    valid=[v for v in candidates if all((a^b).bit_count()==1 for a,b in zip(v,v[1:]+v[:1]))]
    assert len(candidates)==5040 and len(valid)==12
    return valid

def sha(buf):
    return hashlib.sha256(buf).hexdigest()

def compile_controller(key,tour):
    code=source(key,tour).encode()
    with tempfile.TemporaryDirectory() as work:
        def run(*cmd):
            res=subprocess.run(cmd,cwd=work,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            if res.returncode:
                raise RuntimeError(res.stdout.decode()[-1500:])
        p=Path(work)
        (p/'focus.v').write_bytes(code)
        run('yowasp-yosys','-q','-p','read_verilog focus.v; synth_ice40 -nobram -top top -json net.json')
        net=(p/'net.json').read_bytes()
        record=dict(source_sha256=sha(code),full_json_sha256=sha(net),
                    top=json.loads(net)['modules']['top'],routes=[])
        for seed in [19,41,73]:
            run('yowasp-nextpnr-ice40','--hx8k','--package','ct256','--seed',str(seed),
                '--freq','10','--pcf-allow-unconstrained','--json','net.json','--report','route.json')
            record['routes'].append(json.loads((p/'route.json').read_bytes()))
        return record

def run(item):
    key,tid,t,remap=item
    p=Path('tours')/f'{key}_{tid:02d}.json.xz'
    if remap:
        d=compile_controller(key,t)
        p.write_bytes(lzma.compress(json.dumps(d,sort_keys=True,separators=(',',':')).encode(),preset=2))
    raw=lzma.decompress(p.read_bytes())
    d=json.loads(raw)
    assert d['source_sha256']==sha(source(key,t).encode())
    stats=check(key,d['top'],t)
    cnt=Counter(c['type'] for c in d['top']['cells'].values())
    rows=d['routes']
    lc=[r['utilization']['ICESTORM_LC']['used'] for r in rows]
    assert min(lc)==max(lc)
    times=[round(max(sum(s['delay'] for s in path['path']) for path in r['critical_paths']),3) for r in rows]
    high=sum(bool((a^b)&4) for a,b in zip(t,t[1:]+t[:1]))
    assert high in (2,4)
    out=dict(design=key,tour=tid,positions=' '.join(map(str,t)),clock_straight_steps=high if key[1]=='Q' else '',
        lut4=cnt['SB_LUT4'],carry=cnt['SB_CARRY'],packed=lc[0],**stats,
        async_19=times[0],async_41=times[1],async_73=times[2],sha256=sha(raw))
    print(key,tid,lc[0],out['avg_loaded'],flush=True)
    return out

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--map',action='store_true',help='also run Yosys and nextpnr')
    opts=parser.parse_args()
    Path('tours').mkdir(exist_ok=True)
    jobs=[(key,i,t,opts.map) for key in CONFIGS for i,t in enumerate(tours())]
    with ThreadPoolExecutor(max_workers=int(os.environ.get('TOUR_JOBS','2')) if opts.map else 1) as pool:
        rows=list(pool.map(run,jobs))
    assert len(rows)==108
    export(rows,'results/tours.csv')
if __name__=='__main__':main()
