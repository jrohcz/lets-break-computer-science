"""Design a decoder on one chip only. All selection losses are exact integers."""
from bisect import bisect_right
from itertools import accumulate, permutations, combinations
from math import lcm
import json
from samples import load,counts


def normalized(raw):
    unit=lcm(*(sum(row) for row in raw))
    return unit,[[v*(unit//sum(row)) for v in row] for row in raw]


def optimize(rows,k):
    """Two dynamic programs. See the derivation in the README."""
    size=len(rows[0])
    unit=sum(rows[0])
    assert all(sum(x)==unit and len(x)==size for x in rows)
    # Loss at target j for the half-open read interval [a,b).
    pref=[list(accumulate(row,initial=0)) for row in rows]
    def pass_dp(limit):
        # dp[a] is best among earlier labels, for a prefix ending at a.
        dp=[None]*(size+1)
        dp[0]=0 if limit is None else (0,(),())
        # states[j] stores the best ending with exactly target j.
        states=[dp]+[[None]*(size+1) for _ in rows]
        for r in range(1,k+1):
            nxt=[[None]*(size+1) for _ in states]
            prev=[None]*(size+1)
            for j,h in enumerate(pref):
                for a,p in enumerate(states[j]):
                    if p is not None and (prev[a] is None or p<prev[a]):
                        prev[a]=p
                if j<r-1 or len(rows)-j<k-r+1:
                    continue
                dest=nxt[j+1]
                for a,p in enumerate(prev):
                    if p is None:
                        continue
                    for b in range(a+1,size+1-(k-r)):
                        loss=unit-h[b]+h[a]
                        if limit is None:
                            s=max(p,loss)
                        else:
                            if loss>limit:
                                continue
                            s=(p[0]+loss,p[1]+(j,),p[2]+(b,))
                        if dest[b] is None or s<dest[b]:
                            dest[b]=s
            states=nxt
        return min(row[size] for row in states if row[size] is not None)
    worst=pass_dp(None)
    total,t,cuts=pass_dp(worst)
    return dict(starts=list(t),cuts=list(cuts[:-1]),worst=worst,total=total)


def even(k):
    t=[(2*i*59+(k-1))//(2*(k-1)) for i in range(k)]
    return dict(starts=t,cuts=[(a+b+5)//2 for a,b in zip(t,t[1:])])


def oracle(rows,k):
    """Slow enumeration to cross-check the monotone program on small instances."""
    candidates=[]
    size=len(rows[0])
    for t in combinations(range(len(rows)),k):
        for cuts in combinations(range(1,size),k-1):
            losses=[sum(rows[x])-sum(rows[x][a:b])
                    for x,a,b in zip(t,(0,)+cuts,cuts+(size,))]
            candidates.append((max(losses),sum(losses),t,cuts))
    worst,total,starts,cuts=min(candidates)
    return dict(starts=list(starts),cuts=list(cuts),worst=worst,total=total)


def label_decoders(rows,ordinal):
    """Precompute the cost of each subset classification on the eight windows."""
    assert len(rows)==8
    hard=tuple(bisect_right(ordinal['cuts'],y) for y in range(len(rows[0])))
    ml=tuple(max(range(8),key=lambda j:row[j]) if any(row) else hard[y]
             for y,row in enumerate(zip(*rows)))
    cost={m:[] for m in ['interval','symbol','direct']}
    rules={m:[] for m in cost}
    for subset in range(256):
        total={m:0 for m in cost}
        answers={m:[] for m in cost}
        for y,obs in enumerate(zip(*rows)):
            yes=sum(v for i,v in enumerate(obs) if subset>>i&1)
            no=sum(obs)-yes
            literal=subset>>ml[y]&1
            q={'interval':subset>>hard[y]&1,'symbol':literal,
               'direct':literal if yes==no else int(yes>no)}
            for m,result in q.items():
                total[m]+=no if result else yes
                answers[m].append(str(result))
        for m in cost:
            cost[m].append(total[m])
            rules[m].append(''.join(answers[m]))
        assert total['direct']<=min(total['interval'],total['symbol'])
    return cost,rules


def subsets(labels):
    return [sum(1<<j for j,label in enumerate(labels) if label&mask==mask)
            for mask in range(1,8)]


def plans(rows,ordinal):
    sample=[rows[j] for j in ordinal['starts']]
    cost,rules=label_decoders(sample,ordinal)
    best={mode:None for mode in cost}
    for label in permutations(range(8)):
        predicates=subsets(label)
        for mode,values in cost.items():
            score=sum(values[p] for p in predicates)
            if best[mode] is None or score<best[mode][0]:
                best[mode]=score,label
    result={}
    labels={'natural':tuple(range(8)), 'gray':tuple(i^(i>>1) for i in range(8))}
    for mode in best:
        labels['fit-'+mode]=best[mode][1]
    # Score each of the five labelings under all three decoders, so that
    # comparing methods at the very same stored code is also possible.
    for key,label in labels.items():
        predicates=subsets(label)
        result[key]=dict(label=label)
        for mode in cost:
            result[key][mode]=dict(training_loss=sum(cost[mode][p] for p in predicates),
                                   decisions=[rules[mode][p] for p in predicates])
    return result


def design():
    unit,rows=normalized(counts(load(1)))
    codes={str(k):dict(even=even(k),optimized=optimize(rows,k)) for k in (2,5,8)}
    return dict(unit=unit,codes=codes,plans=plans(rows,codes['8']['optimized']))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    print(json.dumps(design(),indent=2,sort_keys=True))
