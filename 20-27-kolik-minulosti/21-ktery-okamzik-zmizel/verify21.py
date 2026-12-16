"""Offline proof replay. No sockets are opened. Exact row comparisons throughout."""
from study import (HERE,E20,RESULT,TEMP,ALL,PROBES,VOC,P,MASK,END,check,ensure,
                   digest,load,save,rows,pilots)
from common import CRC,PRIOR
from collect import baseline,unpack,pilots2
from cross import nodes
from events import star,choose
from residual import calibration,pool
from extend import selected,load_block,chunks
from witness import audit,queries,TREE,TARGET,representatives,walk
from repeat_witness import verify_live,blocks,paths,verify_chunk
from silicon import ID
from fresh import verify_fresh
from collections import Counter
import itertools,statistics,random,sys,struct,zlib

def reject(test):
    try:test()
    except (RuntimeError,IndexError,StopIteration,ValueError):return
    raise RuntimeError('invalid certificate was accepted')

def inputs21():
    check()
    ensure((HERE/'FOLD-PLAN.sha256').read_text().split()[0]==digest(HERE/'FOLD-PLAN.md'),'fold plan')
    lines=(RESULT/'bos.txt').read_text().splitlines()
    ensure(lines[:2]==['slot 4 diff Wq 680 other 0','slot 20 diff Wq 674 other 0'],'Wq')
    ensure(len(lines)==66,'BOS trials')
    same=[];control=None
    for i,line in enumerate(lines[2:]):
        tag,col,delta,a,b=line.split()
        ensure(tag=='BOS' and int(col)==i and 0<=int(delta)<=1536 and a==b=='430','BOS')
        if int(delta)==0:same.append(i)
        if i==1:control=int(delta)
    ensure(same==[0]+list(range(4,64,8)) and control==1278,'control')
    reference={r['s']:r['y'] for r in rows(E20/'results/sky.jsonl')}
    def distance(a,b):return sum(u!=v for u,v in zip(reference[a],reference[b]))
    ensure(max(distance(a,b) for a,b in itertools.combinations(same,2))==distance(4,20)==39,'variant choice')
    tab=unpack((RESULT/'pilot.u16').read_bytes(),len(ALL),pilots())
    ensure(list(tab[0])==reference[4] and list(tab[MASK])==reference[20],'extremes')
    ensure(max(map(max,tab.values()))<2048,'pilot ids')
    return tab,dict(changed_Wq_bytes=[680,674],unchanged_BOS_slots=same,
                    BOS_float_count=1536,control_slot1_changed=control,output_distance=39)

def all_single(pilot):
    meta=load(RESULT/'single.json')
    qs=baseline()
    ensure(len(set(qs))==len(qs)==62 and all(a==END and q in ALL for a,q in qs),'single questions')
    ensure(meta==dict(queries=[list(x) for x in qs],count=MASK+1,rows_per_block=4096),'single metadata')
    sel=[q-4 for _,q in qs]
    words=[None]*(MASK+1)
    for i in range(64):
        data=load_block(i,62)
        ensure(max(memoryview(data).cast('H'))<2048,'id')
        words[4096*i:4096*(i+1)]=chunks(data,124)
    for code,y in pilot.items():
        ensure(struct.unpack('<62H',words[code])==tuple(y[j] for j in sel),'pilot/large')
    for code,y in unpack((RESULT/'star.u16').read_bytes(),62,star()).items():
        ensure(struct.unpack('<62H',words[code])==y,'star/large')
    counts=Counter(words)
    stats=dict(histories=len(words),questions=len(qs),classes=len(counts),
               bits=(len(counts)-1).bit_length(),unique=sum(v==1 for v in counts.values()),largest=max(counts.values()))
    ensure((stats['classes'],stats['unique'],stats['largest'])==(27727,9464,2178),'single classes')
    return words,{q:i for i,(_,q) in enumerate(qs)},stats

