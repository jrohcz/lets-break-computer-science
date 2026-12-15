"""Check 256 pickups and 2302 actual drive connections in a tiled implementation.

No claim of a single-chip route. Each distinct block is independently mapped
and placed. Compositional checks include masks for *all* sensor patterns.
"""
from pathlib import Path
import numpy as np
from collections import Counter
import csv,json,math
from check_logic import net,table,load,require
from relief_logic import symbolic
from cells import BLOCKS
from geometry import export
from billing import PRICE
from channel import READ,KT,LIMIT
from capture import loss
from challenges import first_pass
from passage import EPS
from junction import hold,observe
from physics import BASE_WORK

def local_check(m,skip):
    sim,ports,nodes,refs,N=net(m)
    assert N==2**17
    vals=np.arange(N)&65535

    def pack(a):
        return int.from_bytes(np.packbits(a,bitorder='little').tobytes(),'little')
    hit=pack(vals!=0)
    many=pack((vals&(vals-1))!=0)
    occupied=pack((vals&0xaaaa)!=0)
    allow=[pack(((vals>>i)&1)&(np.arange(N)>=65536)) for i in range(16)]
    require(len(ports['fire'])==144,'missing motor port')
    # No hidden combinational cycle via the grant conductor.
    dirty={ports['sense'][16]}
    while True:
        t=len(dirty)
        for c in m['cells'].values():
            w={k:v[0] for k,v in c['connections'].items()}
            if any(w[k] in dirty for k in ['I0','I1','I2','I3']):dirty.add(w['O'])
        if t==len(dirty):break
    for k in ('hit','many','occupied'):
        require(ports[k][0] not in dirty,'grant feeds status')
    for cmd in range(16):
        s=sim(cmd)
        for k,r in zip(('hit','many','occupied'),(hit,many,occupied)):
            require(s[ports[k][0]]==r,'local occupancy')
        for p,w in enumerate(ports['fire']):
            i,j=divmod(p,9)
            active=j==min(cmd,8) and (j!=8 or i!=skip)
            require(s[w]==(allow[i] if active else 0),'drive mismatch')
    return N*16

def costs(bill):
    p=PRICE
    out=[]
    for a in [1.,math.pi/2]:
        for lam in [0.,.005,.009,.0095,.01,.02,1/3,1.]:
            r=hold(a,lam)
            b=r['beta']
            w=BASE_WORK*a*a/(math.pi/2)
            # Conditional benchmark. Assume a perfect selector can temporarily
            # constrain the trajectory to one chosen guide. At most 9 of 10
            # arms point backwards. Density ratio to a symmetric well <=1.8.
            loss0=loss(b,w,True,order=224)
            assert abs(loss0-loss(b,w,True))<max(1.e-23,1.e-8*loss0)
            move=min(1.,1.8*(loss0+first_pass(b,w,True,0.))+EPS)
            read=min(1.,r['read_tail']+observe()['spot_read_upper'])
            drive=(1151/1152)*(p['drive']+(w+2*b*(1+1276*lam))/p['efficiency'])
            ok=max(r['escape_upper'],move,read)<=LIMIT
            out.append(dict(**r,read_upper=read,ideal_guide_move_upper=move,
                 qualified_in_guide_model=ok,drive_kBT=drive,
                 subtotal_before_motion=bill,ideal_guide_nominal=bill+drive,
                 eligible_subtotal_kBT=bill+drive if ok else ''))
    export(out,'results/junction_bill.csv')

