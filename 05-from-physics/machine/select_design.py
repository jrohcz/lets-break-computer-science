"""Freeze choices using training rounds only. Python 3.10+."""
import csv, json, statistics, hashlib, sys, pathlib
from collections import defaultdict

def sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()

def load(path,phase):
    seeds,rounds=([101,103,107],5) if phase=="train" else ([1009,1013,1019],11)
    regimes=['frequent','cluster','sparse','end']+(['shift'] if phase=='test' else [])
    names=sorted(['bits-scan','bits-count','bits-gray','byte-scan','byte-count','byte-gray','byte-table']+['defer-'+str(64<<i) for i in range(10)])
    pairs=defaultdict(dict)
    hashes=defaultdict(set)
    sizes={}
    with open(path) as f:
        for r in csv.DictReader(f):
            assert r['phase']==phase
            g,s,i,m=r['regime'],int(r['seed']),int(r['round']),r['name']
            assert m in names and m not in pairs[g,s,i]
            assert int(r['edits'])==65536
            assert int(r['reads'])==dict(end=1,sparse=64,cluster=2048,frequent=65536,shift=32769)[g]
            assert int(r['batch_ns'])>0
            pairs[g,s,i][m]=r
            hashes[g,s].add(r['hash'])
            assert sizes.setdefault(m,int(r['bytes']))==int(r['bytes'])
    assert set(pairs)=={(g,s,i+1) for g in regimes for s in seeds for i in range(rounds)}
    assert all(len(h)==1 for h in hashes.values())
    assert all(sorted(v)==names and sorted(int(t['position']) for t in v.values())==list(range(17)) for v in pairs.values())
    return pairs,names,regimes,seeds,sizes

def select(train):
    pairs,names,regimes,seeds,sizes=load(train,'train')
    loss={}
    selected={}
    for g in regimes:
        loss[g]={}
        for m in names:
            relative=[statistics.median(int(z[m]['batch_ns'])/int(z['bits-count']['batch_ns'])
                        for (gg,ss,_),z in pairs.items() if gg==g and ss==s) for s in seeds]
            loss[g][m]=statistics.geometric_mean(relative)
        selected[g]=min(names,key=lambda m:(loss[g][m],sizes[m],m))
    overall={m:statistics.geometric_mean(loss[g][m] for g in regimes) for m in names}
    return {'train_sha256':sha(train),'source_sha256':sha('experiment.cpp'),
            'selector_sha256':sha('select_design.py'),'flags_sha256':sha('compile.sh'),
            'loss':loss,'overall_loss':overall,'selected':selected,
            'global':min(names,key=lambda m:(overall[m],sizes[m],m)),
            'shift':selected['end']}

if __name__=='__main__':
    if not __debug__: raise RuntimeError('run without -O')
    print(json.dumps(select(sys.argv[1] if len(sys.argv)>1 else 'train.csv'),indent=2,sort_keys=True))
