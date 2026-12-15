"""Small coefficient set for live comparisons of one-event error bounds."""
from pathlib import Path
import json
from best_focus import best,options
from focus import VARIANTS

def table():
    data=[]
    for lam in [0.,1/3,1.]:
        design={}
        for k in VARIANTS:
            v=best(k,lam=lam)
            for x in options(k,lam):
                # Optimized controller also minimizes both components that
                # change under the lab's drive price and latch noise sliders.
                assert x['actuators']>=v['actuators']
                assert x['nominal']-1000*x['actuators']+1e-8 >= v['nominal']-v['directions']
            design[k]=dict(b=v['beta'],t=v['tour'],g=v['positions'],a=v['actuators'],
                rest=v['nominal']-v['directions']-v['references'],ph=int(v['references']/1000),
                p=v['pulse']+v['saddle'],lut=v['lut4'],steps=v['thresholds_used'],units=v['units'])
        data.append(design)
    return data

def main():
    rows=[]
    for i,eta,d,r,hold in [(1,1.,1000,1000,0.),(1,1.,300,1000,0.),(1,1.,2000,1000,0.),
                          (1,1.,1000,1000,30.),(2,.8,0,500,0.),(0,1.075,1500,100,1.),
                          (1,1.1,1000,1000,0.),(1,1.01,2200,4000,0.),(1,1.,1000,1000,50.)]:
        data={}
        for k in VARIANTS:
            v=best(k,eta=eta,lam=[0.,1/3,1.][i])
            price=v['nominal']+(d-1000)*v['actuators']+v['references']*(r/1000.-1.)
            total_error=v['union']+hold*1.e-12*v['temporary_channels']
            data[k]=[price,total_error,total_error<=1.e-9]
        rows.append(dict(args=[i,eta,d,r,hold],target=data))
    Path('results/web_focus.json').write_text(json.dumps(rows,indent=2)+'\n')

if __name__=='__main__':main()
