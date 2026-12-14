"""Offline behavior checks for the deliverable, using Chromium via Playwright."""
from itertools import product
from pathlib import Path
import math
import shutil
import sys
import re
from playwright.sync_api import sync_playwright
import build

ROOT = build.BASE
sys.path.insert(0,str(ROOT/'noise/local/grid'))
from validate import encode

JS = r'''(fn) => {
 const el = (id) => document.getElementById(id);
 const pick = (id,value) => {
   el(id).value = String(value);
   el(id).dispatchEvent(new Event('input',{bubbles:true}));
 };
 const text = id=>el(id).textContent;
 const all = sel=>Array.from(document.querySelectorAll(sel));
 const num = s=>Number(s.replace(/\s/g,"").replace(",",".").replace(/[^0-9.\-]/g,""));
 const opts = id=>Array.from(el(id).options,o=>o.value);
'''
# Each script body below has a single argument with test inputs.
def invoke(page,code,*values):
    return page.evaluate(JS+code+'}', list(values))


def test_words(p):
    _,_,book=build.channel()
    keys=[list(range(9)) for _ in range(512)]
    stack=[7 | (6<<3) | (3<<6)]
    path=[]
    while stack:
        x=stack[-1]
        if keys[x]:
            stack.append(x^(1<<keys[x].pop()))
        else:
            path.append(stack.pop())
    path.reverse()
    edges=list(zip(path,path[1:]))
    assert len(edges)==len(set(edges))==4608 and path[-1]==path[0]
    assert all((u^v).bit_count()==1 for u,v in edges)
    obs=invoke(p,'''
      const read = ()=>all("#digits b").map(b=>+b.textContent+(b.parentNode.classList.contains("on")?10:0));
      const data=[read()];
      for(const i of fn[0]){
        el("v"+Math.floor(i/3)+i%3).click();
        data.push(read());
      }
      return data;
    ''',[(a^b).bit_length()-1 for a,b in edges])
    assert len(obs)==4609
    old=None
    for raw,shown in zip(path,obs):
        people=[(raw>>shift)&7 for shift in (0,3,6)]
        expected=encode(book,people)+(people.count(7),)
        mask=[old is not None and x!=old[j] for j,x in enumerate(expected)]
        assert old is None or 1<=sum(mask)<=2
        assert [x+10*int(flag) for x,flag in zip(expected,mask)]==shown
        old=expected
    print('grid: all 512 states, 4,608 distinct directed edits, every changed marker')


def test_cuts(p):
    jobs,limits=build.calendar()
    obs=invoke(p,'''
      const cuts=[];
      for(const scenario of opts("scenario")){
        pick("scenario",scenario);
        for(let i=0;i<=Number(el("stage").max);i++){
          pick("stage",i);
          const hex=all("#dump code").map(x=>x.textContent).join("").replaceAll(" ","").toLowerCase();
          cuts.push([scenario,i,hex,text("survival"),all(".meeting time").map(x=>x.textContent),
                all(".meeting small").map(x=>x.textContent),el("prev").disabled,el("next").disabled]);
        }
      }
      const bounds=[];
      for(const k of opts("transaction"))for(const i of opts("atomic")){
        pick("transaction",k);pick("atomic",i);bounds.push([+k,+i,text("persistentMin")]);
      }
      return [cuts,bounds];
    ''')
    def stamp(n):
        return f'{n//60:02}:{n%60:02}'
    assert len(obs[0])==sum(map(len,jobs.values()))==30
    rejected,stale=[],[]
    for name,i,hexword,status,times,rooms,start,end in obs[0]:
        assert start==(i==0) and end==(i+1==len(jobs[name]))
        assert jobs[name][i]==hexword
        try:
            rows=build.recover(bytes.fromhex(hexword))[0]
        except ValueError:
            rejected.append((name,i))
            assert not times and not rooms and status=='Odmítnuto'
        else:
            assert [stamp(a)+'–'+stamp(b) for a,b,_,_ in rows]==times
            assert [f'Formát {v} · místnost {r}' for _,_,v,r in rows]==rooms
            if rows[1][0]==690:
                stale.append((name,i))
                assert status=='Chybná schůzka'
    assert rejected==[('early',2),('early',3)] and stale==[('early',1)]
    assert len(obs[1])==21
    for k,i,label in obs[1]:
        assert int(re.search(r'\d+',label)[0])==limits[k][i]
    print('restart: 30 steps, 13-byte images, 2 refusals, 1 stale lunch, 21 bounds')


