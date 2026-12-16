"""Fixed inputs. No network activity on import."""
import hashlib
import json
from pathlib import Path
import struct
import zlib

ROOT=Path(__file__).resolve().parent
SRC=ROOT/'source17'
PRIOR=ROOT/'prior'
BUILD=ROOT/'build'
OUT=ROOT/'results'
PROOF=ROOT/'proof'
WEIGHTS=PRIOR/'m92p_bitnet_v1.bin'
PROBES=[17,15,268,266,413,262,284,269,331,319,341,282,339,364,307,5]
CRC=0x2a9820a4
SLOT=2311040
SIZE=2044
ALL=range(4,2048)
WARM=-1

def ensure(ok,why):
    if not ok: raise RuntimeError(why)
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):
    return json.loads(p.read_text())
def save(p,obj):
    with p.open('x') as out:
        json.dump(obj,out,indent=2,ensure_ascii=False,allow_nan=False)
        out.write('\n')
def rows(p):
    return [json.loads(line) for line in p.read_text().splitlines()]
def write_row(f,**fields):
    f.write(json.dumps(fields,separators=(',',':'),allow_nan=False)+'\n')
    f.flush()
def prefix():
    data=(PRIOR/'1-mac.e18').read_bytes()
    magic,model,n,last=struct.unpack_from('<4sIHH',data)
    ensure((magic,model,n)==(b'E18\x01',CRC,128) and zlib.crc32(data[:-4])==int.from_bytes(data[-4:],'little'),'history')
    a=int.from_bytes(data[12:-4],'little')
    ids=[(a>>(i*11))&2047 for i in range(20)]
    ensure(ids[0]==0 and ids[-1]==17,'BOS and full stop')
    return ids[:-1]
VOC=load(PRIOR/'vocab_list.json')
P=prefix()
ensure(''.join(VOC[t] for t in P)=='Once upon a time, a little girl found a very old computer in a box','shared prompt')
def inputs():
    for line in (SRC/'upstream.sha256').read_text().splitlines():
        expected,name=line.split()
        if Path(name).name in ['rv32i_rup_gate.h','zero_os_cortical_rup.c','exp17_live_3chip_run.txt']:
            ensure(digest(SRC/Path(name).name)==expected,name)
    ensure(digest(WEIGHTS)=='c9586f5231b5a978ebb91c478767477e2e1ee13729128ae8b681e7cab79075f0','weights')
    ensure(zlib.crc32(WEIGHTS.read_bytes()[64:])==CRC,'payload CRC')
    ensure(digest(ROOT/'PLAN.md')==(ROOT/'PLAN.sha256').read_text().split()[0],'plan')