def twice(words):
    chosen=selected()
    qs=queries()
    ensure(len(qs)==len(set(qs))==94 and qs[:62]==baseline() and qs[62:]==chosen,'choice')
    ensure(all(t in PROBES and q in ALL for t,q in chosen),'second question domain')
    prep=load(RESULT/'residual.json')
    pairs=calibration();allq=pool()
    ensure(prep['pairs']==pairs and prep['queries']==[list(q) for q in allq],'selection')
    ensure(len(pairs)==320 and len(allq)==744 and all(a!=b and words[a]==words[b] for a,b in pairs),'equal priors')
    codes=sorted(s for pair in pairs for s in pair)
    probe=unpack((RESULT/'residual.u16').read_bytes(),len(allq),codes)
    ensure(max(map(max,probe.values()))<2048,'probe id')
    subs=[allq.index(q) for q in chosen]
    focus={s:tuple(y[k] for k in subs) for s,y in probe.items()}
    tab={t:unpack((RESULT/('after-%04d.u16'%t)).read_bytes(),len(ALL),pilots2()) for t in PROBES}
    ensure(all(max(map(max,v.values()))<2048 for v in tab.values()),'pilot 2 id')
    check2={s:tuple(tab[t][s][q-4] for t,q in chosen) for s in pilots2()}
    group=set()
    counts=[]
    files=sorted((RESULT/'pairs32').glob('*.z'))
    for i,f in enumerate(files):
        ensure(f.name=='%06x.z'%i,'block sequence')
        raw=zlib.decompress(f.read_bytes())
        ensure(len(raw)==4096*64 and max(memoryview(raw).cast('H'))<2048,'double id')
        for s,b in enumerate(chunks(raw,64),start=i*4096):
            if s in focus:ensure(focus[s]==struct.unpack('<32H',b),'probe repeat')
            if s in check2:ensure(check2[s]==struct.unpack('<32H',b),'pilot 2 repeat')
            group.add(words[s]+b)
        counts.append(len(group))
    ensure(len(files)==42 and counts[-2:]==[129953,133109] and max(counts[:-1])<TARGET,'stopping point')
    return tab,dict(extra_questions=len(chosen),leading_ids=len(set(t for t,q in chosen)),
                    pilot_probes=len(allq),calibration_pairs=len(pairs),histories=len(files)*4096,
                    unique_rows=len(group),classes_by_block=counts,minimum_fixed_bits=(len(group)-1).bit_length())

def word_at(words,index,code,q):
    return struct.unpack_from('<H',words[code],2*index[q])[0]

