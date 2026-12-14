"""Prove the packed design by splitting at the RAM ports and the commit step."""
from pathlib import Path
import subprocess as sp
import sys
import tempfile
from run_width import source


def bv(i,n):
    return f'(_ bv{i} {n})'


def part(v,lo,n):
    return f'((_ extract {lo+n-1} {lo}) {v})'


def cat(items):
    values=list(items)
    s=values.pop()
    while values:
        s=f'(concat {values.pop()} {s})'
    return s


def all_of(*clauses):
    return '(and '+' '.join(clauses)+')'


def eq(x,y):
    return f'(= {x} {y})'


def ni(x):
    return f'(not {x})'


def ite(x,y,z):
    return f'(ite {x} {y} {z})'


def n(name,state='s'):
    return f'(|population_n {name}| {state})'


def nt(name):
    return n(name,'t')


def bit(v,i):
    return eq(part(v,i,1),'#b1')


def lane(lg,state):
    value=n('lane',state)
    return value if lg>1 else ite(value,'#b1','#b0')


def ram(i,b,address,state):
    return f'(select (|population_m part[{i}].bank[{b}].mem| {state}) {address})'


def translate(w,mutant):
    rtl=source(w)
    if mutant:
        # Fails to forward to another person sharing the same RAM word.
        assert rtl.count('(previous==incoming)')==1
        rtl=rtl.replace('(previous==incoming)','(previous==incoming) && lane==slot')
    with tempfile.TemporaryDirectory() as work:
        (Path(work)/'population.v').write_text(rtl)
        sp.run(['yosys','-q','-p','read_verilog population.v; prep -top population; '
                'memory -nomap; dffunmap; write_smt2 -wires design.smt2'],cwd=work,check=True)
        return (Path(work)/'design.smt2').read_text()


