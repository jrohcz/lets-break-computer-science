"""Full netlist check of the split phase / single mark interface.
Unused inputs have arbitrary values. Only an observed invalid word blocks action.
"""
from collections import Counter
import numpy as np
from check_logic import net,table,load,physical,raw,require
from geometry import DESIGNS,axes,space,q,read,move,step_axis,export
from local_read import host,DIRECT,ALL,shape,blind

def arrays(name):
    """Probe schedule at the actual physical states. Tick even on uniform agendas."""
    d=host(name)
    n,b,r=shape(name)
    mark,clock,tour=DESIGNS[d]
    states=[s+p for s in space([mark]*n) for p in tour]
    ranks={s:i for i,s in enumerate(states)}
    codes=np.array([read(d,s) for s in states])
    p=np.arange(len(states))%len(tour)
    probe=np.array([raw(clock,tour[k]) for k in p],dtype=np.int64)
    marks=np.array([[physical(mark,s[i]) for s in states] for i in range(n)],dtype=np.int64)
    for a in range(9):
        nxt=[]
        for j,s in enumerate(states):
            dest=move(d,s,a) if a<8 else s[:n]+tour[(p[j]+1)%len(tour)]
            assert step_axis(axes(d),s,dest)[0]>=0
            nxt.append(ranks[dest])
        nxt=np.array(nxt)
        assert np.array_equal(np.sort(nxt),np.arange(len(states)))
        assert np.array_equal(codes[nxt],codes^(1<<a) if a<8 else (codes>>1)+128*(codes&1))
        def observation(i,after):
            z=np.full(len(states),int(after)<<(b*n+r),dtype=np.int64)
            ask=after or a<8
            j=(p[i]+(a if not after else 0))%8
            signal=z.copy()
            if ask or not blind(d):
                signal+=((1<<j) if name in DIRECT else probe[i])<<(b*n)
            seen=signal.copy()
            if ask:
                u=j//(8//n)
                seen+=marks[u,i]<<(u*b)
            return [z,signal,seen]
        pre=observation(np.arange(len(states)),False)
        post=observation(nxt,True)
        yield pre+post+[post[0]]

def check(name,m):
    d=host(name)
    n,b,r=shape(name)
    mark,clock,tour=DESIGNS[d]
    sim,ports,nodes,loadings,N=net(m)
    mask=(1<<N)-1
    post=mask^(mask>>(N//2))
    pre=mask^post
    assert N==1<<(b*n+r+1)
    def equal(value,start,length):
        block=1<<length
        bit=1<<start
        value_word=((1<<bit)-1)<<(value*bit)
        return value_word*(mask//((1<<(block*bit))-1))
    mark_at=[[equal(physical(mark,l),i*b,b) for l in range(q(mark))] for i in range(n)]
    positions=[equal(1<<j if name in DIRECT else raw(clock,z),n*b,r) for j,z in enumerate(tour)]
    phase_valid=sum(positions)
    valid_data=[sum(xx) for xx in mark_at]
    activities=[]
    fweights=np.array([loadings[z] for z in nodes])
    columns=iter(arrays(name))
    prev=[];future=[]
    tick=None
    for cmd in range(16):
        s=sim(cmd)
        edit=cmd<8
        gate=mask if edit else post
        observe=gate if blind(d) else mask
        def exact(port,i,value):require(s[ports[port][i]]==value,(name,cmd,port,i))
        exact('orient',0,observe)
        address=[]
        for j in range(8):
            # In post mode all variants ask for "now", regardless of command.
            beam=((pre if cmd==j else 0)|(post if j==0 else 0))
            exact('guide',j,beam if name in DIRECT else 0)
            if name in DIRECT:hit=positions[j]&gate
            else:
                hit=sum(v for i,v in enumerate(positions) if (i%8)==j)&post
                if edit:hit|=sum(v for i,v in enumerate(positions) if (i+cmd)%8==j)&pre
            address.append(hit)
        bad=observe&(mask^phase_valid)
        lamp=0
        for i in range(n):
            sel=sum(address[i*8//n:(i+1)*8//n])
            exact('chosen',i,sel)
            bad|=sel&(mask^valid_data[i])
            up=down=0
            for z,site in enumerate(mark_at[i]):
                for k in range(8//n):
                    enabled=site&address[i*8//n+k]
                    is_busy=z==1 if n==8 else (z%4) in [(1,2),(2,3)][k]
                    direction=(z==0 if n==8 else z%2==k)
                    if is_busy:lamp|=enabled&post
                    if direction:up|=enabled&pre
                    else:down|=enabled&pre
            exact('plus',i,up)
            exact('minus',i,down)
        exact('fault',0,bad)
        exact('busy',0,lamp)
        for i,a in enumerate(clock):
            up=down=0
            if not edit:
                if blind(d):up=pre
                else:
                    for k,row in enumerate(tour):
                        z=tour[(k+1)%len(tour)][i]-row[i]
                        if a[0]=='C':z=(z+1)%q(a)-1
                        if z==1:up|=positions[k]&pre
                        elif z==-1:down|=positions[k]&pre
                        else:assert z==0
            exact('plus',n+i,up)
            exact('minus',n+i,down)
        if cmd>8:continue
        indexes=np.stack(next(columns))
        def signals(o):
            word=np.frombuffer(s[o].to_bytes(N//8,'little'),dtype=np.uint8)
            return np.unpackbits(word,bitorder='little')[indexes]
        activity=np.zeros(len(nodes))
        before=[];after=[]
        for i,o in enumerate(nodes):
            seq=signals(o)
            activity[i]=np.sum(seq[1:]!=seq[:-1])/seq.shape[1]
            before.append(seq[0,0]);after.append(seq[-1,0])
        activities.append(activity)
        prev.append(before);future.append(after)
        if cmd==8:tick=activity+(np.array(after)!=before)
    # From final neutral bus at one command to the next independent command.
    p=np.mean(prev,axis=0);z=np.mean(future,axis=0)
    act=np.mean(activities,axis=0)+p*(1-z)+z*(1-p)
    return dict(raw_patterns=N*16,legal_actions=9*len(tour)*q(mark)**n,
                avg_comb=round(float(act.sum()),7),avg_loaded=round(float(act@fweights),7),
                tick_loaded=round(float(tick@fweights),7))

def main():
    rows=[]
    for name in ALL:
        key='local_'+name
        m=table(key)
        cnt=Counter(c['type'] for c in m['cells'].values())
        result=check(name,m)
        n,b,r=shape(name)
        row=dict(design=name,storage=host(name),lut4=cnt['SB_LUT4'],carry=cnt['SB_CARRY'],
                 sensors=n*b+r,selector_out=n+(8 if name in DIRECT else 0)+1,**result)
        lc=[]
        for seed in (19,41,73):
            rep=load(f'reports/{key}-{seed}.json')
            lc.append(rep['utilization']['ICESTORM_LC']['used'])
            row['async_ns_'+str(seed)]=round(max(sum(s['delay'] for s in path['path']) for path in rep['critical_paths']),3)
        row['packed']=max(lc)
        rows.append(row)
        print(row,flush=True)
    export(rows,'results/local_logic.csv')
    for prt in ('guide','chosen','fault'):
        m=table('local_Sektor')
        m['ports'][prt]['bits'][0]='0'
        try:check('Sektor',m)
        except ValueError as e:print('Rejected fault:',e)
        else:raise ValueError('mutation undetected')

if __name__=='__main__':main()
