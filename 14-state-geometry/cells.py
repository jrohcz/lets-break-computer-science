"""Distributed implementation of the junction graph, with explicit ports.
There are 16 tiles with 16 wells each, and a single grant block. Types
differ only in whether the first/last tick contact is missing.
"""
from pathlib import Path
from itertools import combinations
BLOCKS={'TubeFirst':1,'TubeMiddle':14,'TubeLast':1,'TubeGrant':1}

def conflicts(prefix):
    return ' | '.join(f'({prefix}[{i}] & {prefix}[{j}])' for i,j in combinations(range(16),2))
def module(name):
    if name=='TubeGrant':
        return f'''// Input groups from all 16 tiles. Low to high: any, several, occupied.
module top(input [47:0] sense,
           output grant,output busy,output fault);
  wire clash={conflicts("sense")};
  assign grant=(|sense[15:0]) & ~clash & ~(|sense[31:16]);
  assign busy=grant & (|sense[47:32]);
  assign fault=~grant;
endmodule
'''
    skip={'TubeFirst':0,'TubeLast':15,'TubeMiddle':None}[name]
    lines=['// Sixteen local sensors. sense[16] is the grant from the global block.',
        'module top(input [16:0] sense, input edit, input [2:0] slot,',
        '           output hit,output many,output occupied,output [143:0] fire);',
        '  assign hit=|sense[15:0];',
        '  assign occupied=|(sense[15:0] & 16\'haaaa);',
        '  assign many='+conflicts('sense')+';']
    for i in range(16):
        for j in range(9):
            what=f"(edit & (slot==3'd{j}))" if j<8 else '~edit'
            pulse="1'b0" if j==8 and i==skip else f'sense[16] & sense[{i}] & {what}'
            lines.append(f'  assign fire[{i*9+j}]={pulse};')
    lines+=['endmodule','']
    return '\n'.join(lines)
def main():
    for k in BLOCKS:
        Path('rtl/'+k+'.v').write_text(module(k))
if __name__=='__main__':main()