def claims(w):
    lg=w.bit_length()-1
    aw=15-lg
    d=aw-3
    z=bv(0,aw)
    last=bv((1<<aw)-1,aw)
    low=part(n('person'),0,lg)
    incoming=part(n('person'),lg,aw)
    newaddr=part(incoming,0,d)
    newbank=part(incoming,d,3)
    reset=n('reset')
    run=all_of(ni(reset),n('ready'))
    clear=all_of(ni(reset),ni(n('ready')))
    fetch=all_of(run,n('valid'),ni(eq(n('mask'),'#b000')))
    empty=lambda state:all_of(ni(n('pending',state)),ni(n('result_valid',state)),
                              eq(n('count',state),'#x0000'))
    # Every state here denotes one step. The RAM contents and the other
    # state variables are left completely arbitrary unless named.
    yield 'reset',reset,all_of(empty('t'),ni(nt('ready')),eq(nt('clear_addr'),z))
    yield 'clear',all_of(clear,empty('s')),all_of(
        empty('t'),eq(nt('ready'),eq(n('clear_addr'),last)),
        eq(nt('clear_addr'),f"(bvadd {n('clear_addr')} {bv(1,aw)})"),
        eq(n('dst'),n('clear_addr')),eq(n('data'),bv(0,3*w)))
    yield 'ports','true',all_of(eq(n('clearing'),clear),eq(n('fetch'),fetch),
        eq(n('incoming'),incoming),
        eq(n('commit'),all_of(run,n('pending'),ni(eq(n('select_bits'),'#b000')))),
        f"(=> {run} {eq(n('dst'),n('previous'))})")
    capture=all_of(eq(nt('select_bits'),n('mask')),eq(nt('set_bit'),n('value')),
                   eq(nt('previous'),incoming),eq(lane(lg,'t'),low))
    yield 'capture',run,all_of(nt('ready'),eq(nt('pending'),n('valid')),
        eq(nt('result_valid'),n('pending')),f"(=> {n('valid')} {capture})")
    yield 'idle',all_of(run,ni(n('pending'))),all_of(
        eq(nt('count'),n('count')),eq(n('write_word'),'#b000'))

    # The independent oracle uses literal offsets and concatenation. No
    # variable shift, hardware lane decoder or dynamic mask is reused.
    count=n('count')
    for pos in range(w):
        raw=n('old_row')
        start=3*pos
        old=part(raw,start,3)
        mask=n('select_bits')
        new=ite(n('set_bit'),f'(bvor {mask} {old})',f'(bvand (bvnot {mask}) {old})')
        row=cat(([part(raw,start+3,3*w-start-3)] if pos<w-1 else [])+
                [new]+([part(raw,0,start)] if pos else []))
        q=lambda v:ite(eq(v,'#b111'),'#x0001','#x0000')
        expected=f'(bvadd {count} (bvsub {q(new)} {q(old)}))'
        marks=[eq(bit(n('write_word'),i),ni(eq(part(raw,w*i,w),part(row,w*i,w)))) for i in range(3)]
        pre=all_of(run,n('pending'),eq(lane(lg,'s'),bv(pos,lg)))
        yield f'edit[{pos}]',pre,all_of(eq(n('data'),row),eq(nt('count'),expected),*marks)
        needed=sum(1<<j for j in {(start+k)//w for k in range(3)})
        yield f'read[{pos}]',eq(low,bv(pos,lg)),eq(n('need_read'),ite(fetch,bv(needed,3),'#b000'))

    for i in range(3):
        enable=f"(or {clear} {bit(n('write_word'),i)})"
        inside=part(n('dst'),0,d)
        bank=part(n('dst'),d,3)
        writes=[]
        forwarding=[]
        for b in range(8):
            sel=all_of(enable,eq(bank,bv(b,3)),eq('j',inside))
            target=ite(sel,part(n('data'),w*i,w),ram(i,b,'j','s'))
            writes.append(eq(ram(i,b,'j','t'),target))
            forwarding.append(f"(=> {eq(newbank,bv(b,3))} "
                              f"{eq(part(nt('old_row'),w*i,w),ram(i,b,newaddr,'t'))})")
        yield f'memory[{i}]','true',all_of(*writes)
        yield f'forward[{i}]',bit(n('need_read'),i),all_of(*forwarding)


def prove(w,mutant=False):
    lg=w.bit_length()-1
    design=translate(w,mutant)
    base=design+f"""
(declare-const s |population_s|)
(declare-const t |population_s|)
(declare-const j (_ BitVec {12-lg}))
(assert (|population_h| s))
(assert (|population_h| t))
(assert (|population_t| s t))
"""
    def solve(query,local=False):
        # The edit identities reduce to finite bit-vector equalities.
        cmd='(check-sat-using (then simplify solve-eqs ackermannize_bv bit-blast sat))' if local else '(check-sat)'
        p=sp.run(['z3','-in','-T:100'],input=base+f'\n(assert {query})\n{cmd}\n',
                 text=True,capture_output=True,check=True)
        ans=p.stdout.strip()
        if ans not in ('sat','unsat'):
            raise RuntimeError(name+": "+ans+p.stderr)
        return ans

    checked=0
    premises=set()
    for name,pre,post in claims(w):
        if mutant and not name.startswith('forward'):
            continue
        if pre not in premises:
            assert solve(pre)=='sat',('empty premise',name)
            premises.add(pre)
        counter=solve(all_of(pre,ni(post)),local=name.startswith('edit'))
        if mutant and counter=='sat':
            print(f'width={w} negative control {name}: SAT')
            return
        assert counter=='unsat',(name,counter)
        checked+=1
    assert not mutant, 'missing mutation witness'
    print(f'width={w} {len(premises)} distinct premises SAT, {checked} counterexample checks UNSAT')


if __name__=='__main__':
    if not __debug__:
        sys.exit('Run without -O')
    print(sp.check_output(['z3','-version'],text=True).strip())
    for width in ([int(x) for x in sys.argv[1:]] or (2,4,8,16)):
        prove(width)
        prove(width,mutant=True)
