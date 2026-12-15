"""Optional UI verification with Playwright and local Chromium.
Compares JavaScript estimates with precomputed Python results.
"""
from pathlib import Path
import csv,math,json,shutil
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    chrome=pw.chromium.launch(executable_path=shutil.which("chromium"),headless=True)
    for width in (1140,390,320):
        tab=chrome.new_page(viewport={'width':width,'height':940},offline=True)
        errors=[]
        tab.on('pageerror',lambda e: errors.append(str(e)))
        tab.set_content(Path('hmota.html').read_text())
        assert not errors,errors
        print(width, tab.inner_text('#score'))
        assert 'Mix' in tab.inner_text('#score')
        tab.screenshot(path='/tmp/hmota'+str(width)+'.png')
        tab.locator('#noise').scroll_into_view_if_needed()
        tab.evaluate("document.querySelector('#noise').scrollIntoView()")
        tab.screenshot(path='/tmp/noise'+str(width)+'.png')
        def check():
            assert tab.evaluate('document.documentElement.scrollWidth <= innerWidth'),tab.evaluate('document.documentElement.scrollWidth')
            assert not errors,errors
        check()
        tab.evaluate("document.getElementById('field').scrollIntoView()")
        tab.screenshot(path='/tmp/wave'+str(width)+'.png')
        assert 'Součet se vejde' in tab.inner_text('#waveResult')
        assert 'Šest prvků' in tab.inner_text('#wBill')
        for case in ('wSine','wLate','wTilt','wLoud'):
            tab.click('#'+case)
            assert 'Prokázané' in tab.inner_text('#waveResult')
            check()
        tab.click('#wBase')
        tab.click('#wCheap')
        assert 'Pět kruhů' in tab.inner_text('#wBill')
        for e in ('wSplit','wShared'):
            tab.click('#'+e)
            assert 'Šest prvků' in tab.inner_text('#wBill')
        for e,ans in [('kWeak','6'),('kStrong','5'),('kTen','5'),('kOriginal','5')]:
            tab.click('#'+e)
            assert tab.inner_text('#mGrid tbody tr:last-child td:last-child')==ans
            check()
        tab.evaluate("document.getElementById('wavePriceBox').parentElement.parentElement.scrollIntoView()")
        tab.screenshot(path='/tmp/material'+str(width)+'.png')
        if width==1140:
            with open('results/web_wave.json') as src: data=json.load(src)
            results=tab.evaluate('cases=>cases.map(c=>fieldCalc(...c.args))',data)
            assert len(results)==56
            for case,row in zip(data,results):
                for key,val in case['ref'].items():
                    assert math.isclose(row[key],val,rel_tol=1.e-7,abs_tol=1.e-23),(case['args'],key,row[key],val)
            corners=[(.89763,'11,6,11,6'),(.89764,'11,6,11,5'),(1.00412,'11,6,11,5'),
                (1.00413,'11,5,11,5'),(1.06829,'11,5,11,5'),(1.0683,'11,5,10,5'),
                (1.11605,'11,5,10,5'),(1.11606,'11,5,9–10,5'),(1.25108,'11,5,9–10,5'),
                (1.25109,'10,5,9–10,5'),(1.33488,'10,5,9–10,5'),(1.33489,'9–10,5,9–10,5')]
            assert tab.evaluate('v=>v.every(([x,val])=>materialMin(x).join()===val)',corners)
            print('wave comparisons',len(data),'four-way material checks',len(corners))
        for e in ('flex','offset','saddle','base'):
            tab.click('#'+e)
            check()
        tab.click('#pattern');tab.click('#tick')
        assert tab.evaluate('readAgenda()')==170
        tab.click('#empty');tab.click('#tick')
        assert tab.evaluate('recent')==-1
        tab.click('#agenda button:first-child')
        assert 'Obsazeno' in tab.locator('#lamp').inner_text()
        tab.click('#noise summary')
        tab.click('#breakTitle')
        for d in ('B11','C4','P3','P4','P8','C8','Rotor','Relief','Mix'):
            tab.select_option('#design',value=d)
            assert tab.locator('#atoms .atom.active').count()==0
            check()
        tab.click('#gridBtn')
        tab.click('#moveMark')
        tab.click('#moveTime')
        assert tab.locator('#mesh div').count()==256
        tab.evaluate("document.getElementById('reliefPanel').scrollIntoView()")
        tab.screenshot(path='/tmp/mesh'+str(width)+'.png')
        check()
        tab.evaluate("document.getElementById('routing').scrollIntoView()")
        tab.screenshot(path='/tmp/dial'+str(width)+'.png')
        assert 'Rotor' in tab.inner_text('#localScore')
        tab.click('#onePad')
        assert 'Sektor4' in tab.inner_text('#localScore')
        assert '29,87' in tab.inner_text('#contactMessage')
        check()
        tab.click('#brokenPad')
        assert 'Rotor' in tab.inner_text('#localScore')
        tab.click('#dialTick')
        assert 'výseč 4' in tab.inner_text('#direction').lower()
        tab.click('#dialFlip')
        assert tab.evaluate('paint')==21
        check()
        tab.evaluate("document.getElementById('duel').scrollIntoView()")
        tab.screenshot(path='/tmp/duel'+str(width)+'.png')
        assert 'C4' in tab.inner_text('#raceScore')
        assert 'uvnitř' in tab.inner_text('#raceCert')
        tab.click('#raceQuiet')
        assert '3,89' in tab.inner_text('#raceScore')
        assert 'uvnitř' not in tab.inner_text('#raceCert')
        tab.click('#raceBad')
        assert 'Arc11' in tab.inner_text('#raceScore')
        tab.click('#raceShort')
        assert 'Ring11' in tab.inner_text('#raceScore')
        tab.click('#raceBase')
        check()
        tab.evaluate("document.getElementById('bends').scrollIntoView()")
        tab.screenshot(path='/tmp/corners'+str(width)+'.png')
        assert 'Žádný' in tab.inner_text('#cornerResult')
        tab.click('#cornerOne')
        assert tab.locator('#cornerOptions .match').count()==4
        tab.click('#cornerNow')
        assert tab.evaluate('testAgenda===readAgenda()')
        tab.click('#cornerPair')
        assert tab.evaluate('testAgenda')==3
        tab.click('#cornerSlots button:first-child')
        assert tab.evaluate('testAgenda')==2
        check()
        tab.evaluate("document.getElementById('focus').scrollIntoView()")
        tab.screenshot(path='/tmp/focus'+str(width)+'.png')
        assert tab.evaluate('helixPath.join("")')=='01573264'
        assert tab.evaluate('''() => {for(let j=1;j<=8;j++){document.querySelector("#helixNext").click();
          if(helixIndex!==j%8)return false} return true}''')
        assert '1,11' in tab.inner_text('#focusWinner')
        tab.evaluate('document.getElementById("focusControls").scrollIntoView()')
        tab.screenshot(path='/tmp/matrix'+str(width)+'.png')
        for action,winner in [('Cheap','BB'),('Costly','QQ'),('Loss','QQ'),('Base','BQ')]:
            tab.click('#focus'+action)
            assert winner in tab.inner_text('#focusWinner')
            check()
        tab.click('[data-combo="AA"]')
        assert 'AA' in tab.inner_text('#focusDetail')
        tab.click('#focusBase')
        tab.evaluate("document.getElementById('workload').scrollIntoView()")
        tab.screenshot(path='/tmp/workload'+str(width)+'.png')
        assert '37,63' in tab.inner_text('#demandRanges')
        tab.click('#demandSwap')
        assert 'QQ' in tab.inner_text('#demandResult')
        tab.select_option('#demandPattern',value='bursts')
        assert 'BQ' in tab.inner_text('#demandResult')
        tab.click('#demandOften')
        assert '9,66' in tab.inner_text('#demandResult')
        tab.select_option('#demandLam',value='2')
        assert 'BB' in tab.inner_text('#demandResult')
        tab.click('#demandBase')
        if width==1140:
            with open('results/demand_cases.csv') as src: data=list(csv.DictReader(src))
            samples=tab.evaluate('xs=>xs.map(t=>demandRank(+t.lam===0?0:+t.lam===1?2:1,t.mode,+t.p))',data)
            for x,t in zip(samples,data):
                assert x['key']==t['winner']
                assert math.isclose(x['fee'],float(t[t['winner']]),rel_tol=1.e-11)
                assert math.isclose(x['gain'],float(t['gain_vs_BB']),abs_tol=1.e-11)
            print('63 workload comparisons')
        check()
        tab.evaluate("document.getElementById('particle').scrollIntoView()")
        tab.screenshot(path='/tmp/particle'+str(width)+'.png')
        assert '10 sousedů' in tab.inner_text('#starResult')
        assert 'selže' in tab.inner_text('#starBill')
        for action,count in [('Alt',9),('Empty',8),('Pair',10)]:
            tab.click('#star'+action)
            assert str(count)+' sousedů' in tab.inner_text('#starResult')
        tab.click('#starTick')
        assert tab.evaluate('starSite===129')
        tab.click('#starEdit button:first-child')
        assert tab.evaluate('starSite===128')
        for a in ('0','1'):
            tab.select_option('#starLength',value=a)
            for action,phrase in [('Zero','vyhoví'),('Tight','vyhoví'),('Fail','selže'),('Third','selže')]:
                tab.click('#star'+action)
                assert phrase in tab.inner_text('#starBill')
                check()
        if width==1140:
            with open('results/junction_thermal.csv') as src: data=list(csv.DictReader(src))
            samples=tab.evaluate('xs=>xs.map(v=>starCalc(+v.length,+v.lam))',data)
            for x,t in zip(samples,data):
                for k,r in [('lo','escape_lower'),('hi','escape_upper'),('beta','beta')]:
                    assert math.isclose(x[k],float(t[r]),rel_tol=1.e-10),(x,t)
            with open('results/junction_edges.csv') as src: data=list(csv.DictReader(src))
            assert tab.evaluate('xs=>xs.every(v=>nextJunction(+v.source,+v.command)===+v.target)',data)
            sizes=tab.evaluate('Array.from({length:256},(_,i)=>starNeighbors(i).length)')
            assert [sizes.count(j) for j in (8,9,10)]==[2,2,252]
            print('junction 2304 commands + 256 degrees + 18 escape comparisons')
        if width==1140:
            with open('results/web_focus.json') as src: cases=json.load(src)
            results=tab.evaluate('cases=>cases.map(c=>Object.fromEntries(Object.entries(focusData(...c.args)).map(([k,x])=>[k,[x.price,x.risk,x.ok]])))',cases)
            for c,rr in zip(cases,results):
                for key,(pr,risk,ok) in rr.items():
                    a,b,d=c['target'][key]
                    assert math.isclose(pr,a,rel_tol=1.e-10) and math.isclose(b,risk,rel_tol=1.e-7,abs_tol=1.e-18) and d==ok,(key,c['args'],pr,a,risk,b)
            print('focused comparisons',len(cases)*16)
            corners=tab.evaluate('Array.from({length:256},(_,x)=>x).filter(x=>cornerWitness(x).forced)')
            assert corners==json.loads(Path('results/five.json').read_text())['witnesses']
            print('square witnesses',len(corners))
            with open('results/web_duel.json') as src: cases=json.load(src)
            results=tab.evaluate('cases=>cases.map(c=>raceResult(...c.args).map(x=>[x.ok,x.read,x.total,x.exposure]))',cases)
            for c,rr in zip(cases,results):
                for (ok,read,total,exposure),val in zip(rr,c['expected']):
                    assert ok==val['ok'],(c,rr)
                    assert math.isclose(read,val['read'],rel_tol=1.e-6,abs_tol=1.e-19)
                    if ok:assert math.isclose(total,val['total'],rel_tol=1.e-8)
                    assert math.isclose(exposure,val['exposure'],rel_tol=1.e-8)
            print('strict comparisons',len(cases)*4)
            with open('results/web_local.json') as src: cases=json.load(src)
            results=tab.evaluate('refs=>refs.map(c=>localKeys.map(k=>contact(k,c.opt)))',cases)
            for c,rr in zip(cases,results):
                for obs,val in zip(rr,c['target']):
                    assert obs['key']==val['key'] and obs['ok']==val['ok'],(obs,val)
                    if obs['ok']:assert math.isclose(obs['total'],val['total'],rel_tol=1.e-10)
                    if val['obs'] is not None:
                        assert math.isclose(obs['obs'],val['obs'],rel_tol=1.e-6,abs_tol=1.e-19)
            print('local cost cross checks',len(cases)*10)
            with open('results/web_checks.json') as src: cases=json.load(src)
            results=tab.evaluate('refs=>refs.map(c=>keys.map(k=>estimate(k,c.opt)))',cases)
            for c,rr in zip(cases,results):
                for i,(r,ref) in enumerate(zip(rr,c['expect'])):
                    assert ref['qualifies']==r['good'],(r,ref)
                    for a,b in [('escape','hold_p'),('obs','read_p'),('act','move_p'),('total','total')]:
                        if not ref['qualifies'] and a=='total':continue
                        if not math.isclose(r[a],ref[b],rel_tol=3.e-5,abs_tol=1.e-19):
                            raise ValueError([i,c['opt'],a,r[a],ref[b]])
            print('price cross checks',len(cases)*9)
            print('event sweep',tab.evaluate('''() => {
              let n=0;
              for (let k of keys) {
                $('design').value=k;
                for(let code=0;code<256;code++){
                  for(let t=0;t<(k==="Relief"?16:D[k].tour.length);t++){
                    for(let a=0;a<9;a++){
                      setup(code);
                      for(let j=0;j<t;j++)step(8);
                      let x=readAgenda(),old=coords.slice();
                      step(a);
                      let y=readAgenda();
                      if(y!==(a===8?((x>>1)|((x&1)<<7)):x^(1<<a)))throw Error(k+' successor');
                      let inc=coords.reduce((s,c,i)=>s+(c!==old[i]),0);
                      if(inc!==Number(x!==y))throw Error(k+' simultaneous moves');
                      n++;
                    }
                  }
                }
              }
              return n;
            }'''))
        tab.close()
    chrome.close()
