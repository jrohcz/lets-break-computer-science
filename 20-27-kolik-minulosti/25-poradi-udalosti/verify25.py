"""Offline proof replay. Option --rebuild also checks every set of ten
received bits directly from the 256 raw outcomes on its complement."""
from silicon25 import validate
from net25 import audit_net
from arrive import *
import math

def lower(counts):
    # A direct two-stage lower bound on the peak, not relying on the
    # dynamic programming optimum. The C program checks these rows anew.
    ten=0;good=[];ext=[];minimum=[10**9]*19
    hist=[0]*19
    for s,w in enumerate(counts):
        k=bin(s).count('1')
        hist[k]+=1
        minimum[k]=min(w,minimum[k])
        if k==10:
            ten+=1
            if w<=260:
                v=[s,w]
                for i in NATURAL:
                    if not s&bit(i):
                        q=counts[s|bit(i)]
                        v+=[i,q]
                        ensure(q>=261,'would allow a smaller peak')
                good.append(v)
    ensure(all(h==math.comb(18,k) for k,h in enumerate(hist)),'cut coverage')
    ensure(ten==43758 and len(good)==2 and sum(minimum)==1037,'bounds')
    proof=[list(map(int,l.split())) for l in (OUT/'direct.txt').read_text().splitlines()]
    ensure(proof==good+[[ten,2]],'direct cross check')
    return dict(min_per_step=minimum,sum_lower=sum(minimum),known10=ten,under261=good)

def solve_other_way(counts):
    # Backward from the full set, minimizing the sum and peak separately.
    total=[0]*(1<<18);peak=total.copy()
    total[FULL]=peak[FULL]=2
    for s in reversed(range(FULL)):
        t=FULL^s
        a=b=1<<40
        while t:
            z=t&-t;t^=z
            a=min(a,total[s|z]);b=min(b,peak[s|z])
        total[s]=counts[s]+a
        peak[s]=max(counts[s],b)
    ensure(total[0]==1235 and peak[0]==261,'exact bounds')

def rebuild():
    collect()
    exe=BUILD/'direct'
    sp.run(['clang','-O3','-Wall','-Wextra','-Werror','-std=c11',str(HERE/'direct.c'),'-o',str(exe)],check=True)
    actual=sp.check_output([exe],input=SOURCE.read_bytes()+(OUT/'cuts.u16').read_bytes())
    ensure(actual==(OUT/'direct.txt').read_bytes(),'direct comparator')
    print('independent exact 256-bit response rows for every ten-bit cut verified',flush=True)

def verify(pending=False):
    words()
    counts=memoryview((OUT/'cuts.u16').read_bytes()).cast('H')
    report=solve(counts)
    ensure(report==load(OUT/'orders.json'),'best schedules')
    bound=lower(counts)
    solve_other_way(counts)
    audit()
    audit_net()
    wrong=validate(('arm',) if pending else ('arm','x86'))
    return dict(cuts=bound,peak=report['smallest_peak']['peak'],total=report['smallest_sum']['total'],
                arrival_orders=math.factorial(18),wrong_order=wrong,
                per_device_histories=3*(1<<18),per_device_events=3*18*(1<<18),
                per_device_stable_register_bits=(9+11+11)*18*(1<<18))

if __name__=='__main__':
    pending='--pending' in sys.argv
    ensure(not(pending and '--record' in sys.argv),'pending')
    if '--rebuild' in sys.argv:rebuild()
    data=verify(pending)
    if pending:print('interim check only')
    else:
        p=OUT/'summary.json'
        if '--record' in sys.argv and not p.exists():save(p,data)
        ensure(load(p)==data,'summary')
        print('E25 OK',data)
