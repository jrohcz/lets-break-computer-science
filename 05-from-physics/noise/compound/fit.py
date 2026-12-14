"""Optional regeneration of rational witnesses. Verification needs no mpmath."""
from pathlib import Path
import json
import mpmath as mp
mp.mp.dps=55
# Active supports identified by numerical optimization over all maximal
# cliques. Only the resulting rational witnesses matter to certify.py.
g=[0,17,19,22,34,36,44]
full=[
 [(16,17,18,19,20,21,22,30),(0,16,17,18,20),(30,33,34,36),(33,36,44)],
 [(16,17,19,20,21,22,30,33),(16,17,18,19,20,21,22),(19,20,21,22,30,33,34),(18,19,20,21,22,34),(30,33,34,36),(0,16,19),(44,)],
 [(16,17,18,19,20,21,22),(21,22,30,33,34),(30,33,34,36),(0,17),(44,)]]
cliq=[full[0],[full[1][0],full[1][2],full[1][4],full[1][5],full[1][6]],full[2]]
weights=[.22678055,.27561243,.20108055,.29652647,
         .09004436,.25599475,.13730327,.26668683,.24997079,
         .08391528,.24132767,.14050025,.28428603,.24997078]
L=[.53362618,.32802904,.13834478]
P=[.25432194,.03880885,.02840893,.18085328,.16951021,.07812601,.24997079]
def terms(x):
 wts=[x[:4],x[4:9],x[9:14]]
 w=[[sum(u for q,u in zip(s,t) if a in q) for a in g] for s,t in zip(cliq,wts)]
 return wts,w,x[14:17],x[17:24],x[24]
def residual(*x):
 ws,w,l,p,z=terms(x)
 eq=[sum(row)-1 for row in ws]+[sum(l)-1]
 eq+=[sum(a*mp.log(b) for a,b in zip(l,vals))+z for vals in zip(*w)]
 eq+=[sum(a*mp.log(b) for a,b in zip(p,row))+z for row in w[1:]]
 for k,S in enumerate(cliq):
  for Q in (S if k==0 else S[:-1]):
   eq.append(sum(u/v for a,u,v in zip(g,p,w[k]) if a in Q)-1)
 return eq

S=10**22

def split(probs,total=S):
    size=sum(probs)
    vals=[int(mp.nint(p*total/size)) for p in probs]
    vals[vals.index(max(vals))]+=total-sum(vals)
    assert min(vals)>0
    return vals


def generate():
    x=list(mp.findroot(residual,tuple(weights+L+P+[1.29527196])))
    ws,w,l,p,z=terms(x)
    margins=[{a:t/u for a,t,u in zip(g,p,row)} for row in w]
    a,b,c=margins
    groups=[
        [(a[22],[0,22,34,44]), (a[19],[0,19,36]), (a[34]-a[22],[17,34,44]),
         (1-a[34]-a[19],[17,36])],
        [(b[17],[0,17,34,44]), (b[22],[0,22,36,44]), (b[19],[19,36,44])],
        [(c[19],[0,19,34,44]), (c[22],[0,22,36,44]), (c[17],[17,34,44])]]
    target=dict(zip(g,split(p)))
    partitions=[]
    for group in groups:
        parts=[{} for _ in group]
        for y in g:
            accept=[(i,u) for i,(u,letters) in enumerate(group) if y in letters]
            vals=split([u for i,u in accept],target[y])
            for (i,u),n in zip(accept,vals):
                parts[i][y]=n
        partitions.append(parts)
    # Split the two identical active clique projections on the second chip
    # to cover all inactive symbols as well. Half and 7:13 suffice.
    a,b,c,d,e=ws[1]
    ws[1]=[a/2,a/2,7*b/20,13*b/20,c,d,e]
    return dict(scale=S,exponents=split(l),mixtures=[list(zip(row,split(u))) for row,u in zip(full,ws)],
                composition=target,parts=partitions)


if __name__=='__main__':
    Path(__file__).with_name('witness.json').write_text(json.dumps(generate(),indent=2)+'\n')
