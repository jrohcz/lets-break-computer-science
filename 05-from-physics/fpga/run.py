"""Reproduce the logic tests and a dry placement. Never programs hardware."""
from collections import Counter
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys
import tempfile
from prove import check, mutate

HERE = Path(__file__).resolve().parent
MACHINE = HERE.parent / 'machine'
OPS = 65536
SEEDS = [19, 41, 73]


def run(args, **kw):
    p = sp.run(args, text=True, capture_output=True, **kw)
    if p.returncode:
        raise RuntimeError(f'{args}\n{p.stderr[-2500:]}\n{p.stdout[-1500:]}')
    return p.stdout + p.stderr


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def vectors(*,width=None):
    # Keep exactly the same stream generator as the VM benchmark.
    Path('trace.hpp').write_text((MACHINE/'experiment.cpp').read_text().split('int main(')[0])
    run(['g++', '-std=c++20', '-Wall', '-Wextra', '-Werror', '-pedantic', '-O3',
         *([] if width is None else [f'-DPEOPLE_PER_GROUP={width}', '-DSWEEP']),
         '-I.', str(HERE/'generate.cpp'), '-o', 'gen'])
    with open('stimulus.hex', 'w') as f:
        summary = sp.run(['./gen'], text=True, stdout=f, stderr=sp.PIPE, check=True).stderr
    with open(MACHINE/'test.csv') as f:
        hashes = {x['hash'] for x in csv.DictReader(f) if x['regime']=='frequent' and x['seed']=='1009'}
    assert hashes == {re.search('hash=([a-f0-9]+)', summary)[1]}, (summary, hashes)
    print(summary, end='')
    print('stimulus sha256', sha('stimulus.hex'))
    return int(re.search('cycles=([0-9]+)', summary)[1])


def simulate(source, cycles, *, bad=False, gates=False):
    extra = []
    if gates:
        datadir = os.environ.get('YOSYS_DATDIR')
        if not datadir:
            datadir = (run(['yosys-config', '--datdir']).strip() if shutil.which('yosys-config')
                       else str(Path(shutil.which('yosys')).resolve().parent.parent/'share/yosys'))
        extra = ['-DMETER', '-DNO_ICE40_DEFAULT_ASSIGNMENTS', f'{datadir}/ice40/cells_sim.v']
    run(['iverilog', '-g2012', '-s', 'tb', '-o', 'sim', *extra, 'tb.v', source])
    p = sp.run(['vvp', 'sim'], capture_output=True, text=True, timeout=1800)
    out = p.stdout + p.stderr
    if bad:
        issue = re.search('cycle=[0-9]+ expected=[a-f0-9]+ got=[a-f0-9]+',out)
        if p.returncode == 0 or not issue:
            raise RuntimeError('mutant did not produce the expected type of failure: '+out)
        print('negative control (same person only):',issue[0])
    else:
        if p.returncode or f'PASS cycles={cycles}' not in out:
            raise RuntimeError(out)
        print(source, out.strip())
    return out


def synth(width=2):
    run(['yosys','-p','read_verilog population.v; synth_ice40 -top population '
         '-json net.json; write_verilog -noattr gates.v'])
    m = json.loads(Path('net.json').read_text())['modules']['population']
    cells = m['cells']
    counts = Counter(c['type'] for c in cells.values())
    print('synthesis',dict(sorted(counts.items())))
    ram = {k:c for k,c in cells.items() if c['type'].startswith('SB_RAM')}
    assert len(ram) == 24
    for c in ram.values():
        assert c['type']=='SB_RAM40_4K'
        assert all(int(c['parameters'][field], 2)==5-width.bit_length() for field in ('READ_MODE','WRITE_MODE'))
        assert c['connections']['RCLK'] == c['connections']['WCLK'] == m['ports']['clk']['bits']
    for port in ['RCLKE','WCLKE']:
        groups=Counter(tuple(c['connections'][port]) for c in ram.values())
        print(port, 'blocks per distinct enable',sorted(groups.values()))
    return ram


def meter(ram,cycles):
    # Evaluate actual pre-edge enables at all memory macros. The last two
    # cycles are idle. The last edit commits on the first idle edge.
    start=cycles-OPS-2
    lines=[f'localparam FIRST = {start}, LIMIT = {start+OPS};',
           'integer reads=0, writes=0;', 'always @(posedge clk) begin']
    for port, count, offset in [('R','reads',0),('W','writes',1)]:
        lines.append(f'  if (n >= FIRST+{offset} && n < LIMIT+{offset}) begin')
        for name in sorted(ram):
            p = f'dut.\\{name} .{port}'
            lines.append(f'    {count}={count}+({p}CLKE & {p}E);')
        lines.append('  end')
    lines+=['  if (n==LIMIT+1) begin',
            '    if (^reads===1\'bx || ^writes===1\'bx) $fatal(1,"unknown RAM enable");',
            '    $display("frequent enabled RAM blocks, reads=%0d writes=%0d",reads,writes);',
            '  end','end']
    Path('meter.vh').write_text('\n'.join(lines)+'\n')


def route():
    for seed in SEEDS:
        run(['nextpnr-ice40', '--hx8k', '--package', 'ct256', '--seed', str(seed),
             '--json', 'net.json','--asc','placed.asc','--report','report.json',
             '--freq', '12', '--pcf-allow-unconstrained'])
        r=json.loads(Path('report.json').read_text())
        timing,=r['fmax'].values()
        assert timing['achieved'] >= timing['constraint'] == 12
        used={k:v['used'] for k,v in sorted(r['utilization'].items()) if v['used']}
        # Packed only to catch configuration errors. Auto-placed pins are
        # unsuitable for a board. Temporary artifacts disappear on exit.
        run(['icepack','placed.asc','placed.bin'])
        print(f"seed={seed} estimated_internal_MHz={timing['achieved']:.3f}",used)
        print('temporary configuration sha256',sha('placed.bin'))


def experiment(variant):
    for cmd in [['g++','--version'],['iverilog','-V'],['yosys','-V'],
                ['z3','-version'],['nextpnr-ice40','--version']]:
        print(run(cmd).strip().splitlines()[0])
    print('variant',variant)
    code = (HERE/'population.v').read_text()
    if variant == 'banked':
        code='`define LOCAL_READS\n'+code
    print('population.v sha256',sha(HERE/'population.v'))
    check(code)
    check(mutate(code),mutant=True)
    cycles=vectors()
    shutil.copy(HERE/'tb.v','tb.v')
    Path('population.v').write_text(code)
    Path('mutant.v').write_text(mutate(code))
    simulate('mutant.v',cycles,bad=True)
    simulate('population.v',cycles)
    ram=synth()
    route()
    meter(ram,cycles)
    simulate('gates.v',cycles,gates=True)


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Run without -O')
    variant=sys.argv[1] if len(sys.argv)>1 else 'flat'
    if variant not in ('flat', 'banked') or len(sys.argv)>2:
        sys.exit('usage: python3 run.py [flat|banked]')
    before=Path.cwd()
    with tempfile.TemporaryDirectory() as work:
        os.chdir(work)
        try:
            experiment(variant)
        finally:
            os.chdir(before)
