"""A controlled top-two policy. All possible 16-bit initial controller states."""
from collections import Counter
import hashlib
from common import RESULTS,ROOT,VOC,save,old_decode,ensure
from oracle import batch,cmd,inference

def tosses(seed):
    # A finite reproducible table of 16 decisions. No claim about random quality.
    bits=hashlib.sha256(b'E19/choice/v1'+seed.to_bytes(2,'little')).digest()
    return tuple((bits[i//8]>>(i%8))&1 for i in range(16))

def policy():
    prompt=old_decode((ROOT/'reference/1-mac.e18').read_bytes())[:20]
    prefix=inference('G',prompt,8)
    ensure(len(prefix)==8 and 1 not in prefix,'prefix length')
    # The eight actual choices are the greedy ones. The candidates differ at each step.
    matching={s:tosses(s)[8:] for s in range(65536) if not any(tosses(s)[:8])}
    tails=sorted(set(matching.values()))
    runs=batch([cmd('B',prompt+prefix,8,t) for t in tails])
    paths={}
    evidence=[]
    for t,line in zip(tails,runs):
        flat=list(map(int,line.split()))
        pairs=list(zip(flat[::2],flat[1::2]))
        ensure(all(a!=b for a,b in pairs),'top two')
        output=tuple(pair[bit] for pair,bit in zip(pairs,t))
        ensure(len(output)==8 or output[-1]==1,'stop')
        paths[t]=output
        evidence.append(dict(decisions=t,pairs=pairs,output=output))
    counts=Counter(paths[t] for t in matching.values())
    samples=[]
    for bit in (0,1):
        s=next(s for s in matching if matching[s][0]==bit)
        b=tosses(s)
        pair_list=list(map(int,batch([cmd('B',prompt,16,b)])[0].split()))
        ids=[pair_list[2*i+b[i]] for i in range(len(pair_list)//2)]
        ensure(ids[:8]==prefix and tuple(ids[8:])==paths[b[8:]],'same prefix from start')
        samples.append(dict(seed=s,decisions=b,ids=ids))
    ensure(samples[0]['ids'][8]!=samples[1]['ids'][8],'different ninth token')
    return dict(prompt=prompt,prefix=prefix,matching_seeds=len(matching),
                classes=len(counts),bits=(len(counts)-1).bit_length(),
                examples=samples,evidence=evidence)

if __name__=='__main__':
    out=policy()
    save(RESULTS/'sampler.json',out)
    print(out['matching_seeds'],out['classes'],out['bits'])
    print([ (r['seed'],[VOC[t] for t in r['ids']]) for r in out['examples']])
