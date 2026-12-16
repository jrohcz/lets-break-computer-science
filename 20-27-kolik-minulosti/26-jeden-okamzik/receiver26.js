/* E26. Only the integer s is carried between events. All remaining
   functions and mappings are fixed by the same measured public task. */
function makeReceiver26(bytes) {
  "use strict";
  if (bytes.length !== 5148 || bytes[0] !== 82 || bytes[1] !== 50 || bytes[2] !== 54 || bytes[3] !== 1)
    throw Error("Tato pravidla nepatří k pokusu 26.");
  const u16 = i => bytes[i] + 256*bytes[i+1];
  const starts = Array.from({length:19},(_,k)=>u16(22+2*k));
  const order = Array.from(bytes.slice(4,22));
  if (starts[0]!==0 || starts[10]!==508 || starts[11]!==757 || starts[17]!==1021 || starts[18]!==1023)
    throw Error("Poškozené hranice stavů.");
  function valid(s) {
    if (!Number.isInteger(s) || s<0 || s>=1023) throw Error("Číslo je mimo rozsah 0 až 1 022.");
    return s;
  }
  function stage(s) {
    valid(s);
    return starts.findIndex(x=>x>s)-1;
  }
  function positions(s) {
    const k=stage(s);
    if(k===17) return [];
    return k===10 ? order.slice(10,12) : [order[k+(k>10)]];
  }
  function step(s,a,b=0) {
    valid(s);
    if ((a!==0&&a!==1)||(b!==0&&b!==1)) throw Error("Volba musí být 0 nebo 1.");
    const joint=s>=508&&s<757;
    const base=2*s+2*Math.min(249,Math.max(0,s-508));
    return valid(u16(60+2*(base+(joint?2*a+b:a))));
  }
  function decode(data) {
    if (data.length!==2) throw Error("Záznam musí mít právě dva bajty.");
    return valid(data[0]+256*data[1]);
  }
  function encode(s) {valid(s);return Uint8Array.of(s&255,s>>>8);}
  function output(s) {valid(s);return s===1021?"was":s===1022?"had":null;}
  return Object.freeze({step,positions,stage,output,decode,encode});
}
