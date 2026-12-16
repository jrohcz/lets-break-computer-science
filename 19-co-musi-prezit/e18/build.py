"""Generate one safe user-space arithmetic replay and an Ivy Bridge PXE image."""
from pathlib import Path
import tempfile, hashlib, subprocess, sys, os
base=Path(__file__).resolve().parent
os.chdir(base)
u=Path("upstream")
out=Path("build")
out.mkdir(exist_ok=True)
for line in Path("upstream.sha256").read_text().splitlines():
    digest,file=line.split()
    if hashlib.sha256(Path(file).read_bytes()).hexdigest()!=digest: raise ValueError(file)
source=(u/"zero_os_llm.c").read_text()
def region(a,b):
    start=source.index(a)
    return source[start:source.index(b,start)]
def replace(s,a,b):
    if s.count(a)!=1: raise ValueError(a)
    return s.replace(a,b)
# Share the exact attention loop. It can only see keys <= pos.
body=region("        /* GQA Attention","        rmsnorm_w(g_h, g_att")
attention="static void attend18(int l,uint32_t pos, const float *q18, float *att18){\n"+body.replace("g_q +","q18 +").replace("g_att +","att18 +")+"}\n"
def lanes(w):
    s=Path("lanes.inc").read_text()
    for old,new in (("WIDTH",str(w)),("VEC","lanes"+str(w)),("LUT","lookup"+str(w)),("PROJECT","project"+str(w))):
        s=s.replace(old,new)
    return s
extra=attention+lanes(4)+lanes(8)+Path("replay.c").read_text()
# Host reference replaces only the platform-specific front end and conversions.
math=region("static uint32_t crc32_ieee","/* ===")
model=region("#define MBN_MAGIC","/* ===")
dot=region("static inline float dot_i8_f32_384","static void init_llm_buffers")
head=dot[:dot.index("        __m128i b0")]+"""
        __m256 wf0,wf1;
        for(int j=0;j<8;j++){wf0[j]=(float)w[i+j];wf1[j]=(float)w[i+8+j];}
        acc0=acc0+wf0*_mm256_loadu_ps(x+i);
        acc1=acc1+wf1*_mm256_loadu_ps(x+i+8);
    }
"""+dot[dot.index("    __m256 acc = _mm256_add_ps"):]
host=Path("host.h").read_text()+"\n"+math+replace(model,dot,head)+extra+"\n"+Path("host_tail.inc").read_text()
(out/"arm.c").write_text(host)
cc=["clang","-Wall","-Wextra","-Wno-sign-compare","-Wno-psabi","-O3","-ffp-contract=off","-fno-fast-math"]
if "--san" in sys.argv: cc.extend(["-g","-fsanitize=address,undefined","-fno-omit-frame-pointer"])
subprocess.run(cc+["build/arm.c","-o","build/host","-lm"],check=True)
if "--host-only" in sys.argv: sys.exit()
insert=source.index("/* ===",source.index("static uint32_t llm_forward_step"))
target=source[:insert]+extra+"\n"+source[insert:]
target=replace(target,"    init_llm_buffers();","    init_llm_buffers();\n    init_replay();")
trigger="                    } else if (req->op == 99) {"
target=replace(target,trigger,"""                    } else if (req->op >= 20 && req->op <= 27) {
                        rep.result = dispatch18(req->op,req->arg0,req->arg1,req->arg2,
                          pkt+42+sizeof(req_t),len-42-sizeof(req_t));
"""+trigger)
target=replace(target,"=== M92p ZERO-OS REAL BITNET","=== E18 M92p ZERO-OS REAL BITNET")
target=replace(target,"                        rep.result = commit_loaded_model(req->arg0);","                        ws->calibrated=0;ws->saved_n=BAD18;\n                        rep.result = commit_loaded_model(req->arg0);")
(out/"time18.c").write_text(target)
with tempfile.TemporaryDirectory() as tmp:
    # Preserve the upstream image layout but use private temporary object names.
    env={"__name__":"builder"}
    orig=(u/"build_x64_avx.py").read_text().replace("/tmp/m92p_",tmp+"/m92p_")
    exec(compile(orig,"build_x64_avx.py","exec"),env)
    boot=env["extract_boot64"](str(u/"boot64_avx.s"))
    for name,file in (("stock",u/"zero_os_llm.c"),("time18",out/"time18.c")):
        img=boot+env["link_elf64_flat"](str(file))
        if len(img)>env["MAX_TOTAL_SIZE"]:raise ValueError("PXE limit")
        (out/(name+".pxe")).write_bytes(img)
        print(name,len(img),hashlib.sha256(img).hexdigest())
