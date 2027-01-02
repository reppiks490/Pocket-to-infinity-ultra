/* Independent portable integer-only typed FK parent snapshot impact. */
export const MAX_BYTES=4194304;
function requireValid(ok) {
  if (!ok) throw new RangeError("Invalid bounded synthetic panel request.");
}
const own = (obj, key) => Object.prototype.hasOwnProperty.call(obj, key);
const isObject = obj => obj !== null && typeof obj === "object" && !Array.isArray(obj);

/* JSON.parse loses duplicate keys. This limited grammar retains exact duplicate
 * checks. Numbers permitted only as safe signed integer tokens; no decimal/exponent/-0. Standard JSON
 * strings still use JSON.parse on one string token after lexical scanning.
 */
export function decodeRequest(text) {
  requireValid(typeof text === "string" && text.length <= MAX_BYTES &&
               new TextEncoder().encode(text).length <= MAX_BYTES);
  let cursor = 0;
  function white() {
    while (cursor < text.length && " \t\r\n".includes(text[cursor])) cursor++;
  }
  function string() {
    requireValid(text[cursor] === '"');
    const start = cursor++;
    while (cursor < text.length) {
      const ch = text[cursor++];
      if (ch === '"') return JSON.parse(text.slice(start, cursor));
      if (ch === "\\") {
        requireValid(cursor < text.length);
        cursor++;
      }
    }
    requireValid(false);
  }
  function value(depth) {
    requireValid(depth <= 16);
    white();
    const ch = text[cursor];
    if (ch === '"') return string();
    if (ch === "{") {
      const obj = Object.create(null);
      cursor++;
      white();
      if (text[cursor] === "}") { cursor++; return obj; }
      while (true) {
        white();
        const key = string();
        requireValid(!own(obj, key));
        white();
        requireValid(text[cursor++] === ":");
        obj[key] = value(depth + 1);
        white();
        if (text[cursor] === "}") { cursor++; return obj; }
        requireValid(text[cursor++] === ",");
      }
    }
    if (ch === "[") {
      const arr = [];
      cursor++;
      white();
      if (text[cursor] === "]") { cursor++; return arr; }
      while (true) {
        requireValid(arr.length < 10000);
        arr.push(value(depth + 1));
        white();
        if (text[cursor] === "]") { cursor++; return arr; }
        requireValid(text[cursor++] === ",");
      }
    }
    for (const [token, parsed] of [["true", true], ["false", false], ["null", null]]) {
      if (text.startsWith(token, cursor)) { cursor += token.length; return parsed; }
    }
    const match=/^-?(?:0|[1-9][0-9]*)/.exec(text.slice(cursor));
    requireValid(match!==null && match[0]!=="-0" && match[0].length<=17);
    const n=Number(match[0]);requireValid(Number.isSafeInteger(n));
    cursor+=match[0].length;return n; // decimal and exponent suffix fail grammar
  }
  const req = value(0);
  white();
  requireValid(cursor === text.length && isObject(req) &&
               keys(req, ["parents_before","parents_after","children","parent_keys","child_keys"]));
  return req;
}

const keys=(x,ks)=>isObject(x)&&Object.keys(x).length===ks.length&&ks.every(k=>own(x,k));
const STATES=["valid","ambiguous","orphan","absent","null"];
function str(v,bound,nonblank=false){
  requireValid(typeof v==="string"&&Array.from(v).length<=bound);
  for(const c of v){let n=c.codePointAt(0);requireValid(n<0xd800||n>0xdfff);}
  requireValid(!nonblank||!/^[\u0009-\u000D\u001C-\u0020\u0085\u00A0\u1680\u2000-\u200A\u2028\u2029\u202F\u205F\u3000]*$/u.test(v));return v;
}
function typed(v){
  if(v===null)return ["null"];
  if(typeof v==="boolean")return ["bool",v];
  if(typeof v==="number"){requireValid(Number.isSafeInteger(v)&&!Object.is(v,-0));return ["int",v];}
  return ["string",str(v,4096)];
}
function keyFields(v){requireValid(Array.isArray(v)&&v.length>=1&&v.length<=16);let a=v.map(x=>str(x,256,true));requireValid(new Set(a).size===a.length);return a;}
function classify(rows,ks){
  requireValid(Array.isArray(rows)&&rows.length<=10000);
  return rows.map((r,index)=>{
    requireValid(isObject(r)&&Object.keys(r).length<=64);
    for(const [k,v] of Object.entries(r)){str(k,256);typed(v);}
    const absent_positions=[],null_positions=[];
    ks.forEach((k,i)=>{if(!own(r,k))absent_positions.push(i);else if(r[k]===null)null_positions.push(i);});
    if(absent_positions.length||null_positions.length)return [null,{index,status:absent_positions.length?"absent":"null",absent_positions,null_positions}];
    return [JSON.stringify(ks.map(k=>typed(r[k]))),{index}];
  });
}
function partition(rows,labels){
  const out={input:rows.length,...Object.fromEntries(labels.map(k=>[k,0]))};
  for(const r of rows)out[r.status]++;return out;
}
function audit(parents,children,pk,ck){
  const pp=classify(parents,pk),cc=classify(children,ck),by=new Map();
  for(const [key,out] of pp)if(key!==null){if(!by.has(key))by.set(key,[]);by.get(key).push(out.index);}
  const dup=new Map(),groups=[];
  for(const [key,list] of by)if(list.length>1){dup.set(key,groups.length);groups.push({group_id:groups.length,parent_indices:list});}
  for(const [key,out] of pp)if(key!==null)Object.assign(out,dup.has(key)?{status:"duplicate",group_id:dup.get(key)}:{status:"unique"});
  for(const [key,out] of cc)if(key!==null)Object.assign(out,!by.has(key)?{status:"orphan"}:dup.has(key)?{status:"ambiguous",group_id:dup.get(key)}:{status:"valid",parent_index:by.get(key)[0]});
  const p=pp.map(x=>x[1]),c=cc.map(x=>x[1]);
  return {parent_keys:pk,child_keys:ck,parents:p,children:c,duplicate_parent_groups:groups,
    counts:{parents:partition(p,["unique","duplicate","absent","null"]),children:partition(c,STATES)}};
}
function asciiLength(v){return JSON.stringify(v).replace(/[\u007f-\uffff]/g,c=>"\\u"+c.charCodeAt(0).toString(16).padStart(4,"0")).length;}
export function impact(spec){
  requireValid(keys(spec,["parents_before","parents_after","children","parent_keys","child_keys"]));
  const pk=keyFields(spec.parent_keys),ck=keyFields(spec.child_keys);requireValid(pk.length===ck.length);
  const before=audit(spec.parents_before,spec.children,pk,ck),after=audit(spec.parents_after,spec.children,pk,ck);
  requireValid(asciiLength(spec)<=MAX_BYTES);
  const indices=Object.fromEntries(STATES.map(x=>[x,Object.fromEntries(STATES.map(y=>[y,[]]))])),changed_indices=[];
  before.children.forEach((r,i)=>{const n=after.children[i];indices[r.status][n.status].push(i);if(r.status!==n.status)changed_indices.push(i);});
  const matrix=Object.fromEntries(STATES.map(x=>[x,Object.fromEntries(STATES.map(y=>[y,indices[x][y].length]))]));
  return {before,after,matrix,indices,changed_indices,counts:{children:spec.children.length,changed:changed_indices.length,unchanged:spec.children.length-changed_indices.length}};
}
