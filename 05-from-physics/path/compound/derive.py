"""Generate the readout from supported indices and the independently checked plan."""
from pathlib import Path
from itertools import product
import sys
import json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'noise/compound/logic'))
from levels import SETS,BOOK,tables


def cpp(values):
    return json.dumps(values,separators=(',',':')).replace('[','{').replace(']','}')


rows=[list(map(int,r.split())) for r in (HERE/'schedule.txt').read_text().splitlines() if r[0].isdigit()]
assert len(rows)==15
print('// Fixed logic and placement')
print('constexpr Plan mixed[15]={')
for h,s,d,n,peak,ways,check in rows:
    print('  {%d,%dULL},'%(3*d+2*(h==15),check))
print('};')
singles=[0,21,36,47,56]
print('constexpr Byte single[5]=',cpp(singles),';')
print('constexpr Byte digits[131][3]=',cpp(BOOK[131]),';')
small,_,_=tables(125)
large,labels,_=tables(131)
print('constexpr Byte simple[65]=',cpp(small),';')
print('constexpr Byte classify[65]=',cpp(large),';')
print('constexpr Byte decode[1728]=',cpp([labels.get(v,255) for v in product(range(12),repeat=3)]),';')
print('// Test apparatus only. The decoder sees raw readings.')
print('constexpr Byte sizes[2][60]=',cpp([[len(r) for r in rows] for rows in SETS]),';')
print('constexpr Byte outcomes[2][60][65]=',cpp([[sorted(r) for r in rows] for rows in SETS]),';')
