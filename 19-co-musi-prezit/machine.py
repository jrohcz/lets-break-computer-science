"""A standalone finite machine for one post-transfer question. No model or logs."""
import argparse
from pathlib import Path
import struct

HEADER=struct.Struct('<4sBBH')
ACTIONS=(None,17,15,268,266,413,262,284,269,331,319,341,282,339,364,307,5)
HISTORIES=2044

def bits(data,i,w):
    offset=i*w
    byte,shift=divmod(offset,8)
    return (int.from_bytes(data[byte:byte+3],'little')>>shift)&((1<<w)-1)

class Machine:
    def __init__(self,data):
        magic,m,b,r=HEADER.unpack_from(data)
        if magic!=b'M19\x01' or not (1<=m<=len(ACTIONS) and 1<=r<=HISTORIES and b==(r-1).bit_length()):
            raise ValueError('machine header')
        ix=(HISTORIES*b+7)//8
        if len(data)!=HEADER.size+ix+(m*r*11+7)//8:
            raise ValueError('machine size')
        self.actions=ACTIONS[:m]
        self.width=b
        self.count=r
        self.encoder=data[HEADER.size:HEADER.size+ix]
        self.decoder=data[HEADER.size+ix:]
    def encode(self,x):
        if not 4<=x<=2047:raise ValueError('x')
        code=bits(self.encoder,x-4,self.width)
        if code>=self.count:raise ValueError('class')
        return format(code,'0%db'%self.width)
    def answer(self,state,action=None):
        if len(state)!=self.width or not set(state)<=set('01'):
            raise ValueError('state width')
        code=int(state,2)
        if not 0<=code<self.count: raise ValueError('class')
        return bits(self.decoder,code*len(self.actions)+self.actions.index(action),11)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('table',type=Path)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--encode',type=int,help='ordinary ID x after BOS')
    g.add_argument('--state',help='exact bits printed by --encode')
    p.add_argument('--insert',type=int,help='optional ID chosen after transfer')
    a=p.parse_args()
    m=Machine(a.table.read_bytes())
    print(m.encode(a.encode) if a.state is None else m.answer(a.state,a.insert))
