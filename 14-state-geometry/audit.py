"""Numerical and structural cross-checks, plus a compact scenario-indexed table."""
import csv,math,json,hashlib,lzma
from fractions import Fraction
from pathlib import Path
import numpy as np
from scipy.special import roots_legendre,i0
from geometry import DESIGNS,export,axes
from channel import LIMIT,probes
from passage import all_layouts,inverse,B0
from elastic import layout
from capture import mean_factor
def rows(base):
    with open('results/'+base+'.csv') as stream:return list(csv.DictReader(stream))
def keyed(base):return {r['design']:r for r in rows(base)}
def obj(base):return json.loads(Path('results/'+base+'.json').read_text())
def absolute_mean(beta,k,last):
    # Independent quadrature over the two nested integrals starting at
    # the maximum-mean point with the appropriate reflecting boundary.
    left=-.5 if k==1 else 0.
    z,h=roots_legendre(176)
    x=left+(last-left)*(z[:,None]+1)/2.
    y=left+(x-left)*(z[None,:]+1)/2.
    v=lambda t:beta*np.sin(np.pi*t)**2
    exact=float(h@((x-left).ravel()*(np.exp(v(x)-v(y))@h)))*(last-left)/4
    I2=i0(.5*beta)**2
    formula=I2/(2*k)-(mean_factor(beta) if k==2 else 0.) if last==.5 else I2/k+(mean_factor(beta) if k==1 else 0.)
    assert abs(exact/formula-1)<1e-10
    return abs(exact/formula-1)