def check_events(words,index,tab):
    sample=choose()
    ensure([r['position'] for r in sample]==list(range(1,19)),'event coverage')
    first=rows(RESULT/'E20-pairs.jsonl');new=rows(RESULT/'observed.jsonl')
    ensure(len(first)==72 and len(new)==72+64,'trial count')
    trial=0
    for row in sample:
        i=row['position'];q=row['q']
        ensure(row['a']^row['b']==1<<(18-i) and row['ya']!=row['yb'],'event witness')
        for label in ('a','b'):
            c=row[label];y=word_at(words,index,c,q)
            ensure(y==row['y'+label],'sample id')
            for bos in (0,1):
                old=first[trial];f=new[trial]
                ensure((old['i'],old['label'],old['bos'],old['history'],old['q'],old['y'])==(i,label,bos,c+(bos<<18),q,y),'E20')
                ensure(old['prefix']['result']==19 and old['answer']['result']==y*2049,'return')
                ensure((f['kind'],f['i'],f['label'],f['fold'],f['code'],f['q'],f['y'])==('one',i,label,bool(bos),c,q,y),'E21')
                ensure(f['trial']['result']==19,'E21 restore')
                trial+=1
    rng=random.Random(92121)
    for c,r in zip(pilots2(),new[72:]):
        chosen=[[t,rng.choice(ALL)] for t in PROBES for _ in range(2)]
        ensure(r['code']==c and r['qs']==chosen and r['kind']=='two' and r['trial']['result']==19,'second')
        ensure(r['ys']==[tab[t][c][q-4] for t,q in chosen],'second id')
    todo=sorted({(v[tag],v['q']) for v in sample for tag in ('a','b')})
    todo.extend((c,q) for c in (0,MASK) for q in [17,284])
    data=(RESULT/'naive.txt').read_text().splitlines()
    ensure(len(data)==len(todo)==33,'splice trials')
    fail=[]
    for line,expected in zip(data,todo):
        code,q,y,guess,fold,*layers=map(int,line.split())
        ensure((code,q)==expected and y==fold and len(layers)==6 and layers[:2]==[0,0],'naive')
        if q in index:ensure(y==word_at(words,index,code,q),'naive answer')
        else:ensure(q==17 and y==316,'period')
        ensure(all(0<=mask<1<<19 for mask in layers),'mask')
        if code in [0,MASK]:ensure(not any(layers) and y==guess,'extremes')
        if guess!=y:
            ensure(layers[2]!=0,'first affected layer')
            fail.append([code,q,y,guess])
    ensure(len(fail)==9 and [1024,1232,331,1498] in fail,'observable failure')
    return dict(single_effects=sample,original_trials=len(first),replay_trials=trial,double_trials=2048,
                naive_trials=len(data),naive_failures=fail)

def validate_boot():
    res=[]
    ref=[v['gen_ids'] for v in load(PRIOR/'golden_eval.json')]
    ensure(len(ref)==5 and sum(map(len,ref))==593,'reference')
    for suffix in ('','2'):
        boot=load(RESULT/('chip%s.json'%suffix))
        p=(RESULT/('pxe-cut%s.txt'%('-2' if suffix else ''))).read_text().split()[1]
        ensure(boot['sha']==p==digest(TEMP/'cut.pxe') and boot['crc']==CRC,'image')
        ensure(boot['status']==[ID,8604032,172032,6144,2900,16,0,0,0],'status')
        ensure(boot['golden']==ref and boot['seed']['result']==172032 and boot['small_tree']['result']==nodes(0,16),'activation')
        res.append(boot['seed']['cpu_us'])
    return dict(image_sha256=p,pxe_bytes=(TEMP/'cut.pxe').stat().st_size,precompute_us=res,
                public_bytes=172032,reference_passes=len(res),ids_per_pass=593)

def validate_induction():
    native=(RESULT/'induction.txt').read_text().splitlines()
    chip=rows(RESULT/'tree.jsonl')
    ensure(len(native)==64 and len(chip)==1024,'blocks')
    total=[0,0]
    for i,line in enumerate(native):
        a,b,n=map(int,line.split())
        ensure((a,b)==(i*4096,4096) and n==nodes(a,b),'ARM nodes')
        total[0]+=n
    for i,r in enumerate(chip):
        a=r['i'];b=r['n'];n=r['measurement']['result']
        ensure((a,b)==(i*256,256) and n==nodes(a,b),'x86 nodes')
        total[1]+=n
    ensure(total==[524286,524286],'complete induction')
    return dict(arm_nodes=total[0],x86_nodes=total[1],bytes_per_node=6144,
                compared_bytes_per_device=total[0]*6144,chip_retries=sum(r['retries'] for r in chip),
                chip_compute_seconds=round(sum(r['measurement']['cpu_us'] for r in chip)/1e6,6))

