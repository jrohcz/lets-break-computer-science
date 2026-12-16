"""A separator tree. Internal: column u8, arity u8, repeated (outcome u16, subtree).
Leaf: byte 255 followed by the 18-bit history in 3 little-endian bytes.
Root-to-leaf responses give pairwise distinct futures, irrespective of how
the tree was found. No claim is made that this tree is shortest.
"""
from extend import *
import struct,itertools
TARGET=(1<<17)+1
TREE=RESULT/'separate.z'
def queries():
    return [tuple(x) for name in ['single.json','pairs32.json'] for x in load(RESULT/name)['queries']]
def representatives(limit=TARGET):
    ret={}
    used=set()
    for f in sorted((RESULT/'pairs32').glob('*.z')):
        i=int(f.stem,16)
        raw=zlib.decompress(f.read_bytes())
        ensure(len(raw)==4096*64,'pair shape')
        code=i*4096
        for a,b in zip(chunks(load_block(i,62),124),chunks(raw,64)):
            row=a+b
            if row not in used:
                used.add(row)
                ret[code]=row
                if len(ret)==limit:return ret
            code+=1
    return ret
def split_tree(reps):
    exe=TEMP/'partition'
    sp.run(['clang','-O3','-Wall','-Wextra',str(HERE/'partition.c'),'-o',str(exe)],check=True)
    q=queries()
    ensure(len(q)==94,'questions')
    buf=bytearray(struct.pack('<I94H',len(reps),*(p for p,t in q)))
    for code,row in reps.items():
        buf.extend(struct.pack('<I',code))
        buf.extend(row)
    return sp.check_output([exe],input=buf)
def walk(tree):
    # The result is a sequence of (history, column ids, expected answers).
    # Querying in a different order within each frozen prefix saves work.
    it=iter(tree)
    path={}
    def u16():return next(it)+256*next(it)
    def visit():
        i=next(it)
        if i==255:
            code=u16()+65536*next(it)
            ensure(code<=MASK,'leaf')
            cols=sorted(path)
            yield code,bytes(cols),array('H',(path[j] for j in cols)).tobytes()
        else:
            d=next(it)
            ensure(0<=i<94 and i not in path and 2<=d<=32,'node')
            old=-1
            for _ in range(d):
                y=u16()
                ensure(old<y<2048,'branch')
                old=y
                path[i]=y
                yield from visit()
                del path[i]
    yield from visit()
    ensure(next(it,None) is None,'trailing proof bytes')
def audit(tree,reps):
    paths=0;depths=Counter();codes=set();total=0;extra=0
    q=queries()
    for code,cols,ys in walk(tree):
        ensure(code in reps and code not in codes,'unique leaf')
        codes.add(code)
        rows16=memoryview(reps[code]).cast('H')
        ensure(array('H',(rows16[j] for j in cols)).tobytes()==ys,'witness on native')
        total+=len(cols)
        extra+=len({q[j][0] for j in cols if q[j][0]!=END})
        depths[len(cols)]+=1
        paths+=1
    ensure(paths==len(reps),'missing leaves')
    return dict(leaves=paths,observations=total,leads=extra,tree_bytes=len(tree),
                min_bits=(paths-1).bit_length(),depth_hist={str(i):depths[i] for i in sorted(depths)})
def prepare(limit=TARGET):
    check()
    reps=representatives(limit)
    print('different rows',len(reps),'needed',limit,flush=True)
    ensure(len(reps)==limit,'not enough observations yet')
    tree=split_tree(reps)
    report=audit(tree,reps)
    print(report,flush=True)
    if limit==TARGET:
        with TREE.open('xb') as f:f.write(zlib.compress(tree,9))
        save(RESULT/'separate.json',report)
if __name__=='__main__':prepare(int(sys.argv[1]) if len(sys.argv)>1 else TARGET)