def test_science(p):
    refs,_=build.scale()
    data=invoke(p,'''
      const scale=[],states=[],noise=[];
      for(const n of opts("size"))for(const kind of opts("layout")){
        pick("size",n);pick("layout",kind);
        scale.push([+n,kind,num(text("ratio")),num(text("chunk0")),num(text("chunk1")),
          all("#dots .dot").length,all("#pairs tr").flatMap(row=>[...row.cells].slice(1).map(x=>num(x.textContent)))]);
      }
      for(const n of opts("people"))for(const h of opts("horizon")){
        pick("people",n);pick("horizon",h);
        states.push([+n,+h,num(text("storage")),...all("#probeBars b").map(x=>num(x.textContent))]);
      }
      for(let d=0;d<=9;d++){
         pick("noise",d);
         noise.push([num(text("alphabet")),all("#channels .band").map(e=>[...e.querySelectorAll("i")].map(x=>x.classList.contains("yes")))]);
      }
      return [scale,states,noise];
    ''')
    assert list(map(len,data))==[20,45,10]
    for n,kind,ratio,c0,c1,dots,table in data[0]:
        ref=refs[n][kind]
        assert math.isclose(ratio,ref['quartiles'][1],abs_tol=.00501)
        assert [c0,c1]==ref['chunks'] and len(table)==dots==27
        assert all(abs(table[(i%9)*3+i//9]-x)<=.000501 for i,x in enumerate(ref['values']))
    for n,h,b,q0,q1 in data[1]:
        assert b==([n+1,pow(5,n),pow(8,n)][h]-1).bit_length()
        assert q0==3*n and q1==n.bit_length()
    for radius,(size,rows) in enumerate(data[2]):
        support=build.union(radius)
        assert size==len(rows)==len(build.cover(support))
        assert all(any(row==list(map(bool,s)) for s in support) for row in rows)
        assert all(sum(items)<=1 for items in zip(*rows))
    print('models: 20 address comparisons, 540 paired ratios, 45 horizons, 10 support radii')


def test_measures(p):
    addresses=sorted({4096*b+i for b in range(8) for i in [*range(16),4095]})
    energy,circuits,invalid=invoke(p,'''
      const energy=[],circuits=[],invalid=[];
      for(const cpu of opts("platform")){
        pick("platform",cpu);
        for(const a of opts("thA"))for(const b of opts("thB"))for(const u of opts("unit")){
          pick("thA",a);pick("thB",b);pick("unit",u);
          energy.push([cpu,+a,+b,+u,all("#wattbars .metric b").map(x=>num(x.textContent)),
                       el("comparePower").classList.contains("warn")]);
        }
      }
      for(const x of ["",1.5,-1,32768]){
        pick("person",x);
        invalid.push([el("person").validity.valid,el("banks").getAttribute("role"),text("active")]);
      }
      for(const w of opts("variant")){
        pick("variant",w);
        for(const x of fn[0]){
          pick("person",x);
          circuits.push([w,x,el("person").validity.valid,
            all("#banks i").flatMap((t,i)=>t.classList.contains("on")?[i]:[]),
            all("#chipbars .metric b").map(b=>num(b.textContent))]);
        }
      }
      return [energy,circuits,invalid];
    ''',addresses)
    energy_data=build.energy()
    assert len(energy)==2*sum(len(g)**2 for g in energy_data.values())
    for name,a,b,off,vals,warning in energy:
        g=energy_data[name]
        ref=[g[t][j] for j in [off,off+1] for t in (a,b)]
        assert len(vals)==4 and all(abs(x-y)<=.000501 for x,y in zip(vals,ref))
        assert warning==((ref[0]-ref[1])*(ref[2]-ref[3])<0)
    assert invalid==[[False,'alert','–']]*4
    stats=build.fpga()
    assert len(circuits)==len(addresses)*6
    for w,x,valid,blocks,bars in circuits:
        assert valid and bars==stats[w][:3]
        bank=3*(x//4096)
        if w=='flat':
            correct=list(range(24))
        elif w=='banked':
            correct=[bank+i for i in range(3)]
        else:
            correct=sorted({bank+((3*x+i)//int(w))%3 for i in range(3)})
        assert blocks==correct,(w,x,blocks,correct)
    print(f'physical evidence: {len(energy)} ordered comparisons and units, {len(circuits)} circuit selections, 4 invalid inputs')


def layout(p):
    pages=('adresy','stav','vypadek','sum','obvod','energie')
    for mode,width in product(('light','dark'),(320,390,680,681,820,821,1220)):
        p.emulate_media(color_scheme=mode)
        p.set_viewport_size(dict(width=width,height=950))
        for key in pages:
            p.locator(f'nav a[href="#{key}"]').click(timeout=2500)
            p.locator('#'+key).wait_for(state='visible',timeout=2000)
            ext=invoke(p,'''
              const section=all("section:not([hidden])");
              all("details").forEach(d=>d.open=true);
              return [section.length,el(fn[0]).hidden,document.documentElement.scrollWidth,
                      document.documentElement.clientWidth,all("nav [aria-current]").length];
            ''',key)
            assert ext[0:2]==[1,False] and ext[2]==ext[3] and ext[4]==1,(mode,width,key,ext)
    p.locator('nav a[href="#vypadek"]').press('Enter')
    p.locator('#scenario').select_option('time')
    p.locator('#stage').press('End')
    assert p.locator('#survival').inner_text()=='Oběd v 12:00'
    p.locator('#prev').press('Enter')
    assert p.locator('#survival').inner_text()=='Oběd v 13:15'
    print('layout: 84 views, light and dark, details open, 320–1220 CSS pixels, keyboard steps')


if __name__=='__main__':
    if not __debug__:
        sys.exit('Run without -O')
    source=(ROOT/'laborator.html').read_text()
    assert build.render()==source
    bad=[]
    with sync_playwright() as pw:
        with pw.chromium.launch(headless=True,executable_path=shutil.which('chromium')) as browser:
            print('Chromium',browser.version)
            p=browser.new_page()
            p.on('pageerror',lambda e:bad.append(str(e)))
            p.on('request',lambda r:bad.append(r.url))
            p.route('**/*',lambda route:route.abort())
            p.set_content(source)
            for path in p.locator('a[data-path]').evaluate_all('(links)=>links.map(a=>a.dataset.path)'):
                assert (ROOT/path).exists()
            layout(p)
            test_cuts(p)
            test_words(p)
            test_science(p)
            test_measures(p)
            assert not bad,bad
    print('PASS: offline, no network requests or uncaught JS errors')
