"""Create and resume a portable continuation of M92P_BITNET_V1."""
import argparse
import json
from pathlib import Path
import struct
import sys
import zlib

START=Path.cwd()
from handoff import host, wipe
from link18 import Chip, UP, CRC, packed, unpacked, ensure
from upstream.m92p_llm_client import bpe_encode_pure

HEADER=struct.Struct("<4sIHH")
CHECK=struct.Struct("<I")
MAGIC=b"E18\x01"

def encode(ids):
    ensure(1<=len(ids)<=256 and 0<=ids[-1]<2048,"context")
    body=HEADER.pack(MAGIC,CRC,len(ids)-1,ids[-1])+packed(ids[:-1])
    return body+CHECK.pack(zlib.crc32(body))

def decode(blob):
    ensure(16<=len(blob)<=367,"file size")
    body=blob[:-CHECK.size]
    ensure(CHECK.unpack(blob[-CHECK.size:])[0]==zlib.crc32(body),"damaged continuation")
    magic,model,n,last=HEADER.unpack_from(body)
    ensure((magic,model)==(MAGIC,CRC) and n<=255 and last<2048,"model or format")
    return unpacked(body[HEADER.size:],n)+[last]

def resume(ids,count,target):
    ensure(1<=count<=240 and len(ids)+count<=256,"exceeds context")
    ensure(ids[-1]!=1,"already at EOS")
    if target=="mac":
        new,_=host(ids,count)
        return new[:new.index(1)+1] if 1 in new else new
    chip=Chip()
    chip.ready()
    # Four lanes need no profiler state after a reboot or after reloading the weights.
    try:
        wipe(chip)
        if len(ids)>1:
            chip.replay(ids[:-1],4)
        return [r[0] for r in chip.burst(ids[-1],count)]
    finally:
        wipe(chip)
        chip.sock.close()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    source=parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--prompt")
    source.add_argument("--read",type=Path)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--target",choices=["mac","lenovo"],required=True)
    parser.add_argument("--count",type=int,required=True)
    args=parser.parse_args()
    out=START/args.out
    ensure(out.parent.is_dir() and not out.exists(),"choose a new output file")
    ids=decode((START/args.read).read_bytes()) if args.read else [0]+bpe_encode_pure(UP/"tokenizer.json",args.prompt)
    new=resume(ids,args.count,args.target)
    data=encode(ids+new)
    with out.open("xb") as f: f.write(data)
    vocab=json.loads((UP/"vocab_list.json").read_text())
    print("".join(vocab[t] for t in new),end="")
    print(f"\n{args.target} +{len(new)} IDs, {len(data)} B, EOS={new[-1]==1}",file=sys.stderr)

if __name__=="__main__":
    main()
