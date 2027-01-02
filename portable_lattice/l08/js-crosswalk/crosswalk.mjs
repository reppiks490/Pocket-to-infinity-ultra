/* Pure selected-version typed crosswalk audit; numeric lexemes retained as typed scalars. */
export const MAX_BYTES=2097152;
const encoder=new TextEncoder(),fail=()=>{throw new TypeError("Invalid bounded crosswalk request");};
class Numeric{constructor(kind,value){this.kind=kind;this.value=value;}}
function parse(text){
 if(typeof text!=="string"||encoder.encode(text).length>MAX_BYTES)fail();
 let i=0;const ws=()=>{while(i<text.length&&" \t\r\n".includes(text[i]))i++;};
 const number=/-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?/y;
 function str(){
  if(text[i++]!=='"')fail();const s=i-1;
  while(i<text.length){const c=text[i++];if(c==='"')return JSON.parse(text.slice(s,i));if(c==="\\"){if(i===text.length)fail();i++;}}fail();
 }
 function read(depth){
  if(depth>16)fail();ws();const c=text[i];
  if(c==='"')return str();
  if(c==="{"){
   i++;ws();const o=Object.create(null);if(text[i]==="}"){i++;return o;}
   for(;;){ws();const k=str();if(Object.hasOwn(o,k))fail();ws();if(text[i++]!==":")fail();o[k]=read(depth+1);ws();if(text[i]==="}"){i++;return o;}if(text[i++]!==",")fail();}
  }
  if(c==="["){
   i++;ws();const a=[];if(text[i]==="]"){i++;return a;}
   for(;;){if(a.length>=10000)fail();a.push(read(depth+1));ws();if(text[i]==="]"){i++;return a;}if(text[i++]!==",")fail();}
  }
  for(const [t,v] of [["true",true],["false",false],["null",null]])if(text.startsWith(t,i)){i+=t.length;return v;}
  number.lastIndex=i;const m=number.exec(text);if(!m||m[0].length>620)fail();const token=m[0];i+=token.length;
  if(/[.eE]/.test(token)){const v=Number(token);if(!Number.isFinite(v))fail();return new Numeric("real",v===0?0:v);}
  const v=BigInt(token);if((v<0n?-v:v).toString(2).length>2048)fail();return new Numeric("integer",v);
 }
 const q=read(0);ws();if(i!==text.length)fail();return q;
}
function shape(o,k){
 if(o===null||typeof o!=="object"||Array.isArray(o)||o instanceof Numeric||Object.keys(o).length!==k.length||!k.every(x=>Object.hasOwn(o,x)))fail();
}
function text(v,version=false){
 if(typeof v!=="string"||encoder.encode(v).length>512)fail();
 for(const c of v){const n=c.codePointAt(0);if(n>=0xd800&&n<=0xdfff)fail();}
 if(version&&/^[\u0009-\u000D\u001C-\u0020\u0085\u00A0\u1680\u2000-\u200A\u2028\u2029\u202F\u205F\u3000]*$/u.test(v))fail();return v;
}
function cp(a,b){const x=Array.from(a,c=>c.codePointAt(0)),y=Array.from(b,c=>c.codePointAt(0));for(let i=0;i<Math.min(x.length,y.length);i++)if(x[i]!==y[i])return x[i]-y[i];return x.length-y.length;}
function category(v){
 const kind=v instanceof Numeric?v.kind:typeof v==="boolean"?"boolean":typeof v==="string"?"string":null;
 if(!kind)fail();if(kind==="string")text(v);
 const scalar=v instanceof Numeric?v.value:v;
 return {kind,scalar,value:v,key:JSON.stringify([kind,String(scalar)])};
}
function cmp(a,b){
 if(a.kind!==b.kind)return cp(a.kind,b.kind);
 if(a.kind==="string")return cp(a.scalar,b.scalar);
 return a.scalar===b.scalar?0:a.scalar<b.scalar?-1:1;
}
function vocab(a){
 if(!Array.isArray(a)||a.length>1000)fail();const m=new Map();
 for(const v of a){const c=category(v);if(m.has(c.key))fail();m.set(c.key,c);}return m;
}
function project(set,lookup){return [...set].map(k=>lookup.get(k)).sort(cmp).map(c=>c.value);}
function add(m,a,b){if(!m.has(a))m.set(a,new Set());m.get(a).add(b);}
function auditVersion(edges,s,t,mode){
 const forward=new Map(),reverse=new Map(),duplicates=[],unknown=[];
 const sorted=[...edges.values()].sort((x,y)=>cmp(x.a,y.a)||cmp(x.b,y.b));
 let count=0;
 for(const {a,b,n} of sorted){
  count+=n;if(n>1)duplicates.push({source:a.value,target:b.value,count:n});
  if(!s.has(a.key)||!t.has(b.key)){unknown.push({source:a.value,target:b.value,count:n,unknown_source:!s.has(a.key),unknown_target:!t.has(b.key)});continue;}
  add(forward,a.key,b.key);add(reverse,b.key,a.key);
 }
 const conflicts=[...forward.keys()].map(k=>s.get(k)).sort(cmp).flatMap(a=>forward.get(a.key).size>1?[{source:a.value,targets:project(forward.get(a.key),t)}]:[]);
 const violations=mode==="one_to_one"?[...reverse.keys()].map(k=>t.get(k)).sort(cmp).flatMap(b=>reverse.get(b.key).size>1?[{target:b.value,sources:project(reverse.get(b.key),s)}]:[]):[];
 const missing=project([...s.keys()].filter(k=>!forward.has(k)),s),uncovered=project([...t.keys()].filter(k=>!reverse.has(k)),t);
 const result={counts:{edges:count,unique_valid_edges:[...forward.values()].reduce((n,x)=>n+x.size,0),mapped_sources:forward.size,covered_targets:reverse.size},
  unmapped_sources:missing,uncovered_targets:uncovered,duplicate_edges:duplicates,unknown_edges:unknown,conflicting_sources:conflicts,cardinality_violations:violations,
  valid:![missing,uncovered,duplicates,unknown,conflicts,violations].some(a=>a.length)};
 return {result,forward};
}
function stable(v){
 if(v instanceof Numeric){
  if(v.kind==="integer")return String(v.value);
  const repr=String(v.value);return /[.eE]/.test(repr)?repr:repr+".0";
 }
 if(v===null||typeof v==="boolean"||typeof v==="number"||typeof v==="string")return JSON.stringify(v);
 if(Array.isArray(v))return "["+v.map(stable).join(",")+"]";
 return "{"+Object.keys(v).sort(cp).map(k=>JSON.stringify(k)+":"+stable(v[k])).join(",")+"}";
}
export function audit(textInput){
 const q=parse(textInput);shape(q,["source_vocab","target_vocab","selected_version","cardinality","edges"]);
 const s=vocab(q.source_vocab),t=vocab(q.target_vocab),sel=text(q.selected_version,true),mode=q.cardinality;
 if(!["one_to_one","many_to_one"].includes(mode)||!Array.isArray(q.edges)||q.edges.length>10000)fail();
 const groups=new Map([[sel,new Map()]]);
 for(const e of q.edges){
  shape(e,["source","target","version"]);const ver=text(e.version,true),a=category(e.source),b=category(e.target);
  if(!groups.has(ver)){if(groups.size>=32)fail();groups.set(ver,new Map());}
  const g=groups.get(ver),k=JSON.stringify([a.key,b.key]);if(g.has(k))g.get(k).n++;else g.set(k,{a,b,n:1});
 }
 const selected=auditVersion(groups.get(sel),s,t,mode),other_versions=[],version_differences=[];
 for(const ver of [...groups.keys()].sort(cp)){
  if(ver===sel)continue;const other=auditVersion(groups.get(ver),s,t,mode);other_versions.push({version:ver,audit:other.result});
  for(const a of [...selected.forward.keys()].filter(k=>other.forward.has(k)).map(k=>s.get(k)).sort(cmp)){
   const x=selected.forward.get(a.key),y=other.forward.get(a.key);
   if(x.size!==y.size||[...x].some(k=>!y.has(k)))version_differences.push({version:ver,source:a.value,other_targets:project(y,t),selected_targets:project(x,t)});
  }
 }
 const present=groups.get(sel).size>0;
 // Return exact JSON text because native JS objects cannot serialize bigint
 // or preserve real 1.0 versus integer 1 via JSON.stringify.
 return stable({selected_version:sel,selected_version_present:present,cardinality:mode,valid:present&&selected.result.valid,selected:selected.result,other_versions,version_differences});
}
