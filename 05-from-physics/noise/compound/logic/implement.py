"""Generate, validate and dry-route. No external download or board programming."""
from collections import Counter
import json
from pathlib import Path
import tempfile
import sys
import os
import shutil
from random import Random
from levels import CUTS,tables,SETS,BOOK
from generate import verilog,pack
from net import compare
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]/'fpga'))
from run import run,route,sha


def stimulus(n):
    rng=Random(n+2026)
    levels,labels,_=tables(n)
    lines=[]
    for i in range(4096):
        if i<2048:
            letter=i%n
            dev=i//n%2
            y=[rng.choice(sorted(SETS[dev][a])) for a in BOOK[n][letter]]
        else:
            y=[rng.randrange(65 if i<3072 else 128) for _ in range(3)]
            letter=labels.get(tuple(levels[x] for x in y),255) if max(y)<65 else 255
        command=i%256
        setting=pack(BOOK[n][command]) if command<n else 0x3ffff
        sense=y[0]+(y[1]<<7)+(y[2]<<14)
        lines.append('%014x'%((sense<<34)+(command<<26)+(letter<<18)+setting))
    Path('stimulus.hex').write_text('\n'.join(lines)+'\n')


def check(source,extra=()):
    run(['iverilog','-g2012','-s','test','-o','test',*extra,str(HERE/'test.v'),source])
    log=run(['vvp','test'])
    assert 'PASS 4096' in log,log
    print(source,log.splitlines()[0])


def test(n):
    print('codebook',n,'shared categories',len(CUTS[n])+1)
    Path('codec.v').write_text(verilog(n))
    print('codec.v sha256',sha('codec.v'))
    stimulus(n)
    print('stimulus sha256',sha('stimulus.hex'))
    check('codec.v')
    run(['yosys','-p','read_verilog codec.v; synth_ice40 -nobram -top codec '
         '-json net.json; write_verilog -noattr gates.v'])
    m=json.loads(Path('net.json').read_text())['modules']['codec']
    print('synthesis',dict(sorted(Counter(c['type'] for c in m['cells'].values()).items())))
    compare(m,n)
    datadir=os.environ.get('YOSYS_DATDIR')
    if not datadir:
        datadir=(run(['yosys-config','--datdir']).strip() if shutil.which('yosys-config')
                 else str(Path(shutil.which('yosys')).resolve().parent.parent/'share/yosys'))
    check('gates.v',('-DNO_ICE40_DEFAULT_ASSIGNMENTS',f'{datadir}/ice40/cells_sim.v'))
    route()


if __name__=='__main__':
    if not __debug__:
        sys.exit('Run without -O')
    original=Path.cwd()
    for cmd in [['iverilog','-V'],['yosys','-V'],['nextpnr-ice40','--version']]:
        print(run(cmd).splitlines()[0])
    for n in (list(map(int,sys.argv[1:])) or CUTS):
        with tempfile.TemporaryDirectory() as work:
            try:
                os.chdir(work)
                test(n)
            finally:
                os.chdir(original)
