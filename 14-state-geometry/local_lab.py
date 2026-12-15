"""Offline laboratory data and independent check vectors for the sector selector."""
from local_cost import price_local,LOGIC,ALL,DIRECT
from pathlib import Path
import json

def local_table():
    out={}
    for name in ALL:
        x=price_local(name,eta=.1,pads=1)
        vals=LOGIC[name]
        r=dict(lut=int(vals['lut4']),installed=int(vals['sensors']),
               cutoff=x['eta_limit'],motion=x['move'],cost=x['total'] or None)
        if name in DIRECT:
            r.update(peer=DIRECT[name],extra_idle=price_local(name)['total']-x['total'],
                     drag=price_local(name,drag=2,pads=1)['total']-x['total'])
        out[name]=r
    return out

def check_vectors():
    checks=[]
    for noise,idle,trans,angle,drag in [(.8,100,100,0,1),(.8,0,100,0,1),(.8,30,90,1,2),(.8,25,80,2,4),
            (.9,15,98,.3,1.1),(1.01,0,100,0,1),(.6,12,67,3,2.4),(.85,19,88,.6,3)]:
        opt=dict(noise=noise,idle=idle,trans=trans,gap=angle,drag=drag)
        targets=[]
        for name in ALL:
            v=price_local(name,eta=noise,pads=1+7*idle/100,transmission=trans/100,gap=angle,drag=drag)
            targets.append(dict(key=name,ok=v['ok'],total=v['total'],obs=v['read'] if name in DIRECT else None))
        checks.append(dict(opt=opt,target=targets))
    Path('results/web_local.json').write_text(json.dumps(checks,indent=2,allow_nan=False)+'\n')

if __name__=='__main__':check_vectors()
