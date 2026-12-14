"""Prove the local induction steps using an SMT translation of the actual RTL."""
from pathlib import Path
import subprocess as sp
import sys
import tempfile

HERE = Path(__file__).resolve().parent
OBLIGATIONS = [
    ('reset', 'init-ok'),
    ('clearing', 'clear-ok'),
    ('active', 'accept-ok'),
    ('active', 'write-ok'),
    ('active', 'sum-ok'),
    ('active', 'forward-ok'),
    ('active', 'economy-ok'),
]
WITNESSES = [
    'reset', 'clearing', 'active',
    '(and clearing (= (|population_n clear_addr| s) (bvnot zero)))',
    '(and active (|population_n conflict| s))',
    '(and active (|population_n valid| s) (|population_n write_cell| s)'
    ' (= a (|population_n incoming| s))'
    ' (distinct (|population_n lane| s) (= ((_ extract 0 0) (|population_n person| s)) #b1))'
    ' (distinct (|population_n mask| s) #b000))',
]


def memory_view(design):
    """Recover one logical 6-bit word from one flat or eight bank arrays."""
    if '|population_m store|' in design:
        return '(select (|population_m store| x) a)'
    branches = [f'(select (|population_m bank[{j}].store| x) ((_ extract 10 0) a))'
                for j in range(8)]
    expr = branches[-1]
    for j in reversed(range(7)):
        expr = f'(ite (= ((_ extract 13 11) a) #b{j:03b}) {branches[j]} {expr})'
    return expr


def check(source, *, mutant=False):
    with tempfile.TemporaryDirectory() as work:
        path = Path(work)
        (path/'population.v').write_text(source)
        sp.run(['yosys', '-q', '-p',
                'read_verilog population.v; prep -top population; memory -nomap; '
                'dffunmap; write_smt2 -wires design.smt2'], cwd=path, check=True)
        design = (path/'design.smt2').read_text()
    spec = (HERE / 'invariant.smt2').read_text()
    script = design + '\n' + spec.replace('MEMORY_VIEW', memory_view(design))
    questions = WITNESSES + [f'(and {pre} (not {post}))' for pre, post in OBLIGATIONS]
    for q in questions:
        script += f'\n(push 1)\n(assert {q})\n(check-sat)\n(pop 1)\n'
    p = sp.run(['z3', '-in', '-T:120'], input=script, text=True, capture_output=True)
    answers = p.stdout.splitlines()
    if p.returncode or len(answers) != len(questions):
        raise RuntimeError(p.stderr + p.stdout)
    expected = ['sat']*len(WITNESSES) + ['unsat']*len(OBLIGATIONS)
    if mutant:
        expected[len(WITNESSES)+OBLIGATIONS.index(('active','forward-ok'))] = 'sat'
    if answers != expected:
        raise AssertionError(list(zip(questions, answers, expected)))
    if mutant:
        print('negative control (same person only): forwarding counterexample SAT')
    else:
        print(f'{len(WITNESSES)} non-vacuity checks SAT including neighboring lanes and final clear')
        for pre, post in OBLIGATIONS:
            print(f'{pre:9} -> {post:11}  counterexample UNSAT')


def mutate(code):
    needle = '(previous == incoming)'
    assert code.count(needle) == 1
    return code.replace(needle, '(previous == incoming) && (lane == person[0])')


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Run without -O')
    rtl = (HERE/'population.v').read_text()
    for preamble in ('', '`define LOCAL_READS\n'):
        code = preamble + rtl
        print('banked' if preamble else 'flat')
        check(code)
        check(mutate(code), mutant=True)
