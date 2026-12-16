"""Independent offline audit. Contains no call that contacts a device."""
from silicon24 import verify_handoffs,ID
from model24 import verify_original
from traces import *
from receiver import Choices

def arithmetic():
    report,blob,ids,prefix,acts=compile24()
    ensure(report==load(OUT/'counts.json') and blob==RULES.read_bytes(),'original')
    more,other,rep,edges,old=compute()
    ensure(more==load(OUT/'one-more.json') and other[0][0]==0 and old==ids,'extension counts')
    second=extension(more,edges)
    ensure(second==WIDER.read_bytes(),'extension ROM')
    info=load(OUT/'layout.json')
    ensure(len(blob)==info['bytes_A']==885464 and len(second)==info['bytes_extension']==981088,'tables')
    ensure(zlib.crc32(blob+second)==info['crc32'] and hashlib.sha256(blob+second).hexdigest()==info['sha256'],'joint')
    ensure(report['total']==201684 and more['total']==218679,'state counts')
    for test in (report,more):
        ensure(test['with_time']==16 and test['without_time_ready']==18,'minimum width')
    ensure(report['widths'][18]==15 and more['widths'][18]==16,'last')
    ensure(more['extra_bits_given_old']==[0]*14+[1,2,3,2,1],'surcharge')
    ensure(more['samples'][16]['old']==988 and len(more['samples'][16]['prefixes'])==5,'five')
    # For every class of the expanded task the old class is a function
    # of the new one. The local index within this old class is sufficient,
    # even with the remaining choices still unknown.
    for k in range(19):
        to_old={};ranks={}
        for i,u in enumerate(other[k]):
            v=ids[k][i]
            ensure(to_old.setdefault(u,v)==v,'projection')
            names=ranks.setdefault(v,{})
            names.setdefault(u,len(names))
        limit=max(len(group) for group in ranks.values())
        ensure((limit-1).bit_length()==more['extra_bits_given_old'][k],'minimal tag')
        if k<18:
            for x,(a,b) in enumerate(edges[k]):
                children=[ids[k+1][(rep[k][x]<<1)+d] for d in (0,1)]
                ensure(tuple(children)==acts[k][to_old[x]],'commutes')
    # An independent reader with no neural arithmetic; check every edge
    # both with a supplied clock and in an autonomous machine.
    machine=Choices()
    for k in range(19):
        for i,item in enumerate(acts[k]):
            w=machine.off[k]+i
            ensure(machine.clock(w)==k,'time by state')
            if k<18:
                ensure(machine.read(w,QUESTIONS[0])==65535,'not yet')
                for t in (0,1):
                    ensure(machine.advance(i,k,t)==item[t] and machine.step(w,t)==machine.off[k+1]+item[t],'transition')
            else:
                ensure(machine.step(w,0)==machine.step(w,1)==w,'stable after end')
                y=tuple(machine.read_at(i,k,q) for q in QUESTIONS)
                ensure(struct.pack('<62H',*y)==item,'all Python outputs')
    print('partitions, timing, all old and refined codes OK',flush=True)
    return (inputs(),ids,other,checked_extra())

def erasure(bundle):
    data,a,b,extra=bundle
    rows_to_test=[1029,17413,33797,50181,58373]
    ensure([a[16][s] for s in rows_to_test]==[988]*5,'old label')
    layers=[b[16][s] for s in rows_to_test]
    ensure(layers==[999,16392,29953,43866,50040],'new labels')
    earlier={data[4*WIDTH*s:4*WIDTH*(s+1)] for s in rows_to_test}
    patterns=[[extra[4*s+t] for t in range(4)] for s in rows_to_test]
    ensure(len(earlier)==1 and len({tuple(p) for p in patterns})==5,'branch count')
    ensure([a[17][v] for v in (4573,70109)]==[3681,36449] and (4573^70109)==1<<16,'once')
    ensure(data[9146*124:9147*124]==data[140218*124:140219*124],'before')
    ensure(extra[9146]!=extra[140218],'counterfactual')
    return dict(old=988,prefixes=rows_to_test,refined=layers,outputs=patterns)

def negative(bundle):
    for mode in range(4):
        raw=bytearray(zlib.decompress(file('arm',mode,0).read_bytes()))
        for i in [0,72,len(raw)-1]:
            raw[i]^=1
            try:compare('arm',mode,0,raw,bundle)
            except RuntimeError as err:ensure('differing byte' in str(err),'wrong reason')
            else:raise RuntimeError('altered observation passed')
            raw[i]^=1
    print('detected twelve altered state or answer bytes',flush=True)

def verify(pending=False):
    bundle=arithmetic()
    example=erasure(bundle)
    replay('arm',bundle)
    negative(bundle)
    if pending:return None
    verify_original()
    hands=verify_handoffs(bundle)
    replay('x86',bundle)
    progress=rows(OUT/'progress.jsonl')
    ensure([(r['mode'],r['block']) for r in progress]==[(m,i) for m in range(4) for i in range(64)],'progress')
    chip=load(OUT/'chip.json')
    pxe=BUILD/'event24.pxe'
    ensure(chip['image']==digest(pxe)==(OUT/'pxe-event24.txt').read_text().split()[1],'x86 image')
    info=load(OUT/'layout.json')
    ensure(chip['after'][:4]==[ID,info['total'],1,info['total']] and chip['after'][6:]==[4,info['crc32'],2900],'new image')
    ensure(load(OUT/'last.json')['status']==chip['after'][:4]+[0]+chip['after'][5:],'empty')
    return dict(prefix_witness=example,program_bytes=[info['bytes_A'],info['bytes_extension']],
                pxe_bytes=pxe.stat().st_size,modes=4,paths_per_mode=262144,
                states_per_device=4*18*(1<<18),returned_ids_per_device=(2*62+2*63)*(1<<18),
                original_model_ids=len(rows(OUT/'on-original.jsonl'))*63,
                handoffs=hands,trace_retries=sum(r['retries'] for r in progress),
                acquisition_seconds=round(sum(r['seconds'] for r in progress),4))

if __name__=='__main__':
    pending='--pending' in sys.argv
    ensure(not(pending and '--record' in sys.argv),'pending')
    report=verify(pending)
    if pending:print('interim check only')
    else:
        dest=OUT/'summary.json'
        if '--record' in sys.argv and not dest.exists():save(dest,report)
        ensure(load(dest)==report,'summary')
        print('E24 OK',report)
