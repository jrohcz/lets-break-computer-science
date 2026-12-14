"""Cross-check the table, full batches and one unexpected socket configuration.
With a ZIP argument, also process that setup independently of reduce.py.
"""
from csv import DictReader
from itertools import combinations
from pathlib import Path
import hashlib,sys,zipfile

# Transcription of the numeric percentages in Alt et al., ICPE 2024,
# Table 3. DOI 10.1145/3629526.3645052. Dashes in the paper are absent.
COLUMNS=['dram','optane','ddr4-16gb-2400','ddr4-32gb-3200','ddr4-2x32gb-3200','ddr4-2x16gb-2400-socket0']
PUBLISHED={
'idle': [49.6,48.4,121.6,118.1,57.7,35.3],
'busywait': [47.1,47.6,117.7,107.4,50.0,7.9],
'addpd': [47.9,47.3,116.4,108.8,49.3,8.2],
'mulpd': [49.4,44.9,119.2,112.6,46.5,7.9],
'compute': [37.1,20.8,58.0,54.8,32.8,4.0],
'matmul': [49.2,45.8,119.0,112.3,50.3,8.0],
'stream_copy_1': [29.9,16.7,46.2,43.1,23.4,-2.3],
'stream_copy_8': [23.3,None,33.4,28.6,10.3,-8.8],
'stream_copy_32': [24.0,None,26.8,22.6,8.3,-9.5],
'memoryread': [42.5,None,101.6,87.1,44.8,-0.1],
}
SOCKET1='ddr4-32gb-3200-socket1'


def verify(rows):
    vals={}
    exact=entries=0
    for workload,reference in PUBLISHED.items():
        vals[workload]=[]
        for config,printed in zip(COLUMNS,reference):
            if printed is None:
                assert (config,workload) not in rows
                vals[workload].append(None)
                continue
            r=rows[config,workload]
            delta=round(100*(float(r['whole_ram_j'])/float(r['whole_ref_j'])-1),1)
            exact+=delta==printed
            entries+=1
            vals[workload].append(delta)
    mismatches=[k for k in PUBLISHED if vals[k]!=PUBLISHED[k]]
    print('Table 3 values matching the archived workload names',exact,'of',entries)
    assert mismatches==['addpd','mulpd']
    for k,j in zip(mismatches,reversed(mismatches)):
        print(k,'computed',vals[k],'published',PUBLISHED[k])
        assert vals[k]==PUBLISHED[j]
    print('Every number matches when exchanging those two labels for the comparison only')


def batches(rows):
    print('whole-window Copy energy, counts of reversed pairs and both 5% apart')
    print('config pairs reversed 5%+ minimum reference J (threads) minimum counter J (threads)')
    total=opposite=large=equal=0
    for config in sorted({c for c,w in rows}):
        cases={int(w.split('_')[-1]):(float(row['whole_ref_j']),float(row['whole_ram_j']))
               for (c,w),row in rows.items() if c==config and w.startswith('stream_copy_')}
        ref,ram=[min(cases,key=lambda k:cases[k][i]) for i in [0,1]]
        count=rev=both=0
        for (x,y),(a,b) in combinations(cases.values(),2):
            count+=1
            if (x-a)*(y-b)<0:
                rev+=1
                both+=min(max(x/a,a/x),max(y/b,b/y))>=1.05
        total+=count
        opposite+=rev
        large+=both
        equal+=ref==ram
        print(config,count,rev,both,f'{cases[ref][0]:.3f} ({ref}) {cases[ram][1]:.3f} ({ram})')
    print('total',total,'reversed',opposite,'5%+',large,'matching observed minimum',equal,'of 10')


def signals(rows,filename):
    import numpy as np
    # Explicit, fixed wire mapping for the anomalous configuration only.
    with open(filename,'rb') as f:
        assert hashlib.file_digest(f,'sha256').hexdigest()=='1bc329d4459b0b0464ffc22aeaeaee7b0e9aee7c7f36ff36fb906eaefdac41d5'
    with zipfile.ZipFile(filename) as z:
        prefix='icpe-2024-rapl-validation-main/data/rapl-and-reference-results/'
        missing=[]
        for n in z.namelist():
            if n.startswith(prefix) and n.endswith('_meta.csv'):
                t=n.removesuffix('_meta.csv')
                assert t+'.csv' in z.namelist()
                if t+'_perf.txt' not in z.namelist():
                    missing.append(t)
        assert len(missing)==19 and all('/ddr4-32gb-3200-both/' in x for x in missing)
        print('19 unmatched voltage traces from icelake/ddr4-32gb-3200-both')
        print('Independent check in watts for',SOCKET1)
        print('name   probe0 probe1 counter0 counter1 (duration-weighted printed watt samples)')
        for k in (0,1,4,8,16,24,32):
            w=f'stream_copy_{k}' if k else 'idle'
            r=rows[SOCKET1,w]
            base=prefix+'icelake/'+SOCKET1+'/'+w+'/'+r['trace']
            txt=z.read(base+'.csv').replace(b'\n',b',')
            a=np.fromstring(txt.decode().rstrip(',\r'),dtype=float,sep=',').reshape((-1,8))
            duration=int(r['ms_1'])
            v=a[1000:1000+duration].T
            # 100 * 0.0025 ohm = 0.25, 200 * 0.005 ohm = 1.
            probe=[float(np.mean(v[i]*v[i+4]*4+v[i+2]*v[i+6])) for i in (1,0)]
            lines=z.read(base+'_perf.txt').decode().splitlines()
            counter=[]
            for sock in ['N0','N1']:
                samples=np.array([[float(s[j]) for j in (0,1,5)] for s in map(lambda x:x.split(','),lines)
                                 if len(s)==6 and s[2]==sock and s[3]=='ram'])
                # Independently use complete intervals and the power
                # column rather than prorating recorded joules.
                window=samples[(samples[:,0]-samples[:,1]>=1) & (samples[:,0]<=1+duration/1000)]
                counter.append(float(np.average(window[:,2],weights=window[:,1])))
            assert abs(sum(probe)-float(r['ref_j_1'])*1000/duration)<1e-8
            assert abs(sum(counter)-float(r['ram_j_1'])*1000/duration)<.005
            print(w,' '.join(f'{x:.4f}' for x in probe+counter))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    rows={(r['config'],r['workload']):r for r in DictReader(Path(__file__).with_name('traces.csv').open())}
    print('sample counts',sum(int(r['ref_samples']) for r in rows.values()),
          sum(int(r['counter_samples']) for r in rows.values()))
    verify(rows)
    batches(rows)
    if len(sys.argv)>1:
        signals(rows,sys.argv[1])
