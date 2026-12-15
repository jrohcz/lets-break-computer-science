let helixIndex=0, focusPick='';
const helixPath=DB.focus[1].BQ.g.split(' ').map(Number);
function helixDraw(){
 const pos=helixPath[helixIndex],rot=[0,1,3,2].indexOf(pos&3),up=pos>=4;
 const nxt=helixPath[(helixIndex+1)%8];
 const advance=(pos^nxt)!==4;
 let svg='<svg role="img" aria-label="Čtyři polohy kruhu a dvě na přímce. Čas '+helixIndex+' z osmi." viewBox="0 0 360 218"><rect width="360" height="218" rx="11" fill="#102e36"/>';
 svg+='<circle cx="103" cy="85" r="52" fill="none" stroke="#698c8c" stroke-width="2"/><path d="M253 33V137" stroke="#698c8c" stroke-width="2"/>';
 for(let k=0;k<4;k++){
   let x=103+52*Math.sin(k*pi/2),y=85-52*Math.cos(k*pi/2);
   if(k===rot)svg+='<path d="M103 85L'+x+' '+y+'" stroke="#aee7bd" stroke-width="3"/>';
   svg+='<circle cx="'+x+'" cy="'+y+'" r="'+(k===rot?10:5)+'" fill="'+(k===rot?'#aee7bd':'#6d9094')+'"/>';
 }
 for(let k=0;k<2;k++)svg+='<circle cx="253" cy="'+(137-k*104)+'" r="'+(k==up?10:5)+'" fill="'+(k==up?'#ffc577':'#6d9094')+'"/>';
 for(let i=0;i<8;i++){
   let x=16+i*41.4;
   svg+='<rect x="'+x+'" y="173" width="36" height="30" rx="5" fill="'+(i===helixIndex?'#fff':'#254a51')+'"/><text x="'+(x+18)+'" y="193" text-anchor="middle" fill="'+(i===helixIndex?'#163942':'#f3ffff')+'" font-size="14">'+i+'</text>';
 }
 $('helixClock').innerHTML=svg+'</svg>';
 $('helixText').textContent='Čas '+helixIndex+'. Následuje '+(advance?'pootočení kruhu o čtvrt otáčky.':'přesun na druhý konec přímky.')+' Během celého oběhu máme čtyři pohyby každého prvku.';
}
$('helixNext').onclick=()=>{helixIndex=(helixIndex+1)%8;helixDraw()};
$('helixReset').onclick=()=>{helixIndex=0;helixDraw()};
helixDraw();
const focusFields={};
function focusedInput(id,title,lower,upper,step,base,digits,unit=''){
 const e=document.createElement('div');e.className='slider';
 e.innerHTML='<div class="label"><label for="'+id+'">'+title+'</label><output id="'+id+'out" for="'+id+'"></output></div><input id="'+id+'" min="'+lower+'" max="'+upper+'" step="'+step+'" value="'+base+'" type="range"/>';
 $('focusControls').append(e);focusFields[id]=[digits,unit];$(id).oninput=focusRender;
}
focusedInput('focusEta','Šum detektoru η',.8,1.1,.001,1,3);
focusedInput('focusDir','Cena jednoho směru',0,3200,10,1000,0,' kBT');
focusedInput('focusRef','Cena úhlové reference',0,5000,10,1000,0,' kBT');
focusedInput('focusHold','Chyba dočasného zachycení',0,60,1,0,0,' × 10⁻¹²');
function focusData(idx,eta,dir,price,hold){
 const cache={},result={},sn=Math.sqrt(520/11)/eta;
 for(let [key,v] of Object.entries(DB.focus[idx])){
   if(!cache[v.b]){
     const e={B:0,Q:0,R:0,single:0};
     for(let [u,w] of equilibrium(v.b)){
       const z=pi*u/2;
       const a=Q(sn*(Math.cos(z)-Math.sin(z))),b=Q(sn*(Math.cos(z)+Math.sin(z)));
       e.B+=w*Q(sn*(1-2*Math.max(u,0)));e.Q+=w*(a+b-a*b);
       e.R+=w*Q(sn*Math.cos(2*z));e.single+=w*a;
     }
     e.A=e.R;cache[v.b]=e;
   }
   const e=cache[v.b],a=key[0],t=key[1];
   const phases=t==='Q'?[e.Q,e.B]:[e[t],e[t],e[t]];
   if(a!=='R')phases.push(e[a]);
   const pre=-Math.expm1(phases.reduce((v,p)=>v+Math.log1p(-p),0));
   const last=a==='Q'?e.single:e[a];
   const risk=pre+last+v.p+hold*1e-12*(3+v.a);
   result[key]={v,key,price:v.rest+dir*v.a+price*v.ph,risk,ok:risk<=1e-9,pre,last};
 }
 return result;
}
function focusRender(){
 for(let [k,[dec,unit]] of Object.entries(focusFields))$(k+'out').value=f(+$(k).value,dec)+unit;
 const rows=focusData(+$('focusBar').value,+$('focusEta').value,+$('focusDir').value,+$('focusRef').value,+$('focusHold').value);
 const rank=Object.values(rows).filter(x=>x.ok).sort((a,b)=>a.price-b.price);
 const w=rank[0],d=rows[focusPick]||w||rows.BQ;
 $('focusWinner').className=w?'score':'score bad';
 $('focusWinner').innerHTML=w?'<div class="small">Nejnižší cena na příkaz</div><h3>'+w.key+' · '+f(w.price/1000,2)+' tis. k<sub>B</sub>T</h3><p>'+(rank.length>1?'O '+f(100*(1-w.price/rank[1].price),2)+' % méně než '+rank[1].key+'.':'Jediná sestava pod mezí.')+'</p>':'<b>Žádná sestava nesplnila přísnější společný limit.</b>';
 const labels=['B','Q','A','R'];
 let content='<div>↓ / →</div>'+labels.map(x=>'<div>'+x+'</div>').join('');
 for(let i of labels){
   content+='<div>'+i+'</div>';
   for(let j of labels){
    const t=rows[i+j];
    content+='<button data-combo="'+t.key+'" class="'+(t===w?'primary':t.ok?'':'nope')+'" aria-label="'+t.key+' '+(t.ok?f(t.price/1000,2):'nesplní')+'" aria-pressed="'+(t===d)+'">'+(t.ok?f(t.price/1000,1):'–')+'</button>';
   }
 }
 $('phaseMap').innerHTML=content;
 $('focusDetail').innerHTML='<b>'+d.key+' · '+d.v.units+' prvků · '+d.v.lut+' LUT4 · '+d.v.a+' směrů</b><p>Horní mez chyby je '+sci(d.risk)+'. Před pohybem přispívá '+sci(d.pre)+', při konečném odečtu '+sci(d.last)+'. Zbytek připadá na držení, pohyb a dočasné zachycení. Z jedenácti instalovaných prahů prověříme v průměru '+f(d.v.steps,2)+' na příkaz.</p>';
}
$('phaseMap').onclick=e=>{
 const b=e.target.closest('button');
 if(!b)return;
 focusPick=b.dataset.combo;focusRender();
 $('phaseMap').querySelector('[data-combo="'+focusPick+'"]').focus({preventScroll:true});
};
function focusPreset(dir,hold){
 $('focusEta').value=1;$('focusDir').value=dir;$('focusRef').value=1000;
 $('focusBar').value=1;$('focusHold').value=hold;focusPick='';focusRender()
}
$('focusBase').onclick=()=>focusPreset(1000,0);
$('focusCheap').onclick=()=>focusPreset(300,0);
$('focusCostly').onclick=()=>focusPreset(2000,0);
$('focusLoss').onclick=()=>focusPreset(1000,30);
$('focusBar').onchange=focusRender;focusRender();
