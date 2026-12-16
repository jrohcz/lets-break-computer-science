"""Build two continuations from identical pinned E17 arithmetic and the E20 switch."""
from study import *
from build20 import c,core,proof_source
import tempfile
def part(name):return '\n'+(HERE/(name+'.inc')).read_text()+'\n'
def folded(host):
    check()
    text=core(host,host)
    if host:
        # Only two complete reference slots and zero are touched in this check.
        text=text.replace(c(748,748),c(748,748)+'        if (sid!=4U && sid!=20U)continue;\n')
        text=text.replace(c(667,667),c(667,667).replace('CORTEX_SLOTS','21U'))
    if not host:
        text=text.replace(proof_source(),'').replace('    ws20=arena_alloc(sizeof(rup_ws_t),64);','')
        ensure('rup_ws_t' not in text and 'g_vault_slots' not in text,'no bank')
    text+=part('cut')
    text+="""
__attribute__((noinline))
static uint32_t capture21(const cortex_slot_t *C,uint32_t tok_id,unsigned bit) {
    if (!g_model_ready || tok_id>=LLM_VOCAB) return FAIL21;
"""+c(780,800)+"""
        if(l==1 && pos)snapshot21(bit,pos);
"""+c(801,857)+"""
    return 0;
}
__attribute__((noinline))
static void fold21(unsigned bit){
    unsigned pos=g_pos;
    move20(column21(bit));
    const cortex_slot_t *C=g_active_cortex;
    const local21 *r=&book->second[bit][pos-1];
    put21(pos,0,&book->first[pos-1]);
    put21(pos,1,&r->kv);
    memcpy(g_x,r->x,sizeof(r->x));memcpy(g_q,r->q,sizeof(r->q));
    for (int l=1;l<LLM_NL;l++){
        const cortex_layer_t *L=&C->layers[l];
        if(l!=1){
"""+c(789,793)+c(795,797)+c(799,799)+"""
        if(l==LLM_NL-1)break;
"""+c(794,794)+c(798,798)+"""
        }
"""+c(801,855)+"""
    g_pos=pos+1;
}
"""+part('bridge')
    return text
def native(san=False):
    mode='san21' if san else 'arm21'
    TEMP.mkdir(exist_ok=True)
    src=TEMP/'arm21.c'
    exe=TEMP/mode
    src.write_text(folded(True)+part('trial'))
    flags=['-fsanitize=address,undefined','-fno-omit-frame-pointer'] if san else []
    sp.run(['clang','-O3','-Wall','-Wextra','-Wno-psabi','-Wno-sign-compare','-Wno-unused-function','-ffp-contract=off',
            '-fno-fast-math',*flags,str(src),'-lm','-o',str(exe)],check=True)
    return exe
def image():
    text=folded(False)+part('device')+c(873,1059)
    text=text.replace(c(962,962),'    puts_raw("=== M92p E21 ===\\n");\n')
    text=text.replace(c(970,970),'    book=arena_alloc(sizeof(book21),64);tmp21=arena_alloc(sizeof(frame21),64);puts_raw("E21 READY\\n");\n')
    text=text.replace(c(1020,1020),'')
    text=text.replace('off + clen <= LLM_MAX_RAW','off <= LLM_MAX_RAW && clen <= LLM_MAX_RAW - off')
    text=text.replace('if (total_len < 64 || total_len > LLM_MAX_RAW)','if (total_len != 2267088U)')
    text=text.replace('if (actual_crc != expected_crc)','if (actual_crc != expected_crc || actual_crc != 0x2a9820a4U)')
    text=text.replace(c(1006,1006),"""                    if (req->op==11)prepared21=0;
                    if (req->op>=10 && req->op<=15 && req->op!=14)frozen21=0;
"""+c(1006,1006))
    text+="""
                    } else {
                        rep.result=dispatch21(req->op,req->arg0,req->arg1,req->arg2,
                            pkt+42+sizeof(req_t),len-42-sizeof(req_t));
                    }
"""+c(1177,1204).replace('EXP17_NODE','EXP21_NODE')
    src=TEMP/'cut.c'
    src.write_text(text)
    dest=TEMP/'cut.pxe'
    with tempfile.TemporaryDirectory() as tmp:
        env={'__name__':'builder'}
        script=(E20/'prior'/'build_x64_avx.py').read_text().replace('/tmp/m92p_',tmp+'/m92p_')
        exec(compile(script,'build_x64_avx.py','exec'),env)
        img=env['extract_boot64'](str(E20/'prior/boot64_avx.s'))+env['link_elf64_flat'](str(src))
        ensure(len(img)<=env['MAX_TOTAL_SIZE'],'size')
        dest.write_bytes(img)
        print('cut',len(img),digest(dest))
        return dest
if __name__=='__main__':
    native('--san' in sys.argv)
    if '--pxe' in sys.argv:image()
