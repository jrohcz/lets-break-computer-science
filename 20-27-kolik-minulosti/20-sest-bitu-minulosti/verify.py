"""Offline audit, including exact comparisons and lower bounds. No network."""
from collections import Counter
import statistics as st
import sys
from common import *
from bench import arm,schedule
from questions import lower,fixed,adaptive,split
from involution import check as proof_check

def test_bench():
    events=rows(OUT/'audit.jsonl')
    cross=[r for r in events if r['op']=='traverse']
    ensure([(r['s'],r['result']) for r in cross]==[(s,64) for s in range(64)],'all pairs')
    ref=schedule()
    reps=range(11)
    ds=(1,2,4,8,16,32,64)
    ensure(len(ref)==84,'schedules')
    raw=[r for r in events if r['op']=='trial']
    moves=[r for r in events if r['op']=='move']
    ensure(len(raw)==252 and len(moves)==24 and len(events)==340,'trial counts')
    trials={(r['rep'],r['dwell'],r['mode']):r for r in raw}
    shift={(r['rep'],r['mode']):r for r in moves}
    for r in range(-1,11):
        for d in ds:
            for k in range(3):
                x=trials[r,d,k]
                ensure(x['result']==len(x['ids'])==64 and x['start']==(13+17*(r+1))%64 and
                       ref[r,d,x['start']]==x['ids'],'schedule vs native')
        for k in (1,2):
            ensure(shift[r,k]['result']==0 and shift[r,k]['n']==(128 if k==1 else 8192),'swap')
    def aggregate(get,modes):
        data={}
        for k in modes:
            data[str(k)]={}
            for metric in ('cpu_us','pkg_uj','pp0_uj'):
                def value(i,m):
                    x=get(i,m)
                    return x[metric]/x.get('n',64)
                values=[value(r,k) for r in reps]
                ratios=[value(r,k)/value(r,2) for r in reps]
                data[str(k)][metric]=dict(median=st.median(values),minimum=min(values),maximum=max(values),
                  paired_ratio_to_patch=st.median(ratios),patch_smaller=sum(z>1 for z in ratios))
        return data
    gen={str(d):aggregate(lambda i,m:trials[i,d,m],range(3)) for d in ds}
    copy=aggregate(lambda i,m:shift[i,m],(1,2))
    changes=[list(map(int,l.split())) for l in (OUT/'mac_check.txt').read_text().splitlines()]
    ensure([(i,n) for i,n,_ in changes]==[(i,64) for i in range(64)] and changes[0][2]==0 and
           (OUT/'mac_check.txt').read_bytes()==(OUT/'mac_san.txt').read_bytes(),'host audit')
    return dict(pairs=4096,bytes_compared_per_platform=4096*SLOT,changed_bytes_from_slot0=[r[2] for r in changes],
       physical_bank=64*SLOT,ids_including_warmup=252*64,ids_measured=231*64,per_switch=copy,per_token=gen)

def records():
    golden=[p['gen_ids'] for p in load(PRIOR/'golden_eval.json')]
    m=arm()
    grid=rows(OUT/'sky.jsonl')
    ensure(len(grid)==64 and {r['s']:r['y'] for r in grid}==m,'Mac vs one')
    for s,y in m.items():ensure(all(0<=v<2048 for v in y),'ID')
    old=rows(OUT/'e17.jsonl')
    ensure(len(old)==1024 and {(r['s'],r['q']):r['y'] for r in old}==
           {(s,q):m[s][q-4] for s in range(64) for q in PROBES},'original E17')
    for mode in ('audit','one'):
        info=load(OUT/(mode+'.json'))
        ensure(info['crc']==CRC and info['golden']==golden and info['mode']==mode,'golden')
        ensure(info['status']['image']==0x20300100+int(mode=='audit') and info['status']['extra_slots']==64*int(mode=='audit'),'image')
        ensure([r['result'] for r in info['proof']]==[511,7<<24,511],'RUP')
        ensure(info['pxe']==(OUT/('pxe-'+mode+'.txt')).read_text().split()[1],'PXE')
        img=BUILD/(mode+'.pxe')
        if img.exists():ensure(digest(img)==info['pxe'],'image hash')
    choices=fixed(m)
    tree=adaptive(m)
    ensure(tree['depth']==6 and len(tree['outliers'])==4 and len(m)-4>3*2**4,'five impossible')
    o=rows(OUT/'observe.jsonl')
    ensure(len(o)==64 and {r['s'] for r in o}==set(m),'live witnesses')
    for r in o:
        s=r['s']
        ensure(r['guess']==r['second']==s and r['adaptive']==tree['paths'][s] and
               r['fixed']==[m[s][q-4] for q in choices['ids']],'observation')
    def stats(qs):
        n=len(split(m,qs))
        return dict(classes=n,bits=(n-1).bit_length(),replay_errors=sum(m[s][q-4]!=m[0][q-4] for q in qs for s in m))
    arity={q:len(split(m,[q])) for q in ALL}
    words=[459,1708,1550,1184,1069,591,1344,284,1873,633,349,641]
    ensure(stats(words)['classes']==64,'word set')
    summary=dict(period=stats([17]),sixteen=stats(PROBES),all=stats(ALL),arities={str(k):n for k,n in Counter(arity.values()).items()},
                 informative=[q for q in ALL if arity[q]>1],words=words,was={str(k):v for k,v in Counter(m[s][280] for s in m).items()},
                 checked_E17=len(old),checked_E20=len(grid)*SIZE,retries=sum(r['retries'] for r in grid+old),
                 fixed=choices,adaptive_depth=tree['depth'],adaptive_lengths={str(k):n for k,n in Counter(map(len,tree['paths'])).items()})
    return summary,tree,lower(m)
def verify(save_new=False):
    from make_rules import validate
    inputs()
    proof_check()
    validate(save_new)
    table,tree,counts=records()
    conclusion=dict(physical=test_bench(),observable=table)
    for name,obj in [('summary.json',conclusion),('decision_tree.json',tree),('six_excluded.json',counts)]:
        path=OUT/name
        if save_new and not path.exists():save(path,obj)
        ensure(load(path)==obj,name)
    print('OK',table['all'],'fixed',table['fixed']['ids'],'adaptive',tree['depth'])
if __name__=='__main__':verify('--record' in sys.argv)
