"""E23: ordinary choices only. Physical cell i lives at bit i-1. Bit 63 selects the reading."""
from pathlib import Path
import sys,json,hashlib
HERE=Path(__file__).resolve().parent
E22=HERE.parent/'22-jeden-pohyb'
E20=HERE.parent/'20-sest-bitu-minulosti'
sys.path.insert(0,str(E22))
from bounds import require,pop
OUT23=HERE/'results'
BUILD23=HERE/'build'
HI=1<<63
LOW=HI-1
def flip(i):return (1<<(i-1)) if i else 0
def f(x):return ((x<<1)&63)^(3 if x&32 else 0)
def inv(x):return (x>>1)^(33 if x&1 else 0)
def powers():
    out=[1]
    while len(out)<63:out.append(f(out[-1]))
    return out
G=powers()
CLEAR=[0,0]+[v for s in reversed(G[:57]) for v in (s,f(s),0,0)]
def syndrome(word):
    x=word&LOW
    s=0
    while x:
        i=x&-x;s^=i.bit_length();x^=i
    return s
def read23(w):
    s=syndrome(w)
    return f(s) if w&HI else s
def event(w,t):
    a=syndrome(w)
    if w&HI:
        if not (a or t):return w^HI
        return w^flip(a^inv(t))
    d=a^t
    if a and t==f(a) and not (w&flip(d)):return w^HI
    return w^flip(d)
def simulate(w,seq):
    for t in seq:w=event(w,t)
    return w
def triple(i):return flip(G[i])^flip(G[i+1])^flip(G[i+6])
def prepare(w):
    # From zero to any physical word via ordinary target requests.
    a=syndrome(w)
    kernel=(w&LOW)^flip(a)
    out=[1,2,0] if w&HI else []
    mode=f if w&HI else lambda v:v
    for i in reversed(range(57)):
        if kernel&flip(G[i+6]):
            out.extend([mode(G[i+1]),mode(G[i]),0])
            kernel^=triple(i)
    require(not kernel,'basis')
    if a:out.append(mode(a))
    require(simulate(0,out)==w,'preparation')
    return out
def evidence():
    require(hashlib.sha256((HERE/'PLAN.md').read_bytes()).hexdigest()==(HERE/'PLAN.sha256').read_text().split()[0],'plan')
    require(set(G)==set(range(1,64)) and f(G[-1])==1 and len(CLEAR)==230,'cycle')
    for s in range(64):
        v=s
        for _ in range(6):v=f(v)
        require(v==s^f(s) and inv(f(s))==s and f(inv(s))==s,'recurrence')
    for s in range(64):
        for t in range(64):require(f(s^t)==f(s)^f(t),'linearity')
    for i in range(57):
        require(pop(triple(i))==3 and syndrome(triple(i))==0 and G[i+6]==G[i]^G[i+1],'triangle')
    # For each possible initial parity and layer, test both values of
    # the local bit involved in the choice. Other bits affect only parity.
    trials=0
    for z in range(2):
        for a in range(64):
            for t in range(64):
                d=a^(inv(t) if z else t)
                other=1 if d!=1 else 2
                difference=flip(d)^flip(other)^flip(d^other)
                for k in range(2):
                    w=z*HI^flip(a)^(difference if k else 0)
                    require(syndrome(w)==a,'parity')
                    v=event(w,t)
                    require(pop(v^w)<=1 and read23(v)==t,'command')
                    require(read23(simulate(w,[0,0]))==0 and not simulate(w,[0,0])&HI,'entry')
                    trials+=1
    # For all pivots, either value with an arbitrary kernel background.
    for i in range(57):
        for side in range(2):
            w=triple(i)*side
            segment=[G[i],G[i+1],0,0]
            x=w
            for t in segment:
                y=event(x,t)
                require(pop(x^y)<=1 and read23(y)==t,'step')
                x=y
            require(x==0,'eliminate')
    return dict(order=G,commands=CLEAR,transitions=trials,independent_triples=57,
                residual_bits_if_stopped_one_early=1)
if __name__=='__main__':
    data=evidence()
    dest=OUT23/'proof.json'
    if not dest.exists():dest.write_text(json.dumps(data,indent=2)+'\n')
    require(data==json.loads(dest.read_text()),'proof')
    print('order',len(G),'events',len(CLEAR),'case checks',data['transitions'])
    for w in (0,HI,LOW,HI|LOW,6727776813577002333):
        require(simulate(w,CLEAR)==0,'reset')
        print(w,len(prepare(w)),simulate(w,CLEAR[:-1]))
