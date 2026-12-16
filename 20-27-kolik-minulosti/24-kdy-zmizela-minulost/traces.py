"""Compare captured application words and every returned ID, without using the ROM to predict them."""
from extended import *
BLOCK=4096
def predictions():
    data=inputs()
    a,_,act=backward(data)
    other=checked_extra()
    b,_,edges=refine(a,other)
    return data,a,b,other

def expect(bundle,mode,start,n):
    data,a,b,other=bundle
    layer=b if mode>=2 else a
    offsets=[0]
    for v in layer:offsets.append(offsets[-1]+(max(v)+1 if mode&1 else 0))
    def row(s):
        return struct.pack('<18I',*(offsets[k]+layer[k][s>>(18-k)] for k in range(1,19)))+data[124*s:124*(s+1)]+(struct.pack('<H',other[s]) if mode>=2 else b'')
    return b''.join(map(row,range(start,start+n)))

def width(mode):return 196+2*(mode>>1)
def file(device,mode,i):return OUT/device/('m%d-%02d.z'%(mode,i))
def compare(device,m,i,payload,bundle,capture=False):
    ensure(len(payload)==BLOCK*width(m),'batch length')
    want=expect(bundle,m,i*BLOCK,BLOCK)
    if payload!=want:
        first=next(j for j,(x,y) in enumerate(zip(payload,want)) if x!=y)
        raise RuntimeError((device,m,i,'differing byte at row, offset',divmod(first,width(m))))
    if capture:
        dest=file(device,m,i)
        dest.parent.mkdir(exist_ok=True)
        if not dest.exists():
            with dest.open('xb') as f:f.write(zlib.compress(payload,6))
    if capture:ensure(zlib.decompress(file(device,m,i).read_bytes())==payload,'capture')

def replay(device,bundle):
    ensure(len(list((OUT/device).glob('*.z')))==256,('archive',device))
    for mode in range(4):
        for i in range(64):
            compare(device,mode,i,zlib.decompress(file(device,mode,i).read_bytes()),bundle)
    print(device,'4 modes, all observations verified')
if __name__=='__main__':replay(sys.argv[1],predictions())
