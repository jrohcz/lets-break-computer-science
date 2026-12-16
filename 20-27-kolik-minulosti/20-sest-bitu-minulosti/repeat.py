"""Recompute the Mac checks and matrix without touching stored results."""
import subprocess as sp
from common import *
from build20 import native
from bench import arm,schedule

def repeat():
    native(True)
    data=sp.check_output([BUILD/'checks',WEIGHTS,'check'])
    ensure(data==(OUT/'mac_san.txt').read_bytes(),'host sanitizer')
    native()
    m=arm()
    def get(*args):
        return sp.check_output([BUILD/'host',WEIGHTS,*args])
    ensure(get('check')==(OUT/'mac_check.txt').read_bytes(),'all transitions')
    ensure(get('schedule','11')==(OUT/'schedule.txt').read_bytes(),'schedule')
    for s in range(64):
        code,*y=map(int,get('grid',str(s),str(s+1)).split())
        ensure(s==code and y==m[s],s)
        if (s+1)%8==0:print(s+1,'rows',flush=True)
    print('native replay passed')
if __name__=='__main__':repeat()
