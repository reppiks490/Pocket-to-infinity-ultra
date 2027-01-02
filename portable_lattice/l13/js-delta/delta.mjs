// Pure semantic projection of the bounded two-snapshot dictionary delta.
export const MAX_BYTES=524288,MAX_OUTPUT=16777216;
const fail=()=>{throw Error('INVALID_INPUT')};
const encoder=new TextEncoder();
const blank=/^[\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]*$/u;
const cp=(a,b)=>{const x=Array.from(a,c=>c.codePointAt(0)),y=Array.from(b,c=>c.codePointAt(0));for(let i=0;i<Math.min(x.length,y.length);i++)if(x[i]!==y[i])return x[i]-y[i];return x.length-y.length};
function shape(o,required,optional=[]){if(!o||typeof o!=='object'||Array.isArray(o)||![Object.prototype,null].includes(Object.getPrototypeOf(o)))fail();const keys=Reflect.ownKeys(o);if(keys.some(k=>![...required,...optional].includes(k)||!Object.hasOwn(Object.getOwnPropertyDescriptor(o,k),'value'))||required.some(k=>!Object.hasOwn(o,k)))fail()}
function txt(s,max,nonempty=false){if(typeof s!=='string'||(nonempty&&blank.test(s))||s.length>max*2||/[\p{Cc}\p{Cf}\p{Cs}\p{Zl}\p{Zp}]/u.test(s)||encoder.encode(s).length>max)fail();return s}
function count(v){if(!Number.isInteger(v)||v<0||v>1e9)fail();return v===0?0:v}
function snapshot(s){
 shape(s,['fields','column_counts']);
 const {fields,column_counts}=s;
 if(!Array.isArray(fields)||!Array.isArray(column_counts)||fields.length<1||fields.length>128||column_counts.length!==fields.length)fail();
 let denominator=null;const counts=new Map(),rows=new Map();
 for(const c of column_counts){shape(c,['column','denominator','absent','null','observed'],['unobserved']);const name=txt(c.column,128,true);if(counts.has(name))fail();const n=count(c.denominator),a=count(c.absent),z=count(c.null),o=count(c.observed);if(n!==a+z+o||(Object.hasOwn(c,'unobserved')&&count(c.unobserved)!==a+z)||(denominator!==null&&n!==denominator))fail();denominator=n;counts.set(name,{denominator:n,absent:a,null:z,observed:o})}
 for(const f of fields){shape(f,['name','type','description','required'],['unit']);const name=txt(f.name,128,true);if(rows.has(name)||!counts.has(name)||typeof f.required!=='boolean')fail();const declared={type:txt(f.type,128,true),unit:{declared:Object.hasOwn(f,'unit'),value:txt(Object.hasOwn(f,'unit')?f.unit:'',128)},description:txt(f.description,4096,true),required:f.required};const obs=counts.get(name);rows.set(name,{declared,observed:obs,observed_required:denominator?obs.absent===0:null})}
 return {rows,denominator};
}
function gcd(a,b){while(b){[a,b]=[b,a%b]}return a}
function observation(row,key){if(!row)return {availability:'field_unavailable',count:null,denominator:null,fraction:null};const denominator=row.observed.denominator,count=row.observed[key],g=denominator?gcd(count,denominator):1;return {availability:denominator?'available':'no_rows',count,denominator,fraction:denominator?{numerator:count/g,denominator:denominator/g}:null}}
function direction(b,a){if(!b.fraction||!a.fraction)return 'unavailable';const d=BigInt(a.count)*BigInt(b.denominator)-BigInt(b.count)*BigInt(a.denominator);return d>0n?'increased':d<0n?'decreased':'unchanged'}
export function delta(q){
 shape(q,['before','after']);const b=snapshot(q.before),a=snapshot(q.after),counts={common:0,introduced:0,removed:0},fields=[];
 for(const field of [...new Set([...b.rows.keys(),...a.rows.keys()])].sort(cp)){
  const left=b.rows.get(field),right=a.rows.get(field),status=!left?'introduced':!right?'removed':'common';counts[status]++;
  const d0=left?.declared??null,d1=right?.declared??null;
  const changed=status==='common'?['type','unit','description','required'].filter(k=>k==='unit'?d0.unit.declared!==d1.unit.declared||d0.unit.value!==d1.unit.value:d0[k]!==d1[k]):[];
  const observed_metrics={};for(const [label,k] of [['absent','absent'],['null','null'],['nonnull','observed']]){const before=observation(left,k),after=observation(right,k);observed_metrics[label]={before,after,direction:direction(before,after)}}
  fields.push({field,status,declared_before:d0,declared_after:d1,declared_changed_fields:changed,observed_required_before:left?.observed_required??null,observed_required_after:right?.observed_required??null,observed_metrics});
 }
 return {schema:'pocket.lattice.l13-b.accessible_dictionary_delta.v1',scope:'supplied_dictionary_snapshots_only',migration_authorized:false,declared_type_validity_verified:false,source_completeness_verified:false,before_denominator:b.denominator,after_denominator:a.denominator,counts,fields}
}
export function parseRequest(s){
 if(typeof s!=='string'||new TextEncoder().encode(s).length>MAX_BYTES)fail();
 let i=0;const ws=()=>{while(i<s.length&&/[ \r\n\t]/.test(s[i]))i++};
 function str(){const a=i++;while(i<s.length){const c=s[i++];if(c==='"')return JSON.parse(s.slice(a,i));if(c==='\\')i++}fail()}
 function value(depth){if(depth>12)fail();ws();const c=s[i];if(c==='"')return str();if(c==='{'||c==='['){i++;ws();const obj=c==='{',o=obj?Object.create(null):[],end=obj?'}':']';if(s[i]===end){i++;return o}while(true){ws();if(obj){if(s[i]!=='"')fail();const k=str();if(Object.hasOwn(o,k))fail();ws();if(s[i++]!==':')fail();o[k]=value(depth+1)}else{o.push(value(depth+1));if(o.length>10000)fail()}ws();if(s[i]===end){i++;return o}if(s[i++]!==',')fail()}}
 for(const [k,v] of [['true',true],['false',false],['null',null]])if(s.startsWith(k,i)){i+=k.length;return v}
 const m=/^-?(?:0|[1-9][0-9]*)/.exec(s.slice(i));if(!m||m[0].length>11)fail();i+=m[0].length;const x=Number(m[0]);if(!Number.isSafeInteger(x))fail();return x}
 const out=value(0);ws();if(i!==s.length)fail();return out;
}
