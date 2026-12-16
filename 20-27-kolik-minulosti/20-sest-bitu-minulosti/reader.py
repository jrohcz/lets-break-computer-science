"""A standalone observer. Needs only rules.e20 and Python's standard library."""
from pathlib import Path
import sys
class Reader:
    def __init__(self,data):
        if len(data)<4 or data[:4]!=b'E20\x01':raise ValueError('header')
        body=int.from_bytes(data[4:],'little')
        self.base=[(body>>(11*i))&2047 for i in range(2044)]
        body>>=11*2044
        self.extra={}
        # 0..2043 represent q-4. 2047 terminates the stream.
        n=0
        while body&2047!=2047:
            if not body:raise ValueError('truncated')
            q=(body&2047)+4
            y=(body>>11)&2047
            mask=(body>>22)&((1<<64)-1)
            if q>2047 or not mask:raise ValueError('row')
            self.extra.setdefault(q,[]).append((mask,y))
            body>>=86
            n+=1
        if body!=2047 or (2044*11+n*86+11+7)//8!=len(data)-4:raise ValueError('end')
    def ask(self,s,q):
        if not (0<=s<64 and 4<=q<=2047):raise ValueError('range')
        for mask,y in self.extra.get(q,()):
            if (mask>>s)&1:return y
        return self.base[q-4]
if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('reader.py 0..63 4..2047')
    m=Reader(Path(__file__).with_name('rules.e20').read_bytes())
    print(m.ask(int(sys.argv[1]),int(sys.argv[2])))