def check():
    assert hashlib.sha256(Path('rtl/ref13.v').read_bytes()).hexdigest()=='52dc19b213583fa3a5fe283a24e002d627329b93213368b1cd0d4524e7444001'
    logic=keyed('logic')
    geo=keyed('geometry')
    local=keyed('local_logic')
    focused=keyed('focus_logic')
    assert set(geo)==set(logic)==set(DESIGNS)
    for d in DESIGNS:
        assert int(logic[d]['sensors'])==sum(map(probes,axes(d)))
        assert float(geo[d]['tick'])==254/256 and float(geo[d]['edit'])==1
    assert len(list(Path('build').glob('*.json')))==34
    for v in Path('build').glob('*.json'):
        m=json.loads(v.read_text())['modules']['top']
        count=sum(c['type']=='SB_LUT4' for c in m['cells'].values())
        used=[]
        for i in [19,41,73]:
            rep=json.loads(Path(f'reports/{v.stem}-{i}.json').read_text())
            used.append(rep['utilization']['ICESTORM_LC']['used'])
        assert min(used)==max(used)
        if v.stem.startswith('local_'):row=local[v.stem[6:]]
        elif v.stem.startswith('focus_'):row=focused[v.stem[6:]]
        elif v.stem.startswith('Tube'):row=keyed('junction_logic')[v.stem]
        elif v.stem=='Ring11':row=keyed('ring_logic')['Ring11']
        else:row=logic.get(v.stem)
        if row:assert int(row['lut4'])==count and int(row['packed'])==max(used)
        else:assert v.stem=='ref13' and count==31
    assert obj('relief_guard')['legal']==2**19
    assert obj('relief_guard')['invalid']+2**19==2**41
    assert sum(int(r['checks']) for r in geo.values())==737280
    assert sum(int(r['checks_valid']) for r in logic.values())==1310720
    assert sum(int(r['raw_patterns']) for r in local.values())==40501248
    assert sum(int(r['legal_actions']) for r in local.values())==479232
    extra=rows('tours')
    assert len(extra)==len(list(Path('tours').glob('*.json.xz')))==108
    assert { (t['design'],int(t['tour'])) for t in extra }=={(k,i) for k in focused for i in range(12)}
    for r in extra:
        p=Path('tours')/f"{r['design']}_{int(r['tour']):02d}.json.xz"
        buf=lzma.decompress(p.read_bytes())
        assert hashlib.sha256(buf).hexdigest()==r['sha256']
        c=json.loads(buf)
        assert len(c['routes'])==3
        assert all(v['utilization']['ICESTORM_LC']['used']==int(r['packed']) for v in c['routes'])
        assert sum(o['type']=='SB_LUT4' for o in c['top']['cells'].values())==int(r['lut4'])
    focus=list(focused.values())+extra
    assert sum(int(r['raw_patterns']) for r in focus)==7667712
    assert sum(int(r['legal_actions']) for r in focus)==2156544
    assert sum(int(r['actuators'])==19 for r in extra if r['design']=='BQ')==4
    assert len(obj('five')['witnesses'])==192 and obj('five')['one_read_noise_ceiling']<.995
    assert obj('lines')['degree_lower']=='1277/128'
    assert all(v['conditional_lower']>v['excluded_error'] for v in obj('lines')['line_exclusions'])
    cert=obj('circle_certificate')
    for r in cert['upper']:
        assert float(Fraction(r['exact_upper']))<=r['rounded_up']<LIMIT
    cuts=obj('rigidity')
    assert len(cuts['good_centers'])==192 and len(cuts['cores'])==32
    assert cuts['min_weight_multilevel']=={'9':18,'10':16,'11':14}
    assert cuts['opposite_turns']==82944 and cuts['transitions']==27648
    for model in ('substance','envelope'):
        certs=obj(model)
        assert min(certs['lower'].values())>LIMIT
        for cond in certs['upper']:
            assert cond['hold_upper']<LIMIT and cond.get('pin_upper',cond.get('pin_kBT'))<=550.
    full={r['design']:r for r in rows('transition') if r['protocol']=='first'}
    for t in obj('settle')['cases']:
        proof=full[t['design']]
        assert float(proof['read_upper'])==t['read']<LIMIT
        assert float(proof['motion_upper'])==t['move']<LIMIT
    for r in rows('transition'):
        assert float(r['force_ratio'])<=1 and float(r['pin_kBT'])<=550.
        assert math.isclose(sum(float(r[k]) for k in ('signal','sampling','thresholds','control',
             'directions','references','support','motion')),float(r['total']))
        assert (r['whole_pass']=='True')==(float(r['union_upper'])<=LIMIT)
        for k in ('hold','read','motion'):
            assert 0<float(r[k+'_numeric'])<=float(r[k+'_upper'])<LIMIT
    field=obj('wave')
    assert field['sine_equal_spacing_lower']>LIMIT
    assert len(field['cases'])==9
    for t in field['cases']:
        assert 0<t['pin_upper']<=550 and max(t['hold_upper'],t['read_upper'],t['move_upper'])<LIMIT
        assert t['whole_pass']==(t['union_upper']<LIMIT)
        assert 0<=2*t['read_upper']+t['hold_upper']+t['move_upper']-t['union_upper']+1e-22<=4.1e-17
    front=obj('wavefront')
    assert min(front['failures'].values())>LIMIT
    assert [s['union_upper']<LIMIT for s in front['cases']]==[True,True,True,False,True]
    costs=obj('wave_cost')
    assert costs['stiffness_45']>1 and costs['ramp_integral_max_relative']<1e-10
    assert costs['shared_total']<costs['C4']<costs['B11']<costs['independent_total']
    assert math.isclose(sum(costs['unchanged_control'].values())+sum(costs['second_field'].values()),costs['shared_total'])
    pr=obj('compact')
    assert all(r['union_upper']<=LIMIT for r in pr['cases'])
    assert pr['cases'][1]['full_signal_cost']<pr['Mix_cost_floor']<costs['shared_total']<pr['B11_cost_floor']
    assert pr['Mix_beats_compact6_below']<pr['Mix_cannot_beat_compact6_above']<pr['second_field']
    strict=next(r for r in rows('strict_read') if float(r['eta'])==1)
    assert float(strict['C4_upper'])<cert['upper'][0]['rounded_up']
    for r in rows('focus_best'):
        full=sum(float(r[k]) for k in ('meter','decision','directions','temporary','selection',
                                       'logic','references','support','motion'))
        assert math.isclose(full,float(r['nominal']),rel_tol=1e-12)
        risks=[float(r[k]) for k in ('phase_read','final_read','saddle','pulse')]
        assert math.isclose(sum(risks),float(r['union']),rel_tol=1e-12)
        assert (r['ok']=='True')==(max(risks)<=LIMIT*1.000001)
        assert int(r['actuators'])+3==int(r['temporary_channels'])
    choices=base_focus()
    assert len(choices)==16
    assert min((float(r['nominal']),r['design']) for r in choices if float(r['union'])<=LIMIT)[1]=='BQ'
    j=obj('junction')
    bill=obj('junction_cost')
    assert j['passages']*2==Fraction(obj('lines')['degree_lower'])*j['minima']
    assert len(rows('junction_edges'))==256*9 and j['directed']==bill['actuators']==2302
    assert j['excess']==713 and j['genus']==179
    assert bill['lut4']==sum(int(r['copies'])*int(r['lut4']) for r in rows('junction_logic'))
    assert math.isclose(sum(bill['charges_before_motion'].values()),bill['subtotal_kBT'])
    for r in rows('junction_bill'):
        assert 0<=float(r['escape_lower'])<=float(r['escape_upper'])<=1
        if float(r['lam'])>=.01:assert float(r['escape_lower'])>LIMIT
        if float(r['lam'])>=1./3:assert float(r['escape_lower'])>.999999
        if float(r['lam'])<=.009:assert r['qualified_in_guide_model']=='True'
    assert [int(r['errors']) for r in rows('ember') if r['chip']=='2']==[0,0,2,75]
    assert 0<max(abs(float(x['z'])) for x in rows('importance'))<2.
    assert sum(int(r['verified_rup']) for r in rows('short_axes'))==180661
    assert abs(float(keyed('local_direct')['Sektor4']['passive_fraction'])-.29870806913575904)<1e-9
    assert 0<obj('strict')['binary_upper']<1<obj('strict')['C4_sine']
    for r in rows('duel'):
        full=sum(float(r[k]) for k in ('acquisition','drives','logic','references','support','push'))
        assert math.isclose(full,float(r['nominal']),rel_tol=1e-12)
        assert float(r['pin_total'])<=550.000001 and float(r['force_ratio'])<=1.000001
        assert float(r['saddle_hi'])>=float(r['saddle_lo'])>=0.
        assert (r['ok']=='True')==(max(float(r[k]) for k in ('saddle_hi','read','pulse'))<=LIMIT*1.000001)
    for r in rows('passage'):
        assert 0<=float(r['minimum_lo'])<=float(r['minimum_hi'])<=1
        assert 0<=float(r['saddle_lo'])<=float(r['saddle_hi'])<=1
    rng=np.random.default_rng(1408)
    tries=0
    for d in DESIGNS:
        ax,w,k=layout(d)
        for factor in [.9,1.,1.1]:
            scale=factor*sum(w)/11
            x,lb,opt=all_layouts(d,scale)
            assert abs(lb/opt-1.)<1e-8
            for spread in [.001,.05,.2,.7]:
                test=x*rng.lognormal(0,spread,size=(1000,len(x)))
                test*=11./(test@w[:,None])
                assert (inverse(test,scale*B0*test)@k).min()>=lb*(1.-1.e-10)
                tries+=len(test)
    err=max(absolute_mean(b,k,z) for b in [0.,1.,20.,42.,50.,110.] for k in [1,2] for z in [.5,1.])
    report=dict(semantic_checks=737280,legal_full_ports=1310720,symbolic_guard=2**41,
        local_raw_ports=40501248,local_transitions=479232,ring_ports=32768,netlists=142,
        focus_raw_ports=7667712,focus_transitions=2156544,clock_tours=12,
        junction_raw_per_tile=2**21,junction_hub=2**48,junction_legal=4096,
        implementation_runs=426,rup_steps=180661,spacing_challenges=tries,
        outer_pairs=cuts['endpoint_tests'],opposite_turns=cuts['opposite_turns'],
        material_witnesses=len(field['cases'])+len(rows('transition')),
        wave_rejections=len(front['failures']),two_field_bins=field['samples'],
        mean_integrals=24,mean_integral_max_relative=float('%.2g'%err))
    print(report)
    Path('results/audit.json').write_text(json.dumps(report,indent=2)+'\n')

