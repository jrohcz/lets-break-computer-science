"""Check held-out samples and compare frozen choices using paired statistics."""
import csv,json,sys,statistics as st
from pathlib import Path
from select_design import select
from heldout_reader import load

def analyze(root):
    frozen=json.loads((root/'frozen.json').read_text())
    assert select(root/'train.csv')==frozen
    rows,names,regimes,seeds,sizes=load(root/'test.csv','test')
    def key(g,m):
        return frozen['shift'] if g=='shift' else frozen['selected'][g]
    def t(v,m,add):
        return int(v[m]['batch_ns'])+int(v[m]['setup_ns'])*add
    def pairs(g,a,b,add=False,s=None):
        return [t(v,a,add)/t(v,b,add) for (gg,ss,r),v in rows.items() if gg==g and (s is None or ss==s)]
    def score(g,a,add=False):
        return st.geometric_mean(st.median(pairs(g,a,'bits-count',add,s)) for s in seeds)
    def line(g,m,b,add=False):
        z=pairs(g,m,b,add)
        return [*st.quantiles(z,method='inclusive'), sum(r<1 for r in z),len(z)]
    def show(g,m,b,add=False):
        a,b,c,w,n=line(g,m,b,add)
        return f"{b:.3f} [{a:.3f}, {c:.3f}] · {w}/{n}"
    out=['# Held-out timings','',
         'Every sampled response and final state passed. No warmup or failed batches appear as measured rounds. For each regime the three seeds have 11 paired rounds each. A value below 1 means the frozen choice took less time than the reference. Each entry gives median [first quartile, third quartile] followed by the number of faster rounds.','',
         '| Regime | Frozen | vs bits-scan | vs bits-count | vs byte-count | Best on test, hindsight only |',
         '|---|---|---:|---:|---:|---|']
    for g in regimes:
        m=key(g,None)
        best=min(names,key=lambda a:score(g,a))
        out.append(f"| {g} | {m} | {show(g,m,'bits-scan')} | {show(g,m,'bits-count')} | {show(g,m,'byte-count')} | {best} |")
    out+=['','## Charge setup too','',
          '| Regime | Frozen vs bits-count | Global vs bits-count | Best on test with setup, hindsight only |',
          '|---|---:|---:|---|']
    for g in regimes:
        m=key(g,None)
        best=min(names,key=lambda a:score(g,a,True))
        out.append(f"| {g} | {show(g,m,'bits-count',True)} | {show(g,frozen['global'],'bits-count',True)} | {best} |")
    out+=['','## Logical transitions vs time','',
          'Compare Gray and binary counters on each underlying layout. Values above 1 mean extra time for Gray. The two-flip guarantee concerns stored bits, irrespective of how a CPU happens to perform the write.','',
          '| Regime | bits-gray / bits-count | byte-gray / byte-count |',
          '|---|---:|---:|']
    for g in regimes:
        out.append(f"| {g} | {show(g,'bits-gray','bits-count')} | {show(g,'byte-gray','byte-count')} |")
    out+=['','## All candidates','',
          'Table values are median batch nanoseconds divided by 65,536 writes, including the queries specified by the regime. State includes C++ object padding, excludes instructions, stack scratch, fixed lookup data and common inputs and outputs. A 96-byte constant table is used for byte-table.','',
          '| Candidate | Mutable object (B) | '+' | '.join(regimes)+' |','|---|---:|'+'---:|'*len(regimes)]
    for m in names:
        times=[st.median(t(v,m,False) for (gg,s,r),v in rows.items() if gg==g)/65536 for g in regimes]
        out.append(f"| {m} | {sizes[m]} | "+' | '.join(f'{v:.2f}' for v in times)+' |')
    out+=['','Hindsight uses a geometric mean across seeds of median ratios to bits-count, as did selection. The two rankings can differ from comparing unpaired medians. Repeated rounds on one VM are not independent replications across processors.','']
    (root/'RESULTS.md').write_text('\n'.join(out))
    with open(root/'summary.csv','w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['regime','candidate','baseline','with_setup','ratio_q1','median_ratio','ratio_q3','faster','pairs'])
        for g in regimes:
            for a in names:
                for b in ['bits-scan','bits-count','byte-count','byte-table']:
                    for add in [False,True]:
                        w.writerow([g,a,b,int(add),*line(g,a,b,add)])
    print('\n'.join(out[:11]))
if __name__=='__main__':
    if not __debug__: raise RuntimeError("run without -O")
    analyze(Path(sys.argv[1]) if len(sys.argv)>1 else Path('.'))
