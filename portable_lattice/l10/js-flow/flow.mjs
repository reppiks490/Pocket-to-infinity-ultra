/** Pure ES module exact observed survey-flow accounting. */
export const MAX_INPUT_BYTES=1048576;

const enc=new TextEncoder();
const fail=()=>{throw new TypeError('Invalid bounded survey input');};

function cmp(a,b){
 const ai=a[Symbol.iterator](),bi=b[Symbol.iterator]();
 for(;;){
  const x=ai.next(),y=bi.next();
  if(x.done||y.done)return x.done===y.done?0:x.done?-1:1;
  const d=x.value.codePointAt(0)-y.value.codePointAt(0);if(d)return d;
 }
}
const sorted=xs=>[...xs].sort(cmp);
const plain=o=>o!==null&&typeof o==='object'&&!Array.isArray(o)&&[Object.prototype,null].includes(Object.getPrototypeOf(o));
function shape(o,keys){
 if(!plain(o)||Reflect.ownKeys(o).length!==keys.length||!keys.every(k=>Object.hasOwn(o,k)))fail();
 for(const k of keys){const d=Object.getOwnPropertyDescriptor(o,k);if(!d||!('value' in d)||!d.enumerable)fail();}
}
function arr(a,max,min=0){
 if(!Array.isArray(a)||a.length<min||a.length>max||Reflect.ownKeys(a).length!==a.length+1)fail();
 for(let i=0;i<a.length;i++){const d=Object.getOwnPropertyDescriptor(a,String(i));if(!d||!('value' in d))fail();}
}
const pyWhitespace=/^[\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]*$/u;
function id(s){
 if(typeof s!=='string'||s.length>128||pyWhitespace.test(s)||enc.encode(s).length>128)fail();
 for(const ch of s){const cp=ch.codePointAt(0);if(cp>=0xd800&&cp<=0xdfff)fail();}
 return s;
}
function quote(s,ascii){
 const q=JSON.stringify(s);
 return ascii?q.replace(/[\u007f-\uffff]/g,c=>'\\u'+c.charCodeAt(0).toString(16).padStart(4,'0')):q;
}
export function canonical(v,ascii=false){
 if(v===null||typeof v==='boolean')return String(v);
 if(typeof v==='string')return quote(v,ascii);
 if(typeof v==='number'){if(!Number.isSafeInteger(v))fail();return String(v);}
 if(Array.isArray(v))return '['+v.map(x=>canonical(x,ascii)).join(',')+']';
 if(plain(v))return '{'+sorted(Object.keys(v)).map(k=>quote(k,ascii)+':'+canonical(v[k],ascii)).join(',')+'}';
 return fail();
}
/** Strict bounded JSON transport: duplicate decoded keys and all numbers refused. */
export function decode(raw){
 if(!(raw instanceof Uint8Array)||raw.byteLength>MAX_INPUT_BYTES)fail();
 const source=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(raw);
 let i=0,tokens=0;
 const ws=()=>{while(i<source.length&&' \t\r\n'.includes(source[i]))i++;};
 function string(){
  if(source[i++]!=='"')fail();const start=i-1;
  for(;i<source.length;i++){
   const c=source[i];
   if(c==='"'){i++;return JSON.parse(source.slice(start,i));}
   if(c==='\\'){i++;if(i>=source.length)fail();continue;}
   if(c.charCodeAt(0)<32)fail();
  }
  fail();
 }
 function value(depth){
  if(depth>16||++tokens>100000)fail();ws();const c=source[i];
  if(c==='"')return string();
  if(c==='{'){
   i++;ws();const o=Object.create(null);
   if(source[i]==='}'){i++;return o;}
   for(;;){ws();if(source[i]!=='"')fail();const k=string();if(Object.hasOwn(o,k))fail();ws();if(source[i++]!==':')fail();
    o[k]=value(depth+1);ws();const d=source[i++];if(d==='}')return o;if(d!==',')fail();}
  }
  if(c==='['){
   i++;ws();const a=[];
   if(source[i]===']'){i++;return a;}
   for(;;){a.push(value(depth+1));ws();const d=source[i++];if(d===']')return a;if(d!==',')fail();}
  }
  for(const [word,v] of [['true',true],['false',false],['null',null]])if(source.startsWith(word,i)){i+=word.length;return v;}
  fail();
 }
 const out=value(0);ws();if(i!==source.length)fail();return out;
}
const eligibility=['eligible','ineligible','unknown'],statuses=['none','partial','complete','excluded'];
const count=()=>Object.fromEntries(statuses.map(x=>[x,0]));
const group=()=>({records:0,invited:0,not_invited:0,response_status_counts:count(),invited_status_counts:count(),exclusion_reason_counts:Object.create(null)});
function increment(c,k){c[k]=(c[k]||0)+1;}
function fraction(n,d){
 if(!d)return {numerator:n,denominator:d,ratio:null};
 let a=n,b=d;while(b){const t=a%b;a=b;b=t;}
 const x=n/a,y=d/a;return {numerator:n,denominator:d,ratio:y===1?String(x):x+'/'+y};
}
export function report(records){
 arr(records,5000);const seen=new Set(),groups=Object.fromEntries(eligibility.map(x=>[x,group()])),reasons=Object.create(null),total=count();let total_invited=0;
 for(const r of records){
  if(!plain(r))fail();const required=['id','eligibility','invited','response_status'];shape(r,Object.hasOwn(r,'exclusion_reason')?[...required,'exclusion_reason']:required);
  const rid=id(r.id);if(seen.has(rid))fail();seen.add(rid);
  const e=r.eligibility,s=r.response_status,inv=r.invited,reason=Object.hasOwn(r,'exclusion_reason')?r.exclusion_reason:null;
  if(!eligibility.includes(e)||!statuses.includes(s)||typeof inv!=='boolean'||(!inv&&s!=='none'))fail();
  if(s==='excluded'){if(typeof reason!=='string'||reason.length>64||reason.match(/^[a-z][a-z0-9_]{0,63}$/)?.[0]!==reason)fail();}
  else if(reason!==null)fail();
  const g=groups[e];g.records++;g.response_status_counts[s]++;total[s]++;
  if(inv){g.invited++;g.invited_status_counts[s]++;total_invited++;}else g.not_invited++;
  if(s==='excluded'){increment(g.exclusion_reason_counts,reason);increment(reasons,reason);}
 }
 const e=groups.eligible,n=e.records,inv=e.invited,c=e.invited_status_counts.complete,p=e.invited_status_counts.partial,x=e.invited_status_counts.excluded;
 return {schema:'pocket.lattice.l10.survey_flow.v1',observation_only:true,total_records:records.length,total_invited,total_not_invited:records.length-total_invited,
  eligibility_counts:Object.fromEntries(eligibility.map(k=>[k,groups[k].records])),response_status_counts:total,by_eligibility:groups,exclusion_reason_counts:reasons,
  fractions:{eligible_invited:fraction(inv,n),eligible_complete:fraction(c,n),invited_eligible_complete:fraction(c,inv),
  eligible_nonexcluded_recorded_response:fraction(c+p,n),invited_eligible_nonexcluded_recorded_response:fraction(c+p,inv),invited_eligible_excluded:fraction(x,inv)}};
}
export function audit(req){shape(req,['records']);return report(req.records);}