def base_focus():
    return [r for r in rows('focus_best') if r['adaptive']=='False' and
            float(r['eta'])==1. and float(r['lam'])==1/3 and float(r['deg'])==0]

def table():
    logic=keyed('logic')
    standard=keyed('limits')
    main={r['design']:r for r in rows('physics') if r['rule']=='pin'}
    out=[]
    def add(protocol,d,l,read,hold,move,total,eta,lam,tick,term,union=''):
        out.append(dict(protocol=protocol,design=d,eta=eta,lambda_barrier=lam,
            tick_mean=tick,thresholds=l['sensors'],LUT4=l['lut4'],LC=l['packed'],
            p_read=read,p_stored=hold,p_motion=move,storage_event=term,
            p_event_upper=union,qualification='whole_event' if union else 'per_mechanism',
            passed=bool(total),model_cost_kBT=total))
    for d,x in standard.items():
        add('full',d,logic[d],x['fixed_08_read'],main[d]['hold'],main[d]['move'],
            x['fixed_08'],.8,0.,254/256,'Kramers')
    for r in rows('duel'):
        if r['adaptive']=='True' or float(r['angle']) or float(r['lam'])!=1/3:continue
        d=r['design']
        l=keyed('ring_logic')[d] if d=='Ring11' else logic['B11' if d=='Arc11' else d]
        add('equal_caps',d,l,r['read'],r['saddle_hi'],r['pulse'],r['total'],r['eta'],r['lam'],254/256,'saddle_upper')
    for r in rows('local_bill'):
        if r['adaptive']=='True' or float(r['lam']) or float(r['eta'])!=.8:continue
        d=r['design']
        add('local_all_pads',d,keyed('local_logic')[d],r['read'],r['hold'],r['move'],r['total'],r['eta'],0.,1.,'Kramers')
    for r in base_focus():
        l=dict(sensors=r['installed'],lut4=r['lut4'],packed=r['LC'])
        read=max(float(r['phase_read']),float(r['final_read']))
        total=r['nominal'] if float(r['union'])<=LIMIT else ''
        add('focus',r['design'],l,read,r['saddle'],r['pulse'],total,r['eta'],r['lam'],1.,'saddle_upper',r['union'])
    for r in rows('junction_bill'):
        if float(r['lam']) not in (0.,1/3) or float(r['length'])!=1:continue
        b=obj('junction_cost')
        l=dict(sensors=b['sense'],lut4=b['lut4'],packed=b['packed'])
        add('network_ideal_guide','Tube',l,r['read_upper'],r['escape_upper'],r['ideal_guide_move_upper'],
            r['eligible_subtotal_kBT'],1.,r['lam'],254/256,'saddle_upper')
    for r in rows('transition'):
        d=r['design']
        add('sine_k'+r['kappa'],d,logic[d],r['read_upper'],r['hold_upper'],r['motion_upper'],
            r['total'],r['eta'],1/3,254/256,'saddle_upper')
    for r in obj('compact')['cases']:
        d=r['design']
        add('shorter_full',d,logic[d],r['read_upper'],r['hold_upper'],r['move_upper'],
            r['full_signal_cost'],r['eta'],1/3,254/256,'saddle_upper',r['union_upper'])
    for r in obj('wavefront')['cases']:
        if r['design']=='Mix' and r['eta']==.8:
            base=next(t for t in obj('wave')['cases'] if t['shape']=='third')
            add('two_harmonics_shared','Mix',logic['Mix'],r['read_upper'],base['hold_upper'],
                base['move_upper'],obj('wave_cost')['shared_total'],r['eta'],1/3,
                254/256,'saddle_upper',r['union_upper'])
    assert len(out)==54
    export(out,'results/summary.csv')

if __name__=='__main__':check();table()
