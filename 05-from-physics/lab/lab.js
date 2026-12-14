'use strict';
(() => {
const data=JSON.parse(document.getElementById('data').textContent);
const $=id=>document.getElementById(id);
const set=(id,x)=>{$(id).textContent=x;};
const html=(id,x)=>{$(id).innerHTML=x;};
const on=(ids,fn,type='input')=>ids.split(' ').forEach(id=>$(id).addEventListener(type,fn));
const options=(id,records,value)=>{
  $(id).replaceChildren(...records.map(([x,v])=>new Option(v,String(x))));
  $(id).value=String(value);
};
const formats=new Map();
function fmt(n,p=0) {
  if(!formats.has(p))formats.set(p,new Intl.NumberFormat('cs-CZ',{minimumFractionDigits:p,maximumFractionDigits:p}));
  return formats.get(p).format(n);
}
const pct=n=>(n>0?'+':'')+fmt(100*n,1)+' %';
const num=id=>Number($(id).value);
const scaleLabel=['Vedle sebe','Rozptýleně'];
const assert=(ok,msg)=>{if(!ok)throw new Error(msg);};
const repo='https://github.com/jrohcz/lets-break-computer-science/tree/main/05-from-physics/';
for(const a of document.querySelectorAll('a[data-path]')) {
  a.href=(a.dataset.path.endsWith('.md')?repo.replace('/tree/','/blob/'):repo)+a.dataset.path;
  a.target='_blank';a.rel='noopener';
}
function bar(label,value,max,tag='',suffix='',p=0) {
  const ratio=100*value/max;
  return '<div class="metric"><div class="topline"><span>'+label+'</span><b>'+fmt(value,p)+suffix+
    '</b></div><div class="track" aria-hidden="true"><i class="'+tag+'" style="width:'+ratio+
    '%"></i></div></div>';
}
function addressMap(n,kind,scatter) {
  const canvas=$('map'+scatter);
  const c=canvas.getContext('2d');
  const css=getComputedStyle(document.documentElement);
  const length={byte:n,pair:n/2,dense:3*n/8+1,word:Math.ceil(n/21)*8}[kind];
  const pixels=new Uint8Array(512);
  for(let i=0;i<32768;i++) {
    const person=scatter?(Math.imul(i,0x9e3779b1)&(n-1)):i;
    const pos=kind==='byte'?person:kind==='pair'?person>>1:kind==='dense'?(3*person)>>3:Math.floor(person/21)*8;
    const last=pos+(kind==='dense'?1:kind==='word'?7:0);
    for(let b=Math.floor(pos*512/length);b<=Math.floor(last*512/length);b++)pixels[b]=1;
  }
  canvas.setAttribute('aria-label',scaleLabel[scatter]+'. Aktivní záznamy zasahují '+pixels.reduce((x,y)=>x+y)+' z 512 částí pole.');
  c.clearRect(0,0,640,80);
  const colors=['--soft',scatter?'--amber':'--green'].map(key=>css.getPropertyValue(key).trim());
  for(let i=0;i<512;i++) {
    c.fillStyle=colors[pixels[i]];
    c.fillRect(10*(i%64),10*Math.floor(i/64),8.65,8.65);
  }
}
function addresses() {
  const n=num('size'), layout=$('layout').value;
  const row=data.scale[n][layout];
  const [a,b,c]=row.quartiles;
  set('ratio',fmt(b,2)+'×');
  set('range','Prostřední polovina poměrů od '+fmt(a,2)+'× do '+fmt(c,2)+'×.');
  for(let j=0;j<2;j++) {
    set('chunk'+j,fmt(row.chunks[j])+' bloků');
    addressMap(n,layout,j);
  }
  const v=row.values;
  set('timing','Mediány času na příkaz jsou '+fmt(row.ns[0],3)+' ns při uložení vedle sebe a '+
      fmt(row.ns[1],3)+' ns při rozptýlení. Medián poměrů se může lišit od poměru mediánů.');
  html('pairs',Array.from({length:9},(_,i)=>'<tr><td>'+(i+1)+'</td>'+
    [0,9,18].map(j=>'<td>'+fmt(v[i+j],3)+'×</td>').join('')+'</tr>').join(''));
  set('wins','Pomalejší v '+v.filter(x=>x>1).length+' z 27 běhů');
  const lo=Math.min(-1,Math.floor(Math.log2(Math.min(...v))));
  const hi=Math.max(1,Math.ceil(Math.log2(Math.max(...v))));
  const pos=x=>100*(x-lo)/(hi-lo);
  const marks=new Set([lo,0,hi]);
  if(hi>3)marks.add(Math.floor(hi/2));
  if(lo< -3)marks.add(Math.ceil(lo/2));
  let lines='';
  for(const x of marks) {
    const label=x<0?'1/'+(2**(-x))+'×':(2**x)+'×';
    lines+='<span class="guide '+(!x?'mid':'')+'" style="left:'+pos(x)+'%"><i>'+label+'</i></span>';
  }
  for(const [i,x] of v.entries()) {
    lines+='<span class="dot '+(x<1?'before':'')+'" style="left:'+pos(Math.log2(x))+'%;top:'+
      (15+Math.floor(i/9)*25+((i%3)-1)*6)+'px" title="Sada '+(1+Math.floor(i/9))+', běh '+
      (1+i%9)+' · '+fmt(x,3)+'×"></span>';
  }
  html('dots',lines);
  $('dots').setAttribute('aria-label','Poměry časů ve třech sadách po devíti bězích. '+v.map(x=>fmt(x,3)).join(', '));
}
options('size',Object.keys(data.scale).map(x=>[x,fmt(x)]),134217728);
html('pages',data.pages.map(([x,y,z],i)=>'<tr><td>'+'ABCD'[i]+'</td><td>'+fmt(x)+'</td><td>'+fmt(y)+'</td><td>'+fmt(z,3)+'</td></tr>').join(''));
on('size layout',addresses);
window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change',addresses);
addresses();

function state() {
  const n=num('people'), h=num('horizon'), q=Math.log2(n)+1;
  const bits=[q,(5n**BigInt(n)-1n).toString(2).length,n*3][h];
  set('storage',fmt(bits));
  set('bitUnit',(bits<5?'bity':'bitů')+' v nejmenší možné paměti');
  set('worlds',['Možných odpovědí je '+fmt(n+1)+'.','Počet rozlišitelných stavů je 5 na '+fmt(n)+'.','Počet rozlišitelných stavů je 8 na '+fmt(n)+'.'][h]);
  set('whyTitle',['Stačí výsledek','Pět případů na člověka','Je potřeba rozlišit každou trojici'][h]);
  set('why',[
    'Když už nic nezměníme, všechny seznamy se stejným počtem vedou ke stejné odpovědi.',
    'U každého člověka stačí vědět, zda už vyhovuje, zda chybí právě A, B nebo C, anebo zda chybí aspoň dvě podmínky.',
    'Když se dva záznamy liší v jednom příznaku, nastav zbývající dva na ano. Rozdíl ve výsledku prozradí původní příznak.'][h]);
  const labels=[n===2?['0','1','2']:['0','1','…',fmt(n)],['ABC','–BC','A–C','AB–','chybí ≥ 2'],['000','001','010','011','100','101','110','111']][h];
  html('classes',labels.map(x=>'<span class="disp">'+x+'</span>').join(''));
  html('probeBars',bar('Paměť '+fmt(3*n)+' bitů',3*n,3*n,'',' čtení')+
       bar('Paměť '+fmt(3*n+1)+' bitů',q,3*n,'alt',' čtení'));
  set('bitNote','Jeden bit navíc umožní zkrátit nejhorší dotaz z '+fmt(3*n)+' čtení na '+fmt(q)+
    '. Délka dotazu sama o sobě neudává rychlost změny ani spotřebu čipu.');
}
options('people',Array.from({length:15},(_,j)=>[2**(j+1),fmt(2**(j+1))]),32768);
on('people horizon',state);state();

const time=m=>String(Math.floor(m/60)).padStart(2,'0')+':'+String(m%60).padStart(2,'0');
function readSlot(bytes) {
  let x=bytes[0]+256*bytes[1]+65536*bytes[2];
  if(x.toString(2).split('1').length%2===0)return null;
  let a,b,v,room;
  if((x>>22)&1) {
    v=2;room=(x>>20)&3;
    const rank=x&0xfffff;
    b=Math.floor((Math.sqrt(1+8*rank)+1)/2);a=rank-b*(b-1)/2;
  } else {
    v=1;room=0;a=x&2047;b=(x>>11)&2047;
  }
  return 0<=a&&a<b&&b<=1439?{a,b,v,room}:null;
}
function decode(s) {
  const bytes=s.match(/../g).map(x=>parseInt(x,16));
  const mask=bytes[0]&7;
  const spare=(mask&3)^((mask&4)?3:0);
  const raw=Array.from({length:4},(_,i)=>readSlot(bytes.slice(3*i+1,3*i+4)));
  const events=raw.filter((_,i)=>i!==spare).sort((a,b)=>(a?.a||0)-(b?.a||0));
  const good=(bytes[0]&248)===168 && events.every((e,i)=>e&&(!i||events[i-1].b<=e.a));
  return {events,spare,mask,good};
}
function stage() {
  const mode=$('scenario').value,stream=data.cuts[mode],step=num('stage'),phase=step%5;
  const word=stream[step],before=stream[step-1]||word;
  const {events,spare,mask,good}=decode(word);
  const broken=mode==='early'&&phase>0&&phase<4;
  const actions=mode==='early'?['Před zápisem','Předčasné potvrzení','První bajt dat','Druhý bajt dat','Třetí bajt dat']:
    ['Před zápisem','První bajt dat','Druhý bajt dat','Třetí bajt dat','Potvrzení jediným bitem'];
  set('stageTag',(step+1)+' / '+stream.length);
  const phaseInfo=(mode==='migrate'?'Záznam '+(1+Math.floor(step/5))+' · ':'')+actions[phase];
  set('cutlabel',phaseInfo);
  $('stage').setAttribute('aria-valuetext',phaseInfo);
  $('next').disabled=step===stream.length-1;$('prev').disabled=step===0;
  let htmlCode='';
  for(let i=-1;i<4;i++) {
    const a=i===-1?0:2+i*6,b=i===-1?2:a+6,x=word.slice(a,b);
    const changed=x!==before.slice(a,b);
    htmlCode+='<div class="block '+(i===spare?'spare':i<0?'selected':'')+(changed?' changed':'')+'">'+
      '<small>'+(i<0?'Výběr':'Místo '+'ABCD'[i])+'</small><code>'+x.match(/../g).join(' ').toUpperCase()+
      '</code><small>'+(i===spare?'Přeskočit':i<0?'1 bajt':'Přečíst')+'</small></div>';
  }
  html('dump',htmlCode);
  set('decoder','Bity výběru '+mask.toString(2).padStart(3,'0')+' vyřazují místo '+'ABCD'[spare]+
      '. Podtržení označuje změněnou část oproti předchozímu kroku.');
  const msg=!good?'Odmítnuto':broken?'Chybná schůzka':mode==='migrate'?'Verze '+events.map(e=>e.v).join(''):
    mode==='room'?'Místnost '+events[1].room:'Oběd v '+time(events[1].a);
  set('survival',msg);
  $('survival').className=broken||!good?'warn':'';
  set('cutExplain',!good?'Vybraná data neprošla kontrolou. Kalendář zastaví start.':
    broken?'Potvrzení přišlo moc brzy. Přes kontrolu prošel údaj, který nebyl původní ani požadovaný.':
    mode==='migrate'?'Každý potvrzený záznam se dá přečíst. Převod lze po restartu dokončit.':
    phase===4?'Nový záznam je úplný. Původní místo se stalo rezervou.':'Rozpracovaná data na rezervním místě se při startu přeskočí.');
  html('schedule',good?events.map((e,j)=>'<div class="meeting"><span>'+['Porada','Oběd s Evou','Telefonát s Janem'][j]+
    '</span><time>'+time(e.a)+'–'+time(e.b)+'</time><small>Formát '+e.v+' · místnost '+e.room+'</small></div>').join(''):
    '<p class="note warn">Zobrazení rozvrhu by nebylo bezpečné.</p>');
}
function scenario() {
  const sel=$('stage');sel.max=data.cuts[$('scenario').value].length-1;
  sel.value=({time:3,room:4,migrate:9,early:1})[$('scenario').value];stage();
}
function bound() {
  const min=data.limits[$('transaction').value][num('atomic')];
  set('persistentMin','Pro zvolenou záruku potřebuješ nejméně '+fmt(min)+' bitů trvalého stavu. '+
    'Bez požadavku na obnovu rozvrhů s oběma formáty vychází 61 bitů.');
}
options('atomic',[1,2,4,8,16,32,64].map((v,i)=>[i,v+(v===1?' bit':v<5?' bity':' bitů')]),0);
on('transaction atomic',bound);
on('scenario',scenario);on('stage',stage);
on('prev',()=>{$('stage').stepDown();stage();},'click');
on('next',()=>{$('stage').stepUp();stage();},'click');
scenario();bound();

let triples=[7,6,3];
const names=['Ada','Bára','Cyril'], labels=['Čas','Doklad','Místo'];
const exact=[7,3,5,6], remainder=[0,1,2,4];
function encode(values) {
  const [a,b,w]=values;
  const pair=(x,t)=>exact.includes(x)?[data.grid.grid[w][t],exact.indexOf(x)]:data.grid.extra[w][t][remainder.indexOf(x)];
  return [...pair(a,0),...pair(b,1),values.filter(x=>x===7).length];
}
function flags(previous) {
  const code=encode(triples);
  for(const [i,t] of triples.entries())for(let j=0;j<3;j++) {
    const button=$('v'+i+j),yes=((t>>j)&1)!==0;
    button.setAttribute('aria-pressed',String(yes));
    button.textContent=yes?'Ano':'Ne';
  }
  let diff=0;
  html('digits',code.map((x,j)=>{
    const changed=previous&&previous[j]!==x;
    if(changed)diff++;
    return '<div class="'+(changed?'on':'')+'"><small>'+(j===4?'Počet':'D'+(j+1))+'</small><b>'+
      x+'</b><small>'+(changed?previous[j]+' → '+x:'·')+'</small></div>';
  }).join(''));
  if(previous)assert(diff>=1&&diff<=2,'Chyba kódu pro tři osoby');
  set('flips',previous?(diff===1?'Změnila se jedna pozice.':'Změnily se dvě pozice.'):'Čtyři pozice pro data a jedna pro počet.');
}
html('flags','<div></div>'+labels.map(s=>'<span class="disp">'+s+'</span>').join('')+
  names.map((s,i)=>'<strong>'+s+'</strong>'+labels.map((v,j)=>'<button aria-label="'+s+', '+v+
    '" id="v'+i+j+'"></button>').join('')).join(''));
for(let i=0;i<3;i++)for(let j=0;j<3;j++)on('v'+i+j,()=>{
  const old=encode(triples);triples[i]^=1<<j;flags(old);
},'click');
function channel() {
  const r=num('noise'), [targets,hits,count]=data.drift[r];
  set('noiseTag','±'+r);
  set('alphabet',fmt(targets.length));
  set('alphabetUnit',(targets.length<5?'rozlišitelné hodnoty':'rozlišitelných hodnot')+' na pozici');
  set('noisySize','Pro 98 304 nezávislých bitů je třeba aspoň '+fmt(count)+' pozic.');
  const supp=data.supports.map(list=>Array.from({length:65},(_,i)=>list.some(x=>Math.abs(x-i)<=r)));
  html('channels',targets.map(t=>{
    const v=supp[t],indices=v.map((b,i)=>b?i:-1).filter(x=>x>=0);
    return '<div class="band" role="img" aria-label="Cíl '+t+' až '+(t+4)+', indexy '+indices.join(', ')+'">'+t+'–'+
      (t+4)+'<span>'+v.map(b=>'<i class="'+(b?'yes':'')+'"></i>').join('')+'</span></div>';
  }).join('')+'<div class="axis"><span>0</span><span>16</span><span>32</span><span>48</span><span>64</span></div>');
  assert(supp.every(v=>hits.some(i=>v[i])),'Neplatná horní mez');
  set('witness','Každý ze 60 cílů připouští aspoň jeden index ze seznamu '+hits.join(', ')+
      '. Kdyby se vracely jen tyto indexy, víc hodnot by nešlo spolehlivě odlišit.');
  set('noiseFoot',r?'Pětihodnotový příklad při tomto posunu už nemá zaručenou čitelnost. Zobrazuje ideální zápis.':
    'Zkouška přes všech 512 kombinací a 4 608 přechodů ověřila nejvýš dvě změněné pozice včetně počtu.');
}
flags();on('noise',channel);channel();

function circuit() {
  const k=$('variant').value, i=num('person');
  if(!$('person').value||!Number.isInteger(i)||i<0||i>32767) {
    $('person').setCustomValidity('Zadej celé číslo od 0 do 32 767.');
    $('active').textContent='–';html('banks','Zadej index od 0 do 32 767.');
    $('banks').removeAttribute('aria-label');$('banks').setAttribute('role','alert');
    html('chipbars','');set('chipExplain','Pro pokračování oprav index.');
    return;
  }
  $('person').setCustomValidity('');
  const [read,write,lut,min,max]=data.fpga[k], width=Number(k)||2;
  const start=3*(i%width),lo=Math.floor(start/width),hi=Math.floor((start+2)/width);
  let numBlocks=0,grid='';
  for(let b=0;b<8;b++) {
    grid+='<div><span>'+b+'</span>';
    for(let w=0;w<3;w++) {
      const active=k==='flat'||(b===(i>>12)&&(k==='banked'||(lo<=w&&w<=hi)));
      if(active)numBlocks++;
      grid+='<i class="'+(active?'on':'')+'">'+(active?'●':'·')+'</i>';
    }
    grid+='</div>';
  }
  set('active',numBlocks+' / 24');
  html('banks',grid);
  $('banks').setAttribute('role','img');
  $('banks').setAttribute('aria-label',numBlocks+' aktivních bloků, '+(k==='flat'?'všechny banky':'banka '+(i>>12)));
  html('chipbars',bar('Povolená čtení bloků RAM',read,data.fpga.flat[0])+
    bar('Povolené zápisy do bloků RAM',write,data.fpga.flat[1],'alt')+
    bar('Logické tabulky LUT4',lut,data.fpga['16'][2],'hot'));
  set('chipExplain','Počet povolených čtení oproti prvnímu zapojení klesl o '+
      fmt((1-read/data.fpga.flat[0])*100,1)+' %. Odhad nejvyšší vnitřní frekvence je '+
      fmt(min,1)+' až '+fmt(max,1)+' MHz. Každý pruh má vlastní stupnici podle nejvyšší hodnoty ze šesti zapojení.');
}
on('variant person',circuit);circuit();

const configurations={
  'ddr4-32gb-3200-socket1':'Ice Lake · 32 GB, práce na patici 1',
  'ddr4-32gb-3200-socket0':'Ice Lake · 32 GB, práce na patici 0',
  'ddr4-32gb-3200':'Ice Lake · 32 GB, měření patice 0',
  'ddr4-16gb-2400':'Ice Lake · 16 GB',
  'ddr4-2x32gb-3200':'Ice Lake · 2 × 32 GB',
  'ddr4-2x16gb-2400-both':'Broadwell · 2 × 16 GB, obě patice',
  'ddr4-2x16gb-2400-socket0':'Broadwell · 2 × 16 GB, patice 0',
  'ddr4-2x16gb-2400-socket1':'Broadwell · 2 × 16 GB, patice 1',
  'dram':'Ice Lake · DRAM + PMM, data v DRAM',
  'optane':'Ice Lake · DRAM + PMM, data v PMM'
};
const threadName=x=>x+(x==1?' vlákno':x<=4?' vlákna':' vláken');
function energy() {
  const platform=$('platform').value, group=data.energy[platform];
  const a=num('thA'), b=num('thB'), off=num('unit');
  const unit=off?' J':' W';
  const x=group[a], y=group[b];
  const max=Math.max(x[off],y[off],x[off+1],y[off+1]);
  const m=y[off]/x[off]-1,r=y[off+1]/x[off+1]-1;
  let code='';
  for(const [i,name] of ['Sondy na napájení pamětí','Čítač RAPL pro paměť'].entries()) {
    code+='<h3 class="groupTitle">'+name+'</h3>'+
      bar('A · '+threadName(a),x[off+i],max,'',unit,3)+bar('B · '+threadName(b),y[off+i],max,'alt',unit,3);
  }
  html('wattbars',code);
  const agree=m*r<0?'Opačné pořadí.':'Stejné pořadí.';
  set('comparePower',a===b?'Obě volby ukazují tentýž běh.':agree+' Při přechodu z A na B ukazují sondy změnu '+
    pct(m)+' a čítač '+pct(r)+'.');
  $('comparePower').className='note'+(m*r<0?' warn':'');
  set('length','Celá délka záznamu A je přibližně '+fmt(x[4],2)+' s a B '+fmt(y[4],2)+
    ' s. '+(off?'Celková energie závisí na příkonu i délce běhu.':'Průměry využívají střed záznamu. Prohlédni si i energii za celý běh.'));
}
function choosePlatform() {
  const threads=Object.keys(data.energy[$('platform').value]).map(Number).sort((a,b)=>a-b);
  const choices=threads.map(x=>[x,threadName(x)]);
  options('thA',choices,threads[0]);options('thB',choices,threads.at(-1));energy();
}
options('platform',Object.entries(configurations),'ddr4-32gb-3200-socket1');
on('platform',choosePlatform);on('thA thB unit',energy);choosePlatform();

function show() {
  const links=[...document.querySelectorAll('nav a')];
  const current=links.find(a=>a.hash===location.hash)||links[0];
  for(const a of links) {
    $(a.hash.slice(1)).hidden=a!==current;
    if(a===current)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');
  }
}
window.addEventListener('hashchange',()=>{show();document.querySelector('nav').scrollIntoView({block:'nearest'});});
show();
})();
