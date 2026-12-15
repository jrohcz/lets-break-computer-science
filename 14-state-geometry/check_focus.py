"""Verify the mapped gates. Simulate all physical steps and both
observations, including arbitrary values on every disabled detector."""
from collections import Counter
import numpy as np
from check_logic import net,table,load,require
from geometry import export
from focus import CONFIGS

# Orders specified independently as sequences of observed polarities.
SITES=np.asarray([0,1,3,2],dtype=int)
CLOCK=np.asarray([0,1,3,2,6,7,5,4],dtype=int)
def rotate(x,p):return ((x>>p)|(x<<(8-p)))&255

def physical(key):
    a,b=key
    return (['Q']*4 if a=='Q' else [a]*8)+(['Q','B'] if b=='Q' else [b]*3)

def check(key,model,tour=CLOCK):
    tour=np.array(tour)
    sim,ports,nodes,loadings,N=net(model)
    axes=physical(key)
    assert N==4096 and len(ports['plus'])==len(ports['minus'])==len(axes)
    raw=np.arange(2048,dtype=int)
    lookup=np.argsort(tour)
    p=lookup[raw>>8]
    word=raw&255
    x=rotate(word,p)
    weights=np.array([loadings[z] for z in nodes])
    def bits(v):
        return np.unpackbits(np.frombuffer(v.to_bytes(N//8,'little'),dtype=np.uint8),bitorder='little')
    activity=[]
    previous=[]
    finish=[]
    directions=0
    for cmd in range(16):
        out=sim(cmd)
        def port(k):return np.array([bits(out[w]) for w in ports[k]],dtype=int)
        select=(1<<np.arange(8))@port('chosen')
        busy=port('busy')[0]
        u,v=port('plus'),port('minus')
        require(not (u[:,2048:]|v[:,2048:]).any(),'motor on after step')
        u,v=u[:,:2048],v[:,:2048]
        drive=u-v
        require(np.all((u+v).sum(axis=0)==1),'motor conflict')
        tick=cmd>=8
        target=(p+cmd)&7
        mood=key[0]
        pre=np.zeros_like(p) if tick or mood=='R' else (3<<(target&6) if mood=='Q' else 1<<target)
        after=(p+int(tick))&7
        post=1<<after
        require(np.array_equal(select,np.r_[pre,post]),'wrong detector')
        require(not busy[:2048].any() and np.array_equal(busy[2048:],(word>>after)&1),'busy not read from requested channel')
        sensed=raw&(1792|pre)
        require(np.array_equal(drive,drive[:,sensed]),'depends on unobserved polarity')
        moved=np.zeros_like(raw)
        start=0
        for i,k in enumerate(axes):
            h=drive[i]
            if k=='Q':
                idx=np.argsort(SITES)[(raw>>start)&3]
                moved|=SITES[(idx+h)&3]<<start
                start+=2
            else:
                q=((raw>>start)&1)+h
                if k=='R':
                    require(np.all(h>=0),'backwards half-turn')
                    q%=2
                require(np.all((q>=0)&(q<2)),'crossed end')
                moved|=q<<start
                start+=1
        require(start==11 and np.array_equal(moved>>8,tour[after]),'wrong time')
        y=rotate(moved&255,after)
        expected=rotate(x,1) if tick else x^(1<<cmd)
        require(np.array_equal(y,expected),'calendar error')
        post_drive=2048+(raw&1792)
        sensed_after=post_drive+(moved&post)
        require(np.array_equal(busy[sensed_after],y&1),'wrong observation after step')
        require(np.array_equal(np.sort(moved),raw),'not a permutation')
        if cmd>8:continue
        # Neutral bus, latch angle, allow mark detectors, isolate drive,
        # post strobe and reading, release all before the next command.
        traces=np.array([bits(out[w]) for w in nodes])
        z=np.zeros_like(raw)
        series=np.stack([z,raw&1792,sensed,post_drive,sensed_after,post_drive,z+2048])
        seq=traces[:,series]
        activity.append((seq[:,1:]!=seq[:,:-1]).sum(axis=1).mean(axis=1))
        previous.append(seq[:,0,0]);finish.append(seq[:,-1,0])
    pa=np.mean(previous,axis=0);pb=np.mean(finish,axis=0)
    act=np.mean(activity,axis=0)+pa*(1-pb)+pb*(1-pa)
    # Duty of the clock command. Compute the independent next-command
    # boundary exactly, also checking it against all 81 command pairs.
    fees=np.array(activity)@weights
    boundary=(np.array(finish)[:,None,:]!=np.array(previous)[None,:,:])@weights
    pair=fees[:,None]+boundary
    ed,et,te,tt=pair[:8,:8].mean(),pair[:8,8].mean(),pair[8,:8].mean(),pair[8,8]
    c0,c1,c2=ed,et+te-2*ed,tt+ed-et-te
    assert abs((act@weights)-pair.mean())<1.e-10
    for p in (0.,1./9,.5,.9,1.):
        rho=np.array([(1-p)/8]*8+[p])
        assert abs(rho@pair@rho-(c0+p*(c1+p*c2)))<1.e-10
    directions=sum(w!='0' for k in ('plus','minus') for w in ports[k])
    # Four helical traversals of a square and a two-position line need
    # only one physical rotational polarity, even with bidirectional data.
    expected_drives=sum(1 if k=='R' else 2 for k in axes)
    if key[1]=='Q':
        ring_positions=np.argsort(SITES)[tour&3]
        delta=(np.roll(ring_positions,-1)-ring_positions)&3
        used=set(delta)-{0}
        assert used in ({1},{3},{1,3})
        expected_drives-=int(len(used)==1)
    assert directions==expected_drives,(key,tour,directions,expected_drives)
    return dict(raw_patterns=N*16,legal_actions=2048*9,actuators=directions,
                avg_comb=round(float(act.sum()),8),avg_loaded=round(float(act@weights),8),
                activity_0=float(c0),activity_1=float(c1),activity_2=float(c2))
def main():
    rows=[]
    for key in CONFIGS:
        d='focus_'+key
        m=table(d)
        cnt=Counter(c['type'] for c in m['cells'].values())
        result=check(key,m)
        row=dict(design=key,lut4=cnt['SB_LUT4'],carry=cnt['SB_CARRY'],sensors=11,selectors=8,clock_latches=3,**result)
        lc=[]
        for seed in [19,41,73]:
            rep=load(f'reports/{d}-{seed}.json')
            lc.append(rep['utilization']['ICESTORM_LC']['used'])
            row['async_ns_'+str(seed)]=round(max(sum(s['delay'] for s in path['path']) for path in rep['critical_paths']),3)
        row['packed']=max(lc)
        rows.append(row)
        print(row)
    export(rows,'results/focus_logic.csv')
    for prt in ('chosen','plus','busy'):
        m=table('focus_QQ')
        m['ports'][prt]['bits'][0]='0'
        try:check('QQ',m)
        except ValueError as e:print('Rejected fault:',e)
        else:raise ValueError('mutation undetected')

if __name__=='__main__':main()
