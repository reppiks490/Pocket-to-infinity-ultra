/* Pure independent exact-byte JSONL quarantine projection, Web Crypto SHA256. */
export const MAX_INPUT=2097152;
const MAX_LINES=10000, MAX_LINE=65536, MAX_RECORD=32768;
class Reject extends Error{}
const fail=reason=>{throw new Reject(reason);};
const invalid=()=>fail("invalid_json");
const decoder=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true});
const hex=buffer=>Array.from(new Uint8Array(buffer),b=>b.toString(16).padStart(2,"0")).join("");
const hash=async bytes=>hex(await crypto.subtle.digest("SHA-256",bytes));
function checkNesting(text){
  let level=0,quoted=false,escaped=false;
  for(const ch of text){
    if(quoted){
      if(escaped)escaped=false;
      else if(ch==="\\")escaped=true;
      else if(ch==='"')quoted=false;
    }else if(ch==='"')quoted=true;
    else if(ch==="{"||ch==="["){if(++level>64)fail("nesting_too_deep");}
    else if(ch==="}"||ch==="]"){if(--level<0)invalid();}
  }
}
function parse(text){
  let pos=0;
  const white=()=>{while(pos<text.length&&" \t\r\n".includes(text[pos]))pos++;};
  function string(){
    if(text[pos]!=='"')invalid();
    const start=pos++;
    while(pos<text.length){
      const ch=text[pos++];
      if(ch==='"'){try{return JSON.parse(text.slice(start,pos));}catch{invalid();}}
      if(ch==="\\"){if(pos===text.length)invalid();pos++;}
    }
    invalid();
  }
  // Sticky exact JSON token scanner, avoiding int conversion/truncation.
  const number=/-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?/y;
  function value(){
    white();const c=text[pos];
    if(c==='"')return string();
    if(c==="{"){
      pos++;white();const pairs=[];
      if(text[pos]==="}"){pos++;return new Map();}
      while(true){
        white();const k=string();white();if(text[pos++]!==":")invalid();
        pairs.push([k,value()]);white();
        if(text[pos]==="}"){pos++;break;}
        if(text[pos++]!==",")invalid();
      }
      // Python object_pairs_hook runs after the complete object is parsed.
      const map=new Map();
      for(const [k,v] of pairs){if(map.has(k))fail("duplicate_key");map.set(k,v);}
      return map;
    }
    if(c==="["){
      pos++;white();const a=[];
      if(text[pos]==="]"){pos++;return a;}
      while(true){a.push(value());white();if(text[pos]==="]"){pos++;return a;}if(text[pos++]!==",")invalid();}
    }
    for(const [token,v] of [["true",true],["false",false],["null",null]]){
      if(text.startsWith(token,pos)){pos+=token.length;return v;}
    }
    for(const token of ["NaN","Infinity","-Infinity"])if(text.startsWith(token,pos))fail("nonfinite_number");
    number.lastIndex=pos;const m=number.exec(text);
    if(!m)invalid();const token=m[0];pos+=token.length;
    const floating=/[.eE]/.test(token);
    if((floating?token.length:token.replace(/^-/,"").length)>512)fail("number_too_long");
    if(floating&&!Number.isFinite(Number(token)))fail("nonfinite_number");
    return true; // scalar only; never retain raw numeric values
  }
  const record=value();white();if(pos!==text.length)invalid();return record;
}
function unicodeValid(s){
  for(const c of s){const n=c.codePointAt(0);if(n>=0xd800&&n<=0xdfff)return false;}return true;
}
function classify(line){
  if(line.length>MAX_LINE)fail("line_too_long");
  let end=line.length;
  if(line[end-1]===10){end--;if(line[end-1]===13)end--;}
  const payload=line.subarray(0,end);
  if(payload.length>MAX_RECORD)fail("record_too_large");
  if(payload.every(b=>b===32||b===9||b===13))fail("blank_line");
  let text;
  try{text=decoder.decode(payload);}catch{fail("invalid_utf8");}
  checkNesting(text);
  const record=parse(text);
  if(!(record instanceof Map))fail("not_object");
  if(record.size>128)fail("too_many_fields");
  for(const [k,v] of record){
    if(v instanceof Map||Array.isArray(v))fail("non_scalar");
    if(!unicodeValid(k)||(typeof v==="string"&&!unicodeValid(v)))fail("invalid_unicode");
  }
}
export async function quarantine(raw){
  if(!(raw instanceof Uint8Array))throw new TypeError("bytes required");
  if(raw.length>MAX_INPUT)return {error:"input_too_large"};
  const lines=[];let start=0;
  for(let i=0;i<raw.length;i++)if(raw[i]===10){lines.push(raw.subarray(start,i+1));start=i+1;if(lines.length>MAX_LINES)return {error:"too_many_lines"};}
  if(start<raw.length)lines.push(raw.subarray(start));
  if(lines.length>MAX_LINES)return {error:"too_many_lines"};
  const accepted=[],rejected=[];
  // Bound concurrent digest promises for large line arrays.
  for(let offset=0;offset<lines.length;offset+=128){
    const batch=lines.slice(offset,offset+128);
    const results=await Promise.all(batch.map(async(line,j)=>{
      const item={line:offset+j+1,sha256:await hash(line)};
      try{classify(line);return item;}catch(e){if(!(e instanceof Reject))throw e;return {...item,reason:e.message};}
    }));
    for(const item of results)if("reason" in item)rejected.push(item);else accepted.push(item);
  }
  return {input_sha256:await hash(raw),counts:{lines:lines.length,accepted:accepted.length,rejected:rejected.length},accepted,rejected};
}
