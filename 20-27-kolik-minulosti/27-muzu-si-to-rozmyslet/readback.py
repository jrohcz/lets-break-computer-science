"""Final E27 readback. --live is only for the dedicated node after the
main experiment. Changes the application word, ending on zero. No reboot."""
from silicon27 import *
from datetime import datetime
import argparse

LOG=OUT/'readback.json'
EXPECTED=[[[8,0],[1032,0],[1024,0]],[[9,0],[1033,0],[1025,1]]]
def check_log():
    rec=load(LOG)
    ensure(rec['before']==rec['after']==STATUS,'control and endpoint')
    ensure(rec['trial']==EXPECTED,'observed two-step output')
    ensure(rec['served_sha256']==digest(BUILD/'change.pxe')==load(OUT/'chip.json')['image'],'served copy')
    return rec

def observe(boot):
    sha=digest(boot)
    ensure(sha==digest(BUILD/'change.pxe')==load(OUT/'chip.json')['image'],'served image')
    ensure(not LOG.exists(),'new measurement directory needed')
    c=connect()
    try:
        before=[c.read(94,j) for j in range(5)]
        ensure(before==STATUS,'blank')
        trial=[]
        for x in (8,9):
            placed=deposit(c,18,x)
            read=[[placed,c.read(97,18)]]
            for j in (8,15):read.append([c.read(96,18,j),c.read(97,18)])
            trial.append(read)
        ensure(trial==EXPECTED,'post-run actual behavior')
        ensure(deposit(c,18,0)==0,'zero')
        after=[c.read(94,j) for j in range(5)]
        ensure(after==STATUS and c.read(97,18)==0,'last word')
        ensure(digest(boot)==sha,'image still offered')
        save(LOG,dict(time=datetime.now().astimezone().isoformat(timespec='seconds'),
                      before=before,trial=trial,after=after,served_sha256=sha))
    finally:c.sock.close()
if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('--live',metavar='BOOT_PXE',type=Path)
    opt=args.parse_args()
    if opt.live:observe(opt.live)
    print(check_log())
