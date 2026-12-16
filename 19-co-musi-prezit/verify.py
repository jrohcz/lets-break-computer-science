"""Audit the recorded data without a network. --native re-executes the arm64 reference."""
import hashlib
import json
import random
from statistics import median
import subprocess
import sys
import tempfile
from pathlib import Path
from common import ROOT, RESULTS, MODEL, E18, PROBES, VOC, ensure, read_json,old_decode
from cases import cases
from classes import table,analyze
from codec import recipe,from_other,choices
from compile19 import compile_for
from machine import Machine,ACTIONS
from sampler import tosses

def rows(file):
    return [json.loads(l) for l in (RESULTS/file).read_text().splitlines()]

def identities():
    for line in (ROOT/'PLAN.sha256').read_text().splitlines():
        expected,name=line.split()
        ensure(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==expected,'plan')
    baseline={line.split()[1]:line.split()[0] for line in (ROOT/'reference/e18.sha256').read_text().splitlines()}
    for p in (E18/'upstream').iterdir():
        if p.is_file(): ensure(hashlib.sha256(p.read_bytes()).hexdigest()==baseline['upstream/'+p.name],p.name)
    for name in ['build/time18.pxe','build/arm.c','link18.py','continue18.py','handoff.py']:
        ensure(hashlib.sha256((E18/name).read_bytes()).hexdigest()==baseline[name],name)
    for f in (ROOT/'reference').glob('*.e18'):
        ensure(hashlib.sha256(f.read_bytes()).hexdigest()==baseline['results/story/'+f.name],f.name)
    digest=(RESULTS/'pxe.txt').read_text().split()[-1]
    ensure(hashlib.sha256((ROOT/'build/time19.pxe').read_bytes()).hexdigest()==digest,'boot image')
    ensure('Reference IDs 593' in (RESULTS/'boot.log').read_text(),'regression')

def classes():
    t=table(RESULTS/'native.txt',RESULTS/'answers.jsonl')
    cert,stats=analyze(t)
    ensure(read_json(RESULTS/'partitions.json')==cert and read_json(RESULTS/'classes.json')==json.loads(json.dumps(stats)),'partitions')
    sizes={}
    for m in [1,2,3,17]:
        f=(ROOT/f'tables/{m}.bin').read_bytes()
        ensure(f==compile_for(t,m),'standalone tables')
        mach=Machine(f)
        groups=set()
        for x,r in enumerate(t,4):
            code=mach.encode(x)
            groups.add(code)
            correct=[r['natural'][0]]+r['answers'][:m-1]
            ensure([mach.answer(code,q) for q in ACTIONS[:m]]==correct,'finite decoder')
        ensure(mach.count==len(groups)==cert['choice'][m-1]['classes'],'finite classes')
        sizes[m]=[mach.count,mach.width,len(f)]
    return dict(model_outputs=stats['matched_ids'],H1=sizes[17][0]>1024,tables=sizes)

