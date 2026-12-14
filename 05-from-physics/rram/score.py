"""Evaluate the frozen decisions. Read chips only by explicit selection."""
from bisect import bisect_right
from fractions import Fraction
import csv
import json
from pathlib import Path
import sys
from samples import BASE,load,counts
from design import normalized,subsets,label_decoders


def evaluate(groups,starts,tests):
    # tests[i] is a sequence of masks. Each string marks error (1) or
    # correct answer (0) at a given raw reading y for target i.
    raw_errors=members=affected=0
    by_window=[]
    by_question=[Fraction() for _ in tests[0]]
    for j,t in enumerate(starts):
        addresses=groups[t]
        members+=len(addresses)
        size=sum(len(v) for v in addresses.values())
        errs=[0]*len(tests[j])
        for seq in addresses.values():
            per_address=[sum(int(q[y]) for y in seq) for q in tests[j]]
            affected+=int(any(per_address))
            for u,e in enumerate(per_address):
                errs[u]+=e
        raw_errors+=sum(errs)
        for u,e in enumerate(errs):
            by_question[u]+=Fraction(e,size*len(starts))
        by_window.append(Fraction(sum(errs),size*len(errs)))
    mean=sum(by_window)/len(by_window)
    assert mean==sum(by_question)/len(by_question)
    return dict(mean=mean,worst=max(by_window),errors=raw_errors,affected=affected,
                addresses=members,predicates=by_question)


def failures(label,answers):
    return [[''.join(str(int(x)^int(symbol&mask==mask)) for x in decision)
             for mask,decision in enumerate(answers,1)] for symbol in label]


def crowded(groups,train):
    _,input_rows=normalized(counts(train))
    label=[i^(i>>1) for i in range(8)]
    for begin in range(53):
        starts=list(range(begin,begin+8))
        # Centers are begin+2 through begin+9.
        ordinal={'cuts':[begin+3+i for i in range(7)]}
        _,rules=label_decoders([input_rows[j] for j in starts],ordinal)
        for method in ('symbol','direct'):
            answers=[rules[method][p] for p in subsets(label)]
            result=evaluate(groups,starts,failures(label,answers))
            yield str(begin),method,result


def score(chip,out):
    groups=load(chip)
    d=json.loads((BASE/'frozen.json').read_text())
    regular=[]
    for k,methods in d['codes'].items():
        for method,code in methods.items():
            tests=[[''.join(str(int(bisect_right(code['cuts'],y)!=i)) for y in range(65))]
                   for i in range(int(k))]
            result=evaluate(groups,code['starts'],tests)
            if chip==1 and method=='optimized':
                assert result['mean']*int(k)*d['unit']==code['total']
                assert result['worst']*d['unit']==code['worst']
            regular.append((k,method,result))
    alloc=d['codes']['8']['optimized']['starts']
    for key,plan in d['plans'].items():
        for m in ('interval','symbol','direct'):
            tests=failures(plan['label'],plan[m]['decisions'])
            result=evaluate(groups,alloc,tests)
            if chip==1:
                assert result['mean']*56*d['unit']==plan[m]['training_loss']
            regular.append((key,m,result))
    stress=list(crowded(groups,load(1)))
    with open(out,'w',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['kind','plan','method','mean','worst_target','errors','affected_addresses',
                         'addresses']+[f'predicate_{m}' for m in range(1,8)])
        for kind,items in [('primary',regular),('crowded',stress)]:
            for tag,method,x in items:
                writer.writerow([kind,tag,method,x['mean'],x['worst'],x['errors'],x['affected'],
                                 x['addresses']]+(x['predicates'] if len(x['predicates'])==7 else ['']*7))
                if kind=='primary':
                    print(f"{tag:12} {method:10} mean={100*float(x['mean']):8.4f}% "
                          f"worst={100*float(x['worst']):8.4f}% errors={x['errors']:5} "
                          f"addresses={x['affected']}/{x['addresses']}")
    a=[x['mean'] for _,m,x in stress if m=='symbol']
    b=[x['mean'] for _,m,x in stress if m=='direct']
    assert len(a)==len(b)==53
    print('crowded: symbol/direct',' '.join(f'{100*float(sum(s)/len(s)):.6f}%' for s in (a,b)))
    print('spans: lower, same, higher loss with direct',
          *(sum(((y>x)-(y<x))==z for x,y in zip(a,b)) for z in (-1,0,1)))


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=3 or sys.argv[1] not in ('1','2'):
        sys.exit('usage: python3 score.py 1|2 output.csv')
    score(int(sys.argv[1]),Path(sys.argv[2]))
