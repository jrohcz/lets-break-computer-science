"""All 18! fixed schedules via their exact cuts. Bits 17..0 are positions 1..18."""
from pathlib import Path
import zlib,sys,struct,hashlib,subprocess as sp,json
from array import array
from math import factorial
HERE=Path(__file__).resolve().parent
E24=HERE.parent/'24-kdy-zmizela-minulost'
E20=HERE.parent/'20-sest-bitu-minulosti'
sys.path.insert(0,str(E20))
from common import load,save,ensure,digest,P,VOC
OUT=HERE/'results'
BUILD=HERE/'build'
SOURCE=E24/'results/and-farmer.u16'
N=18;FULL=(1<<N)-1
NATURAL=list(range(1,19))
def bit(i):return 1<<(18-i)
def words():
    ensure(sys.byteorder=='little','local order')
    ensure(digest(HERE/'PLAN.md')==(HERE/'PLAN.sha256').read_text().split()[0],'plan')
    a=memoryview(SOURCE.read_bytes()).cast('H')
    ensure(len(a)==1<<18 and set(a)=={284,364},'answers')
    return a
def collect(san=False):
    data=words()
    BUILD.mkdir(exist_ok=True)
    exe=BUILD/('cuts-san' if san else 'cuts')
    flags=['-fsanitize=address,undefined','-fno-omit-frame-pointer'] if san else []
    sp.run(['clang','-Wall','-Wextra','-Werror','-std=c11','-O3',*flags,str(HERE/'cuts.c'),'-o',str(exe)],check=True)
    raw=sp.check_output([exe],input=data.tobytes())
    ensure(len(raw)==2*(1<<N),'cuts')
    p=OUT/'cuts.u16'
    if not p.exists():
        with p.open('xb') as f:f.write(raw)
    ensure(raw==p.read_bytes(),'counts changed')

def costs(counts,order):
    ensure(sorted(order)==NATURAL,'permutation')
    v=[counts[0]];s=0
    for i in order:
        s|=bit(i);v.append(counts[s])
    return dict(order=order,words=[VOC[P[i]] for i in order],classes=v,
                peak=max(v),max_bits=(max(v)-1).bit_length(),total=sum(v),own_bits=(sum(v)-1).bit_length())

def solve(counts):
    ensure(len(counts)==1<<18 and counts[0]==1 and counts[FULL]==2,'cuts')
    # For each subset independently find the lexicographically best pair
    # (peak,total) and the minimum total. First criterion is exact peak,
    # secondary tie-breaking only, with no global guarantee on that tie.
    peak=[1]*(1<<18);total=peak.copy();pt=peak.copy()
    atp=[0]*(1<<18);att=atp.copy()
    for s in range(1,FULL+1):
        mask=s;w=counts[s]
        bp=bt=bs=1<<40
        while mask:
            z=mask&-mask;mask^=z
            p=s^z
            a=max(w,peak[p]);b=w+pt[p]
            if a<bp or (a==bp and b<bt):bp=a;bt=b;atp[s]=z
            if total[p]+w<bs:bs=total[p]+w;att[s]=z
        peak[s]=bp;total[s]=bs;pt[s]=bt
    def path(prev):
        s=FULL;v=[]
        while s:
            z=prev[s];s^=z;v.append(19-z.bit_length())
        return v[::-1]
    result=dict(natural=costs(counts,NATURAL),backward=costs(counts,NATURAL[::-1]),
                smallest_peak=costs(counts,path(atp)),smallest_sum=costs(counts,path(att)))
    ensure(result['smallest_peak']['peak']==peak[-1] and result['smallest_sum']['total']==total[-1],'end')
    # Obtain sharp simultaneous witnesses whenever possible. Also count
    # every fixed order whose maximum is at most the exact peak.
    cap=peak[-1]
    exact=[0]*(1<<18);exact[0]=1
    best=[10**12]*(1<<18);best[0]=1
    back=[0]*(1<<18)
    for s in range(1,FULL+1):
        if counts[s]>cap:continue
        mask=s
        while mask:
            z=mask&-mask;mask^=z
            p=s^z
            exact[s]+=exact[p]
            if best[p]+counts[s]<best[s]:best[s]=best[p]+counts[s];back[s]=z
    result.update(best_sum_at_best_peak=costs(counts,path(back)),optimal_peak_orders=exact[-1],
                  permutations=factorial(18),all_cuts=1<<18,source_sha256=digest(SOURCE))
    return result

def run():
    words()
    data=memoryview((OUT/'cuts.u16').read_bytes()).cast('H')
    d=solve(data)
    for k,row in d.items():
        if isinstance(row,dict):print(k,row['order'],row['classes'],row['max_bits'],row['total'],row['own_bits'])
        else:print(k,row)
    dst=OUT/'orders.json'
    if not dst.exists():save(dst,d)
    ensure(load(dst)==d,'schedule')

if __name__=='__main__':
    if '--build' in sys.argv or '--san' in sys.argv:collect('--san' in sys.argv)
    run()
