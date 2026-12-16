"""Find an observable effect of each single event and check on the original E20 receiver."""
from collect import *
from bench import connect
def star():
    rng=random.Random(92103)
    bases=[0,MASK]+[rng.randint(0,MASK) for _ in range(24)]
    return sorted(set(b^(1<<i) for b in bases for i in range(18))|set(bases))
def make_stars():
    codes=star()
    with (RESULT/'star.u16').open('xb') as f:f.write(run(codes,baseline(),workers=2))
def choose():
    ids=[q for _,q in baseline()]
    m=unpack((RESULT/'star.u16').read_bytes(),len(ids),star())
    def quality(r):
        score=lambda v:0 if VOC[v].startswith(' ') and len(VOC[v])>=3 and VOC[v].strip().isalpha() else int(v!=17)+1
        return (score(r['q']),score(r['ya'])+score(r['yb']),bin(r['a']).count('1'),r['a'],r['q'])
    out=[]
    for i in range(1,19):
        opts=[]
        for a in m:
            b=a^(1<<(18-i))
            if b<=a or b not in m:continue
            for q,ya,yb in zip(ids,m[a],m[b]):
                if ya!=yb:opts.append(dict(position=i,a=a,b=b,q=q,ya=ya,yb=yb))
        ensure(opts,('no witness',i))
        out.append(min(opts,key=quality))
    return out
def event_bits(code):
    return [20 if code>>(18-i)&1 else 4 for i in range(19)]
def original(dest):
    records=choose()
    c=connect('one')
    c.read(14,expect=0x2a9820a4)
    with dest.open('x') as out:
        for record in records:
            for label in ('a','b'):
                code=record[label]
                q=record['q'];y=record['y'+label]
                for bos in (0,1):
                    history=code+(bos<<18)
                    prefix=c.ask(52,0,0,0,bytes(event_bits(history)),expect=19)
                    c.read(40,6,expect=0)
                    answer=c.ask(41,q,q,expect=y+(y<<11))
                    write_row(out,i=record['position'],label=label,bos=bos,history=history,prefix=prefix,q=q,y=y,answer=answer)
    c.reset();c.sock.close()
    print('72 histories passed')
if __name__=='__main__':
    check()
    if sys.argv[1]=='star':
        make_stars()
        for r in choose():print(r['position'],r['a'],r['b'],*(VOC[r[k]] for k in ('q','ya','yb')))
    elif sys.argv[1]=='device':original(RESULT/'E20-pairs.jsonl')
