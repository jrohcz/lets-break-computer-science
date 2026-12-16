"""Post-plan test on native E19. OP28 restores and OP29 restores and predicts."""
import json
import random
import sys
import time
from cases import cases
from common import RESULTS,ensure,read_json,connect,close,wipe,save
from node19 import identity,restore
from oracle import inference
from sampler import tosses

def measure(c,folder,dest):
    ss=read_json(folder/'sizes.json')
    rng=random.Random(243192)
    with dest.open('x') as out:
        for name,ids in cases():
            js=ss[name]['selected']
            blobs={j:(folder/f'{name}-{j}.e19').read_bytes() for j in js}
            nxt=inference('G',ids,1)[0]
            reps=range(-1,7) if name=='story' else range(1)
            for predict in (False,True):
                wipe(c)
                c.replay(ids[:-1],0)
                if predict:c.call(13,ids[-1],1,expect=nxt)
                c.call(21,0,expect=0)
                for rep in reps:
                    order=list(js)
                    rng.shuffle(order)
                    for i,j in enumerate(order):
                        c.call(21,2,expect=0)
                        b=blobs[j]
                        begin=time.perf_counter_ns()
                        response=restore(c,b,predict)
                        stop=time.perf_counter_ns()
                        diff=c.call(21,1)['result']
                        row=dict(case=name,rep=rep,index=i,j=j,op=28+int(predict),
                                 tx=24+len(b),rx=48,elapsed_ns=stop-begin,diff=diff,**response)
                        out.write(json.dumps(row,separators=(',',':'))+'\n')
                        out.flush()
                        ensure(diff==0 and response['result']==(nxt if predict else ids[-1]),(name,j,predict))
            print(name,len(js)*len(reps)*2,'matched',flush=True)

def choose(c,x):
    data=c.call(31,x)['result']
    ensure(data<(1<<22) and (data&2047)!=(data>>11),'two candidates')
    return [data&2047,data>>11]

def samples(c):
    s=read_json(RESULTS/'sampler.json')
    start=s['prompt']+s['prefix']
    examples=[]
    for e in s['examples']:
        wipe(c)
        c.replay(s['prompt'][:-1],4)
        token=s['prompt'][-1]
        generated=[]
        for i,bit in enumerate(tosses(e['seed'])):
            pair=choose(c,token)
            token=pair[bit]
            generated.append(token)
            if i==7:
                sig=c.signature()
                ensure(c.call(27)['result']==len(start)-1,'cut')
            if token==1:break
        ensure(generated==e['ids'],'sampled path')
        examples.append(dict(seed=e['seed'],generated=generated,cut_signature=sig))
    ensure(examples[0]['cut_signature']==examples[1]['cut_signature'],'cut signature')
    rows=[]
    for record in s['evidence']:
        wipe(c)
        c.replay(start[:-1],4)
        token=start[-1]
        pairs=[]
        for b in record['decisions']:
            pair=choose(c,token)
            pairs.append(pair)
            token=pair[b]
            if token==1:break
        ensure(pairs==record['pairs'],'candidates on x86')
        rows.append(pairs)
    return dict(examples=examples,pairs=rows)

def main(folder,name):
    costs=RESULTS/f'{name}.jsonl'
    policy=RESULTS/f'{name}_samples.json'
    ensure(not costs.exists() and not policy.exists(),'choose an unused run name')
    c=connect()
    try:
        identity(c)
        measure(c,folder,costs)
        d=samples(c)
        save(policy,d)
        print('Matched',len(d['pairs']),'decision patterns')
    finally:
        close(c)

if __name__=='__main__':
    main(RESULTS/sys.argv[1],sys.argv[2])
