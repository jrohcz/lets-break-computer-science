let starSite=3;
function nextJunction(x,j){
 return j===9?((x*2)&255)+(x>>7):j===8?(x>>1)+128*(x&1):x^(1<<j);
}
function starNeighbors(x){
 const pairs=new Map();
 for(let j=0;j<10;j++){
   let z=nextJunction(x,j);
   if(x===z) continue;
   if(pairs.has(z))pairs.get(z).push(j);
   else pairs.set(z,[j]);
 }
 return [...pairs];
}
function starDraw(){
 const list=starNeighbors(starSite);
 const slots=(x,y,n,pitch,lit,tone)=>{
   let s='';
   for(let j=0;j<8;j++)s+='<circle cx="'+(x+(j-3.5)*pitch)+'" cy="'+y+'" r="'+(.34*pitch)+'" fill="'+((n>>j)&1?lit:tone)+'"/>';
   return s;
 };
 let svg='<svg role="img" aria-label="Jamka a jejích '+list.length+' sousedů" viewBox="0 0 390 343"><rect width="390" height="343" fill="#102e36" rx="12"/>';
 const nx=195,ny=171;
 for(let [i,[z,choices]] of list.entries()){
   const j=choices[0],theta=(i+1)*2*pi/list.length;
   let x=nx+153*Math.sin(theta),y=ny-136*Math.cos(theta);
   const color=j<8?'#aee7bd':j===8?'#ffc577':'#b9d6d5';
   const label=j<8?(j===0?'Teď':'+'+j):j===8?(choices.length===1?'Čas':'Čas ↔'):'Dříve';
   svg+='<line x1="'+nx+'" y1="'+ny+'" x2="'+x+'" y2="'+y+'" stroke="'+color+'" stroke-width="1.5" '+(j===9?'stroke-dasharray="4,4"':'')+'/>';
   svg+='<rect x="'+(x-33)+'" y="'+(y-22)+'" width="66" height="44" rx="8" fill="#20434a" stroke="'+color+'"/>';
   svg+='<text x="'+x+'" y="'+(y-2)+'" font-size="15" font-weight="650" fill="'+color+'" text-anchor="middle">'+label+'</text>';
   svg+=slots(x,y+10,z,7,color,'#517077');
 }
 svg+='<rect x="139" y="139" width="112" height="64" rx="10" fill="#f3fbf9"/><text x="195" y="165" font-size="16" text-anchor="middle" fill="#143f49" font-weight="650">'+(starSite&1?'Obsazeno':'Volno')+'</text>';
 $('starMap').innerHTML=svg+slots(195,184,starSite,11,'#006c61','#c5d7d4')+'</svg>';
 $('starResult').textContent=list.length+' sousedů. '+(list.length===8?'Časový krok zůstane ve stejné jamce.':list.length===9?'Předchozí a následující rozvrh jsou shodné. Pro čas stačí jediná cesta.':'Čas potřebuje dvě oddělené cesty. Osm dalších slouží úpravám.');
}
for(let j=0;j<8;j++){
 let b=document.createElement('button');b.textContent=j?'+'+j:'Teď';
 b.setAttribute('aria-label','Změnit místo '+j);b.onclick=()=>{starSite=nextJunction(starSite,j);starDraw()};
 $('starEdit').append(b);
}
$('starTick').onclick=()=>{starSite=nextJunction(starSite,8);starDraw()};
for(const [id,x] of [['starEmpty',0],['starPair',3],['starAlt',85]]){
 $(id).onclick=()=>{starSite=x;starDraw()};
}
function starCalc(a,lambda){
 const beta=Math.min(50,550/(1+1276*lambda)),t=a*a*8e-7;
 let I=1,u=1;
 for(let j=1;j<=75;j++){u*=(beta/(4*j))**2;I+=u}
 const mean=t*I*I/4;
 const lo=Math.max(0,1-mean,(1-t/4)/(mean+1));
 const hi=Math.min(1,(1+t/4)/(mean-t/8));
 return {beta,lo,hi};
}
function starReport(){
 const t=+$('starLambda').value,idx=+$('starLength').value;
 const lambda=t<=100?t/10000:t<=200?.01+(t-100)*.0009:.1+(t-200)*.009;
 $('starDisplay').value=f(100*lambda,4)+' %';
 const {beta,lo,hi}=starCalc(idx?pi/2:1,lambda),ok=hi<=limit;
 const msg=ok?'Držení vyhoví':lo>limit?'Držení selže':'Meze nestačí k rozhodnutí';
 function risk(z){return z>.01?f(100*z,6)+' %':sci(z)}
 $('starBill').className=ok?'score space':'score bad space';
 $('starBill').innerHTML='<div class="small">Výška bariéry '+f(beta,3)+' k<sub>B</sub>T</div><h3>'+msg+'</h3><p>Riziko dosažení sedla je '+(ok?'nejvýše '+risk(hi):'nejméně '+risk(lo))+'. Pro limit 10⁻⁹ vychází mezní cena dalšího průchodu přibližně '+f(100*DB.star.limits[idx].lam_sufficient,5)+' % ceny prvního.</p>';
}
for(const [id,t] of [['starZero',0],['starTight',95],['starFail',100],['starThird',200+(1/3-.1)/.009]]){
 $(id).onclick=()=>{$('starLambda').value=t;starReport()};
}
$('starLambda').oninput=starReport;$('starLength').onchange=starReport;
starDraw();$('starThird').click();
