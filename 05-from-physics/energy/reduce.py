"""Recompute module power and RAM-domain energies from the original ICPE artifact.
Input is an offline ZIP. No upstream code is executed or extracted.
"""
import csv
from collections import defaultdict
import hashlib
from io import StringIO
import json
from math import ceil, floor, fsum, isfinite
from pathlib import Path
import sys
import zipfile

ROOT='icpe-2024-rapl-validation-main/data/rapl-and-reference-results/'
BLOCK=200_000                     # integer microseconds
SOURCE='f95fd1d13a3bddd8ba829c02fb442358'


def rail_power(z,base,conf):
    meta=dict(csv.reader(StringIO(z.read(base+'_meta.csv').decode())))
    hz=float(meta['Actual Scan Rate'])
    channels=list(map(int,meta['Channels'].split(',')))
    assert hz==1000 and channels==list(range(8))
    # Pick only the rails mapped by this experiment. Voltage readings are
    # divided by their voltage-channel gain, current by sense gain and ohms.
    rails=[]
    for c in conf['channels']:
        scale=conf.get('riser_multipliers',[1]*len(conf['riser_names']))[c['riser']]
        k=scale/(c['voltage_gain']*c['gain']*c['csr_resistance'])
        rails.append((c['voltage_channel'],c['voltage_drop_channel'],k))
    data=[]
    for row in csv.reader(StringIO(z.read(base+'.csv').decode())):
        volts=list(map(float,row))
        assert len(volts)==8
        data.append(fsum(volts[v]*volts[u]*k for v,u,k in rails))
    assert data and all(map(isfinite,data))
    return data


def counters(z,base,conf):
    selected=conf.get('sockets',[0])
    rows=defaultdict(list)
    bad_omp=0
    for line in z.read(base+'_perf.txt').decode().splitlines():
        if line.startswith('#') or not line.strip():
            continue
        if line.strip()=='libgomp: Invalid value for environment variable OMP_NUM_THREADS':
            bad_omp+=1
            print('OMP warning',base[len(ROOT):],file=sys.stderr)
            continue
        t,interval,socket,domain,joules,watts=line.split(',')
        if domain!='ram' or int(socket[1:]) not in selected:
            continue
        t,dt=(round(1e6*float(x)) for x in [t,interval])
        assert dt>0 and t>0 and float(joules)>=0 and isfinite(float(watts))
        rows[int(socket[1:])].append((t,dt,float(joules)))
    assert sorted(rows)==sorted(selected)
    return rows,bad_omp


def counter_energy(items,lo,hi):
    # The timestamp and the reported interval are independently rounded
    # to microseconds. Use adjacent timestamps for interior endpoints.
    # A busy counter may have an irregular sampling interval.
    last=items[0][0]-items[0][1]
    assert last<=lo and items[-1][0]>=hi
    terms=[]
    for end,dt,energy in items:
        assert end>last
        overlap=min(hi,end)-max(lo,last)
        if overlap>0:
            terms.append(energy*overlap/(end-last))
        last=end
    return fsum(terms)


def windows(ref,ram):
    first=max([0]+[v[0][0]-v[0][1] for v in ram.values()])
    end=min([len(ref)*1000]+[v[-1][0] for v in ram.values()])
    begin=ceil(first/BLOCK)*BLOCK
    stop=(end//BLOCK)*BLOCK
    assert stop-begin>4_000_000, (first,end)
    result=[]
    for trim in (0,1,2):
        lo,hi=begin+trim*1000000,stop-trim*1000000
        duration=(hi-lo)/1e6
        jw=fsum(ref[lo//1000:hi//1000])/1000
        jr=fsum(counter_energy(v,lo,hi) for v in ram.values())
        assert jw>0 and jr>0
        result.extend([int(duration*1000+0.5),f'{jw:.9f}',f'{jr:.9f}'])
    return begin//1000,result


def estimate(ref,ram):
    # Independent check against the whole-trace convention used for
    # the paper's phase plots. The reference trace sometimes extends
    # beyond the counter trace. Trapezoidal endpoints count half each.
    n=min(len(ref),max(x[-1][0] for x in ram.values())//1000)
    ref_j=(fsum(ref[:n])-(ref[0]+ref[n-1])/2)/1000
    ram_j=fsum(item[2] for stream in ram.values() for item in stream)
    residual=max(abs(t-last-d) for stream in ram.values() for (t,d,_),(last,_,_) in zip(stream[1:],stream))
    return (len(ref),n,sum(map(len,ram.values())),residual,f'{ref_j:.9f}',f'{ram_j:.9f}')


def main(path):
    with open(path,'rb') as f:
        assert hashlib.file_digest(f,'md5').hexdigest()==SOURCE
    with open(path,'rb') as f:
        digest=hashlib.file_digest(f,'sha256').hexdigest()
        assert digest=='1bc329d4459b0b0464ffc22aeaeaee7b0e9aee7c7f36ff36fb906eaefdac41d5'
        print('archive SHA-256',digest,file=sys.stderr)
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow(['platform','config','workload','trace','sockets','omp_warning','ref_samples',
                     'whole_ms','counter_samples','max_dt_residual_us','whole_ref_j',
                     'whole_ram_j','first_ms']+
                    [f'{v}_{i}' for i in range(3) for v in ('ms','ref_j','ram_j')])
    with zipfile.ZipFile(path) as z:
        configs={}
        entries=sorted(p for p in z.namelist() if p.startswith(ROOT) and p.endswith('_perf.txt'))
        assert entries
        for file in entries:
            platform,config,workload,name=file[len(ROOT):].split('/')
            folder=ROOT+platform+'/'+config+'/'
            if folder not in configs:
                configs[folder]=json.loads(z.read(folder+'config.json'))
                print(platform,config,'sockets',configs[folder].get('sockets',[0]),file=sys.stderr)
            conf=configs[folder]
            base=file.removesuffix('_perf.txt')
            ref=rail_power(z,base,conf)
            ram,bad_omp=counters(z,base,conf)
            start,values=windows(ref,ram)
            writer.writerow([platform,config,workload,name.removesuffix('_perf.txt'),
                             '+'.join(map(str,sorted(ram))),bad_omp,*estimate(ref,ram),start,*values])
        print('processed',len(entries),'traces in',len(configs),'configurations',file=sys.stderr)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main(Path(sys.argv[1]))
