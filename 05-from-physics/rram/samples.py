"""Extract only the columns needed here from the authors' immutable snapshot."""
import csv
import hashlib
import io
from pathlib import Path
import sys
import urllib.request

REVISION='966a64cbe8f2d67c67e1cf6112df1777ececc832'
GIT_BLOB={1:'a0f29c5356cc31f78415235b4d4b70277dcea68c',
          2:'3ebeeb77913415cc45c7b8f8813af9e5e04037f5'}
BASE=Path(__file__).resolve().parent


def extract(chip,path=None):
    if path:
        raw=Path(path).read_bytes()
    else:
        suffix='' if chip==1 else '2'
        url=f'https://raw.githubusercontent.com/Anjiang-Wei/PBA/{REVISION}/data/retention1s{suffix}.csv'
        with urllib.request.urlopen(url,timeout=60) as f:
            raw=f.read()
    sha=hashlib.sha1(f'blob {len(raw)}\x00'.encode()+raw).hexdigest()
    if sha!=GIT_BLOB[chip]:
        raise ValueError(f'wrong input blob {sha}')
    groups={}
    seconds=[]
    for row in csv.DictReader(io.StringIO(raw.decode('ascii'))):
        address,idx,read,lo,hi,pt=(int(row[key]) for key in
            ['addr','i','after_relax','tmin','tmax','timept'])
        seconds.append(float(row['time']))
        assert 0<=read<=64 and 0<=lo<=59 and hi-lo==4 and pt==1
        g=groups.setdefault((lo,address),{})
        assert idx not in g
        g[idx]=read
    print(f'chip={chip} sha256={hashlib.sha256(raw).hexdigest()}')
    print(f'records={len(seconds)} groups={len(groups)} time_range={min(seconds):.6f}..{max(seconds):.6f} s')
    print('addresses',len({a for _,a in groups}),'readouts per group',sorted({len(g) for g in groups.values()}))
    lines=['tmin,address,after_relax_in_repeat_order']
    for (lo,address),values in sorted(groups.items()):
        # One byte per read, printed in hex to keep the repository diffable.
        data=bytes(values[i] for i in sorted(values))
        lines.append(f'{lo},{address},{data.hex()}')
    return '\n'.join(lines)+'\n'


def load(chip):
    groups={lo:{} for lo in range(60)}
    with (BASE/f'chip{chip}.csv').open() as f:
        for lo,a,s in list(csv.reader(f))[1:]:
            group=groups[int(lo)]
            assert int(a) not in group
            group[int(a)]=bytes.fromhex(s)
    assert all(groups.values())
    return groups


def counts(groups):
    def histogram(addresses):
        bins=[0]*65
        for seq in addresses.values():
            for y in seq:
                bins[y]+=1
        return bins
    return [histogram(groups[i]) for i in range(len(groups))]


if __name__=='__main__':
    if not __debug__ or len(sys.argv) not in (2,3) or sys.argv[1] not in ('1','2'):
        sys.exit('usage: python3 samples.py 1|2 [original.csv]')
    chip=int(sys.argv[1])
    out=extract(chip,*sys.argv[2:])
    dest=BASE/f'chip{chip}.csv'
    if dest.exists():
        assert dest.read_text()==out, 'unexpected change in samples'
        print('matches checked-in observations')
    else:
        dest.write_text(out)
