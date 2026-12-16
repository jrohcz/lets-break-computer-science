"""Near-identical combinational rule on the lab CPU. This is a separate platform from gate synthesis."""
from generate import *
import tempfile
sys.path.insert(0,str(E20))
from build20 import c
from common import inputs
from make_rules import validate
def make_state():
    validate()
    data=(E20/'rules.e20').read_bytes()
    require(len(data)==3999,'reader size')
    lines=['static const uint8_t rules22[]={'+','.join(map(str,data))+'};',
        'static const uint64_t masks22[]={'+','.join(hex(x)+'ULL' for x in MASKS)+'};']
    return '\n'.join(lines)+'\n'+(BASE/'state.inc').read_text()
def firmware(state):
    inputs()
    code=c(24,27)+c(29,101)+c(189,438)+state+'\n'+(BASE/'node.inc').read_text()+'\n'+c(873,1005)
    code=code.replace(c(962,962),'    puts_raw("=== M92p E22 ===\\n");\n')
    code=code.replace(c(969,970),'    puts_raw("E22 READY\\n");\n')
    code+="""
                    rep.result=dispatch22(req->op,req->arg0,req->arg1);
"""+c(1177,1204).replace('EXP17_NODE','EXP22_NODE').replace('done_rpc:','')
    require(all(v not in code for v in ['llm_forward','g_vault','cortex_slot_t','g_raw_buf','rup_ws','trit5']),'weights')
    src=BUILD/'event.c'
    src.write_text(code)
    dest=BUILD/'event.pxe'
    with tempfile.TemporaryDirectory() as tmp:
        env={'__name__':'builder'}
        script=(E20/'prior'/'build_x64_avx.py').read_text().replace('/tmp/m92p_',tmp+'/m92p_')
        exec(compile(script,'build_x64_avx.py','exec'),env)
        img=env['extract_boot64'](str(E20/'prior/boot64_avx.s'))+env['link_elf64_flat'](str(src))
        require(len(img)<=env['MAX_TOTAL_SIZE'],'size')
        dest.write_bytes(img)
    print('image',len(img),hashlib.sha256(img).hexdigest())
def host(state,san=False):
    src=BUILD/'host.c'
    exe=BUILD/('host-san' if san else 'host')
    src.write_text('#include <stdio.h>\n#include <stdlib.h>\n#include <stdint.h>\n'+state+"""
int main(void){
    if(retained22 || sense22(0)!=0)return 1;
    for (unsigned pass=0;pass<2;pass++) {
        for (unsigned s=0;s<64;s++) {
            uint32_t prev=sense22(retained22);
            uint64_t before=retained22;
            uint32_t count=choose22(pass?(prev^s):s,pass);
            if (count!=(s!=prev) || __builtin_popcountll(before^retained22)!=count || sense22(retained22)!=s)return 2;
            uint64_t word=retained22;
            for(unsigned q=4;q<=2047;q++){
                uint16_t y=(uint16_t)answer22(q);
                fwrite(&y,2,1,stdout);
                if(retained22!=word)return 3;
            }
        }
    }
    return 0;
}
""")
    flags=['-fsanitize=address,undefined','-fno-omit-frame-pointer'] if san else []
    subprocess.run(['clang','-O3','-Wall','-Wextra',*flags,str(src),'-o',str(exe)],check=True)
    data=subprocess.check_output([exe])
    from array import array
    m=observed()
    golden=array('H',(x for s in range(64) for x in m[s])).tobytes()
    require(data==golden*2,'arm')
    print('arm',len(data)//2,'responses, sanitizers',san)
if __name__=='__main__':
    BUILD.mkdir(exist_ok=True)
    state=make_state()
    host(state,'--san' in sys.argv)
    if '--pxe' in sys.argv:firmware(state)
