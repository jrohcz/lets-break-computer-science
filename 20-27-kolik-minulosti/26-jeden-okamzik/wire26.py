"""Translate the same fixed post-map logic to 32 simultaneous pulse traces."""
from circuits26 import *
import wire25
import subprocess as sp,time
NAMES26=tuple(KINDS)
def code26(carry=False):
    s=[];sets=[]
    def init(line):return '{'+','.join(map(str,line))+'}'
    for j,name in enumerate(NAMES26):
        m=data26(name);check26(name,m)
        size=len(m['nodes'])
        ensure(size+m['pins']<=2600,'scratch')
        s+=['static const gate25 joint_lut%d[]={\n'%j+',\n'.join(init(g) for g in m['nodes'])+'};',
            'static const ff25 joint_ff%d[]={'%j+','.join(init(ff) for ff in m['ff'])+'};']
        sets.append(init([len(m['ff']),int(name=='pair_marked'),m['pins'],size,*m['output'],
                          'joint_lut'+str(j),'joint_ff'+str(j)]))
    s.append('static const net25 circuits26[]={'+','.join(sets)+'};')
    return '\n'.join(s)+'\n'+(ROOT/'gates26.inc').read_text()+'\n'+((ROOT/'carry26.inc').read_text()+'\n' if carry else '')

def native26(san=False):
    src=TEMP/'sim26.c';exe=TEMP/('sim26-san' if san else 'sim26')
    src.write_text('#include <stdio.h>\n#include <stdlib.h>\n#include <stdint.h>\n'+wire25.code()+code26()+"""
int main(int argc,char **argv){
    (void)gates25;
    if(argc!=2)return 1;
    unsigned design=atoi(argv[1]);
    uint8_t in[136],out[1024];
    while(fread(in,1,136,stdin)==136){
        unsigned n=gates26(design,in,out);
        if(n>sizeof(out)||fwrite(out,1,n,stdout)!=n)return 2;
    }
    return ferror(stdin)||ferror(stdout);
}
""")
    flags=['-fsanitize=address,undefined','-fno-omit-frame-pointer'] if san else []
    sp.run(['clang','-Wall','-Wextra','-Werror','-O3',*flags,str(src),'-o',str(exe)],check=True)
    return exe

def size26(name):return 4*(36+17*KINDS[name])
def pulses(start,late):
    levels=struct.unpack('<18I',wire25.planes(start))
    result=[]
    for j in range(17):
        first=levels[j+(j>TWO)]
        # Irrelevant pin activity is independent of every supplied bit.
        second=0x5a5a5a5a if j&1 else 0xa5a5a5a5
        if j==TWO:second=0 if late else levels[11]
        if late and j==TWO+1:second=levels[11]
        result.extend((first,second))
    return struct.pack('<34I',*result)

def expected(name):
    width=KINDS[name]
    labels,_,off,truth,steps=join()
    step=4*(width+2);stride=size26(name)
    data=bytearray(stride*8192)
    for k in range(1,18):
        offset=0 if name=='pair_marked' else off[k]
        row=labels[k];t=steps[k]
        if t<=13:
            block_size=1<<(13-t)
            for i,local in enumerate(row):
                w=local+offset
                pattern=struct.pack('<%dI'%width,*(0xffffffff if w>>j&1 else 0 for j in range(width)))
                for b in range(i*block_size,(i+1)*block_size):
                    start=b*stride+8+(k-1)*step
                    data[start:start+4*width]=pattern
        else:
            for b in range(8192):
                run=[row[(32*b+i)>>(18-t)]+offset for i in range(32)]
                masks=[sum(((x>>j)&1)<<i for i,x in enumerate(run)) for j in range(width)]
                struct.pack_into('<%dI'%width,data,b*stride+8+(k-1)*step,*masks)
    for b in range(8192):
        bits=sum(truth[32*b+i]<<i for i in range(32))
        struct.pack_into('<II',data,(b+1)*stride-8,0xffffffff,bits)
    correct=bytes(data)
    # Position 12 of an 18-bit stream is bit 6 in its numeric value.
    delayed=b''.join(correct[(b&~2)*stride:((b&~2)+1)*stride] for b in range(8192))
    return correct,delayed

def path26(device,name,late):
    return RESULT/(device+'-'+name+('-late' if late else '')+'.z')

def simulate(san=False,capture=False):
    TEMP.mkdir(exist_ok=True)
    exe=native26(san)
    payload=[b''.join(pulses(i,late) for i in range(0,1<<18,32)) for late in (False,True)]
    for j,name in enumerate(NAMES26):
        for late,expected_bytes in enumerate(expected(name)):
            t=time.monotonic()
            observed=sp.check_output([exe,str(j)],input=payload[late])
            print(name,late,len(observed),round(time.monotonic()-t,2),'s',flush=True)
            ensure(observed==expected_bytes,('gates',name,late))
            dest=path26('arm',name,late)
            if capture and not dest.exists():
                with dest.open('xb') as f:f.write(zlib.compress(observed,7))
            if dest.exists():ensure(zlib.decompress(dest.read_bytes())==observed,'repeat')
if __name__=='__main__':simulate('--san' in sys.argv,'--capture' in sys.argv)
