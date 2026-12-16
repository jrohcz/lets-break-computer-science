"""Build the separate E27 device. Only immutable selectors, the one-edit
dictionary and their small reader are added to the transport from E17."""
from past import *
from build20 import c
from wires import constant,array27
from common import inputs as fixed_inputs,PRIOR
import subprocess as sp,tempfile
def text_data(name,buf):
    return 'static const uint8_t '+name+'[]={\n'+''.join(','.join(str(v) for v in buf[i:i+48])+',\n' for i in range(0,len(buf),48))+'};\n'

def logic():
    fixed_inputs()
    t=ROM.read_bytes();d=BOOK.read_bytes()
    ensure(t==pack_truth(raw()) and len(d)==32496,'inputs')
    ensure(d[21:24]==bytes(3) and int.from_bytes(d[93:96],'little')==524287,'terminals')
    return array27()+text_data('book27',d)+(HERE/'state27.inc').read_text()+(HERE/'probe27.inc').read_text()

def firmware():
    code=c(24,27)+c(29,101)+c(189,438)+logic()+'\n'+c(873,1005)
    code=code.replace(c(962,962),'    puts_raw("=== M92p E27 ===\\n");\n')
    code=code.replace(c(969,970),'    puts_raw("E27 READY\\n");\n')
    code=code.replace('g_tx_frame[128]','g_tx_frame[1536]')
    code=code.replace('(8 + sizeof(rep_t))','(8 + sizeof(rep_t) + size27)')
    code=code.replace('nic_send(f, (uint16_t)(42 + sizeof(rep_t)));',
        'if(size27)memcpy(f+42+sizeof(rep_t),extra27,size27);\n    nic_send(f,(uint16_t)(42+sizeof(rep_t)+size27));')
    code+="""
                    size27=0;
                    rep.result=dispatch27(req->op,req->arg0,req->arg1,req->arg2,pkt+42+sizeof(req_t),len-42-sizeof(req_t));
"""+c(1177,1204).replace('EXP17_NODE','EXP27_NODE').replace('done_rpc:','')
    ensure('g_tx_frame[1536]' in code and 'sizeof(rep_t)+size27' in code and '8 + sizeof(rep_t) + size27' in code,'capture')
    ensure(not any(v in code for v in ['llm_forward','g_vault','cortex_slot_t','rup_ws','trit5','g_active_cortex','state24','circuits26']),'independent')
    src=BUILD/'change.c'
    src.write_text(code)
    dest=BUILD/'change.pxe'
    with tempfile.TemporaryDirectory() as tmp:
        env={'__name__':'builder'}
        script=(PRIOR/'build_x64_avx.py').read_text().replace('/tmp/m92p_',tmp+'/m92p_')
        exec(compile(script,'build_x64_avx.py','exec'),env)
        img=env['extract_boot64'](str(PRIOR/'boot64_avx.s'))+env['link_elf64_flat'](str(src))
        ensure(len(img)<=env['MAX_TOTAL_SIZE'] and ROM.read_bytes() not in img and BOOK.read_bytes() in img and constant() in img,'size / reader')
        if dest.exists():ensure(dest.read_bytes()==img,'use a new destination if compiler changes')
        else:dest.write_bytes(img)
    print('image',len(img),digest(dest),flush=True)

MODES=(14,18,19)
def stride(m):return 3 if m==14 else 43
def size(m):return 10832 if m==14 else N
def plan(m):
    n=size(m);d=1200//stride(m)
    for i in range(0,n,d):yield i,min(d,n-i)

def predicted(info):
    code,tags,first,two,second=info
    ensure(code[7]==0 and code[31]==(1<<19)-1,'inside terminal')
    single=b''.join(x.to_bytes(3,'little') for x in code)
    vec=[code[t] for t in tags]
    double=bytearray()
    for x,v in enumerate(vec):
        w=v
        for j,d in enumerate(ONE):
            w|=(vec[x^d]>>1)<<(19+18*j)
        double.extend(w.to_bytes(43,'little'))
    return {14:single,18:bytes(double),19:bytes(double)}

def path(core,m):return OUT/('%s-%d.z'%(core,m))
def check(core,mode,data,expected,record):
    p=path(core,mode)
    ensure(len(data)==size(mode)*stride(mode) and data==expected,'answer mismatch')
    if record and not p.exists():
        with p.open('xb') as f:f.write(zlib.compress(data,7))
    if p.exists():ensure(zlib.decompress(p.read_bytes())==data,'recorded bytes')

def host(san,record):
    source=BUILD/'host.c'
    source.write_text('#include <stdio.h>\n#include <stdint.h>\n'+logic()+"""
int main(void){
    const unsigned modes[3]={14,18,19};
    if(dispatch27(94,0,0,0,0,0)!=0x27001201U)return 1;
    for(unsigned h=0;h<3;h++){
        unsigned m=modes[h], n=m==14?TAGS27:SIZE27;
        unsigned step=m==14?3:43;
        for(unsigned start=0;start<n;){
            unsigned count=1200/step;
            if(count>n-start)count=n-start;
            unsigned r=dispatch27(98,m,start,count,0,0);
            if(r!=step*count || r!=size27 || held27!=0)return 2;
            if(fwrite(extra27,1,r,stdout)!=r)return 3;
            start+=count;
        }
    }
    return 0;
}
""")
    exe=BUILD/('host-san' if san else 'host')
    flags=['-fsanitize=address,undefined','-fno-omit-frame-pointer'] if san else []
    sp.run(['clang','-O3','-Wall','-Wextra','-Werror',*flags,str(source),'-o',str(exe)],check=True)
    data=sp.check_output([exe])
    expected=predicted(solve()[2])
    for m in MODES:
        n=size(m)*stride(m)
        check('arm',m,data[:n],expected[m],record)
        data=data[n:]
        print('arm',m,'initial states',size(m),'answers',size(m)*(19 if m==14 else 343),'bytes',n,flush=True)
    ensure(not data,'complete')
if __name__=='__main__':
    BUILD.mkdir(exist_ok=True)
    if '--pxe' in sys.argv:firmware()
    if '--only-pxe' not in sys.argv:host('--san' in sys.argv,'--capture' in sys.argv)
