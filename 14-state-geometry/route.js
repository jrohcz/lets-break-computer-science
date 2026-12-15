const localKeys=Object.keys(DB.local);
let wheel=0,paint=5;
const localSliders={};
function field(id,label,min,max,step,value,unit='',box='localControl'){
 const el=document.createElement('div');el.className='slider';
 el.innerHTML='<div class="label"><label for="'+id+'">'+label+'</label><output id="'+id+'out" for="'+id+'"></output></div><input id="'+id+'" min="'+min+'" max="'+max+'" step="'+step+'" value="'+value+'" type="range"/>';
 $(box).append(el);
 localSliders[id]=[unit,step<1?(step<.1?2:1):0];
 $(id).oninput=localRender
}
field('offsetDial','Za kolik kroků',0,7,1,3,'','dialInput');
field('idle','Vedlejší přijímač vůči aktivnímu',0,100,1,100,' %');
field('noiseLocal','Šum detektoru η',.5,1.1,.01,.8);
field('trans','Prostupnost rozvaděče',60,100,1,100,' %');
field('gap','Neaktivní okraj výseče po každé straně',0,6,.1,0,'°');
field('drag','Tření rozvaděče vůči ukazateli',1,5,.1,1,'×');
function drawDial(){
 const j=+$('offsetDial').value, k=(j+wheel)%8;
 const xy=(x,r)=>[160+r*Math.sin(2*pi*x/8),160-r*Math.cos(2*pi*x/8)];
 const path=(x,r)=>xy(x,r).join(' ');
 let g='<circle cx="160" cy="160" r="132" stroke="#719697" fill="none" stroke-width="1"/>';
 for(let a=0;a<8;a++){
  let [x,y]=xy(a,112),[fx,fy]=xy(a,88);
  let fill=k===a?'#ffcd85':a===wheel?'#99e3d2':'#30515a',txt=a===k||a===wheel?'#102e36':'#eafff8';
  g+='<path d="M'+path(a-.48,136)+' A136 136 0 0 1 '+path(a+.48,136)+' L'+path(a+.48,76)+' A76 76 0 0 0 '+path(a-.48,76)+'Z" fill="'+fill+'"/>';
  g+='<text x="'+x+'" y="'+(y+6)+'" fill="'+txt+'" font-size="18" font-weight="700" text-anchor="middle">'+a+'</text>';
  g+='<circle cx="'+fx+'" cy="'+fy+'" r="4" fill="'+((paint&(1<<a))?txt:'none')+'" stroke="'+txt+'" stroke-width="1.5"/>';
 }
 g+='<path d="M160 160 L'+path(wheel,72)+'" stroke="#99e3d2" stroke-width="9" stroke-linecap="round"/>';
 g+='<path d="M160 160 L'+path(k,74)+'" stroke="#ffcd85" stroke-width="4" stroke-linecap="round"/>';
 g+='<circle cx="160" cy="160" r="26" fill="#102e36" stroke="#ffcd85" stroke-width="2"/><text x="160" y="167" fill="#ffcd85" font-size="19" text-anchor="middle">+'+j+'</text>';
 $('dial').innerHTML='<svg viewBox="0 0 320 320">'+g+'</svg>';
 $('direction').textContent='Přítomnost '+wheel+'  /  vstup +'+j+'  /  výseč '+k;
 $('spot').textContent='Teď '+((paint>>wheel)&1?'obsazeno':'volno')+'. Ve vybrané výseči '+((paint>>k)&1?'obsazeno.':'volno.');
}
function contact(k,opts){
 const {noise,idle,trans,gap,drag}=opts,v=DB.local[k];
 if(!v.peer)return {key:k,ok:v.cost!==null&&noise<=v.cutoff,total:v.cost};
 const d=D[v.peer],x=Math.sqrt(520/d.W)/noise,b=550/d.axes.length;
 let mark=0,sector=0,th=pi/8,margin=th-pi*gap/180,r=x*Math.sqrt(trans/100)/Math.sin(th);
 for(let [u,w] of equilibrium(b)){
  let z=2*th*u;
  sector+=w*Math.min(1,Q(r*Math.sin(margin-z))+Q(r*Math.sin(margin+z)));
  if(k==='Sektor')mark+=w*Q(x*(1-2*Math.max(u,0)));
  else {
   const a=Q(x*(Math.cos(2*z)-Math.sin(2*z))),c=Q(x*(Math.cos(2*z)+Math.sin(2*z)));
   mark+=w*(a+c-a*c);
  }
 }
 const obs=prob([sector,mark]);
 const total=v.cost+v.extra_idle*idle/100+v.drag*(drag-1);
 return {key:k,ok:obs<=limit,total,obs};
}
function localRender(){
 for(let [id,[unit,dec]] of Object.entries(localSliders))$(id+'out').value=f(+$(id).value,dec)+unit;
 drawDial();
 let opt={noise:+$('noiseLocal').value};
 for(let k of ['idle','trans','gap','drag'])opt[k]=+$(k).value;
 let list=localKeys.map(k=>contact(k,opt));
 let ranked=list.filter(x=>x.ok).sort((a,b)=>a.total-b.total);
 let best=ranked[0],std=ranked.find(x=>!DB.local[x.key].peer),mx=Math.max(...ranked.map(x=>x.total),1);
 let ref=list[0],info='B11 nesplňuje limit.';
 if(best&&ref.ok)info=best.key==='B11'?'B11 má nejnižší účet.':'O '+f(100*(1-best.total/ref.total),2)+' % méně než B11 při stejném způsobu čtení.';
 $('localScore').className=best?'score':'score bad';
 $('localScore').innerHTML='<div class="small">Výběrové čtení</div><h3>'+(best?best.key:'Žádný návrh neprošel')+'</h3>'+(best?'<p>'+info+'</p>':'');
 const hit=list.find(x=>x.key==='Sektor4'),v=DB.local.Sektor4;
 const cut=std?100*(std.total-(v.cost+v.drag*(opt.drag-1)))/v.extra_idle:0;
 $('contactMessage').innerHTML='Riziko zásahu a odečtu u Sektoru4 je <b class="'+(hit.ok?'pass':'fail')+'">'+sci(hit.obs)+'</b>. '+(!hit.ok?'Zlevnění přijímačů samo nestačí.':!std?'Elektronický výběr neprošel.':cut<=0?'Ani nulový odběr nečinných přijímačů na vítězství nestačí.':cut>100?'Vůči elektronickému výběru vede i při plné ceně všech přijímačů.':'Proti nejlepšímu elektronickému výběru ('+std.key+') má výhodu pod <b>'+f(cut,2)+' %</b> na vedlejší přijímač.');
 $('localBars').innerHTML=list.map(x=>'<div class="bar '+(x===best?'sel':x===ref?'base':'')+'"><b>'+x.key+'</b><div class="track"><div class="fill" style="width:'+(x.ok?100*x.total/mx:0)+'%"></div></div><strong>'+(x.ok?f(x.total/1000,1):'–')+'</strong></div>').join('');
 $('localTable').innerHTML='<table><thead><tr><th>Tvar</th><th>Prahy</th><th>LUT4</th><th>Riziko odečtu<br>nebo mez η</th></tr></thead><tbody>'+list.map(z=>{
    const v=DB.local[z.key];
    return '<tr><td>'+z.key+'</td><td>'+v.installed+'</td><td>'+v.lut+'</td><td>'+(v.peer?'p ≤ '+sci(z.obs):'η ≤ '+f(v.cutoff,4))+'</td></tr>'
 }).join('')+'</tbody></table><p class="note">Mez η platí jen pro odečet. Nezaručuje úspěšný pohyb ani uchování stavu.</p>';
}
$('dialTick').onclick=()=>{wheel=(wheel+1)%8;drawDial()};
$('dialFlip').onclick=()=>{paint^=1<<((wheel+(+$('offsetDial').value))%8);drawDial()};
function contactPreset(idle,trans,gap,drag){
 for(let [k,v] of Object.entries({noiseLocal:.8,idle,trans,gap,drag}))$(k).value=v;
 localRender()
}
$('allPads').onclick=()=>contactPreset(100,100,0,1);
$('onePad').onclick=()=>contactPreset(0,100,0,1);
$('brokenPad').onclick=()=>contactPreset(0,80,2,4);
localRender();
