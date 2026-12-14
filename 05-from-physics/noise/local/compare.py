"""Check three layouts against exactly the same external fixture."""
import csv
from collections import Counter
import sys
from layout import N,Observer,Tree,Pairs
from observer import trace


def trial(kind,fixture):
    start,stream,final=fixture
    model=kind(start)
    assert model.inspect()==start
    assert len(model.mem.targets)==model.DATA+7
    changed=Counter()
    reads=Counter()
    for i,j,v,answer in stream:
        r,w=model.mem.reads,model.mem.writes
        model.put(i,j,v)
        reads[model.mem.reads-r]+=1
        changed[model.mem.writes-w]+=1
        r=model.mem.reads
        assert model.query()==answer
        assert model.mem.reads==r+7
    assert model.inspect()==final
    assert len(stream)==sum(reads.values())==sum(changed.values())==65536
    assert len(stream)-changed[0]==32845
    assert max(changed)<={Observer:147,Tree:31,Pairs:2}[kind]
    assert max(reads)<={Observer:153,Tree:37,Pairs:9}[kind]
    count=lambda c:sum(v*k for k,v in c.items())
    print(f'{kind.__name__}: cells={model.DATA}+7 queries={len(stream)} '
          f'edit_probes={count(reads)} max_probes={max(reads)} '
          f'changes={count(changed)} max_changes={max(changed)} '
          f'per_effective={count(changed)/32845:.6f}',file=sys.stderr)
    return reads,changed


if __name__=='__main__':
    if not __debug__:
        sys.exit('Run without -O')
    fixture=trace()
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow(['design','measure','value','frequency'])
    for kind in (Observer,Tree,Pairs):
        measurements=trial(kind,fixture)
        for label,metric in zip(('edit_probes','changed_positions'),measurements):
            for value,freq in sorted(metric.items()):
                out.writerow([kind.__name__,label,value,freq])
