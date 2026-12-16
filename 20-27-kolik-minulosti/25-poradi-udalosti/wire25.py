"""Fixed 32-lane program on both CPUs, taken from the verified post-map logic."""
from net25 import *
import struct,time
NAMES=tuple(TYPES)
def code():
    s=['typedef struct { uint16_t a,b,c,d,table; } gate25;',
       'typedef struct { uint16_t data,reset,enable; } ff25;',
       'typedef struct { unsigned width,marked,pins,count,ready,had; const gate25 *nodes; const ff25 *ff; } net25;']
    def init(line):return '{'+','.join(map(str,line))+'}'
    sets=[]
    for j,name in enumerate(NAMES):
        m=read(name)
        check(name,m)
        size=len(m['nodes'])
        ensure(size+m['pins']<=2600,'scratch')
        s+=['static const gate25 fixed_lut%d[]={\n'%j+',\n'.join(init(g) for g in m['nodes'])+'};',
            'static const ff25 fixed_ff%d[]={'%j+','.join(init(ff) for ff in m['ff'])+'};']
        sets.append(init([len(m['ff']),int(name=='marked'),m['pins'],size,*m['output'],
                          'fixed_lut'+str(j),'fixed_ff'+str(j)]))
    s.append('static const net25 circuits25[]={'+','.join(sets)+'};')
    return '\n'.join(s)+'\n'+(HERE/'gates25.inc').read_text()+'\n'

def native(san=False):
    src=BUILD/'sim25.c';exe=BUILD/('sim25-san' if san else 'sim25')
    src.write_text('#include <stdio.h>\n#include <stdlib.h>\n#include <stdint.h>\n'+code()+"""
int main(int argc,char **argv){
    if(argc!=2)return 1;
    unsigned design=atoi(argv[1]);
    uint8_t in[72],out[1024];
    while(fread(in,1,72,stdin)==72){
        unsigned n=gates25(design,in,out);
        if(n>sizeof(out)||fwrite(out,1,n,stdout)!=n)return 2;
    }
    return ferror(stdin)||ferror(stdout);
}
""")
    flags=['-fsanitize=address,undefined','-fno-omit-frame-pointer'] if san else []
    sp.run(['clang','-Wall','-Wextra','-Werror','-O3',*flags,str(src),'-o',str(exe)],check=True)
    return exe

def size(name):return 4*(38+18*TYPES[name][1])
def planes(start):
    # All possible 18-bit input streams in numeric order, 32 per group.
    ensure(start%32==0 and 0<=start<=FULL-31,'lane')
    return struct.pack('<18I',*[(0xffffffff if start>>j&1 else 0) for j in reversed(range(5,18))],
                       0xffff0000,0xff00ff00,0xf0f0f0f0,0xcccccccc,0xaaaaaaaa)

def oracle(name):
    task,width=TYPES[name]
    seq=load(OUT/'orders.json')[task]['order']
    ids,_,starts,truth=layout(seq,words())
    return width,ids,starts,truth

def all_wires(name):
    """Expected DFFs for every stage and sequence in each 32-way block.
       Computed directly from the measured truth, not synthesized logic."""
    width,labels,off,truth=oracle(name)
    step=4*(width+2);stride=size(name)
    data=bytearray(stride*8192)
    for k in range(1,19):
        offset=0 if name=='marked' else off[k]
        row=labels[k]
        if k<=13:
            block_size=1<<(13-k)
            for i,local in enumerate(row):
                w=local+offset
                pattern=struct.pack('<%dI'%width,*(0xffffffff if w>>j&1 else 0 for j in range(width)))
                for b in range(i*block_size,(i+1)*block_size):
                    start=b*stride+8+(k-1)*step
                    data[start:start+4*width]=pattern
        else:
            for b in range(8192):
                run=[row[(32*b+i)>>(18-k)]+offset for i in range(32)]
                masks=[sum(((x>>j)&1)<<i for i,x in enumerate(run)) for j in range(width)]
                struct.pack_into('<%dI'%width,data,b*stride+8+(k-1)*step,*masks)
    for b in range(8192):
        bits=sum(truth[32*b+i]<<i for i in range(32))
        struct.pack_into('<II',data,(b+1)*stride-8,0xffffffff,bits)
    return bytes(data)

def trial(san=False,store=False):
    BUILD.mkdir(exist_ok=True)
    exe=native(san)
    payload=b''.join(planes(i) for i in range(0,1<<18,32))
    for j,name in enumerate(NAMES):
        t=time.monotonic()
        observed=sp.check_output([exe,str(j)],input=payload)
        print(name,len(observed),round(time.monotonic()-t,2),'s',flush=True)
        expect=all_wires(name)
        ensure(observed==expect,('native waveforms',name))
        dest=OUT/('arm-'+name+'.z')
        if store and not dest.exists():
            with dest.open('xb') as f:f.write(zlib.compress(observed,7))
        if dest.exists():ensure(zlib.decompress(dest.read_bytes())==observed,'record')
        print(name,'all stable registers and outputs verified',flush=True)

if __name__=='__main__':trial('--san' in sys.argv,'--capture' in sys.argv)
