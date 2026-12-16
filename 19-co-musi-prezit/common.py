"""Use the preserved E18 client without changing callers' working directory."""
import json
import os
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
E18=ROOT/'e18'
UP=E18/'upstream'
RESULTS=ROOT/'results'
MODEL=UP/'m92p_bitnet_v1.bin'
PROBES=[17,15,268,266,413,262,284,269,331,319,341,282,339,364,307,5]
VOC=json.loads((UP/'vocab_list.json').read_text())
_original=Path.cwd()
sys.path.insert(0,str(E18))
try:
    from link18 import Chip, packed, unpacked, ensure, CRC, ID
    from handoff import wipe
    from continue18 import decode as old_decode
    from upstream.m92p_llm_client import bpe_encode_pure
finally:
    os.chdir(_original)

def read_json(path):
    return json.loads(path.read_text())

def save(path,data):
    with path.open('x') as out:
        json.dump(data,out,indent=2,ensure_ascii=False,allow_nan=False)
        out.write('\n')

def connect():
    c=Chip()
    c.ready()
    c.call(27,expect=0)
    return c

def close(c):
    wipe(c)
    c.ready()
    c.sock.close()
