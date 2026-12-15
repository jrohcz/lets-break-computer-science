"""Fixed coefficients for the independent, stricter comparison."""
from duel import bill,NAMES,logic
from strict import lower_binary
import json
from pathlib import Path
LAM=[0.,.10,.17,.18,1./3,.40,.45,.46,.47,1.]
def constants():
    table=[]
    for l in LAM:
        m={}
        for d in NAMES:
            row=bill(d,lam=l)
            m[d]=dict(b=row['beta'],saddle=row['saddle_hi'],move=row['pulse'],
                logic=int(logic['B11' if d=='Arc11' else d]['lut4']),
                fixed=row['nominal']-row['references']-110520,angles=int(row['references']/1000))
        table.append(m)
    return dict(cases=table,lam=LAM,floor=[lower_binary(j/1000) for j in range(800,1101)])
def main():
    rows=[]
    for i,eta,a,p,opt in [(4,.8,0.,1000,False),(4,1.,0.,1000,False),(0,1.,0.,1000,True),(1,1.05,2.,200,False),
                 (3,.97,0.,0,True),(6,.995,.9,2000,True),(7,.9,7.,1000,False),(9,1.02,16.,200,True),
                 (8,1.10,3.,500,True),(5,1.,0.,1000,False),(2,1.,0.,1000,False)]:
        expected=[]
        for d in NAMES:
            r=bill(d,eta,LAM[i],a,opt,p)
            expected.append({k:r[k] for k in ('ok','total','read','exposure')})
        rows.append(dict(args=[i,eta,a,p,opt],expected=expected))
    Path('results/web_duel.json').write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
