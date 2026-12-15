"""One portable HTML document without network access or external libraries."""
from pathlib import Path
import csv,json
from scipy.special import roots_legendre
from geometry import DESIGNS, axes, length
from channel import weight
from physics import motion_profile,profiles,work
from billing import PRICE
from local_lab import local_table
from duel_lab import constants
from focus_lab import table as focus_table
def rows(s):
    with open('results/'+s+'.csv') as f:return list(csv.DictReader(f))

def demand():
    laws=rows('demand')
    ranges=rows('demand_ranges')
    data=[]
    for lam in [0.,1/3,1.]:
        cards=[]
        for r in laws:
            if float(r['lam'])!=lam or float(r['event_bound'])>1e-9:continue
            cards.append([r['design'],int(r['tour']),*(float(r[k]) for k in ('fee0','fee_p','fee_u'))])
        cuts=[[v['mode'],float(v['lo']),float(v['hi']),v['design'],int(v['tour'])] for v in ranges if float(v['lam'])==lam]
        data.append(dict(candidates=cards,ranges=cuts))
    return data

def wave():
    read=lambda key:json.loads(Path('results/'+key+'.json').read_text())
    a=read('wave')
    corner=read('wavefront')
    return dict(cert=next(c['union_upper'] for c in corner['cases'] if c['design']=='Mix' and c['eta']==.8),
        quiet=next(c['union_upper'] for c in a['cases'] if c['shape']=='third'),
        fail=corner['failures'],sine=a['sine_equal_spacing_lower'],budget=read('compact'))

def build():
    meta={}
    for d,r,m in zip(DESIGNS,rows('logic'),rows('geometry')):
        assert d==r['design']==m['design']
        meta[d]=dict(axes=axes(d),marks=length(d),tour=DESIGNS[d][2] if d!='Relief' else [],
                     loaded=float(r['avg_loaded']),lc=int(r['packed']),lut=int(r['lut4']),
                     senses=int(r['sensors']),checks=int(m['checks']),W=weight(d),
                     panel=[x for x,p in profiles(d)],drive={a:work(d,a) for a in axes(d)},
                     motion=[[a,k,v] for (a,k),v in motion_profile(d).items()])
    n,w=roots_legendre(64)
    blob=json.dumps(dict(items=meta,wave=wave(),demand=demand(),star=json.loads(Path('results/junction.json').read_text()),focus=focus_table(),local=local_table(),duel=constants(),relief=[[int(r[k]) for k in ['phase','mark','edit','tick']] for r in rows('relief')],nodes=list((1+n)/4),weights=list(w/4),price=PRICE,
                        ember=rows('ember')[4:]),separators=(',',':'),ensure_ascii=False)
    template=Path('template.html').read_text()
    template=template.replace('@@ROUTE@@',Path('route.html').read_text()).replace('@@ROUTEJS@@',Path('route.js').read_text())
    template=template.replace('@@DUEL@@',Path('duel.html').read_text()).replace('@@DUELJS@@',Path('duel.js').read_text())
    template=template.replace('@@CORNERS@@',Path('corners.html').read_text()).replace('@@CORNERSJS@@',Path('corners.js').read_text())
    template=template.replace('@@FOCUS@@',Path('focus.html').read_text()).replace('@@FOCUSJS@@',Path('focus.js').read_text())
    template=template.replace('@@JUNCTION@@',Path('junction.html').read_text()).replace('@@JUNCTIONJS@@',Path('junction.js').read_text())
    template=template.replace('@@DEMAND@@',Path('demand.html').read_text()).replace('@@DEMANDJS@@',Path('demand.js').read_text())
    template=template.replace('@@WAVE@@',Path('wave.html').read_text()).replace('@@WAVEJS@@',Path('wave.js').read_text())
    assert template.count('@@DATA@@')==1
    Path('hmota.html').write_text(template.replace('@@DATA@@',blob))
if __name__=='__main__':build()
