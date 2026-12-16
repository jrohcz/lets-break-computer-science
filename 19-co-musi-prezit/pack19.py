"""Encode a transcript from a .e18 file or a JSON array starting at BOS."""
import argparse
import json
from pathlib import Path
from common import old_decode,ensure
from codec import variants,best_split,recipe,compress
from oracle import inference

def pack(ids,split=None):
    ensure(1<=len(ids)<=256 and ids[0]==0 and all(type(t)==int and 0<=t<2048 for t in ids),'ID sequence')
    pred=inference('T',ids[:-1]) if len(ids)>1 else []
    if split is not None:
        return compress(ids,pred,split)
    vs=variants(ids,pred)
    return vs[best_split(vs)]

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('dest',type=Path)
    p.add_argument('--split',type=int,help='literal IDs following BOS, default shortest file')
    a=p.parse_args()
    ids=old_decode(a.source.read_bytes()) if a.source.suffix=='.e18' else json.loads(a.source.read_text())
    blob=pack(ids,a.split)
    detail=recipe(blob)
    with a.dest.open('xb') as f:f.write(blob)
    print(len(blob),'bytes | literal',detail.j,'| corrections',len(detail.corrections))
