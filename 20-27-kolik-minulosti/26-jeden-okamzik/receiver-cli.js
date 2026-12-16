/* Read the receiver embedded in the deliverable. This file plus
   Dva-bajty.html is the entire command line reader. No lab imports. */
"use strict";
const fs=require("node:fs"),path=require("node:path"),vm=require("node:vm");
const check=require("node:assert/strict");
const page=fs.readFileSync(path.join(__dirname,"Dva-bajty.html"),"utf8");
const logic=page.split('<script id="receiver-engine">')[1].split('</script>')[0];
const rules=Buffer.from(page.match(/atob\("([a-zA-Z0-9+/=]+)"\)/)[1],"base64");
const api=vm.runInNewContext(logic+"\n;makeReceiver26",{Uint8Array})(rules);
const hex=s=>Buffer.from(api.encode(s)).toString("hex");

function advance(s,str){
  check.match(str,/^[01]*$/);
  let i=0;
  while(i<str.length){
    const count=api.positions(s).length;
    if(!count)throw Error("Volby za koncem příběhu.");
    if(i+count>str.length)throw Error("Dvojice musí přijít společně.");
    s=api.step(s,Number(str[i]),count===2?Number(str[i+1]):0);
    i+=count;
  }
  return s;
}
function full(){
  const raw=Buffer.alloc(262144);
  let n=0,was=0,had=0;
  function walk(s) {
    const out=api.output(s);
    if(out!==null) {
      check.ok(n<raw.length);
      raw[n++]=Number(out==="had");
      if(out==="had")had++;else was++;
      return;
    }
    const two=api.positions(s).length===2;
    for(let i=0;i<2;i++)for(let j=0;j<=(two?1:0);j++)walk(api.step(s,i,j));
  }
  walk(0);
  check.equal(n,262144);
  check.equal(was,124005);
  check.equal(had,138139);
  return raw;
}
function rows(){
  const data=Buffer.alloc(1023*4*2);
  for(let s=0;s<1023;s++){
    check.equal(api.decode(api.encode(s)),s);
    for(let pair=0;pair<4;pair++){
      const target=api.step(s,pair>>1,pair&1);
      data.writeUInt16LE(target,2*(s*4+pair));
      if(api.output(s))check.equal(target,s);
      else check.equal(api.stage(target),api.stage(s)+1);
    }
  }
  for(const a of [[],[0],[0,0,0],[255,3],[255,255]])check.throws(()=>api.decode(Uint8Array.from(a)));
  check.throws(()=>advance(547,"1"));
  check.throws(()=>advance(1021,"0"));
  return data;
}
const [source,stream=""]=process.argv.slice(2);
if(source==="--truth")process.stdout.write(full());
else if(source==="--transitions")process.stdout.write(rows());
else if(source==="--verify"){
  console.log(JSON.stringify({transitions:rows().length/2,histories:full().length}));
}else{
  if(!source)throw Error("Zadej čtyři hexadecimální číslice nebo název souboru .e26 a případné další volby.");
  const raw=/^[0-9a-f]{4}$/i.test(source)?Buffer.from(source,"hex"):fs.readFileSync(source);
  const start=api.decode(raw);
  if(stream==="--six"){
    const answers=Array.from({length:64},(_,i)=>api.output(advance(start,i.toString(2).padStart(6,"0"))));
    check.ok(answers.every(x=>x!==null));
    console.log(JSON.stringify(answers));
  }else{
    const word=advance(start,stream);
    console.log(JSON.stringify({word,hex:hex(word),answer:api.output(word)}));
  }
}
