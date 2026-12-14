"""One fixed input bit changes. How many bits differ in this code?
Hamming distances are exact. These are not timing or power measurements.
"""
from codec import Code
from random import Random
from time import perf_counter_ns
from statistics import median
import csv,sys


def run(n, trials=7):
    rng = Random(n+23)
    start = perf_counter_ns()
    c = Code(n)
    prep = perf_counter_ns()-start
    # Charge all work of the reference implementation. The scratch state
    # in Python and an address-independent decoder are outside the bit bound.
    s = bytearray(rng.randrange(8) for i in range(n))
    s[n//2]=6
    x = c.encode(s)
    times=[]
    for j in range(trials):
        now=perf_counter_ns()
        y=c.assign(x,n//2,0,1)
        times.append(perf_counter_ns()-now)
        assert c.answer(y[0])==s.count(7)+1
        assert c.assign(y,n//2,0,0)==x
    diff = (x[0]^y[0]).bit_count()+(x[1]^y[1]).bit_count()
    return (n,c.bits,c.q,diff,prep,int(median(times)),trials)


if __name__=="__main__":
    if not __debug__: raise RuntimeError("run without -O")
    w=csv.writer(sys.stdout,lineterminator="\n")
    w.writerow(("n","mutable_bits","count_probes","encoding_hamming_distance","build_ns","median_edit_ns","repetitions"))
    for n in (1,8,32,128,512,2048,8192,32768):
        w.writerow(run(n))
