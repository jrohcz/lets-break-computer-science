"""Synthesize and simulate a candidate width. Temporary local files only."""
from pathlib import Path
import os
import shutil
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import run as base

N=32768
OPS=65536


def source(width):
    assert width in (2,4,8,16)
    return (HERE/'packed.v').read_text().replace('parameter PORT_LOG2 = 4',
                                                f'parameter PORT_LOG2 = {width.bit_length()-1}')


def model(cycles,width):
    """Independent model over *global* bit positions. Check every edge."""
    remaining=0
    values=[0]*N
    prior=set()
    sweep_start=N//width+1
    trace_start=cycles-OPS-2
    trace_reads=trace_writes=trace_raw=sweep_reads=0
    # Bit 4:0 of each byte is the expected number of block enables.
    lines=Path('stimulus.hex').read_text().splitlines()
    assert len(lines)==cycles
    with open('expected.hex','w') as f:
        for t,line in enumerate(lines):
            x=int(line,16)>>18
            reset=x>>20
            valid=(x>>19)&1
            i=(x>>4)&(N-1)
            mask=(x>>1)&7
            value=x&1
            raw=reads=writes=0
            if reset:
                remaining=N//width
                values=[0]*N
                prior=set()
            elif remaining:
                remaining-=1
                writes=3
            else:
                writes=len(prior)
                dirty=set()
                if valid and mask:
                    incoming={p//width for p in (3*i,3*i+1,3*i+2)}
                    raw=len(incoming)
                    reads=len(incoming-prior)
                    old=values[i]
                    new=old|mask if value else old & ~mask
                    dirty={(3*i+j)//width for j in range(3) if (new^old)&(1<<j)}
                    values[i]=new
                prior=dirty
            if sweep_start<=t<sweep_start+N:
                assert writes==0 and raw==reads
                sweep_reads+=reads
            if trace_start<=t<trace_start+OPS:
                trace_reads+=reads
                trace_raw+=raw
            if trace_start<t<=trace_start+OPS:
                trace_writes+=writes
            print(f'{reads:02x}{writes:02x}',file=f)
    assert sweep_reads==N+2*N//width
    print(f'predicted sweep={sweep_reads} trace_without_forwarding={trace_raw} '
          f'trace_reads={trace_reads} trace_writes={trace_writes}')
    return sweep_reads,trace_reads,trace_writes


def meter(ram,cycles,width):
    """Count all enabled memory read/write ports in the simulated mapped logic."""
    parts=[f'localparam FIRST={cycles-OPS-2}, LIMIT={cycles-2}, SWEEP={N//width+1};',
           'integer reads, writes, tr=0, tw=0, sr=0;',
           f'reg [15:0] meters [0:{cycles-1}];',
           'initial $readmemh("expected.hex",meters);',
           'always @(posedge clk) begin',
           '  reads=0; writes=0;']
    for port,count in [('R','reads'),('W','writes')]:
        for name in sorted(ram):
            p = f'dut.\\{name} .{port}'
            parts.append(f'  {count}={count}+({p}CLKE & {p}E);')
    parts += [
        '  if (reads !== {24\'d0,meters[n][15:8]} || writes !== {24\'d0,meters[n][7:0]})',
        '    $fatal(1,"edge=%0d expected=%h block_reads=%0d block_writes=%0d",n,meters[n],reads,writes);',
        '  if (n>=FIRST && n<LIMIT) tr=tr+reads;',
        '  if (n>FIRST && n<=LIMIT) tw=tw+writes;',
        '  if (n>=SWEEP && n<SWEEP+32768) sr=sr+reads;',
        '  if (n==LIMIT+1) $display("measured enables sweep=%0d reads=%0d writes=%0d",sr,tr,tw);',
        'end']
    Path('meter.vh').write_text('\n'.join(parts)+'\n')


def experiment(width):
    for cmd in [['g++','--version'],['iverilog','-V'],['yosys','-V'],['nextpnr-ice40','--version']]:
        print(base.run(cmd).strip().splitlines()[0])
    print(f'port_width={width} clear_edges={N//width}')
    Path('population.v').write_text(source(width))
    print('instantiated source sha256',base.sha('population.v'))
    shutil.copy(HERE.parent/'tb.v','tb.v')
    cycles=base.vectors(width=width)
    sweep,reads,writes=model(cycles,width)
    base.simulate('population.v',cycles)
    ram=base.synth(width)
    base.route()
    meter(ram,cycles,width)
    result=base.simulate('gates.v',cycles,gates=True)
    assert f'measured enables sweep={sweep} reads={reads} writes={writes}' in result


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2 or sys.argv[1] not in ('2','4','8','16'):
        sys.exit('usage: python3 run_width.py 2|4|8|16')
    before=Path.cwd()
    with tempfile.TemporaryDirectory() as work:
        os.chdir(work)
        try:
            experiment(int(sys.argv[1]))
        finally:
            os.chdir(before)
