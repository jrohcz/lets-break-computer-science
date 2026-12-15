const demandPalette={BB:'#244773',BQ:'#006c61',QQ:'#8f4113',RQ:'#784581'};
function demandRank(idx,mode,p){
 const u=mode==='iid'?p*p:mode==='bursts'?p:Math.max(0,2*p-1);
 let w=null,b=Infinity;
 for(let [key,t,c,g,h] of DB.demand[idx].candidates){
   const fee=c+g*p+h*u;
   if(key==='BB')b=Math.min(b,fee);
   if(!w||fee<w.fee)w={key,t,fee};
 }
 return {...w,b,gain:1-w.fee/b};
}
function demandRender(){
 const idx=+$('demandLam').value,mode=$('demandPattern').value,p=+$('demandTime').value;
 const v=demandRank(idx,mode,p),s=DB.demand[idx].ranges.filter(x=>x[0]===mode);
 $('demandTimeOut').value=f(100*p,2)+' %';
 const x=i=>23+354*i;
 let svg='<svg role="img" aria-label="Nejlevnější konstrukce od samých úprav po samé kroky času" viewBox="0 0 400 126">';
 for(let [_,a,b,key,t] of s){
   svg+='<rect x="'+x(a)+'" y="37" width="'+(x(b)-x(a)+.2)+'" height="45" fill="'+demandPalette[key]+'"/>';
   if(b-a>.1)svg+='<text x="'+x((a+b)/2)+'" y="66" text-anchor="middle" fill="#fff" font-weight="650" font-size="17">'+key+' · '+t+'</text>';
 }
 for(let z=0;z<=1;z+=.25)svg+='<text x="'+x(z)+'" y="105" text-anchor="middle" font-size="14" fill="#334955">'+(100*z)+'%</text>';
 svg+='<path d="M'+(x(p)-7)+' 21 h14 l-7 11 z" fill="#102e36"/><line x1="'+x(p)+'" y1="34" x2="'+x(p)+'" y2="84" stroke="#fff" stroke-dasharray="3,3" opacity=".8"/>';
 $('demandPlot').innerHTML=svg+'</svg>';
 $('demandResult').innerHTML='<div class="small">'+v.key+' · oběh '+v.t+'</div><h3>'+f(v.fee/1000,2)+' tis. k<sub>B</sub>T</h3><p>'+(v.key==='BB'?'Přímá binární sestava má nejnižší cenu.':'O '+f(v.gain*100,2)+' % levnější než BB se stejnou zátěží.')+'</p>';
 const statements=s.slice(1).map(([_,lo,hi,key,t],j)=>'Při '+f(100*lo,2)+' % '+(key===s[j][3]?'se změní jen oběh na číslo '+t:'přejde prvenství na '+key)+'.');
 $('demandRanges').textContent=(statements.join(' ')||'BB zůstává nejlevnější pro všechny podíly času.')+' Číslo za písmeny určuje pořadí osmi poloh času. Pro každý režim vybíráme ze všech dvanácti oběhů a původního zapojení.';
}
function demandSet(p){
 $('demandTime').value=p;$('demandLam').value='1';$('demandPattern').value='iid';demandRender()
}
$('demandTime').oninput=demandRender;$('demandLam').onchange=demandRender;
$('demandPattern').onchange=demandRender;
$('demandBase').onclick=()=>demandSet(1/9);$('demandSwap').onclick=()=>demandSet(.38);
$('demandOften').onclick=()=>demandSet(.90);demandSet(1/9);
