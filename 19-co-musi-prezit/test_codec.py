"""Independent C decoding of the same files, plus the native inference path."""
import random
import subprocess
from common import MODEL,ROOT,RESULTS,ensure,read_json
from cases import cases
from codec import compress,recipe,from_other,as_other,variants
from oracle import inference

def run(tag,items):
    lines=['%s %s\n'%(tag,item.hex()) for item in items]
    p=subprocess.run([str(ROOT/'build/runner'),str(MODEL)],input=''.join(lines),text=True,
                     stdout=subprocess.PIPE,check=True)
    words=p.stdout.splitlines()
    ensure(len(words)==len(items),'response count')
    return [list(map(int,w.split())) for w in words]

def comparison():
    rng=random.Random(19301)
    examples=[]
    for n in range(256):
        a=[0]+[rng.randrange(2048) for _ in range(n)]
        for rate in (0,0.04,0.5,0.95,1):
            pred=[v if rng.random()>=rate else (v+rng.randrange(1,2048))%2048 for v in a[1:]]
            for j in sorted({0,n,rng.randrange(n+1)}):
                b=compress(a,pred,j)
                r=recipe(b)
                s=r.literals.copy()
                for i in range(j+1,n+1):
                    q=pred[i-1]
                    s.append(from_other(r.corrections[i],q) if i in r.corrections else q)
                r.check(s)
                ensure(s==a,'artificial history')
                examples.append(b)
    for name,ids in cases():
        pred=inference('T',ids[:-1])
        vs=variants(ids,pred)
        examples.extend(vs)
        for t in (RESULTS/'files').glob(name+'-*.e19'):
            j=int(t.stem.split('-')[-1])
            ensure(t.read_bytes()==vs[j],'reproducible file')
    for b,fields in zip(examples,run('D',examples)):
        r=recipe(b)
        expect=[r.n,r.j]+r.literals[1:]+[v for t in r.corrections.items() for v in t]
        ensure(fields==expect,'independent C decoding')
    return len(examples)

def neural():
    files=sorted((RESULTS/'files').glob('*.e19'))
    blobs=[f.read_bytes() for f in files]
    rs=run('R',blobs)
    cs=run('C',blobs)
    ref=dict(cases())
    seen={}
    for f,b,r,c in zip(files,blobs,rs,cs):
        name=f.stem.rsplit('-',1)[0]
        ids=ref[name]
        if name not in seen:
            seen[name]=(r,c)
            ensure(inference('G',ids,1)==[c[0]],'new token')
        ensure(r[0]==ids[-1] and r[1]==len(ids)-1 and c[1]==len(ids),'positions')
        ensure(len(r)==len(c)==14 and (r,c)==seen[name],'host CRC')
        if name=='story':ensure(r[2:]==read_json(RESULTS/'resumed.json')['crc'],'cross-ISA CRC')
    return len(files)

if __name__=='__main__':
    print("C and Python decoding",comparison(),flush=True)
    print("Full native replays, with and without next ID",neural(),flush=True)
