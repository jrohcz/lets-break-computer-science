"""A fresh native process supplies each group of reference queries."""
from common import ROOT, MODEL, PROBES, RESULTS, ensure
import subprocess
import sys

EXE=ROOT/'build/oracle'
def build(sanitize=False):
    EXE.parent.mkdir(exist_ok=True)
    flags=['-fsanitize=address,undefined','-fno-omit-frame-pointer'] if sanitize else []
    subprocess.run(['clang','-O3','-Wall','-Wextra','-Wno-sign-compare','-Wno-psabi',
                    '-fno-fast-math','-ffp-contract=off',*flags,str(ROOT/'oracle.c'),
                    '-o',str(EXE),'-lm'],check=True)

def cmd(tag,ids,k,more=()):
    return ' '.join(map(str,[tag,len(ids),k,*ids,*more]))+'\n'

def batch(lines):
    out=subprocess.run([str(EXE),str(MODEL)],input=''.join(lines),capture_output=True,
                       text=True,check=True)
    answers=out.stdout.splitlines()
    ensure(len(lines)==len(answers),'oracle count')
    return answers

def inference(tag,ids,k=0,bits=()):
    return list(map(int,batch([cmd(tag,ids,k,bits)])[0].split()))

def matrix(dest):
    with dest.open('x') as out:
        for i in range(4,2048,128):
            xs=range(i,min(i+128,2048))
            answers=batch([cmd('A',[0,x],len(PROBES),PROBES) for x in xs])
            for x,row in zip(xs,answers):
                out.write(str(x)+' '+row+'\n')
            out.flush()
            print('Native through',xs[-1],flush=True)

if __name__=='__main__':
    build('--san' in sys.argv)
    if len(sys.argv)>1 and not sys.argv[1].startswith('-'):
        matrix(RESULTS/sys.argv[1])
