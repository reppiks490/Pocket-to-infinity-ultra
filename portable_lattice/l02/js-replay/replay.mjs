/** Pure ES module integer-domain L02 replay; Web Crypto only. */
export const MAX_INPUT_BYTES=4*1024*1024;
const encoder=new TextEncoder();
const fail=()=>{throw new TypeError('Invalid bounded replay input');};

export function compareCodePoints(a,b){
 const ai=a[Symbol.iterator](),bi=b[Symbol.iterator]();
 for(;;){
  const x=ai.next(),y=bi.next();
  if(x.done||y.done)return x.done===y.done?0:x.done?-1:1;
  const d=x.value.codePointAt(0)-y.value.codePointAt(0);
  if(d)return d;
 }
}
const sorted=xs=>[...xs].sort(compareCodePoints);
const plain=o=>o!==null&&typeof o==='object'&&!Array.isArray(o)&&[Object.prototype,null].includes(Object.getPrototypeOf(o));
function shape(o,keys){
 if(!plain(o))fail();
 const own=Reflect.ownKeys(o);
 if(own.length!==keys.length||!keys.every(k=>Object.hasOwn(o,k)))fail();
 for(const k of keys){const d=Object.getOwnPropertyDescriptor(o,k);if(!d||!('value' in d)||!d.enumerable)fail();}
}
function arr(a,max,min=0){
 if(!Array.isArray(a)||a.length<min||a.length>max)fail();
 for(let i=0;i<a.length;i++){const d=Object.getOwnPropertyDescriptor(a,String(i));if(!d||!('value' in d))fail();}
 if(Reflect.ownKeys(a).length!==a.length+1)fail();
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

/** Strict JSON byte transport. Keep exact integer lexical policy before JS numbers. */
export function decode(raw){
 if(!(raw instanceof Uint8Array)||raw.byteLength>MAX_INPUT_BYTES)fail();
 const source=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(raw);
 let i=0,tokens=0;
 const ws=()=>{while(i<source.length&&' \t\r\n'.includes(source[i]))i++;};
 function string(){
  if(source[i++]!=='"')fail();
  const start=i-1;
  for(;i<source.length;i++){
   const c=source[i];
   if(c==='"'){i++;return JSON.parse(source.slice(start,i));}
   if(c==='\\'){i++;if(i>=source.length)fail();continue;}
   if(c.charCodeAt(0)<32)fail();
  }
  fail();
 }
 function value(depth){
  if(depth>16||++tokens>250000)fail();
  ws();const c=source[i];
  if(c==='"')return string();
  if(c==='{'){
   i++;ws();const o=Object.create(null);
   if(source[i]==='}'){i++;return o;}
   for(;;){
    ws();if(source[i]!=='"')fail();const k=string();if(Object.hasOwn(o,k))fail();
    ws();if(source[i++]!==':')fail();o[k]=value(depth+1);ws();
    const d=source[i++];if(d==='}')return o;if(d!==',')fail();
   }
  }
  if(c==='['){
   i++;ws();const a=[];
   if(source[i]===']'){i++;return a;}
   for(;;){a.push(value(depth+1));ws();const d=source[i++];if(d===']')return a;if(d!==',')fail();}
  }
  for(const [word,v] of [['true',true],['false',false],['null',null]]){
   if(source.startsWith(word,i)){i+=word.length;return v;}
  }
  if(c==='-'||c>='0'&&c<='9'){
   const start=i;
   if(source[i]==='-')i++;
   if(source[i]==='0'){i++;if(source[i]>='0'&&source[i]<='9')fail();}
   else{
    if(!(source[i]>='1'&&source[i]<='9'))fail();
    while(source[i]>='0'&&source[i]<='9'){i++;if(i-start>17)fail();}
   }
   if(i-start>17||'.eE'.includes(source[i]??' '))fail();
   const n=Number(source.slice(start,i));if(!Number.isSafeInteger(n))fail();return n;
  }
  fail();
 }
 const out=value(0);ws();if(i!==source.length)fail();return out;
}
const MAX_RECORDS=1000, MAX_FIELDS=128, MAX_ROW_BYTES=1048576;
const keysOf=o=>Object.keys(o);
const bytes=x=>encoder.encode(x).length;
const canon=x=>canonical(x,false);
function bounded(s,n){
 if(typeof s!=='string'||s.length>n||bytes(s)>n)fail();
 for(const c of s){const p=c.codePointAt(0);if(p>=0xd800&&p<=0xdfff)fail();}
}
function scalar(v){
 if(v===null||typeof v==='boolean'||Number.isSafeInteger(v))return;
 if(typeof v==='string'){bounded(v,4096);return;}fail();
}
function keys(k){
 arr(k,8,1);for(const x of k)bounded(x,128);if(new Set(k).size!==k.length)fail();
}
function row(r,k,fields){
 if(!plain(r)||Reflect.ownKeys(r).length>128)fail();
 for(const f of Reflect.ownKeys(r)){
  bounded(f,128);const d=Object.getOwnPropertyDescriptor(r,f);if(!d.enumerable||!('value'in d))fail();
  scalar(d.value);fields.add(f);if(fields.size>MAX_FIELDS)fail();
 }
 for(const x of k)if(!Object.hasOwn(r,x)||r[x]===null)fail();
 return [canon(k.map(x=>r[x])),canon(r)];
}
function index(rows,k,fields,budget){
 arr(rows,MAX_RECORDS);const g=new Map();
 for(const r of rows){const [key,t]=row(r,k,fields);budget.n-=bytes(t);if(budget.n<0)fail();
  if(!g.has(key))g.set(key,new Map());const c=g.get(key);c.set(t,(c.get(t)||0)+1);}
 return g;
}
const total=c=>[...c.values()].reduce((n,x)=>n+x,0);
function residual(c,m){return sorted(c.keys()).filter(t=>c.get(t)>(m.get(t)||0)).map(t=>({row:JSON.parse(t),count:c.get(t)-(m.get(t)||0)}));}
function differences(b,a){
 const out=[];for(const field of sorted(new Set([...keysOf(b),...keysOf(a)]))){
  const bp=Object.hasOwn(b,field),ap=Object.hasOwn(a,field);
  if(bp&&ap&&canon(b[field])===canon(a[field]))continue;
  const d={field,before_present:bp,after_present:ap};if(bp)d.before_value=b[field];if(ap)d.after_value=a[field];out.push(d);
 }return out;
}
export function compare(before,after,key_fields){
 keys(key_fields);const f=new Set(),budget={n:MAX_ROW_BYTES},b=index(before,key_fields,f,budget),a=index(after,key_fields,f,budget);
 const groups=[];let unchanged_rows=0,removed_rows=0,added_rows=0,duplicate_key_groups=0,unique_changed_groups=0;
 for(const key of sorted(new Set([...b.keys(),...a.keys()]))){
  const l=b.get(key)||new Map(),r=a.get(key)||new Map(),bn=total(l),an=total(r),m=new Map();
  for(const [t,n] of l)m.set(t,Math.min(n,r.get(t)||0));const n=total(m);
  const before_residual=residual(l,m),after_residual=residual(r,m);let status,changes=[];
  if(Math.max(bn,an)>1){duplicate_key_groups++;status=bn===an&&an===n?'duplicate_unchanged':'duplicate_delta';}
  else if(!bn)status='added_key';else if(!an)status='removed_key';else if(n===1)status='unique_unchanged';
  else {status='unique_changed';unique_changed_groups++;changes=differences(before_residual[0].row,after_residual[0].row);}
  unchanged_rows+=n;removed_rows+=bn-n;added_rows+=an-n;
  groups.push({key:JSON.parse(key),status,before_count:bn,after_count:an,unchanged_count:n,before_residual,after_residual,changes});
 }
 return {schema:'pocket.lattice.l02.keyed_multiset_delta.v1',key_fields:[...key_fields],rows_before:before.length,rows_after:after.length,unchanged_rows,removed_rows,added_rows,duplicate_key_groups,unique_changed_groups,groups};
}
function counter(rows,k){const out=new Map();for(const c of index(rows,k,new Set(),{n:MAX_ROW_BYTES}).values())for(const [t,n] of c)out.set(t,n);return out;}
function rows(c){
 if(total(c)>MAX_RECORDS||[...c].some(([t,n])=>n<0))fail();
 if([...c].reduce((n,[t,v])=>n+bytes(t)*v,0)>MAX_ROW_BYTES)fail();
 return sorted(c.keys()).flatMap(t=>Array.from({length:c.get(t)},()=>JSON.parse(t)));
}
function apply(start,l,r){
 const x=new Map(start);for(const [t,n] of l){const z=(x.get(t)||0)-n;if(z<0)fail();if(z)x.set(t,z);else x.delete(t);}
 for(const [t,n] of r)x.set(t,(x.get(t)||0)+n);return rows(x);
}
function validateReport(report,k){
 shape(report,['schema','key_fields','rows_before','rows_after','unchanged_rows','removed_rows','added_rows','duplicate_key_groups','unique_changed_groups','groups']);
 if(report.schema!=='pocket.lattice.l02.keyed_multiset_delta.v1'||canon(report.key_fields)!==canon(k))fail();
 for(const x of ['rows_before','rows_after','unchanged_rows','removed_rows','added_rows','duplicate_key_groups','unique_changed_groups'])
  if(!Number.isSafeInteger(report[x])||report[x]<0||report[x]>(x==='duplicate_key_groups'?2000:1000))fail();
 arr(report.groups,2000);const l=new Map(),r=new Map(),f=new Set(),seen=new Set();let budget=MAX_ROW_BYTES;
 for(const g of report.groups){
  shape(g,['key','status','before_count','after_count','unchanged_count','before_residual','after_residual','changes']);
  arr(g.key,8,1);if(g.key.length!==k.length)fail();for(const x of g.key){scalar(x);if(x===null)fail();}
  const token=canon(g.key);if(seen.has(token))fail();seen.add(token);
  for(const x of ['before_count','after_count','unchanged_count'])if(!Number.isSafeInteger(g[x])||g[x]<0||g[x]>1000)fail();
  arr(g.changes,128);
  for(const [name,c] of [['before_residual',l],['after_residual',r]]){
   arr(g[name],1000);
   for(const item of g[name]){
    shape(item,['row','count']);if(!Number.isSafeInteger(item.count)||item.count<1||item.count>1000)fail();
    const [key,t]=row(item.row,k,f);if(key!==token||c.has(t))fail();budget-=bytes(t)*item.count;if(budget<0)fail();
    c.set(t,item.count);if(total(c)>1000)fail();
   }
  }
  for(const d of g.changes){
   if(!plain(d)||typeof d.before_present!=='boolean'||typeof d.after_present!=='boolean')fail();
   shape(d,['field','before_present','after_present',...(d.before_present?['before_value']:[]),...(d.after_present?['after_value']:[])]);
   bounded(d.field,128);if(d.before_present)scalar(d.before_value);if(d.after_present)scalar(d.after_value);
  }
 }
 if(bytes(canon(report))>MAX_INPUT_BYTES)fail();return [l,r];
}
async function sha(v){
 const h=await globalThis.crypto.subtle.digest('SHA-256',encoder.encode(canon(v)));
 return [...new Uint8Array(h)].map(b=>b.toString(16).padStart(2,'0')).join('');
}
export async function replay(req){
 shape(req,['before','key_fields','report']);const {before,key_fields:k,report}=req;keys(k);
 const start=counter(before,k),[l,r]=validateReport(report,k),target=apply(start,l,r);
 const forward=compare(before,target,k);if(canon(forward)!==canon(report))fail();
 const inverse=apply(counter(target,k),r,l);if(canon(inverse)!==canon(rows(start)))fail();
 const ir=compare(target,inverse,k);if(canon(ir)!==canon(compare(target,before,k)))fail();
 return {schema:'pocket.lattice.l02.replay.v1',row_order_preserved:false,target,inverse,inverse_verified:true,
  original_row_multiset_sha256:await sha(rows(start)),target_row_multiset_sha256:await sha(target),
  forward_report_sha256:await sha(forward),inverse_report_sha256:await sha(ir),counts:{original:before.length,target:target.length,inverse:inverse.length}};
}
