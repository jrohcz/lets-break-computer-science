"""A six-element counterexample to the price win of the five-element field.
All costs use the decimal coefficients recorded in the results, as exact inputs.
No new synthesis: neither contract nor any threshold/direction ordering changes.
"""
from pathlib import Path
import json,csv
from fractions import Fraction as F
from envelope import bounds,exponential
from line_theorem import PI0,PI1
from wave import A,H,X,N,SPAN
from substance import TAU,L,round_up,round_down,layout,upper,lower
from settle import read,motion,weights,EPS

M=F(1151,1152)
ETA=F('.8')
def act(d,x,b):
    # Expected cost per command. All C4 data edits move a ring.
    if d=='B11':units=M
    elif d=='C4':
        # The C4 clock tour is rectangle(4), 6 ring and 2 line moves.
        units=F(8,9)*2+(M-F(8,9))*F(14,8)
    else:
        assert d=='Mix'
        units=F(8,9)*2+(M-F(8,9))*F(10,3)
    return 2500*M+4*(M*800*x/SPAN+2*b*units)

def fixed(d):
    with open('results/logic.csv') as f:r=next(t for t in csv.DictReader(f) if t['design']==d)
    S,H0,Z={'B11':(11,0,11),'C4':(11,5,21),'Mix':(10,5,24)}[d]
    cost=2*(5000*S+2000*int(r['sensors']))+1000*int(r['actuators'])
    return cost+50*int(r['packed'])+500*F(r['avg_loaded'])+1000*H0+10*Z+20000

def compact(d):
    x=F('.89')
    beta=50*x
    risk=pulse=F()
    w,norm=weights(beta,N)
    g=[(a,n,x,beta) for a,n,_,_ in layout(d)]
    used=F()
    for a,n,_,_ in g:
        used+=n*x*(1 if a=='P2' else (4/PI0)**2)
        risk+=n*read(a,x,w,norm,ETA)
        c,e=motion(x,w,norm,SPAN)
        pulse=max(pulse,c+e+EPS)
    power=act(d,x,beta)
    total=fixed(d)+520+power
    stored=upper(g)
    event=2*risk+stored+pulse
    assert event<L and used<=11 and x<=1 and x<=SPAN**2
    return dict(design=d,width_used=float(used),eta=float(ETA),pulse_ns=float(SPAN),
        beta=float(beta),pitch2=float(x),read_upper=round_up(risk),hold_upper=round_up(stored),
        move_upper=round_up(pulse),union_upper=round_up(event),motion=float(power),
        full_signal_cost=float(total),actual_signal_cost=float(total-520+520*used/11))

def calculate():
    c=json.loads(Path('results/prices.json').read_text())
    assert c==dict(sample=5000,threshold=2000,direction=700,fabric=50,net=500,latch=300,
        drive=2500,common=20000,phase=1000,efficiency=.25,edge_reserve=10,standby=0)
    report=json.loads(Path('results/wave_cost.json').read_text())
    extra=5*1000+(2500+2*500)*M+24*10
    base=fixed('Mix')+520+act('Mix',X,A+H)
    absolute=base+extra
    assert abs(float(absolute)-report['shared_total'])<1e-8
    # Equations (1) and (2) in TVAR.md. At the force limit any moved
    # coordinate has x <= SPAN^2. The first-escape exclusions hold even
    # with a free pin budget. Two sides for every circular element.
    tiny=F('.70')
    short=lower(2*bounds(tiny,F(1))[0])
    low=lower(4*exponential(F(35))[0]/(TAU*SPAN**2))
    assert min(short,low)>L
    drive=act('Mix',tiny,F(35))
    sig=520*128*tiny/(PI1**2*11)
    floor=fixed('Mix')+sig+drive+extra
    line=fixed('B11')+2500*M
    examples=[compact(d) for d in ('B11','C4')]
    upper6=fixed('C4')+520+act('C4',F('.89'),F('44.5'))
    assert abs(float(upper6)-examples[1]['full_signal_cost'])<1e-8
    assert upper6<floor<absolute<line
    return dict(cases=examples,minimum_pitch_failure=round_down(short),
        minimum_height_failure=round_down(low),Mix_signal_floor=float(sig),Mix_motion_floor=float(drive),
        Mix_cost_floor=float(floor),B11_cost_floor=float(line),upper6_lower5_gap=float(floor-upper6),
        second_field=float(extra),Mix_core=float(base),Mix_beats_compact6_below=float(upper6-base),
        Mix_cannot_beat_compact6_above=float(upper6-floor+extra))

if __name__=='__main__':
    data=calculate()
    print(data)
    Path('results/compact.json').write_text(json.dumps(data,indent=2)+'\n')
