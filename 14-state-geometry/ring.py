"""Two antipodal wells on a circle. Either step advances to the other well.
The controller therefore needs only one physical drive polarity per element.
"""
from pathlib import Path
from collections import Counter
import sys
from check_logic import table,check_design,load
from geometry import export
def create():
    core=Path('rtl/B11.v').read_text().replace('module top(', 'module orientation(')
    comment='// Ring11. Wire levels have the same meaning as in the two-site reference.'
    src=comment+'\n'+core[core.index('module orientation'):]
    src+="""
module top(input [10:0] sense, input edit, input [2:0] slot,
           output busy, output fault, output [10:0] plus, minus);
wire [10:0] h,l;
orientation base(sense,edit,slot,busy,fault,h,l);
assign plus=h | l;
assign minus=11'd0;
endmodule
"""
    Path('rtl/Ring11.v').write_text(src)
def check():
    m=table('Ring11')
    # Yosys retains a name-only scope marker for the inlined submodule.
    for key,c in list(m['cells'].items()):
        if c['type']=='$scopeinfo' and not c['connections']:
            del m['cells'][key]
    assert set(m['ports']['minus']['bits'])=={'0'}
    r=check_design('B11',m,media=['C2']*11)
    assert r['raw_patterns']==r['checks_valid']==32768
    r['actuators']=11
    cnt=Counter(c['type'] for c in m['cells'].values())
    row=dict(design='Ring11',lut4=cnt['SB_LUT4'],carry=cnt['SB_CARRY'],**r)
    sizes=[]
    for seed in [19,41,73]:
        report=load(f'reports/Ring11-{seed}.json')
        row['async_ns_'+str(seed)]=round(max(sum(s['delay'] for s in path['path']) for path in report['critical_paths']),3)
        sizes.append(report['utilization']['ICESTORM_LC']['used'])
    row['packed']=max(sizes)
    print(row)
    export([row],'results/ring_logic.csv')
if __name__=='__main__':
    if sys.argv[1:]==['--generate']:create()
    else:check()
