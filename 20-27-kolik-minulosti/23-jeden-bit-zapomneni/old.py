from law import *
from bench22 import live,raw,read,load,save,OUT
from generate import observed
def record():
    c=live()
    last=json.loads((OUT/'loops.jsonl').read_text().splitlines()[-1])['word']
    require(raw(c)==last and syndrome(last)==0,'previous endpoint')
    reports=[]
    m=observed()
    for _ in range(2):
        row=dict(initial=raw(c),ids=[],words=[])
        w=row['initial']
        for t in CLEAR:
            d=t^syndrome(w)
            c.read(71,t,0,expect=int(bool(d)))
            w=raw(c)
            row['words'].append(w)
            resp=read(c,72,17,284)
            require(resp==m[t][13]+(m[t][280]<<11),'outputs')
            row['ids'].append(resp)
        reports.append(row)
    c.sock.close()
    save(OUT23/'before.json',reports)
def verify_old():
    a,b=load(OUT23/'before.json');m=observed()
    require(a['initial']!=b['initial'] and syndrome(a['initial'])==syndrome(b['initial'])==0,'distinct')
    for r in (a,b):
        w=r['initial']
        require(len(r['words'])==len(CLEAR)==len(r['ids']),'duration')
        for t,v,y in zip(CLEAR,r['words'],r['ids']):
            require(v==w^flip(syndrome(w)^t) and y==m[t][13]+(m[t][280]<<11),'old')
            w=v
    require(all(x^y==a['initial']^b['initial'] for x,y in zip(a['words'],b['words'])),'difference')
    print('E22 same observations, initial and final distance',pop(a['initial']^b['initial']))
if __name__=='__main__':
    if '--live' in sys.argv:record()
    verify_old()
