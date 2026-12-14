"""Exact one-use alphabets and zero-error products of observed support sets."""
from fractions import Fraction
from certificate import N,counts,load,packing,cover


def union(radius=0):
    """Expand each empirical support by up to radius index steps in either direction."""
    p,q=(counts(load(i)) for i in [1,2])
    return [[sum(r[max(0,j-radius):j+radius+1])+sum(s[max(0,j-radius):j+radius+1])
             for j in range(65)] for r,s in zip(p,q)]


def cells(m,k):
    """Smallest d for which k**d >= m."""
    assert m>0 and k>=2
    low=-1
    high=m.bit_length()
    while high-low>1:
        mid=(low+high)//2
        if k**mid>=m:
            high=mid
        else:
            low=mid
    return high


def clique_coloring(rows,witness):
    """Partition targets into groups with pairwise overlapping support."""
    outputs=[{i for i,n in enumerate(row) if n} for row in rows]
    disjoint=[{j for j,t in enumerate(outputs) if s.isdisjoint(t)} for s in outputs]
    colors={v:i for i,v in enumerate(witness)}

    def find():
        unassigned=set(range(len(rows)))-colors.keys()
        if not unassigned:
            return True
        avoid={v:{colors[j] for j in disjoint[v] if j in colors} for v in unassigned}
        v=max(sorted(unassigned),key=lambda i:(len(avoid[i]),len(disjoint[i])))
        for c in range(len(witness)):
            if c in avoid[v]:
                continue
            colors[v]=c
            if find():
                return True
            del colors[v]
        return False

    assert find()
    code=[colors[i] for i in range(len(rows))]
    assert set(code)==set(range(len(witness)))
    assert all(outputs[i]&outputs[j] for i in range(len(rows)) for j in range(i)
               if code[i]==code[j])
    return code


def main():
    worlds=8**N
    for chip in (1,2):
        rows=counts(load(chip))
        w=packing(rows)
        groups=clique_coloring(rows,w)
        print(f'chip {chip} witnesses={w}, upper colors=' + ''.join(map(str,groups)))
        print('  minimum cells',cells(worlds,len(w)))
    for radius in range(10):
        rows=union(radius)
        w=packing(rows)
        u=cover(rows)
        k=len(w)
        assert k==len(u)
        print(f'union +/-{radius} targets={w}, hitting set={u}, min cells={cells(worlds,k)}')
    rows=union()
    chosen=packing(rows)
    for t in chosen:
        seen={i for i,v in enumerate(rows[t]) if v}
        assert seen==set(range(min(seen),max(seen)+1))
        print(f'  {(t,t+4)} -> [{min(seen)}, {max(seen)}] ({sum(rows[t])} observations)')
    assert chosen==[0,21,36,47,56]
    for h,m in enumerate([N+1,5**N,worlds]):
        print(f'future edits={h}, cells={cells(m,5)}')

    # A query-only decoder has more freedom than a systematic layout.
    s=cells(worlds,5)
    q=cells(N+1,5)
    capacity=5**(s-q)
    upper_leaves=(worlds+capacity-1)//capacity+N
    assert upper_leaves<=5**q
    print(f'{s} cells, {q} query positions by enumeration: '
          f'at most {upper_leaves}/{5**q} prefixes needed')
    # Independent raw blocks must each represent every input in the block.
    # Rule out every partition with all blocks of size at most 112.
    best=min((Fraction(cells(8**b,5),b),b) for b in range(1,113))
    assert best[0]*N>s
    full,last=divmod(N,113)
    used=full*cells(8**113,5)+cells(8**last,5)
    assert used==s
    print(f'best cell/person ratio for blocks 1..112 = {best[0]}; '
          f'{full} x 113 + {last} people take {full} x {cells(8**113,5)} '
          f'+ {cells(8**last,5)} = {used} cells')
    print('one net change per assignment => at least', (3*N+3)//4, 'probe positions')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main()
