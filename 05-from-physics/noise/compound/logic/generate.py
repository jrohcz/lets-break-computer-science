"""Generate combinational membership tests between two register banks."""
from levels import CUTS,BOOK,SETS
from pathlib import Path
import sys


def rectangle(chip,x,cuts):
    """Bit mask of raw input indices in a bin touched by this chip and target."""
    out=0
    for lo,hi in zip((0,)+cuts,cuts+(65,)):
        if any(lo<=v<hi for v in SETS[chip][x]):
            out|=(1<<hi)-(1<<lo)
    return out


def pack(triple):
    return sum(t<<(6*i) for i,t in enumerate(triple))


def verilog(n):
    book=BOOK[n]
    text=['// Generated from measured output supports. See generate.py.',
          'module codec(input wire clk, input wire [20:0] sense, input wire [7:0] request,',
          '             output reg [7:0] decoded, output reg [17:0] targets);',
          'reg [20:0] sample;', 'reg [7:0] data;', 'reg [17:0] program_next;',
          'wire [7:0] value;',f'wire [{n-1}:0] hit;',
          'always @(posedge clk) begin',
          '  sample <= sense;', '  data <= request;',
          '  decoded <= value;', '  targets <= program_next;', 'end',
          'always @* begin', '  case (data)']
    for i,word in enumerate(book):
        text.append(f"    8'd{i}: program_next = 18'h{pack(word):05x};")
    text+=["    default: program_next = 18'h3ffff;",'  endcase','end']
    for k in range(3):
        for x in sorted({w[k] for w in book}):
            for d in (0,1):
                mask=rectangle(d,x,CUTS[n])
                label=f'd{d}_t{x}_k{k}'
                text.append(f"localparam [127:0] m_{label} = 128'h{mask:032x};")
                text.append(f'wire {label} = m_{label}[sample[{7*k} +: 7]];')
    for i,w in enumerate(book):
        # The same chip must support all three reads.
        terms=[' & '.join(f'd{d}_t{x}_k{k}' for k,x in enumerate(w)) for d in (0,1)]
        text.append(f'assign hit[{i}] = ({terms[0]}) | ({terms[1]});')
    for j in range(8):
        complement=sum(1<<i for i in range(n) if (i>>j)&1==0)
        text.append(f"assign value[{j}] = ~|(hit & {n}'h{complement:x});")
    return '\n'.join(text+['endmodule',''])


if __name__=='__main__':
    if len(sys.argv)!=2 or int(sys.argv[1]) not in CUTS:
        sys.exit('Specify 125, 128 or 131')
    print(verilog(int(sys.argv[1])),end='')
