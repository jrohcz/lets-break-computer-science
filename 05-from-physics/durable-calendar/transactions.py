"""Count ordered changes of a group of times. Three meetings, rooms unchanged."""
from itertools import combinations
from math import comb
from edges import required, closed, physical


def count(t):
    v,e=closed(t,3)
    # Pairs agreeing at one designated meeting. The left and right
    # sub-calendars can be chosen independently in each of two worlds.
    total=0
    for i in range(3):
        prefix=0
        for b in range(1,t):
            a=b-1
            prefix+=comb(a+i,2*i)**2
            total+=prefix*comb(t-1-b+2-i,2*(2-i))**2
    exact2=total-3*v-4*e
    exact3=v*v-v-2*e-exact2
    assert min(exact2,exact3)>=0 and not (exact2%2 or exact3%2)
    return v,e,exact2//2,exact3//2


def direct(t):
    intervals=list(combinations(range(t),2))
    sched=[(a,b,c) for a,b,c in combinations(intervals,3)
           if a[1]<=b[0] and b[1]<=c[0]]
    hist=[len(sched),0,0,0]
    for x,y in combinations(sched,2):
        hist[sum(a!=b for a,b in zip(x,y))]+=1
    return tuple(hist)


def main():
    for t in range(4,10):
        assert direct(t)==count(t)
    print('all pairs enumerated for t=4..9')
    v,x,y,z=count(1440)
    assert x+y+z==comb(v,2)
    print(f'V={v} distance 1={x}, 2={y}, 3={z}')
    print('lower bounds for atomic time changes of at most k meetings')
    for r in (1,5):
        for k,edges in enumerate([x,x+y,x+y+z],start=1):
            n,e=v*r**3,edges*r**3
            bits=required(n,e)
            assert physical(bits-1,1)<e<=physical(bits,1)
            print(f'r={r} k={k} raw={(n-1).bit_length()} crash>={bits}')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main()
