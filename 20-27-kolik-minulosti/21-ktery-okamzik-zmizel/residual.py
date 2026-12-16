"""Look only at response collisions. One query is (optional leading ID, final ID)."""
from collect import *
from build20 import c
from collections import defaultdict
import zlib
def compact():
    text=core(True,True)
    text=text.replace(c(748,748),c(748,748)+'        if(sid!=4U && sid!=20U)continue;\n')
    text=text.replace(c(667,667),c(667,667).replace('CORTEX_SLOTS','21U'))
    host=(HERE/'host21.inc').read_text().replace('if (!strcmp(argv[2],"check"))check21();','if (!strcmp(argv[2],"check"))return 2;')
    src=TEMP/'few.c'
    src.write_text(text+'\n'+host)
    sp.run(['clang','-O3','-Wall','-Wextra','-Wno-psabi','-Wno-sign-compare','-Wno-unused-function','-ffp-contract=off',
            '-fno-fast-math',str(src),'-lm','-o',str(TEMP/'few')],check=True)
    codes=pilots()
    a=run(codes,baseline(),workers=1,compact=True)
    full=unpack((RESULT/'pilot.u16').read_bytes(),len(ALL),codes)
    ensure(unpack(a,len(baseline()),codes)=={s:tuple(full[s][q-4] for _,q in baseline()) for s in codes},'reference')
def pool():
    probes=[]
    for lead in PROBES:
        f=RESULT/('after-%04d.u16'%lead)
        mat=unpack(f.read_bytes(),len(ALL),pilots2())
        probes.extend((lead,q) for q,v in zip(ALL,zip(*mat.values())) if len(set(v))>1)
    return probes
def singles(limit=64):
    info=load(RESULT/'single.json')
    w=len(info['queries'])*2
    data={}
    for i in range(limit):
        f=RESULT/'single'/('%06x.u16'%(i*4096))
        a=f.read_bytes()
        ensure(len(a)==4096*w,'length')
        data.update((i*4096+j//w,a[j:j+w]) for j in range(0,len(a),w))
    return data
def calibration():
    items=singles(16)
    groups=defaultdict(list)
    for code,y in items.items():groups[y].append(code)
    rng=random.Random(92127)
    order=list(items)
    rng.shuffle(order)
    seen=set();pairs=[]
    for s in order:
        group=groups[items[s]]
        if len(group)<2 or items[s] in seen:continue
        seen.add(items[s])
        pairs.append([s,rng.choice([z for z in group if z!=s])])
        if len(pairs)==320:break
    return pairs
def focus():
    ts=time.monotonic()
    compact()
    pairs=calibration()
    codes=sorted(s for pair in pairs for s in pair)
    qs=pool()
    print('pilot',len(qs),'queries on',len(codes),flush=True)
    save(RESULT/'residual.json',dict(pairs=pairs,queries=qs))
    raw=run(codes,qs,workers=2,compact=True)
    with (RESULT/'residual.u16').open('xb') as f:f.write(raw)
    print('seconds',round(time.monotonic()-ts,1),flush=True)
def ranking():
    info=load(RESULT/'residual.json')
    pairs=info['pairs']
    codes=sorted(s for pair in pairs for s in pair)
    choices=[tuple(q) for q in info['queries']]
    data=unpack((RESULT/'residual.u16').read_bytes(),len(choices),codes)
    diffs={q:[i for i,(a,b) in enumerate(pairs) if data[a][j]!=data[b][j]] for j,q in enumerate(choices)}
    hits=[0]*len(pairs);order=[]
    for _ in range(144):
        prior=set(x[0] for x in order)
        q=max((q for q in diffs if q not in order),key=lambda q:sum(1/(1+hits[i]) for i in diffs[q])/(1 if q[0] in prior else 1.12))
        order.append(q)
        for i in diffs[q]:hits[i]+=1
    return order,diffs
if __name__=='__main__':
    check()
    if sys.argv[1]=='pilot':focus()
    if sys.argv[1]=='rank':
        order,diffs=ranking()
        print([(q,len(diffs[q])) for q in order[:10]])
        for k in (8,16,24,32,48,64,96,144,len(diffs)):
            chosen=order[:k] if k<=144 else list(diffs)
            print(k,len(set(i for q in chosen for i in diffs[q])),'of 320',len(set(q[0] for q in chosen)),'leading IDs')
