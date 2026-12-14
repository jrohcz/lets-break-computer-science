"""Find a linear encoding from required transitions, then check it.

No Gray function is used to generate the code. Images of observed steps
are determined by encounter order. Fail explicitly if a linear embedding
cannot make every required step change only one bit.
"""
from itertools import product


def synthesize(width, pairs):
    # Solve T(v_i) = 2**i for distinct nonzero transition differences v_i.
    # A GF(2) basis stores pairs (input pivot vector, its requested image).
    pivots = {}

    def reduce(x):
        y = 0
        while x and x.bit_length() in pivots:
            v, image = pivots[x.bit_length()]
            x, y = x ^ v, y ^ image
        return x, y

    def add(x, required):
        if not 0 < x < 1<<width:
            raise ValueError("outside width")
        r, y = reduce(x)
        if not r:
            if required:
                raise ValueError("dependent transition differences")
            return
        pivots[r.bit_length()] = (r,y^(1<<len(pivots)))

    for v in dict.fromkeys(a^b for a,b in pairs if a!=b):
        add(v,True)
    for j in range(width):
        add(1<<j,False)
    assert len(pivots)==width

    def apply(x):
        r, y = reduce(x)
        assert not r
        return y
    return apply


def test_small(n):
    code = synthesize(n.bit_length(), ((i,i+1) for i in range(n)))
    width = n.bit_length()
    inv = {code(i):i for i in range(n+1)}
    assert len(inv)==n+1
    steps = 0
    worst = 0
    for s in product(range(8),repeat=n):
        low = sum(v<<(3*i) for i,v in enumerate(s))
        word = (low<<width) | code(s.count(7))
        for index in range(3*n):
            other = low^(1<<index)
            new_count = sum(((other>>(3*i))&7)==7 for i in range(n))
            other_word = (other<<width) | code(new_count)
            distance = (word^other_word).bit_count()
            assert inv[other_word&((1<<width)-1)]==new_count
            assert distance == 1 + (new_count != s.count(7))
            worst=max(worst,distance)
            steps+=1
    print(f"n={n}, checked {steps} single-bit changes, max net flips={worst}")


if __name__=="__main__":
    if not __debug__: raise RuntimeError("run without -O")
    for n in range(1,6): test_small(n)
    n=32768
    q=n.bit_length()
    code=synthesize(q,((i,i+1) for i in range(n)))
    assert len({code(i) for i in range(1<<q)})==1<<q
    assert all((code(i)^code(i+1)).bit_count()==1 for i in range(n))
    print("images of input basis bits:",[code(1<<i) for i in range(q)])
    # Identification after synthesis, across the entire domain.
    assert all(code(i)==(i^(i>>1)) for i in range(1<<q))
    print("identified reflected Gray code on 65536 patterns; all 32768 adjacent count changes checked")
    try:
        synthesize(2,[(0,1),(1,2),(2,0)])
    except ValueError:
        print("negative control: triangle of transitions rejected")
    else:
        raise AssertionError("impossible graph accepted")
