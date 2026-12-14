"""Plan the calendar independently of geometric label enumeration.
For speed, compute just cardinalities. Off the root hold the same
two first-bit classes, separately for no-hit and first-hit outcomes.
"""
from functools import lru_cache


@lru_cache(maxsize=60)
def counts(keep, root=False):
    if not keep:
        return [[1, 0], [0, 1]], [[], []], 0
    no, hit, t = counts(keep[:-1])
    half = 1 << (len(keep)-1)
    budget = 2*half - keep[-1]
    d = budget - 2*t
    assert d >= 0
    pop = [sum(no[j])+sum(hit[j]) for j in (0,1)]
    # For no hit prohibit the middle pair. A left hit masks all right hits.
    # Otherwise emit either the boundary or a hit in the right half.
    a = [[sum(no[f][j]*no[g][l] for g in (0,1) for j in (0,1) if not g*j)
          for l in (0,1)] for f in (0,1)]
    h = [[x*sum(pop) for x in hit[f]] + [no[f][1]*pop[1]] + [
        sum(no[f])*x + no[f][0]*y for x, y in zip(*hit)] for f in (0,1)]
    assert sum(map(sum,a+h)) == sum(pop)**2
    def rounded(x):
        return (x + (1<<d)-1) >> d
    if root:
        return rounded(sum(map(sum,a))) + sum(rounded(i+j) for i,j in zip(*h))
    return ([[rounded(x) for x in r] for r in a],
            [[rounded(x) for x in r] for r in h], budget)


def plan():
    first = (2,4,8,16)
    uniform = first + (29,)*10 + (15,)
    def record(label, widths):
        print(f'{label:23s} labels={counts(widths, True):5d}/65536 edit={3+sum(widths[:-1])}')
    record('uniform 29', uniform)
    record('uniform 30', first + (30,)*10 + (15,))
    for j in range(4,14):
        extra = list(uniform)
        extra[j] += 1
        record(f'29 except at {2**(j+1)}', tuple(extra))
    record('29 except 32 at 16384', first + (29,)*9 + (32,15))


if __name__ == '__main__':
    plan()
