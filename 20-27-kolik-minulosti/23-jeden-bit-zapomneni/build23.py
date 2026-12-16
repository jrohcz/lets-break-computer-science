from law import *
import subprocess as sp,tempfile
import hardware
from build20 import c
def state():
    source=hardware.make_state()
    return source[:source.index('/* E22.')]+(HERE/'state23.inc').read_text()+'\n'+source[source.index('static unsigned bits22'):]
def firmware():
    hardware.inputs()
    ctrl=(E22/'node.inc').read_text().replace('0x22003f01U','0x23004001U')
    code=c(24,27)+c(29,101)+c(189,438)+state()+'\n'+ctrl+'\n'+c(873,1005)
    code=code.replace(c(962,962),'    puts_raw("=== M92p E23 ===\\n");\n')
    code=code.replace(c(969,970),'    puts_raw("E23 READY\\n");\n')
    code+="""
                    rep.result=dispatch22(req->op,req->arg0,req->arg1);
"""+c(1177,1204).replace('EXP17_NODE','EXP23_NODE').replace('done_rpc:','')
    require(all(v not in code for v in ['llm_forward','g_vault','cortex_slot_t','g_raw_buf','rup_ws','trit5','CLEAR']),'independent')
    src=BUILD23/'event23.c'
    src.write_text(code)
    dest=BUILD23/'event23.pxe'
    with tempfile.TemporaryDirectory() as tmp:
        env={'__name__':'builder'}
        script=(E20/'prior'/'build_x64_avx.py').read_text().replace('/tmp/m92p_',tmp+'/m92p_')
        exec(compile(script,'build_x64_avx.py','exec'),env)
        img=env['extract_boot64'](str(E20/'prior/boot64_avx.s'))+env['link_elf64_flat'](str(src))
        require(len(img)<=env['MAX_TOTAL_SIZE'],'size')
        dest.write_bytes(img)
    print('image',len(img),hashlib.sha256(img).hexdigest())
def host(san):
    src=BUILD23/'host.c'
    exe=BUILD23/('test-san' if san else 'test')
    src.write_text('#include <stdio.h>\n#include <stdint.h>\n'+state()+"""
int main(void){
    uint64_t in[2];
    while (fread(in,8,2,stdin)==2){
        retained22=in[0];
        uint32_t n=choose22((unsigned)in[1],0);
        uint64_t w=retained22;
        if (n>1 || sense22(w)!=in[1])return 2;
        uint64_t pair[2]={w,answer22(284)};
        fwrite(pair,8,2,stdout);
    }
    return 0;
}
""")
    sp.run(['clang','-O3','-Wall','-Wextra',*(['-fsanitize=address,undefined'] if san else []),str(src),'-o',str(exe)],check=True)
    import random,struct
    m=hardware.observed()
    rng=random.Random(920023)
    cases=[]
    for b in (0,HI):
        for s in range(64):
            for t in range(64):
                d=s^(inv(t) if b else t)
                a=2 if d==1 else 1
                w=b|flip(s)
                cases.extend([(w,t),(w^flip(a)^flip(d^a)^flip(d),t)])
    for _ in range(128):
        w=rng.getrandbits(64)
        for t in CLEAR:
            cases.append((w,t));w=event(w,t)
        require(not w,'sample clear')
    buf=b''.join(struct.pack('<QQ',w,t) for w,t in cases)
    got=sp.check_output([exe],input=buf)
    expected=b''.join(struct.pack('<QQ',event(w,t),m[t][280]) for w,t in cases)
    require(expected==got,'native')
    print(len(cases),'actual native events')
if __name__=='__main__':
    BUILD23.mkdir(exist_ok=True)
    evidence()
    host('--san' in sys.argv)
    if '--pxe' in sys.argv:firmware()
