/** Pure ES module strict lexical typed foreign-key audit. */
export const MAX_INPUT_BYTES=4*1024*1024;

const enc=new TextEncoder();
const fail=()=>{throw new TypeError('Invalid bounded FK input');};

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
function text(s,bound,nonblank=false){
 if(typeof s!=='string'||s.length>bound*2||(nonblank&&pyWhitespace.test(s)))fail();
 let count=0;
 for(const ch of s){const cp=ch.codePointAt(0);if(cp>=0xd800&&cp<=0xdfff||++count>bound)fail();}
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
/** Strict bounded JSON transport: duplicate decoded keys, lexical numeric tags retained. */
class Numeric {constructor(kind,value){this.kind=kind;this.value=value;Object.freeze(this);}}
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
  if(depth>16||++tokens>1400000)fail();ws();const c=source[i];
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
  const pattern=/-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?/y;pattern.lastIndex=i;
  const m=pattern.exec(source);if(!m)fail();i=pattern.lastIndex;
  const tok=m[0],real=/[.eE]/.test(tok),n=Number(tok);
  if(!Number.isFinite(n)||(!real&&(tok.length>17||!Number.isSafeInteger(n))))fail();
  return new Numeric(real?'float':'int',real?n:(n===0?0:n));

 }
 const out=value(0);ws();if(i!==source.length)fail();return out;
}
function floatBits(n){
 const b=new ArrayBuffer(8),d=new DataView(b);d.setFloat64(0,n,false);
 return d.getBigUint64(0,false).toString(16).padStart(16,'0');
}
function typed(v){
 if(v===null)return ['null'];
 if(typeof v==='boolean')return ['bool',v];
 if(v instanceof Numeric)return v.kind==='int'?['int',v.value]:['float',floatBits(v.value)];
 if(typeof v==='string')return ['string',text(v,4096)];
 return fail();
}
function keys(a){arr(a,16,1);const k=a.map(x=>text(x,256,true));if(new Set(k).size!==k.length)fail();return k;}
function classify(rows,k){
 arr(rows,10000);return rows.map((r,index)=>{
  if(!plain(r)||Reflect.ownKeys(r).length>64)fail();
  for(const f of Reflect.ownKeys(r)){text(f,256);const d=Object.getOwnPropertyDescriptor(r,f);if(!d.enumerable||!('value'in d))fail();typed(d.value);}
  const absent=[],nul=[];for(let j=0;j<k.length;j++){if(!Object.hasOwn(r,k[j]))absent.push(j);else if(r[k[j]]===null)nul.push(j);}
  if(absent.length||nul.length)return [null,{index,status:absent.length?'absent':'null',absent_positions:absent,null_positions:nul}];
  return [canonical(k.map(x=>typed(r[x])),true),{index}];
 });
}
function partition(rows,labels){const r={input:rows.length,...Object.fromEntries(labels.map(x=>[x,0]))};for(const x of rows)r[x.status]++;return r;}
export function audit(req){
 shape(req,['parents','children','parent_keys','child_keys']);const pkeys=keys(req.parent_keys),ckeys=keys(req.child_keys);if(pkeys.length!==ckeys.length)fail();
 const p=classify(req.parents,pkeys),c=classify(req.children,ckeys),by=new Map(),groups=[],ids=new Map();
 for(const [k,out] of p)if(k!==null){if(!by.has(k))by.set(k,[]);by.get(k).push(out.index);}
 for(const [k,indexes] of by)if(indexes.length>1){ids.set(k,groups.length);groups.push({group_id:groups.length,parent_indices:indexes});}
 for(const [k,out] of p)if(k!==null){if(ids.has(k)){out.status='duplicate';out.group_id=ids.get(k);}else out.status='unique';}
 for(const [k,out] of c)if(k!==null){if(!by.has(k))out.status='orphan';else if(ids.has(k)){out.status='ambiguous';out.group_id=ids.get(k);}else{out.status='valid';out.parent_index=by.get(k)[0];}}
 const parents=p.map(x=>x[1]),children=c.map(x=>x[1]);
 return {parent_keys:pkeys,child_keys:ckeys,parents,children,duplicate_parent_groups:groups,counts:{parents:partition(parents,['unique','duplicate','absent','null']),children:partition(children,['valid','ambiguous','orphan','absent','null'])}};
}
