let testAgenda=3;
function cornerWitness(x){
 const shift=(t)=>((x>>t)|(x<<(8-t)))&255;
 const side=(t,u)=>Array.from({length:8},(_,k)=>shift(t)^(1<<k)).concat(shift(u));
 const a=side(7,6),b=side(1,2),common=new Set(a.filter(y=>b.includes(y)));
 const live=shift(2)!==x;
 return {a,b,common,live,forced:live&&!common.size}
}
function drawCorners(){
 const {a,b,common,live,forced}=cornerWitness(testAgenda);
 [...$('cornerSlots').children].forEach((el,k)=>{
   const busy=!!(testAgenda&(1<<k));
   el.setAttribute('aria-pressed',String(busy));
   el.setAttribute('aria-label',(k?'Místo +'+k:'Přítomnost')+(busy?', obsazeno':', volno'));
   el.textContent=busy?'●':'○'
 });
 const item=x=>'<div class="tinySlots'+(common.has(x)?' match':'')+'" aria-label="Rozvrh '+Array.from({length:8},(_,i)=>(x>>i)&1).join('')+'">'+Array.from({length:8},(_,i)=>'<i'+((x>>i)&1?' class="mark"':'')+'></i>').join('')+'</div>';
 $('cornerOptions').innerHTML=[a,b].map((arr,j)=>'<div><b>'+(j?'Z pozdějšího':'Z dřívějšího')+'</b>'+arr.map(item).join('')+'</div>').join('');
 $('cornerResult').className='score space'+(forced?'':' bad');
 $('cornerResult').innerHTML='<b>'+(forced?'Žádný společný rozvrh':live?'Počet společných možností je '+common.size:'Krátká perioda')+'</b><p>'+(forced?'Zatáčka je vyloučena. Čas musí v tomto místě pokračovat po téže ose.':live?'Tento rozvrh sám zatáčku nevyloučí. Zkus dvě sousední schůzky.':'U tohoto rozvrhu nemusí čas využít oba směry. Zkus dvě sousední schůzky.')+'</p>';
}
for(let j=0;j<8;j++){
 const b=document.createElement('button');b.onclick=()=>{testAgenda^=1<<j;drawCorners()};
 $('cornerSlots').append(b)
}
$('cornerPair').onclick=()=>{testAgenda=3;drawCorners()};
$('cornerOne').onclick=()=>{testAgenda=1;drawCorners()};
$('cornerNow').onclick=()=>{testAgenda=readAgenda();drawCorners()};
drawCorners();
