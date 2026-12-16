"""Run the mathematical application interface on the local CPU before PXE.
No sockets and no hardware register access. Confirm the full handoff routine
in an isolated temporary directory without altering any live observation."""
import ctypes as ct
from build24 import *
import silicon24 as lab
sys.path.insert(0,str(HERE.parent/'25-poradi-udalosti'))
import wire25
sys.path.insert(0,str(HERE.parent/'26-jeden-okamzik'))
import wire26
class Local:
    def __init__(self):
        self.sock=self
        BUILD.mkdir(exist_ok=True)
        src=BUILD/'dry.c'
        lib=BUILD/'dry.dylib'
        code='#include <stdint.h>\n#include <stdlib.h>\n#include <string.h>\n#define SENSOR25 1\n'
        code+='static const uint32_t g_arena_ptr=0x04000000U,g_tsc_mhz=2900;\n'
        code+='#define SENSOR26 1\n'+shared()+wire25.code()+wire26.code26(carry=True)+(HERE/'device24.inc').read_text()+"""
static fixed24 storage;
uint32_t local24(uint32_t op,uint32_t a,uint32_t b,uint32_t c,const uint8_t *d,uint32_t n,uint8_t *out){
    rom24=&storage;
    extra_len24=0;
    uint32_t v=dispatch24(op,a,b,c,d,n);
    for(unsigned j=0;j<extra_len24;j++)out[j]=extra24[j];
    return v;
}
"""
        src.write_text(code)
        sp.run(['clang','-Wall','-Wextra','-Werror','-O3','-fPIC','-shared',str(src),'-o',str(lib)],check=True)
        self.lib=ct.CDLL(str(lib))
        self.fn=self.lib.local24
        self.fn.argtypes=[ct.c_uint32]*4+[ct.c_char_p,ct.c_uint32,ct.c_char_p]
        self.fn.restype=ct.c_uint32
        self.buf=ct.create_string_buffer(1200)
    def read(self,op,a=0,b=0,c=0,payload=b'',expect=None):
        value=self.fn(op,a,b,c,payload,len(payload),self.buf)
        if expect is not None:ensure(value==expect,(op,a,b,c,value,expect))
        return value
    def close(self):pass

def exercise():
    c=Local()
    c.read(80,expect=lab.ID)
    ensure([c.read(88,i) for i in range(5)]==[0x2500090b,10400,2521,1869,2453],'gates')
    for j,name in enumerate(wire25.NAMES):
        length=wire25.size(name)
        archive=zlib.decompress((wire25.OUT/('arm-'+name+'.z')).read_bytes())
        for s in [0,32,8224,130048,262112]:
            c.read(87,j,0,0,wire25.planes(s),expect=length)
            ensure(c.buf.raw[:length]==archive[s//32*length:(s//32+1)*length],'gate reply')
    ensure([c.read(90,i) for i in range(3)]==[0x2600080a,2065,2027],'joint gates')
    for j,name in enumerate(wire26.NAMES26):
        length=wire26.size26(name)
        for late in (False,True):
            archive=zlib.decompress(wire26.path26('arm',name,late).read_bytes())
            for s in [0,32,8224,130048,262112]:
                c.read(89,j,0,0,wire26.pulses(s,late),expect=length)
                ensure(c.buf.raw[:length]==archive[s//32*length:(s//32+1)*length],'joint gate reply')
    _,edges,off,_,_=wire26.join()
    for k,layer in enumerate(edges):
        for i,row in enumerate(layer):
            x=off[k]+i
            for idx,y in enumerate(row):
                c.read(91,0,0,0,x.to_bytes(2,'little'),expect=x)
                c.read(93,expect=x+((x>=1021)<<16)+((x==1022)<<17))
                v=off[min(k+1,17)]+y
                c.read(92,idx>>1,idx&1,expect=v)
                c.read(93,expect=v+((v>=1021)<<16)+((v==1022)<<17))
    blob=RULES.read_bytes()+WIDER.read_bytes()
    for cursor in range(0,len(blob),1024):
        chunk=blob[cursor:cursor+1024]
        c.read(81,cursor,len(chunk),0,chunk,expect=cursor+len(chunk))
    c.read(82,expect=zlib.crc32(blob))
    c.read(80,7,expect=zlib.crc32(blob))
    ref=predictions()
    with tempfile.TemporaryDirectory() as t:
        saved=lab.OUT;attached=lab.attached;plan=lab.scenarios()
        try:
            lab.OUT=Path(t)
            lab.attached=lambda:c
            lab.scenarios=lambda:plan
            lab.handoff()
            ensure(lab.verify_handoffs(ref)==596,'full handoffs')
        finally:lab.OUT=saved;lab.attached=attached
    for m in range(4):
        for start,count in [(0,6),(1234,6),(262140,4)]:
            v=c.read(86,m,start,count,expect=count*width(m))
            ensure(c.buf.raw[:v]==expect(ref,m,start,count),'word+answer sequence')
    print('local application controls passed')
if __name__=='__main__':exercise()