def main():
    types=['TubeFirst']+['TubeMiddle']*14+['TubeLast']
    assert Counter(types+['TubeGrant'])==Counter(BLOCKS)
    rows=[]
    for k,n in BLOCKS.items():
        m=table(k)
        assert all(cell['type']=='SB_LUT4' for cell in m['cells'].values())
        is_hub=k=='TubeGrant'
        row=dict(design=k,copies=n,lut4=len(m['cells']),carry=0,
                 raw_patterns=2**48 if is_hub else local_check(m,{'TubeFirst':0,'TubeLast':15}.get(k)),
                 dag_nodes=symbolic(m,True) if is_hub else '',
                 actuators=0 if is_hub else sum(w!='0' for w in m['ports']['fire']['bits']))
        used=[];pins=[]
        for seed in [19,41,73]:
            rep=load(f'reports/{k}-{seed}.json')
            used.append(rep['utilization']['ICESTORM_LC']['used'])
            pins.append(rep['utilization']['SB_IO']['used'])
            row['async_ns_'+str(seed)]=round(max(sum(s['delay'] for s in path['path']) for path in rep['critical_paths']),3)
        assert len(set(used))==len(set(pins))==1
        rows.append(dict(**row,packed=max(used),pins=max(pins)))
    export(rows,'results/junction_logic.csv')
    # Full-system test. For each of the 256 positions generate its one
    # actual active contact. Evaluate tiles without grant, then the hub,
    # then all tiles with the real grant. Test the wired target independently.
    with open('results/junction_edges.csv') as f:
        edges=list(csv.DictReader(f))
    destinations={(int(r['source']),int(r['command'])):int(r['target']) for r in edges}
    assert len(destinations)==2304
    N=256
    current=np.arange(N)
    sensors=[1<<i for i in range(N)]
    def bits(t):return np.unpackbits(np.frombuffer(t.to_bytes(32,'little'),dtype=np.uint8),bitorder='little')
    def tile(i,grant):
        return net(table(types[i]),patterns=sensors[16*i:16*i+16]+[grant],length=N)
    status=[[],[],[]]
    for i in range(16):
        sim,ports,*_=tile(i,0)
        s=sim(0)
        for lst,name in zip(status,('hit','many','occupied')):lst.append(s[ports[name][0]])
    hub=table('TubeGrant')
    # net() normally supplies the 4 command inputs. This hub takes status only.
    for name,w in [('edit',1),('slot',3)]:
        hub['ports'][name]={'direction':'input','bits':list(range(-1-w,-1)) if w>1 else [-20]}
    root,ports,nodes,loadings,_=net(hub,patterns=sum(status,[]),length=N)
    summary=root(0)
    enable=summary[ports['grant'][0]]
    assert enable==(1<<N)-1 and not summary[ports['fault'][0]]
    busy=bits(summary[ports['busy'][0]])
    assert np.array_equal(busy,current%2)
    blocks=[tile(i,enable) for i in range(16)]+[(root,ports,nodes,loadings,N)]
    logic=[]
    internal=[]
    for c in range(16):
        j=min(c,8)
        out=[]
        for b,(sim,ports,nodes,loadings,n) in enumerate(blocks):
            s=sim(c)
            out.extend(bits(s[w]) for w in nodes)
            if b==16:continue
            for port,w in enumerate(ports['fire']):
                x=16*b+port//9
                travel=destinations[x,j]!=x
                require(s[w]==(sensors[x] if travel and port%9==j else 0),'interconnect')
        expected=current^(1<<c) if c<8 else (current>>1)|((current&1)<<7)
        target=np.array([destinations[x,j] for x in current])
        require(np.array_equal(target,expected) and np.array_equal(busy[target],expected&1),'junction behavior')
        if c<=8:
            f=np.stack(out)
            logic.append(f)
            internal.append((f!=f[:,target]).mean(axis=1))
    high=np.stack(logic).sum(axis=0).astype(float)
    rates=(2*high*(9-high)/81).mean(axis=1)+np.mean(internal,axis=0)
    fanouts=np.array([refs[o] for _,_,nodes,refs,_ in blocks for o in nodes])
    fan=float(fanouts@rates)
    # Additional inter-tile capacitance, analog gates, rejection, settling,
    # pulsed drives and switching of barriers are deliberately still missing.
    totals={k:sum(r[k]*r['copies'] for r in rows) for k in ('lut4','packed','actuators')}
    assert totals['actuators']==2302
    p=PRICE
    charges=dict(sensors=2*(READ+256*(p['sample']+p['threshold'])),
            outputs=2302*(p['direction']+p['latch']),support=1277*p['edge_reserve']+p['common'],
            logic=totals['packed']*p['fabric']+fan*p['net'])
    bill=sum(charges.values())
    costs(bill)
    result=dict(**totals,sense=256,tiles=17,legal_cases=N*16,guard_inputs=256,
            raw_per_tile=2**21,hub_patterns=2**48,loaded=fan,avg_comb=float(rates.sum()),
            charges_before_motion=charges,subtotal_kBT=bill,subtotal_J=KT*bill)
    print(result)
    Path('results/junction_cost.json').write_text(json.dumps(result,indent=2)+'\n')
    for k,port in [('TubeGrant','grant'),('TubeMiddle','hit'),('TubeFirst','fire')]:
        m=table(k)
        m['ports'][port]['bits'][0]='0'
        try:
            if k=='TubeGrant':symbolic(m,True)
            else:local_check(m,0 if k=='TubeFirst' else None)
        except ValueError as e:print('Rejected fault:',e)
        else:raise ValueError('mutation undetected')

if __name__=='__main__':main()
