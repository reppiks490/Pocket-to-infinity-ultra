/* Pure offline schema drift; numeric lexical category is preserved, values are not returned. */
export const MAX_BYTES=1048576;
const INTEGER=Symbol("integer"),REAL=Symbol("real"),EMPTY="uncomparable_empty_snapshot";
const encoder=new TextEncoder(),fail=()=>{throw new TypeError("Invalid bounded schema request");};
function object(x){return x!==null&&typeof x==="object"&&!Array.isArray(x);}
function keys(x,k){return object(x)&&Object.keys(x).length===k.length&&k.every(v=>Object.hasOwn(x,v));}
function parse(text){
 if(typeof text!=="string"||encoder.encode(text).length>MAX_BYTES)fail();
 let i=0;const ws=()=>{while(i<text.length&&" \t\r\n".includes(text[i]))i++;};
 const number=/-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?/y;
 function str(){
  if(text[i++]!=='"')fail();const start=i-1;
  while(i<text.length){const c=text[i++];if(c==='"')return JSON.parse(text.slice(start,i));if(c==="\\"){if(i===text.length)fail();i++;}}
  fail();
 }
 function value(depth){
  if(depth>16)fail();ws();const c=text[i];
  if(c==='"')return str();
  if(c==="{"){
   i++;ws();const o=Object.create(null);if(text[i]==="}"){i++;return o;}
   for(;;){ws();const k=str();if(Object.hasOwn(o,k))fail();ws();if(text[i++]!==":")fail();o[k]=value(depth+1);ws();if(text[i]==="}"){i++;return o;}if(text[i++]!==",")fail();}
  }
  if(c==="["){
   i++;ws();const a=[];if(text[i]==="]"){i++;return a;}
   for(;;){if(a.length>=1000)fail();a.push(value(depth+1));ws();if(text[i]==="]"){i++;return a;}if(text[i++]!==",")fail();}
  }
  for(const [t,v] of [["true",true],["false",false],["null",null]])if(text.startsWith(t,i)){i+=t.length;return v;}
  number.lastIndex=i;const m=number.exec(text);if(!m)fail();const token=m[0];i+=token.length;
  if(/[.eE]/.test(token)){if(!Number.isFinite(Number(token)))fail();return REAL;}
  if(token.length>17||!Number.isSafeInteger(Number(token)))fail();return INTEGER;
 }
 const req=value(0);ws();if(i!==text.length||!keys(req,["before","after"]))fail();return req;
}
function checkText(v,limit){
 if(typeof v!=="string"||encoder.encode(v).length>limit)fail();
 for(const c of v){const n=c.codePointAt(0);if(n>=0xd800&&n<=0xdfff)fail();}
}
function kind(v){
 if(v===null)return "null";if(typeof v==="boolean")return "boolean";
 if(v===INTEGER)return "integer";if(v===REAL)return "real";
 if(typeof v==="string"){checkText(v,4096);return "string";}fail();
}
function scan(rows,fields){
 if(!Array.isArray(rows)||rows.length>1000)fail();
 const counts=new Map();
 for(const r of rows){
  if(!object(r)||Object.keys(r).length>128)fail();
  for(const [k,v] of Object.entries(r)){
   checkText(k,128);fields.add(k);if(fields.size>128)fail();
   if(!counts.has(k))counts.set(k,new Map());const c=counts.get(k),type=kind(v);c.set(type,(c.get(type)??0)+1);
  }
 }
 return counts;
}
function cpSort(a,b){
 const x=Array.from(a,c=>c.codePointAt(0)),y=Array.from(b,c=>c.codePointAt(0));
 for(let i=0;i<Math.min(x.length,y.length);i++)if(x[i]!==y[i])return x[i]-y[i];return x.length-y.length;
}
function snapshot(c,n){
 c=c??new Map();const present=[...c.values()].reduce((x,y)=>x+y,0);
 return {present,absent:n-present,null:c.get("null")??0,types:Object.fromEntries([...c].filter(([k])=>k!=="null").sort(([a],[b])=>cpSort(a,b))),required_observed:n?present===n:null};
}
function change(b,bn,a,an){
 if(!bn||!an)return EMPTY;const d=a*bn-b*an;return d>0?"increased":d<0?"decreased":"unchanged";
}
export function compare(text){
 const req=parse(text),fields=new Set(),b=scan(req.before,fields),a=scan(req.after,fields);
 const bn=req.before.length,an=req.after.length,both=Boolean(bn&&an);
 const output=[...fields].sort(cpSort).map(field=>{
  const before=snapshot(b.get(field),bn),after=snapshot(a.get(field),an),bt=Object.keys(before.types),at=Object.keys(after.types);
  return {field,before,after,presence_change:!both?EMPTY:!before.present?"introduced":!after.present?"removed":"observed_on_both_sides",
    types_added:both?at.filter(x=>!bt.includes(x)).sort():[],types_removed:both?bt.filter(x=>!at.includes(x)).sort():[],
    absent_rate_change:change(before.absent,bn,after.absent,an),null_rate_change:change(before.null,bn,after.null,an)};
 });
 return {schema:"pocket.lattice.l01.observed_schema_drift.v1",observation_only:true,rows_before:bn,rows_after:an,comparison_available:both,fields:output};
}
