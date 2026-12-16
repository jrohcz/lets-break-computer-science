"""Restore both partial histories from independent tiny files, then change one future input."""
from pathlib import Path
import sys
from common import RESULTS, read_json,ensure,save,connect,close,wipe,VOC
from codec import compress
from node19 import identity,restore
from oracle import inference

def create(folder):
    d=read_json(RESULTS/'depth.json')
    folder.mkdir(exist_ok=False)
    for i,x in enumerate(d['xs']):
        ids=[0,x]+d['future'][:d['last']]
        pred=inference('T',ids[:-1])
        (folder/f'{i}.e19').write_bytes(compress(ids,pred,0))

def trial(folder):
    chip=connect()
    reports=[]
    try:
        identity(chip)
        for i in [0,1]:
            data=(folder/f'{i}.e19').read_bytes()
            wipe(chip)
            r=restore(chip,data,True)
            pos=chip.call(27,expect=243)['result']
            sig=chip.signature()
            # The next predicted ID has not yet been consumed. Supply the same external input.
            other=chip.call(13,269,1)
            wipe(chip)
            repeated=restore(chip,data,True)
            ensure(repeated['result']==r['result'],'repeated prediction')
            free=[r['result']]+[s[0] for s in chip.burst(r['result'],12)]
            reports.append(dict(bytes=len(data),pos=pos,first=r,forced=other,free=free,crc=sig))
            print(i,repr(VOC[r['result']]),repr(VOC[other['result']]),len(free),flush=True)
    finally:
        close(chip)
    ensure(reports[0]['free']==reports[1]['free'] and reports[0]['forced']['result']!=reports[1]['forced']['result'],'fork')
    return reports

if __name__=='__main__':
    folder=Path(sys.argv[1])
    if len(sys.argv)==2:
        create(folder)
    else:
        dest=Path(sys.argv[2])
        ensure(not dest.exists(),'choose an unused output path')
        save(dest,trial(folder))
