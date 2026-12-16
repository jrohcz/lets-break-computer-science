"""Build from the pinned E17 and E15C/E18 files. No device I/O."""
import subprocess as sp
import sys,tempfile
from common import ROOT,SRC,BUILD,PRIOR,P,inputs,digest,ensure
def piece(src):
    lines=src.read_text().splitlines(keepends=True)
    return lambda a,b: ''.join(lines[a-1:b])
c=piece(SRC/'zero_os_cortical_rup.c')
h=piece(SRC/'rv32i_rup_gate.h')
def inc(name):return '\n'+(ROOT/(name+'.inc')).read_text()+'\n'
def prompt():
    return '\n#define NP20 %d\nstatic const uint16_t p20[NP20]={%s};\n'%(len(P),','.join(map(str,P)))

def core(host,audit):
    if host:
        out=(PRIOR/'host.h').read_text()+'\n'+c(111,188)+c(439,492)
        out+='\nstatic void cortical_page_in_avx(cortex_slot_t *dst,const cortex_slot_t *src){memcpy(dst,src,sizeof(*dst));}\n'
        out+=c(529,626)+"""
        __m256 wf0,wf1;
        for(int j=0;j<8;j++){wf0[j]=(float)w[i+j];wf1[j]=(float)w[i+8+j];}
        acc0=acc0+wf0*_mm256_loadu_ps(x+i);acc1=acc1+wf1*_mm256_loadu_ps(x+i+8);
    }
"""+c(639,646)
    else:
        out=c(24,27)+c(29,492)
        if audit:out+=c(500,528)
        else:out=out.replace(c(479,479),'')
        out+=c(529,646)
    out+=prompt()+inc('switch')
    if not host:out+=proof_source()
    out+=c(648,661)
    if audit:out+=c(667,667)
    if not host:out+='\n    ws20=arena_alloc(sizeof(rup_ws_t),64);\n'
    out+=c(674,675)+c(677,712)
    out+=c(713,713) if audit else '    cortex_slot_t *s0=g_active_cortex;\n'
    out+=c(714,746)
    if audit:out+=c(747,764)
    out+=c(765,770)+'    remember20();\n'+c(774,871)
    return out

def native(san=False):
    inputs()
    BUILD.mkdir(exist_ok=True)
    s=core(True,True)+inc('host')
    src=BUILD/'host.c'
    src.write_text(s)
    flags=['-fsanitize=address,undefined','-fno-omit-frame-pointer'] if san else []
    sp.run(['clang','-O3','-Wall','-Wextra','-Wno-psabi','-Wno-sign-compare','-ffp-contract=off',
            '-fno-fast-math',*flags,str(src),'-lm','-o',str(BUILD/('checks' if san else 'host'))],check=True)
def proof_source():
    from involution import proof
    seq=[x for clause in proof() for x in clause+[0]]
    out="""
#define RUP_MAX_VARS 40
#define RUP_MAX_CLAUSES 4800
#define RUP_MAX_LITS_POOL 42000
#define RUP_MAX_BAD_TERMS 1
#define RUP_HT_SIZE 1U
"""
    out+=h(40,40)+h(45,47)+h(50,75)+h(82,106)+h(136,159)+h(167,169)+h(727,806)
    out+="""static rup_verdict_t check20(rup_ws_t *ws,const int8_t *rup_stream,uint32_t rup_len) {
    rup_verdict_t v={0};
"""+h(829,919)
    out+='static const int8_t ruplit20[]={'+','.join(map(str,seq))+'};\n'
    return out+inc('law')

def firmware(audit):
    inputs()
    BUILD.mkdir(exist_ok=True)
    mode='audit' if audit else 'one'
    out='#define AUDIT20 %d\n'%audit+core(False,audit)+(inc('audit') if audit else '')+inc('node')+c(873,1059)
    out=out.replace(c(962,962),'    puts_raw("=== M92p E20 '+mode+' ===\\n");\n')
    out=out.replace(c(970,970),'    puts_raw("E20 '+mode+' READY\\n");\n')
    out=out.replace(c(1020,1020),'')
    out=out.replace('off + clen <= LLM_MAX_RAW','off <= LLM_MAX_RAW && clen <= LLM_MAX_RAW - off')
    out=out.replace('if (total_len < 64 || total_len > LLM_MAX_RAW)','if (total_len != 2267088U)')
    out=out.replace('if (actual_crc != expected_crc)','if (actual_crc != expected_crc || actual_crc != 0x2a9820a4U)')
    out=out.replace(c(1006,1006),'                    if (req->op>=10 && req->op<=15 && req->op!=14) ready20=0;\n'+c(1006,1006))
    out+="""
                    } else {
                        rep.result=dispatch20(req->op,req->arg0,req->arg1,req->arg2,
                            pkt+42+sizeof(req_t),len-42-sizeof(req_t));
                    }
"""+c(1177,1204).replace('EXP17_NODE','EXP20_NODE')
    if not audit:ensure('g_vault_slots' not in out,'leaked copy')
    return build_image(mode,out)

def build_image(mode,out):
    src=BUILD/(mode+'.c')
    src.write_text(out)
    dest=BUILD/(mode+'.pxe')
    with tempfile.TemporaryDirectory() as tmp:
        env={'__name__':'builder'}
        script=(PRIOR/'build_x64_avx.py').read_text().replace('/tmp/m92p_',tmp+'/m92p_')
        exec(compile(script,'build_x64_avx.py','exec'),env)
        img=env['extract_boot64'](str(PRIOR/'boot64_avx.s'))+env['link_elf64_flat'](str(src))
        ensure(len(img)<=env['MAX_TOTAL_SIZE'],'size')
        dest.write_bytes(img)
        print(mode,len(img),digest(dest))
        return dest
if __name__=='__main__':
    native('--san' in sys.argv)
    if '--pxe' in sys.argv:firmware(True);firmware(False)
