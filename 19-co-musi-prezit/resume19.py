"""Receiver. Needs one .e19 file, the public rule and the fixed model."""
import argparse
from pathlib import Path
import time
from common import VOC,connect,close,wipe,ensure,save
from codec import recipe
from restore import on_mac,on_node
from oracle import inference

def resume(data,target,count):
    r=recipe(data)
    ensure(1<=count<=min(240,255-r.n),'context for requested output')
    if target=='mac':
        ids=on_mac(data)
        return dict(ids=ids,future=inference('G',ids,count))
    chip=connect()
    try:
        wipe(chip)
        t0=time.perf_counter_ns()
        ids,stats=on_node(chip,data)
        elapsed=time.perf_counter_ns()-t0
        chip.call(27,expect=r.n)
        signatures=chip.signature()
        out=[s[0] for s in chip.burst(ids[-1],count)]
        return dict(ids=ids,future=out,stats=stats,restore_ns=elapsed,crc=signatures)
    finally:
        close(chip)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('file',type=Path)
    p.add_argument('--target',choices=['mac','lenovo'],required=True)
    p.add_argument('--count',type=int,required=True)
    p.add_argument('--out',type=Path)
    a=p.parse_args()
    if a.out: ensure(not a.out.exists(),'choose an unused output path')
    result=resume(a.file.read_bytes(),a.target,a.count)
    if a.out: save(a.out,result)
    print(''.join(VOC[t] for t in result['future']))
