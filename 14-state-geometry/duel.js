const raceData=DB.duel, racers=Object.keys(raceData.cases[0]);
const raceColors=['#24599b','#00695b','#b04b13','#824c8c'];
const raceInputs={};
function raceField(id,title,lower,upper,step,base,digits,unit=''){
 const e=document.createElement('div');e.className='slider';
 e.innerHTML='<div class="label"><label for="'+id+'">'+title+'</label><output id="'+id+'out" for="'+id+'"></output></div><input id="'+id+'" min="'+lower+'" max="'+upper+'" step="'+step+'" value="'+base+'" type="range"/>';
 $('raceControl').append(e);raceInputs[id]=[digits,unit];$(id).oninput=raceRender
}
raceField('raceEta','Šum detektoru η',.8,1.1,.001,1,3);
raceField('raceAngle','Chyba natočení',0,18,.1,0,1,'°');
raceField('raceCost','Cena úhlové reference',0,4000,50,1000,0,' kBT');
raceData.lam.forEach((v,i)=>$('raceLam').add(new Option(i===4?'⅓ · stejné připnutí pro C4 a B11':f(v,2),i)));
$('raceLam').value='4';
function raceReadout(d,b,angle){
 const eq=equilibrium(b),offset=pi*angle/180;
 const points=eq.map(([u,w])=>{
  let z=pi*u/2+offset;
  return [1-2*Math.max(u,0),Math.cos(pi*u+offset),Math.cos(z)-Math.sin(z),Math.cos(z)+Math.sin(z),w]
 });
 return eta=>{
  let x=Math.sqrt(520/11)/eta,a=0,c=0;
  for(let [lin,arc,p,m,w] of points){
    if(d==='C4'){
     let l=Q(x*p),r=Q(x*m);
     c+=w*(l+r-l*r);
     a+=w*Q(x*lin);
    }else a+=w*Q(x*(d==='B11'?lin:arc))
  }
  return d==='C4'?-Math.expm1(Math.log1p(-a)+5*Math.log1p(-c)):-Math.expm1(11*Math.log1p(-a));
 }
}
function raceResult(i,eta,angle,ref,tune){
 return racers.map((key,j)=>{
   const p=raceData.cases[i][key],readout=raceReadout(key,p.b,angle);
   let exposure=1;
   if(tune&&p.saddle<=limit&&readout(.01)<limit){
     let a=.01,b=2;for(let t=0;t<42;t++){let mid=(a+b)/2;if(readout(mid)<=limit)a=mid;else b=mid}
     exposure=(eta/a)**2;
   }
   const read=readout(eta/Math.sqrt(exposure)),ok=Math.max(p.move,p.saddle,read)<=limit*1.000001;
   return {key,j,p,read,exposure,ok,readout,total:p.fixed+ref*p.angles+110520*exposure};
 })
}
function plotRace(arr,eta){
 const x=s=>48+340*(s-.8)/.3,y=p=>18+160*(1-(Math.log10(Math.max(p,1e-18))+18)/14);
 let svg='<svg role="img" aria-label="Riziko odečtu v závislosti na šumu, svislá osa logaritmická" viewBox="0 0 405 250"><defs><clipPath id="scope"><rect x="48" y="18" width="340" height="160"/></clipPath></defs><rect x="'+x(.995)+'" y="18" width="'+(x(1.007)-x(.995))+'" height="160" fill="#d7f0dc"/>';
 for(let v of [-4,-6,-9,-12,-15,-18]){
   const yy=y(10**v);
   svg+='<text x="41" y="'+(yy+4)+'" text-anchor="end" fill="#48606a" font-size="12">1e'+v+'</text><path d="M48 '+yy+'h340" stroke="'+(v===-9?'#a02f1d':'#d6dedb')+'" '+(v===-9?'stroke-dasharray="5 3"':'')+'/>';
 }
 for(let s of [.8,.85,.9,.95,1,1.05,1.1])svg+='<text x="'+x(s)+'" y="198" fill="#48606a" font-size="12" text-anchor="middle">'+f(s,2)+'</text>';
 svg+='<path d="M'+x(eta)+' 18v160" stroke="#1b3741"/><g clip-path="url(#scope)">';
 for(let d of arr){
   const path=Array.from({length:61},(_,i)=>{let t=.8+i/200;return (i?'L':'M')+x(t)+' '+y(d.readout(t))}).join(' ');
   svg+='<path fill="none" stroke="'+raceColors[d.j]+'" d="'+path+'" stroke-width="2.7" '+(d.j===3?'stroke-dasharray="4 5"':'')+'/><circle cx="'+x(eta)+'" cy="'+y(d.readout(eta))+'" r="3.5" fill="'+raceColors[d.j]+'"/>';
 }
 svg+='</g>';
 arr.forEach((d,i)=>svg+='<g transform="translate('+(25+i*95)+',226)"><path d="M0 0h19" stroke="'+raceColors[i]+'" stroke-width="3" '+(i===3?'stroke-dasharray="4 3"':'')+'/><text x="23" y="4" font-size="12" fill="'+raceColors[i]+'">'+d.key+'</text></g>');
 $('racePlot').innerHTML=svg+'</svg>';
}
function raceRender(){
 for(let [k,[dec,unit]] of Object.entries(raceInputs))$(k+'out').value=f(+$(k).value,dec)+unit;
 const eta=+$('raceEta').value,angle=+$('raceAngle').value,tune=$('raceTuned').checked;
 const data=raceResult(+$('raceLam').value,eta,angle,+$('raceCost').value,tune);
 const ranked=data.filter(d=>d.ok).sort((a,b)=>a.total-b.total),winner=ranked[0];
 $('raceScore').className=winner?'score':'score bad';
 let explanation=ranked.length>1?'O '+f(100*(1-winner.total/ranked[1].total),2)+' % méně než '+ranked[1].key+'.':winner?'Jako jediný splnil všechny tři limity.':'Zkus snížit šum nebo prodloužit měření.';
 if(tune&&winner)explanation+=' Doba odečtu je '+f(winner.exposure,3)+'× základní doba.';
 $('raceScore').innerHTML='<div class="small">Nejnižší cena ze čtyř</div><h3>'+(winner?winner.key:'Nikdo neprošel')+'</h3><p>'+explanation+'</p>';
 function cell(x){return '<td class="'+(x>limit*1.000001?'fail':'pass')+'">'+sci(x)+'</td>'}
 $('raceRows').innerHTML=data.map(d=>'<tr class="'+(d===winner?'sel':'')+'"><td>'+d.key+'</td><td>'+d.p.logic+'</td>'+cell(d.p.saddle)+cell(d.read)+cell(d.p.move)+'<td>'+(d.ok?f(d.total/1000,1):'–')+'</td></tr>').join('');
 const floor=raceData.floor[Math.round(eta*1000)-800];
 $('raceFloor').textContent='Při η = '+f(eta,3)+' je dolní mez chyby jednoho pevného odečtu B11 přibližně '+sci(floor)+'. Platí i po úpravě tvaru symetrických důlků a přerozdělení amplitud na přímkách s lineárním odečtem a omezenou tuhostí. Pro měření průmětu na oblouku se důkaz nepoužije.';
 const valid=eta>=.995&&eta<=1.007&&angle===0&&data[1].p.b===50&&!tune;
 $('raceCert').textContent=(valid?'Teď jsi uvnitř prokázaného pásma. ':'Prokázané pásmo platí pro pevný odečet, přesné natočení a výšku 50 kBT. ')+
 'Od η = 0,995 do 1,007 stačí C4 právě šest prvků. Pět je vyloučeno. Stejné přesnosti nedosáhne žádný počet samostatných přímek s pravidelnými roztečemi, stejnými symetrickými jamkami na dané ose a přímým odečtem při této tuhosti. Posuzujeme celý rozvrh.';
 plotRace(data,eta);
}
function racePreset(angle,tune,i,eta=1){
 $('raceEta').value=eta;$('raceAngle').value=angle;$('raceCost').value=1000;$('raceLam').value=i;$('raceTuned').checked=tune;raceRender()
}
$('raceQuiet').onclick=()=>racePreset(0,false,4,.8);
$('raceBase').onclick=()=>racePreset(0,false,4);$('raceBad').onclick=()=>racePreset(1.1,false,4);
$('raceShort').onclick=()=>racePreset(0,true,0);
$('raceLam').onchange=raceRender;$('raceTuned').onchange=raceRender;raceRender();