def witnesses(partial):
    d=read_json(RESULTS/'depth.json')
    w=read_json(RESULTS/'witness.json')
    live=read_json(RESULTS/'physical_witness.json')
    text=read_json(RESULTS/'same_text.json')
    fork=read_json(RESULTS/'fork.json')
    ensure(d['xs']==w['xs']==[r['x'] for r in live],'histories')
    ensure(len(d['future'])==254 and 1 not in d['future'],'uninterrupted length')
    ensure(len(text['choices'][0])==len(text['choices'][1]) and text['choices'][0][-1]==text['choices'][1][-1],'alignment')
    ensure(text['choices'][0]!=text['choices'][1] and text['future'][0][0]!=text['future'][1][0],'ambiguous rendering')
    for i,r in enumerate(live):
        ensure(''.join(VOC[x] for x in text['choices'][i])==text['text'] and r['text']==text['future'][i],'text')
        ensure(r['free']==d['future'] and r['free'][:240]==w['future'][i],'free branch')
        ensure(w['answers'][i]==r['first'] and d['answers'][i]==r['late'],'branch')
        f=fork[i]
        ensure(f['pos']==d['last']+2 and f['free']==d['future'][d['last']:],'restored tail')
        ensure(f['forced']['result']==r['late'] and f['first']['result']==f['free'][0],'forced input')
        b=(RESULTS/'fork'/f'{i}.e19').read_bytes()
        shape=recipe(b)
        seq=[0,d['xs'][i]]+d['future'][:d['last']]
        shape.check(seq)
        ensure(shape.n==len(seq)-1 and len(b)==f['bytes'],'fork file')
    scan=rows('depth_x86.jsonl')
    expected=list(range(253))
    random.Random(190241).shuffle(expected)
    ensure([r['t'] for r in scan]==(expected[:len(scan)] if partial else expected),'scan coverage')
    for r in scan:
        t=r['t']
        ensure(r['pair']==[a[16*t:16*t+16] for a in d['grid']],'grid disagreement')
    diffs=[divmod(i,16) for i,(a,b) in enumerate(zip(*d['grid'])) if a!=b]
    ensure(len(d['grid'][0])==len(d['grid'][1])==253*16,'matrix columns')
    ensure(len(diffs)==d['count'] and max(diffs)==(d['last'],PROBES.index(d['probe'])),'last split')
    return dict(H2=live[0]['first']!=live[1]['first'],common=len(d['future']),device_cells=len(scan)*32,
                different_cells=len(diffs),different_positions=len(set(t for t,q in diffs)),
                last=d['last'],to_positions=[t for t,q in diffs if PROBES[q]==269])

