const fieldInputs={};
function fieldSlider(box,id,title,lo,hi,step,value,precision,unit,update){
 slider(id,title,lo,hi,step,value,unit,box);
 $(id).format=()=>{$(id+'out').value=f(+$(id).value,precision)+unit};
 $(id).oninput=update;
 fieldInputs[id]=box;
}
fieldSlider('waveControls','fieldH','Velikost příměsi',0,135,1,100,0,' %',drawField);
fieldSlider('waveControls','fieldE','Šum detektoru η',.6,1.05,.001,.8,3,'',drawField);
fieldSlider('waveControls','fieldA','Pootočení snímače',0,6,.05,0,2,'°',drawField);
fieldSlider('waveControls','fieldT','Změna doby pohonu',-6,6,.1,0,1,' %',drawField);
fieldSlider('wavePriceBox','fieldFee','Příplatek za druhý zdroj',0,21000,1,8737,0,' kBT',drawFee);
fieldSlider('materialSlider','fieldK','Dovolený sklon i křivost κ',.89,1.34,.00001,1,5,' ×',drawMaterial);
const fieldX=.8481691282;
function fieldCalc(percent,eta,angle,delay){
 const x=fieldX,h=44/119*percent/100,a=Math.min(44+h,50*x+9*h,50*Math.sqrt(x)-3*h);
 const t=delay/100,mu=1+t,W=800*x/1.12,sd=Math.sqrt(2*mu/W);
 const offset=pi*angle/180,scale=Math.sqrt(520*x/11)/eta;
 let nodes=[],z=0;
 DB.nodes.forEach((v,i)=>{
  let w=DB.weights[i]*Math.exp(-a*Math.sin(pi*v)**2+h*Math.sin(3*pi*v)**2);
  nodes.push([-v,w],[v,w]);z+=2*w;
 });
 const hold=5*(1+800e-9*x/4)/(800e-9*x*(z*z*Math.exp(a-h)/4-.125));
 // Stable evaluation of exp(2cd/s^2)Q((c+d)/s) via the Mills ratio.
 function hit(c,d){
  const u=(c-d)/sd,v=(c+d)/sd;
  if(v<2.5)return Q(u)+Math.exp(2*c*d/(sd*sd))*Q(v);
  let r=0;for(let j=50;j>=1;j--)r=j/(v+r);
  return Q(u)+Math.exp(-u*u/2)*.3989422804014327/(v+r);
 }
 let read=0,extra=0,cap=0;
 for(const [u,w] of nodes){
  for(const n of [4,8]){
   let theta=pi/n,v=2*theta*u+offset,r=scale/theta;
   read+=w*(n===4?4:1)*(Q(r*Math.sin(theta-v))+Q(r*Math.sin(theta+v)));
  }
  extra+=w*(Q((u+mu-.5)/sd)+hit(1.5-u,mu)+hit(.5+u,-mu));
  for (const [v,b] of nodes){
   let q=.5-u-v;
   cap+=w*b*(Q((q-t)/sd)+Q((q+t)/sd));
  }
 }
 read/=z;
 let pulse=cap/(z*z)+extra/z+2**-40;
 return {a,h,beta:a-h,hold,read,pulse,event:2*read+hold+pulse,
         slope:(a+3*h)/(50*Math.sqrt(x)),curvature:(a-9*h)/(50*x)};
}
function fieldPath(a,h){
 return Array.from({length:121},(_,i)=>{
  let v=pi*i/120;
  let y=165-134*(a*Math.sin(v)-3*h*Math.sin(3*v))/(50*Math.sqrt(fieldX));
  return (i===0?'M':'L')+(22+336*i/120).toFixed(2)+','+y.toFixed(2)
 }).join(' ');
}
function drawField(){
 for(let id in fieldInputs)if(fieldInputs[id]==='waveControls')$(id).format();
 const params=['fieldH','fieldE','fieldA','fieldT'].map(id=>+$(id).value);
 const [p,e,b,t]=params,x=fieldCalc(...params),ok=x.event<=limit;
 const cert=DB.wave.cert,raw=DB.wave.fail;
 let clue='',bad=false;
 if(p===100 && t===0 && b===0 && e<=.8){
  let high=e<=.7?DB.wave.quiet:cert;
  clue='Pro tuto oblast je ověřena horní mez '+sci(high)+' na celý příkaz. Číslo nahoře ukazuje jemnější numerický odhad.'
 }else if(p===0){bad=true;clue='Pro samotné držení na této rozteči vychází dolní mez '+sci(DB.wave.sine)+'. Změna snímače sama nepomůže.'}
 else if(p===100&&t===4){bad=true;clue='Při zpoždění o 4 % vychází dolní mez chybného zachycení '+sci(raw.delay_04)+'.'}
 else if(p===100&&b===5&&e===.7){bad=true;clue='Stačí jediná strana osmičetného kruhu. Dolní mez chyby je '+sci(raw.angle_5_at_07)+'.'}
 else if(p===100&&e===1&&b===0){bad=true;clue='Jediná strana jednoho čtyřpolohového kruhu má chybu alespoň '+sci(raw.eta_1)+'.'}
 else clue='Toto nastavení počítá prohlížeč numericky. Ověřené krajní body vyzkoušíš tlačítky nahoře.';
 $('waveResult').className='score'+(ok?'':' bad');
 $('waveResult').innerHTML='<div class="small">Pět kruhů · celý příkaz</div><h3>'+(bad?'Prokázané překročení':ok?'Součet se vejde pod mez':'Součet přesahuje mez')+'</h3><div class="num">'+sci(x.event)+'</div><p class="note">Cíl je nejvýš 1 × 10⁻⁹. Číslo je součet odhadů rizik.</p>';
 $('waveRisks').innerHTML=[['Dva odečty',2*x.read],['Sekunda v klidu',x.hold],['Přesun a návrat',x.pulse]].map(([name,y])=>'<div class="riskRow"><span>'+name+'</span><b class="mono">'+sci(y)+'</b><div class="track"><div class="fill" style="width:'+Math.min(100,(y/limit)*100)+'%;background:'+(y>limit?'#b34025':'#248174')+'"></div></div></div>').join('');
 $('waveEvidence').innerText=clue;
 $('wellGraph').innerHTML='<svg viewBox="0 0 380 205" role="img" aria-label="Velikost síly od dna k sedlu. Přerušovaná křivka je samotný sinus."><g fill="#e1f4ef" font-size="13"><text x="21" y="19">Mez síly</text><text x="358" y="19" text-anchor="end">'+f(100*x.slope,2)+' %</text><text x="22" y="188">Dno</text><text x="358" text-anchor="end" y="188">Sedlo</text></g><path stroke="#fdd296" stroke-dasharray="4 4" d="M22,31 H358"/><path stroke="#56747a" d="M22,165 H358"/><path fill="none" stroke="#90eed1" stroke-width="4" d="'+fieldPath(x.a,x.h)+'"/><path fill="none" stroke="#ffd293" stroke-width="2" stroke-dasharray="5 5" d="'+fieldPath(50*fieldX,0)+'"/></svg>';
 $('wellCaption').innerHTML='<p>Přerušovaně je čistý sinus. Plocha pod křivkou určuje výšku bariéry.</p><div class="row"><b>'+f(x.beta,3)+' kBT</b><span>Tuhost '+f(x.curvature*100,2)+' %</span></div>';
}
function setField(p,e,b,t){['fieldH','fieldE','fieldA','fieldT'].forEach((id,i)=>{$(id).value=[p,e,b,t][i]});drawField()}
$('wSine').onclick=()=>setField(0,.8,0,0);
$('wBase').onclick=()=>setField(100,.8,0,0);
$('wLate').onclick=()=>setField(100,.7,0,4);
$('wTilt').onclick=()=>setField(100,.7,5,0);
$('wLoud').onclick=()=>setField(100,1,0,0);
function drawFee(){
 $('fieldFee').format();
 let fee=+$('fieldFee').value,c=DB.wave.budget;
 let rows=[['Šest prvků',c.cases[1].full_signal_cost],['Pět kruhů',c.Mix_core+fee],['B11',c.cases[0].full_signal_cost]];
 rows.sort((a,b)=>a[1]-b[1]);
 $('wBill').innerHTML='<div class="small">Nejnižší ze tří účtů</div><h3>'+rows[0][0]+'</h3><p>O '+f(rows[1][1]-rows[0][1],1)+' kBT pod druhým návrhem.</p>';
 $('wPrices').innerHTML=rows.map(([name,y])=>'<div class="row"><b>'+name+'</b><span class="mono">'+f(y,1)+' kBT</span></div>').join('');
 $('wFloor').innerText=fee<c.Mix_beats_compact6_below?'Pětice zde poráží zkrácenou šestici. Všechny položky za vytvoření příměsi musí vejít do příplatku.':fee>c.Mix_cannot_beat_compact6_above?'Ani jiné rozteče všech pěti kruhů při stejném řízení už cenu nesníží pod šestici.':'Dnešní pětice prohrává. Výhodnější rozteče zatím nemáme vyloučené.';
}
for(let [id,v] of [['wCheap',6000],['wShared',8737],['wSplit',18737]])$(id).onclick=()=>{$('fieldFee').value=v;drawFee()};
function materialMin(k){
 const a=Math.round(100000*k);
 return [a<125109?'11':a<=133488?'10':'9–10',a<100413?'6':'5',
         a<106830?'11':a<=111605?'10':'9–10',a<89764?'6':'5'];
}
function drawMaterial(){
 $('fieldK').format();
 const [a,b,c,d]=materialMin(+$('fieldK').value);
 $('mGrid').innerHTML='<table><thead><tr><th>Tvar jamky</th><th>Pouze přímky</th><th>I kruhy</th></tr></thead><tbody><tr><td>Sinus</td><td>'+a+'</td><td>'+b+'</td></tr><tr class="sel"><td>Volný tvar</td><td>'+c+'</td><td>'+d+'</td></tr></tbody></table>';
}
for(let [id,v] of [['kWeak',.89],['kOriginal',1],['kFive',1.00413],['kTen',1.06830],['kStrong',1.25109]])$(id).onclick=()=>{$('fieldK').value=v;drawMaterial()};
drawField();drawFee();drawMaterial();
