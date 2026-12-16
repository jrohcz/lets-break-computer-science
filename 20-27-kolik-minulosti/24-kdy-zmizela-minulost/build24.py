"""Build a reference on the Mini and a PXE image for a dedicated M92p.
Both perform the same observable transition. No neural network code is linked."""
from traces import *
from build20 import c
from common import inputs as fixed_inputs,PRIOR
import tempfile,subprocess as sp

def shared():
    fixed_inputs()
    info=load(OUT/'layout.json')
    blob=RULES.read_bytes()+WIDER.read_bytes()
    ensure(hashlib.sha256(blob).hexdigest()==info['sha256'] and zlib.crc32(blob)==info['crc32'],'fixed table')
    head='\n'.join('#define %s %dU'%(k,info[v]) for k,v in [
        ('SIZEB24','bytes_extension'),('BYTES24','total'),('CRC24','crc32'),('EDGES24','add_edges'),('EXITS24','exit_pairs')])
    return c(111,121)+'\n'+head+'\n'+(HERE/'state24.inc').read_text()+'\n'+(HERE/'trace24.inc').read_text()+'\n'

def native(san=False,capture=False):
    code='#include <stdint.h>\n#include <stdlib.h>\n#include <stdio.h>\n'+shared()+(HERE/'host24.inc').read_text()
    src=BUILD/'host24.c';exe=BUILD/('host24-san' if san else 'host24')
    src.write_text(code)
    flags=['-fsanitize=address,undefined','-fno-omit-frame-pointer'] if san else []
    sp.run(['clang','-O3','-Wall','-Wextra','-Werror',*flags,str(src),'-o',str(exe)],check=True)
    ref=predictions()
    for mode in range(4):
        with sp.Popen([exe,RULES,WIDER,str(mode)],stdout=sp.PIPE) as p:
            for i in range(64):
                data=p.stdout.read(BLOCK*width(mode))
                compare('arm',mode,i,data,ref,capture)
            ensure(not p.stdout.read(1) and p.wait()==0,'arm end')
        print('arm',mode,'paths',1<<18,'ids',(62+(mode>>1))<<18,flush=True)

def firmware(with25=True):
    ctrl=(HERE/'device24.inc').read_text()
    circuit=''
    if with25:
        sys.path.insert(0,str(HERE.parent/'25-poradi-udalosti'))
        sys.path.insert(0,str(HERE.parent/'26-jeden-okamzik'))
        from wire25 import code as code25
        from wire26 import code26
        circuit='#define SENSOR25 1\n#define SENSOR26 1\n'+code25()+code26(carry=True)
    code=c(24,27)+c(29,101)+c(189,438)+shared()+circuit+ctrl+'\n'+c(873,1005)
    code=code.replace(c(962,962),'    puts_raw("=== M92p E24 ===\\n");\n')
    code=code.replace(c(969,970),'    rom24=arena_alloc(sizeof(fixed24),64);puts_raw("E24 READY\\n");\n')
    code=code.replace('g_tx_frame[128]','g_tx_frame[1536]')
    code=code.replace('(8 + sizeof(rep_t))','(8 + sizeof(rep_t) + extra_len24)')
    code=code.replace('nic_send(f, (uint16_t)(42 + sizeof(rep_t)));',
        'if(extra_len24)memcpy(f+42+sizeof(rep_t),extra24,extra_len24);\n    nic_send(f,(uint16_t)(42+sizeof(rep_t)+extra_len24));')
    code+="""
                    extra_len24=0;
                    rep.result=dispatch24(req->op,req->arg0,req->arg1,req->arg2,pkt+42+sizeof(req_t),len-42-sizeof(req_t));
"""+c(1177,1204).replace('EXP17_NODE','EXP24_NODE').replace('done_rpc:','')
    ensure('g_tx_frame[1536]' in code and 'sizeof(rep_t)+extra_len24' in code and '8 + sizeof(rep_t) + extra_len24' in code,'response capacity')
    ensure(not any(v in code for v in ['llm_forward','g_vault','cortex_slot_t','g_raw_buf','rup_ws','trit5','g_active_cortex']),'independent')
    base='event24' if with25 else 'only24'
    src=BUILD/(base+'.c')
    src.write_text(code)
    dest=BUILD/(base+'.pxe')
    with tempfile.TemporaryDirectory() as tmp:
        env={'__name__':'builder'}
        script=(PRIOR/'build_x64_avx.py').read_text().replace('/tmp/m92p_',tmp+'/m92p_')
        exec(compile(script,'build_x64_avx.py','exec'),env)
        img=env['extract_boot64'](str(PRIOR/'boot64_avx.s'))+env['link_elf64_flat'](str(src))
        ensure(len(img)<=env['MAX_TOTAL_SIZE'],'size')
        dest.write_bytes(img)
    print('image',len(img),digest(dest))
if __name__=='__main__':
    BUILD.mkdir(exist_ok=True)
    if '--pxe' in sys.argv:firmware('--alone' not in sys.argv)
    if '--only-pxe' not in sys.argv:native('--san' in sys.argv,'--capture' in sys.argv)