def verify_rows(raw,ops):
    idx={(r['case'],r.get('op',0),r['rep'],r['j']):r for r in raw}
    ensure(len(idx)==len(raw),'duplicates')
    settings=read_json(RESULTS/'files/sizes.json')
    expected=set()
    ref=dict(cases())
    rng=random.Random(243191 if ops==[0] else 243192)
    byte_count=0
    for case,ids in ref.items():
        s=settings[case]
        n=len(ids)-1
        ensure(n==s['n'],'case length')
        predicted=ids[1:].copy()
        for pos,est in zip(s['events'],s['predicted']):
            ensure(ids[pos]!=est,'unexpected event')
            predicted[pos-1]=est
        for op in ops:
            for rep in (range(-1,7) if case=='story' else [0]):
                order=s['selected'].copy()
                rng.shuffle(order)
                for i,j in enumerate(order):
                    key=(case,op,rep,j)
                    expected.add(key)
                    r=idx[key]
                    b=(RESULTS/'files'/f'{case}-{j}.e19').read_bytes()
                    dec=recipe(b)
                    decoded=dec.literals.copy()
                    for pos in range(j+1,n+1):
                        y=predicted[pos-1]
                        decoded.append(from_other(dec.corrections[pos],y) if pos in dec.corrections else y)
                    dec.check(decoded)
                    ensure(decoded==ids and len(b)==s['sizes'][j],'reconstruction')
                    ensure(r['index']==i and r['diff']==0 and r['cycles']>0 and r['pkg_nj' if op==0 else 'pkg_uj']>0,'trial')
                    byte_count+=(n+(op!=28))*6144
                    if op:
                        ensure(r['tx']==24+len(b) and r['rx']==48 and r['elapsed_ns']>=r['cpu_us']*1000,'packet')
                        target=ids[-1] if op==28 else idx[case,29,0,n]['result']
                        ensure(target==r['result'],'on-chip prediction')
                    else:
                        ensure(r['history_ok'] and r['file_bytes']==len(b) and r['rx']==48*(1+n-j),'client')
                        ensure(r['tx']==24*r['calls']+(11*j+7)//8 and r['first_ns']>=r['restore_ns'],'requests')
    ensure(set(idx)==expected,'measurement set')
    return idx,byte_count

def recovery():
    settings=read_json(RESULTS/'files/sizes.json')
    base=read_json(RESULTS/'resumed.json')
    direct=read_json(RESULTS/'direct.json')
    ref=old_decode((ROOT/'reference/3-mac.e18').read_bytes())
    ensure(base['ids']+base['future']==ref and ref[129:]==direct['continued'],'full story')
    ensure(direct['pos']==len(ref)-1 and direct['first']['result']==ref[129],'direct position')
    old,ob=verify_rows(rows('costs.jsonl'),[0])
    new,nb=verify_rows(rows('onchip.jsonl'),[28,29])
    for key,r in old.items():
        name,op,rep,j=key
        ensure(new[name,29,rep,j]['result']==r['first'],'cross-boot token')
    s=settings['story']
    outcomes=[]
    for j in s['selected']:
        def med(op,key):
            group=old if op==0 else new
            return median(group['story',op,rep,j][key] for rep in range(7))
        outcomes.append(dict(j=j,bytes=s['sizes'][j],client_restore_ms=med(0,'restore_ns')/1e6,
                             client_tx=med(0,'tx'),client_rx=med(0,'rx'),
                             node_restore_ms=med(28,'elapsed_ns')/1e6,
                             node_first_ms=med(29,'elapsed_ns')/1e6,
                             package_mj=med(29,'pkg_uj')/1000,tx=med(29,'tx'),rx=med(29,'rx')))
    small=outcomes[0]
    ensure(s['split']==0 and small['bytes']==min(s['sizes']),'shortest split')
    return dict(H3=small['bytes']<=48,H4=small['client_restore_ms']>outcomes[-1]['client_restore_ms'],
                observations=len(new)+len(old),compared_bytes=nb+ob,remaining_ids=len(direct['continued']),
                price=outcomes)

def policy():
    s=read_json(RESULTS/'sampler.json')
    node=read_json(RESULTS/'onchip_samples.json')
    seeds=[tosses(t) for t in range(65536)]
    matched=[t for t in seeds if not any(t[:8])]
    suffix=sorted(set(t[8:] for t in matched))
    ensure(len(matched)==s['matching_seeds'] and len(suffix)==len(node['pairs'])==len(s['evidence']),'seeds')
    answers=set()
    for r,t,pairs in zip(s['evidence'],suffix,node['pairs']):
        ensure(r['pairs']==pairs and list(t)==r['decisions'],'candidates')
        ensure(all(a!=b for a,b in pairs),'top-two tie rule')
        ids=[p[b] for p,b in zip(pairs,t)]
        ensure(ids==r['output'] and (len(ids)==8 or ids[-1]==1) and 1 not in ids[:-1],'policy result')
        answers.add(tuple(ids))
    ensure(len(answers)==s['classes'] and (len(answers)-1).bit_length()==s['bits'],'classes')
    a,b=node['examples']
    ensure(a['generated'][:8]==b['generated'][:8]==s['prefix'] and a['cut_signature']==b['cut_signature'],'matching cut')
    ensure(a['generated'][8]!=b['generated'][8],'ambiguity')
    for d,e in zip(node['examples'],s['examples']):
        ensure(d['generated']==e['ids'] and d['seed']==e['seed'] and list(tosses(d['seed']))==e['decisions'],'seed witness')
    return dict(seeds=len(matched),outcomes=len(answers),required_bits=s['bits'])

def main():
    identities()
    partial='--partial' in sys.argv
    info=dict(**classes(),**witnesses(partial),**recovery(),**policy())
    if '--native' in sys.argv:
        from oracle import matrix
        from test_codec import comparison,neural
        from witness import late
        from sampler import policy as sample
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'native.txt'
            matrix(out)
            table(out,RESULTS/'answers.jsonl')
        ensure(late()==read_json(RESULTS/'depth.json'),'native branch scan')
        ensure(json.loads(json.dumps(sample()))==read_json(RESULTS/'sampler.json'),'native sampling')
        print('Codec and inference tests',comparison(),neural())
    text=json.dumps(info,indent=2,allow_nan=False)+'\n'
    if not partial:
        path=RESULTS/'summary.json'
        if '--write' in sys.argv:path.write_text(text)
        else:ensure(path.read_text()==text,'summary')
    print(text)
if __name__=='__main__':main()
