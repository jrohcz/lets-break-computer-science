"""Native arm64 measurements. The x86 receiver uses an independent replay path."""
import os,sys,struct,random,time,subprocess as sp
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from array import array
HERE=Path(__file__).resolve().parent
E20=HERE.parent/'20-sest-bitu-minulosti'
sys.path.insert(0,str(E20))
from common import P,VOC,PROBES,ALL,inputs,ensure,digest,WEIGHTS,save,load,rows,write_row
from build20 import core
RESULT=HERE/'results'
TEMP=HERE/'build'
MASK=(1<<18)-1
END=65535
def check():
    inputs()
    ensure(len(P)==19 and (HERE/'PLAN.sha256').read_text().split()[0]==digest(HERE/'PLAN.md'),'plan')
    ensure(sys.byteorder=='little' and array('I').itemsize==4 and array('H').itemsize==2,'local array sizes')
def build(san=False):
    check()
    TEMP.mkdir(exist_ok=True)
    RESULT.mkdir(exist_ok=True)
    src=TEMP/'arm.c'
    exe=TEMP/('san' if san else 'arm')
    src.write_text(core(True,True)+'\n'+(HERE/'host21.inc').read_text())
    flags=['-fsanitize=address,undefined','-fno-omit-frame-pointer'] if san else []
    sp.run(['clang','-O3','-Wall','-Wextra','-Wno-psabi','-Wno-sign-compare','-Wno-unused-function','-ffp-contract=off',
            '-fno-fast-math',*flags,str(src),'-lm','-o',str(exe)],check=True)
    return exe
def run(codes,queries,workers=4,san=False,compact=False):
    check()
    exe=TEMP/('san' if san else ('few' if compact else 'arm'))
    def one(j):
        a,b=len(codes)*j//workers,len(codes)*(j+1)//workers
        if a>=b:return b''
        chunk=struct.pack('<II',b-a,len(queries))+b''.join(struct.pack('<HH',*q) for q in queries)+array('I',codes[a:b]).tobytes()
        data=sp.run([exe,WEIGHTS,'rows'],input=chunk,stdout=sp.PIPE,check=True).stdout
        ensure(len(data)==2*(b-a)*len(queries),'response length')
        return data
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return b''.join(pool.map(one,range(workers)))
def pilots():
    cases={0,MASK}
    for i in range(18):cases.update([1<<i,MASK^(1<<i)])
    rng=random.Random(920021)
    while len(cases)<128:cases.add(rng.randrange(1<<18))
    return sorted(cases)
def pilot():
    exe=build()
    report=sp.check_output([exe,WEIGHTS,'check'])
    with (RESULT/'bos.txt').open('xb') as f:f.write(report)
    ts=time.monotonic()
    codes=pilots()
    data=run(codes,[(END,q) for q in ALL])
    with (RESULT/'pilot.u16').open('xb') as f:f.write(data)
    print('pilot',len(codes),len(ALL),round(time.monotonic()-ts,2),'seconds')
if __name__=='__main__':pilot()
