"""Opposite BOS, full replay per history, reversed query order, no shared leading step."""
from witness import *
from build20 import c
from concurrent.futures import ThreadPoolExecutor

FRESH=RESULT/'fresh'
BATCH=2048
def program(san=False):
    check();TEMP.mkdir(exist_ok=True)
    source=core(True,True)
    source=source.replace(c(748,748),c(748,748)+'        if (sid!=4U && sid!=20U)continue;\n')
    source=source.replace(c(667,667),c(667,667).replace('CORTEX_SLOTS','21U'))
    src=TEMP/'fresh.c';exe=TEMP/('fresh-san' if san else 'fresh')
    src.write_text(source+'\n'+(HERE/'fresh.inc').read_text())
    flags=['-fsanitize=address,undefined','-fno-omit-frame-pointer'] if san else []
    sp.run(['clang','-O3','-Wall','-Wextra','-Wno-psabi','-Wno-sign-compare','-Wno-unused-function',
            '-ffp-contract=off','-fno-fast-math',*flags,str(src),'-lm','-o',str(exe)],check=True)
    return exe

def batches():
    tree=zlib.decompress(TREE.read_bytes())
    # Reverse both batch order and leaf order within batches relative to the chip.
    jobs=list(walk(tree))[::-1]
    return [jobs[i:i+BATCH] for i in range(0,len(jobs),BATCH)]

def raw_y(batch):
    return b''.join(memoryview(y).cast('H')[::-1].tobytes() for _,_,y in batch)

def compare(batch,path):
    expected=raw_y(batch)
    ensure(zlib.decompress(path.read_bytes())==expected,('opposite BOS',path.name))
    return len(expected)//2

def path(i):return FRESH/('%03d.z'%i)

def verify_fresh():
    data=batches()
    ensure(len(data)==65 and len(list(FRESH.glob('*.z')))==len(data),'batch count')
    total=sum(compare(b,path(i)) for i,b in enumerate(data))
    ensure(total==load(RESULT/'separate.json')['observations'],'total replay')
    return dict(other_BOS=20,replayed_from_zero=sum(len(b) for b in data),probes=total,blocks=len(data))

def replay(workers,san=False):
    jobs=batches()
    q=queries()
    exe=program(san)
    FRESH.mkdir(exist_ok=True)
    def task(i):
        batch=jobs[i][:32] if san else jobs[i]
        p=path(i)
        if p.exists() and not san:return compare(batch,p)
        b=bytearray()
        for code,cols,_ in batch:
            b.extend(struct.pack('<II',code,len(cols)))
            for j in reversed(cols):b.extend(struct.pack('<HH',*q[j]))
        y=sp.check_output([exe,WEIGHTS],input=b)
        ensure(y==raw_y(batch),('new replay',i))
        if not san:
            tmp=p.with_suffix('.partial')
            tmp.write_bytes(zlib.compress(y,9))
            compare(batch,tmp)
            tmp.replace(p)
        return len(y)//2
    t=time.monotonic()
    if san:
        print('sanitized',sum(task(i) for i in [0,1,25,40,63,64]),'outputs')
        return
    total=0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for i,k in enumerate(pool.map(task,range(len(jobs)))):
            total+=k
            if (i+1)%4==0 or i==len(jobs)-1:
                print(i+1,total,round(time.monotonic()-t,1),'s',flush=True)
    print(verify_fresh())
if __name__=='__main__':
    if '--run' in sys.argv or '--san' in sys.argv:replay(3,'--san' in sys.argv)
    else:print(verify_fresh())
