"""Factor the response matrix into a class encoder and an answer table."""
from pathlib import Path
import json
import sys
from machine import HEADER, Machine, ACTIONS, HISTORIES

def pack(values,width):
    result=bytearray()
    acc=used=0
    for v in values:
        if not 0<=v<(1<<width): raise ValueError(v)
        acc|=v<<used
        used+=width
        while used>=8:
            result.append(acc&255)
            used-=8
            acc>>=8
    if used:result.append(acc)
    return bytes(result)

def compile_for(rows,m):
    if len(rows)!=HISTORIES or not 1<=m<=len(ACTIONS):raise ValueError('dimensions')
    words=[tuple([r['natural'][0]]+r['answers'][:m-1]) for r in rows]
    distinct=sorted(set(words))
    codes={w:i for i,w in enumerate(distinct)}
    width=(len(distinct)-1).bit_length()
    data=(HEADER.pack(b'M19\x01',m,width,len(distinct))+
          pack((codes[row] for row in words),width)+pack((v for row in distinct for v in row),11))
    machine=Machine(data)
    for x,row in enumerate(words,4):
        state=machine.encode(x)
        if tuple(machine.answer(state,a) for a in machine.actions)!=row:
            raise RuntimeError(('bad output',x))
    return data

if __name__=='__main__':
    rows=list(map(json.loads,Path(sys.argv[1]).read_text().splitlines()))
    dest=Path(sys.argv[2])
    dest.mkdir(exist_ok=False)
    for m in (1,2,3,17):
        data=compile_for(rows,m)
        (dest/f'{m}.bin').write_bytes(data)
        mach=Machine(data)
        print(m,mach.count,mach.width,len(mach.encoder),len(mach.decoder),len(data))
