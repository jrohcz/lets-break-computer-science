/* Headless functional control of both embedded scripts and all actions.
   This checks event wiring and data flow, not rendering or the OS picker. */
"use strict";
const vm=require("node:vm"),fs=require("node:fs"),path=require("node:path"),a=require("node:assert/strict");
const html=fs.readFileSync(path.join(__dirname,"Dva-bajty.html"),"utf8");
const [engine,ui]=Array.from(html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g),r=>r[1]);
const dom={};
let download=null;
class Element{
  constructor(tag){this.tag=tag;this.children=[];this.attributes={};this.textContent="";this.value="";}
  set id(v){this.name=v;dom[v]=this;}
  append(...items){this.children.push(...items);}
  add(x){if(!this.children.length)this.value=x.value;this.append(x);}
  replaceChildren(...items){
    if(this.name==="questions"){delete dom.choice0;delete dom.choice1;}
    this.children=items;
  }
  setAttribute(k,v){this.attributes[k]=v;}
  click(){if(this.onclick)this.onclick();else if(this.tag==="a")download=this.href;}
  remove(){}
}
for(const match of html.matchAll(/<([a-z]+)[^>]* id="([^"]+)"/g)){
  const e=new Element(match[1]);e.id=match[2];
}
const context=vm.createContext({
  Uint8Array,atob,Blob,
  document:{getElementById:name=>dom[name],body:new Element("body"),createElement:tag=>new Element(tag)},
  URL:{createObjectURL:blob=>blob,revokeObjectURL:()=>{}},
  setTimeout:f=>f(),Option:class{constructor(text,value){this.text=text;this.value=value;}}
});
vm.runInContext(engine,context);
vm.runInContext(ui,context);
const press=name=>dom[name].click();
const same=(word,answer)=>{a.equal(dom.code.textContent,String(word));a.equal(dom.answer.textContent,answer);};
const open=file=>dom.open.onchange({target:{files:[file]}});
(async()=>{
  same(547,"…");a.equal(dom.questions.children.length,2);
  a.equal(dom.text.children.map(n=>n.textContent).join(""),"Once upon a time, a little girl found a very old computer in a box");
  press("save");a.equal(download.size,2);
  a.equal(Buffer.from(await download.arrayBuffer()).toString("hex"),"2302");
  press("advance");same(807,"…");a.equal(dom.questions.children.length,1);
  press("finish");same(1021,"was");a.equal(dom.finish.hidden,true);
  await open(download);same(547,"…");dom.choice1.value="1";press("advance");same(782,"…");
  press("finish");same(1022,"had");press("example");press("finish");same(1021,"was");
  press("example");dom.choice1.value="1";press("finish");same(1022,"had");
  press("start");same(0,"…");
  for(const key of "0010000000"){dom.choice0.value=key;press("advance");}
  same(547,"…");
  for(const raw of [[0],[255,3],[255,255],[0,0,0]]){
    await open(new Blob([Uint8Array.from(raw)]));
    a.equal(dom.notice.className,"error");same(547,"…");
  }
  for(let n=0;n<1023;n++){
    await open(new Blob([Uint8Array.of(n&255,n>>8)]));
    a.equal(dom.code.textContent,String(n));
    press("save");a.equal(download.size,2);
    a.equal(Buffer.from(await download.arrayBuffer()).readUInt16LE(),n);
  }
  console.log("Page controls OK. Both paths, all 1023 two-byte round trips and four invalid files.");
})().catch(err=>{console.error(err);process.exitCode=1;});
