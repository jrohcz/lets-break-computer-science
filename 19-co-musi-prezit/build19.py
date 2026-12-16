"""Build a native test runner and, optionally, the E18-compatible PXE extension."""
from pathlib import Path
import tempfile, hashlib, subprocess, sys
from common import ROOT, E18, UP, ensure
from oracle import build

def compile19(san=False,host_only=False):
    build(san)
    out=ROOT/'build'
    flags=['-fsanitize=address,undefined','-fno-omit-frame-pointer'] if san else []
    subprocess.run(['clang','-O3','-Wall','-Wextra','-Wno-sign-compare','-Wno-psabi',
                    '-fno-fast-math','-ffp-contract=off',*flags,str(ROOT/'runner.c'),
                    '-o',str(out/'runner'),'-lm'],check=True)
    if host_only:return
    subprocess.run([sys.executable,'-B','build.py'],cwd=E18,check=True)
    original=(E18/'build/time18.c').read_text()
    source=original
    anchor='static uint32_t dispatch18('
    ensure(source.count(anchor)==1,'dispatcher')
    source=source.replace(anchor,(ROOT/'native19.c').read_text()+'\n'+anchor)
    anchor='                    } else if (req->op == 99) {'
    ensure(source.count(anchor)==1,'protocol')
    source=source.replace(anchor,"""                    } else if (req->op == 28 || req->op == 29) {
                        uint32_t sz=req->arg0;
                        rep.result = (sz <= len-42-sizeof(req_t)) ?
                            restore19(pkt+42+sizeof(req_t),sz,req->op==29) : BAD18;
                    } else if (req->op == 30) {
                        rep.result = ID19;
                    } else if (req->op == 31) {
                        rep.result = top_two19(req->arg0);
"""+anchor)
    source=source.replace('=== E18 M92p','=== E19 M92p')
    (out/'time19.c').write_text(source)
    with tempfile.TemporaryDirectory() as tmp:
        env={"__name__":"builder"}
        text=(UP/'build_x64_avx.py').read_text().replace('/tmp/m92p_',tmp+'/m92p_')
        exec(compile(text,'build_x64_avx.py','exec'),env)
        img=env['extract_boot64'](str(UP/'boot64_avx.s'))+env['link_elf64_flat'](str(out/'time19.c'))
        ensure(len(img)<=env['MAX_TOTAL_SIZE'],'size')
        (out/'time19.pxe').write_bytes(img)
        print('time19',len(img),hashlib.sha256(img).hexdigest())

if __name__=='__main__':
    compile19('--san' in sys.argv,'--host-only' in sys.argv)
