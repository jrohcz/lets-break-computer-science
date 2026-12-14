"""Run from this directory. No port means proof only."""
import argparse
import json
from pathlib import Path
import struct
import sys
import z3 as z
from elftools.elf.elffile import ELFFile
from search import B, X, Y, spec, menus, ops, seeds

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"08-proof-carrying-silicon"))
from rv32i import RV32I, disassemble
from host import SiliconClient, PMP_CFG0

def compile_ssa(name, program):
    asm = RV32I()
    regs = [0,10,11] if name in ("ahead","mid") else [0,10]
    for i,(token,a,b) in enumerate(program):
        assert token in menus[name].split()
        op,*imm = token.split(":")
        dest = 10 if i+1 == len(program) else 12+i
        getattr(asm,op+"_" if op in ("and","or") else op)(
            dest, regs[a], int(imm[0]) if imm else regs[b])
        regs.append(dest)
    return asm.finish()

def clang(elf, name):
    sym, = elf.get_section_by_name(".symtab").get_symbol_by_name(name)
    section = elf.get_section(sym["st_shndx"])
    off = sym["st_value"] - section["sh_addr"]
    body = section.data()[off:off+sym["st_size"]]
    assert body[-4:] == bytes.fromhex("67800000")
    return body[:-4]

def prove(body, target):
    # Decode the actual timed words, not the SSA. Forward branches only.
    ins = disassemble(body,0)
    def step(pc, regs):
        if pc == len(body):
            return regs[10]
        assert pc % 4 == 0 and 0 <= pc < len(body)
        d = ins[pc//4]
        op = d.mnemonic
        a = regs[d.rs1]
        if op == "bltu":
            assert d.imm > 0
            return z.If(z.ULT(a,regs[d.rs2]),step(pc+d.imm,regs),step(pc+4,regs))
        assert op in ops and 10 <= d.rd <= 17
        b = d.imm if op.endswith("i") or op=="sltiu" else regs[d.rs2]
        return step(pc+4,{**regs,d.rd:ops[op](a,b)})
    s = z.SolverFor("QF_BV")
    s.add(step(0,{0:B(0),10:X,11:Y}) != target)
    if s.check() != z.unsat:
        raise ValueError("unproved body")
    return "; ".join(d.format() for d in ins)

def wrap(body,n):
    asm = RV32I()
    asm.mv("s0","a0")
    asm.addi("s1",0,n)
    asm.label("loop")
    asm.lw("a0","s0")
    asm.lw("a1","s0",4)
    asm.addi("s1","s1",-1)
    for word, in struct.iter_unpack("<I",body):
        asm.emit(word)
    asm.bne("s1",0,"loop")
    asm.ecall()
    return asm.finish()

def live(port, jobs):
    c = SiliconClient(port)
    try:
        info = c.ping()
        assert info["pmpcfg0"] == PMP_CFG0 and info["status"]==0
        count = info["exec_count"]
        print("clock estimate MHz %.3f; initial count %d"%(c.measure_clock_mhz()[0],count))
        def execute(body,n,x,y,target):
            nonlocal count
            r,mac,_ = c.exec_native(wrap(body,n),struct.pack("<II",x,y))
            count += 1
            assert r.status==0 and r.mcause==8 and r.canary_ok==1
            assert r.pmpcfg0==PMP_CFG0 and r.hw_mac==mac and r.exec_count==count
            assert r.ret_a0 == z.simplify(z.substitute(target,(X,B(x)),(Y,B(y)))).as_long()
            return r.cycles
        print("case variant input_pair cycles_1 cycles_1001 slope")
        for name,variant,body,target in jobs:
            for x,y in seeds:
                execute(body,1,x,y,target)
            pairs = [(7,5),(256,257)] if name=="clip" else [(7,5)]
            for x,y in pairs:
                small,large = [],[]
                for _ in range(3):
                    small.append(execute(body,1,x,y,target))
                    large.append(execute(body,1001,x,y,target))
                print(name,variant,(x,y),small,large,(sum(large)-sum(small))/3000,flush=True)
        assert c.ping()["exec_count"] == count
        print("final count",count)
    finally:
        c.close()

if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    p = argparse.ArgumentParser()
    p.add_argument("--port")
    args = p.parse_args()
    solutions = json.loads(Path("solutions.json").read_text())
    jobs = [("empty","loop",b"",X)]
    with open("build/kernels.elf","rb") as f:
        elf = ELFFile(f)
        assert elf.elfclass==32 and elf.little_endian and elf["e_machine"]=="EM_RISCV"
        for name,target in spec.items():
            jobs.append((name,"SMT",compile_ssa(name,solutions[name]),target))
            jobs.append((name,"O3",clang(elf,name),target))
            control = {"mid":"wide","ahead":"signed_delta","busy":"prefix"}.get(name)
            if control:
                jobs.append((name,control,clang(elf,control),target))
    for name,variant,body,target in jobs[1:]:
        print(name,variant,len(body),prove(body,target))
    try:
        prove(jobs[1][2],B(0))
    except ValueError as exc:
        assert str(exc)=="unproved body"
    else:
        raise AssertionError("bad spec passed")
    if args.port:
        live(args.port,jobs)
