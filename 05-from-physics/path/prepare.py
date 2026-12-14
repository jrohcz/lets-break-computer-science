"""Prepare the fixed trace and the same large input as one-bit/disruption.py."""
import csv
from pathlib import Path
from random import Random
import sys
import hashlib

HERE=Path(__file__).resolve().parent
work=Path(sys.argv[1])
(work/'trace.hpp').write_text((HERE.parent/'machine'/'experiment.cpp').read_text().split('int main(')[0])
n=32768
rng=Random(n+23)
values=bytearray(rng.randrange(8) for i in range(n))
values[n//2]=6
(work/'disruption.raw').write_bytes(values)
print('central input sha256',hashlib.sha256(values).hexdigest())
with (HERE/'levels.csv').open() as f:
    rows=list(csv.DictReader(f))
assert len(rows)==30
head='struct Plan { unsigned digits; unsigned long long hash; };\n'
head+='constexpr Plan plans[2][15]={\n'
for b in (2,5):
    head+='{\n'
    for row in rows:
        if int(row['radix'])==b:
            head+='  {'+row['private']+','+row['fingerprint']+'ULL},\n'
    head+='},\n'
(work/'levels.hpp').write_text(head+'};\n')
