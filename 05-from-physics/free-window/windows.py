"""One bit per slot plus one bit, packed, for a changing earliest free pair.
Only the bytearray survives between commands as input-dependent state.
"""
from bisect import bisect_right
from collections import defaultdict

# Summary tuple: first bit, earliest pair (-1 for none), last bit
# (last is irrelevant following a hit). Suppress both endpoints at root.
NONE = -1


def merge(a, b, half, root):
    f, i, l = a
    g, j, r = b
    if i != NONE:
        h = i
    elif l and g:
        h = half - 1
    elif j != NONE:
        h = half + j
    else:
        h = NONE
    return (0, h, 0) if root else (f, h, 0 if h != NONE else r)


class Level:
    def __init__(self, prev=None, *, root=False, keep=0, q=0):
        self.prev, self.root = prev, root
        self.bounds = {}
        self.blocks = defaultdict(list)
        self.volume = defaultdict(int)
        if prev is None:
            self.size = 1
            self.budget = self.width = self.path = 0
            self.volume.update({(0, NONE, 0): 1, (1, NONE, 1): 1})
        else:
            self.size = prev.size * 2
            self.budget = self.size+1-q if root else max(0, self.size-keep)
            self.width = self.budget - 2*prev.budget
            assert self.width >= 0
            self.path = self.width + prev.path
            self.rectangles()
            assert sum(self.volume.values()) == prev.count**2
        self.mask = (1 << self.width) - 1
        self.keys = sorted(self.volume)
        self.start = []
        self.count = 0
        for key in self.keys:
            self.start.append(self.count)
            lo = self.count
            self.count += (self.volume[key] + self.mask) >> self.width
            self.bounds[key] = (lo, self.count)
        del self.volume
        self.blocks = dict(self.blocks)

    def rectangles(self):
        p = self.prev
        # The following rectangles partition all ordered pairs of child
        # labels. Grouping by first bit makes "any first=1" a single span.
        def add(a, b, l, r):
            key = merge(a, b, p.size, self.root)
            x, y = l
            u, v = r
            assert x < y and u < v
            self.blocks[key].append((x, y, u, v, self.volume[key]))
            self.volume[key] += (y-x)*(v-u)

        no = [k for k in p.keys if k[1] == NONE]
        yes = [k for k in p.keys if k[1] != NONE]
        first1 = (1, NONE, 1) if p.size == 1 else (1, NONE, 0)
        first1_start = p.bounds[first1][0]
        assert first1_start > 0
        for a in yes:  # left hit suppresses all other possibilities
            add(a, p.keys[0], p.bounds[a], (0, p.count))
        for a in no:
            if a[2]:   # cross-boundary hit suppresses the right interior
                add(a, first1, p.bounds[a], (first1_start, p.count))
            for b in p.keys:
                if not (a[2] and b[0]):
                    add(a, b, p.bounds[a], p.bounds[b])

    def key(self, label):
        assert 0 <= label < self.count
        return self.keys[bisect_right(self.start, label)-1]

    def join(self, x, y):
        p = self.prev
        key = merge(p.key(x), p.key(y), p.size, self.root)
        for a, b, c, d, offset in self.blocks[key]:
            if a <= x < b and c <= y < d:
                rank = offset + (x-a)*(d-c) + (y-c)
                lo, hi = self.bounds[key]
                label = lo + (rank >> self.width)
                assert label < hi
                return label, rank & self.mask
        raise AssertionError('missing rectangle')

    def split(self, label, low):
        key = self.key(label)
        rank = ((label - self.bounds[key][0]) << self.width) | low
        for a, b, c, d, offset in reversed(self.blocks[key]):
            if rank >= offset:
                assert rank-offset < (b-a)*(d-c)
                i, j = divmod(rank-offset, d-c)
                return a+i, c+j
        raise AssertionError('invalid label')


def design(n, keep):
    assert n >= 2 and n & (n-1) == 0
    q = n.bit_length()
    assert isinstance(keep, dict) or keep >= q-1
    x = Level()
    while x.size < n:
        k = keep.get(2*x.size, q-1) if isinstance(keep, dict) else keep
        x = Level(x, root=x.size*2 == n, keep=k, q=q)
    assert len(x.keys) == n
    return x


def field(buf, pos, width):
    if not width:
        return 0
    return (int.from_bytes(buf[pos//8:(pos+width+7)//8], 'little') >> (pos%8)) & ((1<<width)-1)


def flip(buf, pos, diff):
    # XOR exactly the indicated bits. Other fields may share boundary bytes.
    i, bits = pos//8, diff << (pos%8)
    while bits:
        buf[i] ^= bits & 255
        bits >>= 8
        i += 1
    return diff.bit_count()


class Calendar:
    def __init__(self, n, keep):
        self.root = design(n, keep)
        self.q = n.bit_length()
        self.n = n
        assert self.root.budget + self.q == n+1
        assert self.root.count <= 1 << self.q, 'root header too short'
        self.limit = self.root.path + self.q

    def encode(self, slots):
        assert len(slots) == self.n
        buf = bytearray((self.n+8)//8)
        def pack(p, pos, i):
            if p.size == 1:
                return slots[i]
            s = p.prev
            x = pack(s, pos+p.width, i)
            y = pack(s, pos+p.width+s.budget, i+s.size)
            lbl, z = p.join(x, y)
            flip(buf, pos, z)
            return lbl
        flip(buf, 0, pack(self.root, self.q, 0))
        return buf

    def decode(self, buf):
        out = bytearray(self.n)
        def unpack(p, pos, i, label):
            if p.size == 1:
                out[i] = label
                return
            x, y = p.split(label, field(buf, pos, p.width))
            s = p.prev
            unpack(s, pos+p.width, i, x)
            unpack(s, pos+p.width+s.budget, i+s.size, y)
        unpack(self.root, self.q, 0, field(buf, 0, self.q))
        return out

    def query(self, buf):
        return self.root.key(field(buf, 0, self.q))[1]

    def edit(self, buf, i, value):
        assert 0 <= i < self.n and value in (0, 1)
        p = self.root
        pos = self.q
        stack = []
        label = old = field(buf, 0, self.q)
        reads = self.q
        while p.size > 1:
            bits = field(buf, pos, p.width)
            reads += p.width
            x, y = p.split(label, bits)
            right = i >= p.prev.size
            stack.append((p, pos, bits, right, x if right else y))
            label = y if right else x
            pos += p.width
            p = p.prev
            if right:
                i -= p.size
                pos += p.budget
        assert i == 0 and reads == self.limit
        changes = 0
        label = value
        for p, pos, bits, right, other in reversed(stack):
            label, low = p.join(other, label) if right else p.join(label, other)
            changes += flip(buf, pos, bits ^ low)
        changes += flip(buf, 0, old ^ label)
        assert changes <= reads
        return changes
