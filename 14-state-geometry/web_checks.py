from billing import price
from geometry import DESIGNS
import json
from pathlib import Path

def main():
    rows=[]
    for mode,eta,lam,angle,drift,disc in [
        ('fixed',.8,0,0,0,0),('fixed',.8,0,4,0,0),
        ('fixed',.8,1,0,0,0),('continuous',1,0,0,0,0),
        ('fixed',.9,.45,1,.05,12),('integer',1,0,2,.03,10),
        ('continuous',.8,.15,3,.06,0),('fixed',1.25,1,10,.23,5),
        ('fixed',.98,0,3.05,.08,0),('fixed',.91,.1,3.5,.04,10)]:
        opt=dict(eta=eta,lam=lam,angle=angle,drift=drift,mode=mode,rotor=1000,saving=disc,sampling=5000,comp=2000,fan=500)
        wanted=[]
        for d in DESIGNS:
            r=price(d,lam,eta,angle,duration=drift,mode=mode)
            if r['hold_p']>1.e-9: # Web stops spending on a design after it fails storage.
                r=price(d,lam,eta,angle,duration=drift,mode='fixed')
            if r['qualifies'] and d=='B11':r['total']*=1-disc/100
            wanted.append({k:r[k] for k in ('read_p','hold_p','move_p','qualifies','total')})
        rows.append(dict(opt=opt,expect=wanted))
    Path('results/web_checks.json').write_text(json.dumps(rows,allow_nan=False,indent=2)+'\n')
if __name__=='__main__':main()