def timing(words,index):
    rng=random.Random(921222)
    data=rows(RESULT/'time.jsonl')
    ensure(len(data)==44,'timing')
    trials={};ratios=[]
    for rep in range(-1,21):
        c=rng.randrange(MASK+1);modes=[0,1];rng.shuffle(modes)
        for k,mode in enumerate(modes):
            r=data[(rep+1)*2+k];obs=r['trial']
            ensure((r['rep'],r['a'],r['mode'],obs['result'])==(rep,c,mode,19),'order')
            ensure(r['y']==[word_at(words,index,c,q) for q in [284,1057]],'timed results')
            ensure(abs(obs['cycles']/2900-obs['cpu_us'])<.001 and obs['pkg_uj']>0,'tsc')
            trials[rep,mode]=obs
        if rep>=0:ratios.append(trials[rep,0]['cpu_us']/trials[rep,1]['cpu_us'])
    med=statistics.median
    def series(k):return [med(trials[j,m][k] for j in range(21)) for m in (0,1)]
    return dict(repeats=21,warmups=1,raw_folded_cpu_us=series('cpu_us'),raw_folded_rtt_us=series('rtt_us'),
                raw_folded_pkg_uj=series('pkg_uj'),median_paired_ratio=round(med(ratios),6))

def proof():
    rep=representatives()
    tree=zlib.decompress(TREE.read_bytes())
    stats=audit(tree,rep)
    ensure(stats==load(RESULT/'separate.json') and len(rep)==TARGET and stats['min_bits']==18,'tree proof')
    code,cols,ys=next(walk(tree))
    # A changed observation on the first path invalidates the certificate.
    bad=rep[code]
    p=2*cols[0]
    rep[code]=bad[:p]+bytes([bad[p]^1])+bad[p+1:]
    reject(lambda:audit(tree,rep))
    rep[code]=bad
    reject(lambda:next(walk(bytes([94,2,0,0,255,1,1,0]))))
    return stats

def validate_evidence(pending):
    progress=rows(RESULT/'x86-progress.jsonl')
    if pending:
        for i,batch in enumerate(blocks(zlib.decompress(TREE.read_bytes()))):
            if i>=len(progress):break
            verify_chunk(batch,paths(i))
        return dict(complete=False,blocks=len(progress))
    live=verify_live()
    ensure(len(progress)==257 and len(list((RESULT/'leaves').glob('*.z')))==257,'leaf blocks')
    for i,r in enumerate(progress):
        ensure((r['block'],r['n'])==(i,512 if i<256 else 1) and r['sec']>0,'coverage')
    ensure(sum(r['n'] for r in progress)==TARGET and live['probes']==2164256,'all leaves')
    # A single altered answer must fail on an otherwise valid real block.
    class Altered:
        def read_bytes(self):
            data=bytearray(zlib.decompress(paths(0).read_bytes()))
            data[4]^=1
            return zlib.compress(data)
    batch=next(blocks(zlib.decompress(TREE.read_bytes())))
    reject(lambda:verify_chunk(batch,Altered()))
    return dict(complete=True,blocks=len(progress),**live,retries=sum(r['retries'] for r in progress),
                seconds=round(sum(r['sec'] for r in progress),4))

def verify(pending=False):
    pilot,src=inputs21()
    words,index,single=all_single(pilot)
    print('single',single,flush=True)
    tab,pairs=twice(words)
    print('combined',pairs['histories'],pairs['unique_rows'],flush=True)
    events=check_events(words,index,tab)
    report=dict(inputs=src,single=single,combined=pairs,events=events,boot=validate_boot(),
                induction=validate_induction(),times=timing(words,index),certificate=proof(),
                x86=validate_evidence(pending))
    if not pending or len(list((RESULT/'fresh').glob('*.z')))==65:
        report['arm_replay']=verify_fresh()
    print(report['induction'],report['times'],report['x86'],flush=True)
    return report

if __name__=='__main__':
    pending='--pending' in sys.argv
    ensure(not (pending and '--record' in sys.argv),'pending cannot record results')
    report=verify(pending)
    if pending:print('interim check only')
    else:
        p=RESULT/'summary.json'
        if '--record' in sys.argv and not p.exists():save(p,report)
        ensure(load(p)==report,'summary')
        print('E21 OK')
