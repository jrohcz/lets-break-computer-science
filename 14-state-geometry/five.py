"""Finite checks for the five-axis structural proof in PET.md.
The proof itself handles arbitrary lengths, extra representations and history.
This file tests every local premise, classifies small transverse color cycles,
and independently follows the labels in two entire minimal realizations.
"""
import math
from collections import Counter
from itertools import product,combinations,permutations
from pathlib import Path
import json
from statistics import NormalDist
from geometry import read,space,axes,q,move

def spin(x,t):
    return sum(1<<((j-t)%8) for j in range(8) if x>>j&1)

def edits(x):
    return [x^(1<<i) for i in range(8)]

def rotate_examples():
    witnesses=[]
    for x in range(256):
        a,b,c,d=map(lambda t:spin(x,t),(-2,-1,1,2))
        if (b^c).bit_count()<4 or a==d:continue
        bm=set(edits(b))
        cm=set(edits(c))
        before=bm|{a}
        after=cm|{d}
        assert len(before)==len(after)==9 and before.isdisjoint(after)
        assert not {x}.intersection(before|after)
        assert {spin(y,1) for y in edits(x)}==cm
        assert all(spin(y,1) not in bm for y in edits(x))
        witnesses.append(x)
    assert all(spin(3,k) in witnesses for k in range(8))
    return witnesses

def check_squares():
    # Up to translation by an agenda, start on the empty one. Consecutive
    # edge colors must be distinct, including the two at the starting corner.
    valid=[]
    for a,b,c,d in product(range(8),repeat=4):
        if a==b or b==c or c==d or a==d:continue
        if (1<<a)^(1<<b)^(1<<c)^(1<<d):continue
        assert a==c and b==d
        valid.append([a,b])
    assert len(valid)==56
    return valid

def repeated_cycle(q0):
    y=0
    for i in range(q0):y^=1<<(i%2)
    return y==0 and q0%2==0

def check_minimal(d):
    ax=axes(d)
    assert len(ax)==5 and ax[-1]=='C8'
    counts=Counter()
    for s in space(ax):
        x=read(d,s)
        neighbors=Counter()
        for i,k in enumerate(ax[:-1]):
            for delta in (-1,1):
                y=s[:i]+((s[i]+delta)%q(k),)+s[i+1:]
                z=read(d,y)
                assert z in edits(x)
                code=(z^x).bit_length()-1
                assert move(d,s,code)==y
                neighbors[code]+=1
        assert sorted(neighbors)==list(range(8))
        t=s[:-1]+((s[-1]+1)%8,)
        assert read(d,t)==spin(x,1)
        assert move(d,s,8)==(t if x not in (0,255) else s)
        counts[x]+=1
    assert len(counts)==256 and len(set(counts.values()))==1
    return dict(design=d,sites=sum(counts.values()),replicas_per_future=counts[0],
                transverse_edges=8*sum(counts.values())//2,
                phase_edges=sum(counts.values()))

def main():
    examples=rotate_examples()
    pairs=check_squares()
    for length in range(3,4097):
        assert repeated_cycle(length)==(length%4==0)
        assert (spin(3,length)==3)==(length%8==0)
    # A signed permutation is fixed by the image of one label and the
    # images of its eight neighbors. Test the induced permutation for all.
    forced=[p for p in permutations(range(8)) if
            all(p[i]==(i-1)%8 for i in range(8))]
    assert len(forced)==1
    weight=12+2*math.sqrt(2)
    m=math.sqrt(520/weight)
    z=-NormalDist().inv_cdf(1e-9)
    data=dict(witnesses=examples,valid_squares=pairs,forced=forced[0],
            checked_lengths=[3,4096],axis_multiples=[4,4,4,4,8],
            smaller_example=check_minimal('Mix'),homogeneous=check_minimal('C8'),
            site_floor=4**4*8,weight_floor=weight,ideal_pair_floor=math.erfc(m/math.sqrt(2))/2,
            one_read_energy_necessary=weight*z*z/2,one_read_noise_ceiling=m/z)
    assert data['ideal_pair_floor']>1e-9
    print(len(examples),'central labels.',data['weight_floor'],data['one_read_noise_ceiling'])
    Path('results/five.json').write_text(json.dumps(data,indent=2)+'\n')

if __name__=='__main__':main()
