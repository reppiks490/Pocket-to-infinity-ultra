// Pure fixed ordered-wave semantic projection over the reviewed L10-C bounds.
import {bounds,MAX_BYTES,MAX_RECORDS} from '../js-bounds/eligibility_bounds.mjs';
export {MAX_BYTES};
export const MAX_OUTPUT=16*1024*1024;
const fail=()=>{throw new RangeError('INVALID_INPUT')};
const blank=/^[\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]*$/u;
const cp=(a,b)=>{const x=Array.from(a,c=>c.codePointAt(0)),y=Array.from(b,c=>c.codePointAt(0));for(let i=0;i<Math.min(x.length,y.length);i++)if(x[i]!==y[i])return x[i]-y[i];return x.length-y.length};
function shape(o,keys){if(!o||typeof o!=='object'||Array.isArray(o)||![Object.prototype,null].includes(Object.getPrototypeOf(o))||Reflect.ownKeys(o).length!==keys.length||keys.some(k=>!Object.hasOwn(o,k)||!Object.hasOwn(Object.getOwnPropertyDescriptor(o,k),'value')))fail()}
function id(s){if(typeof s!=='string'||s.length>128||blank.test(s)||/[\ud800-\udfff]/u.test(s)||new TextEncoder().encode(s).length>128)fail();return s}
function gcd(a,b){while(b){[a,b]=[b,a%b]}return a<0n?-a:a}
function sub(a,b){let n=BigInt(a.numerator)*BigInt(b.denominator)-BigInt(b.numerator)*BigInt(a.denominator),d=BigInt(a.denominator)*BigInt(b.denominator),g=gcd(n,d);return {numerator:Number(n/g),denominator:Number(d/g)}}
function difference(a,b){
 const possible=a.valid_assignment_available&&b.valid_assignment_available,undef=a.undefined_assignment_possible||b.undefined_assignment_possible;
 const out={defined_pair_available:possible,undefined_assignment_possible:undef,before_undefined_assignment_possible:a.undefined_assignment_possible,after_undefined_assignment_possible:b.undefined_assignment_possible,conditional_on_both_positive_denominators:true,classification:'unavailable',minimum_delta:null,maximum_delta:null,minimum_witness:null,maximum_witness:null};
 if(possible){
  const lo=sub(b.minimum.fraction,a.maximum.fraction),hi=sub(b.maximum.fraction,a.minimum.fraction);
  if(BigInt(lo.numerator)*BigInt(hi.denominator)>BigInt(hi.numerator)*BigInt(lo.denominator))fail();
  Object.assign(out,{classification:lo.numerator>0?'guaranteed_greater':hi.numerator<0?'guaranteed_less':lo.numerator===0&&hi.numerator===0?'exact_equal':'overlap_or_touch',minimum_delta:lo,maximum_delta:hi,minimum_witness:{before_endpoint:'maximum',after_endpoint:'minimum',before:a.maximum,after:b.minimum},maximum_witness:{before_endpoint:'minimum',after_endpoint:'maximum',before:a.minimum,after:b.maximum}});
 }
 return out;
}
export function audit(q){
 shape(q,['roster_ids','waves']);
 if(!Array.isArray(q.roster_ids)||q.roster_ids.length>5000||!Array.isArray(q.waves)||q.waves.length<1||q.waves.length>32||q.waves.length*q.roster_ids.length>100000)fail();
 const roster=new Set(q.roster_ids.map(id));if(roster.size!==q.roster_ids.length)fail();
 const waves=[],seen=new Set();let total=0;
 for(const w of q.waves){
  shape(w,['wave_id','records']);const wave_id=id(w.wave_id);if(seen.has(wave_id))fail();seen.add(wave_id);
  if(!Array.isArray(w.records)||w.records.length>MAX_RECORDS||(total+=w.records.length)>10000)fail();
  const b=bounds(w.records),reported=new Set(w.records.map(r=>r.id));for(const rid of reported)if(!roster.has(rid))fail();
  const missing=[...roster].filter(r=>!reported.has(r)).sort(cp);
  waves.push({wave_id,reported_roster_count:reported.size,unreported_roster_count:missing.length,unreported_roster_ids:missing,roster_fully_reported:!missing.length,scope:'supplied_wave_records_only; unreported roster members not imputed',bounds:b});
 }
 const adjacent_differences=[];
 for(let i=1;i<waves.length;i++){
  const a=waves[i-1],b=waves[i],metrics=Object.fromEntries(Object.keys(a.bounds.metrics).map(k=>[k,difference(a.bounds.metrics[k],b.bounds.metrics[k])]));
  adjacent_differences.push({before_wave_id:a.wave_id,after_wave_id:b.wave_id,both_roster_fully_reported:a.roster_fully_reported&&b.roster_fully_reported,scope:'each supplied wave independently; no joint longitudinal inference',metrics});
 }
 return {schema:'pocket.lattice.e10.wave_bounds_difference.v1',scope:'supplied synthetic wave records only; no unreported roster eligibility, invitation or response imputed',assignments_independent_across_waves_by_assumption:true,conditional_on_positive_denominators:true,population_rate_estimated:false,causal_trend_verified:false,joint_longitudinal_rate_inferred:false,source_completeness_verified:false,roster_count:roster.size,wave_count:waves.length,waves,adjacent_differences};
}
export function parseRequest(s){
 if(typeof s!=='string'||new TextEncoder().encode(s).length>MAX_BYTES)fail();
 let i=0;const ws=()=>{while(i<s.length&&/[ \r\n\t]/.test(s[i]))i++};
 function str(){const a=i++;while(i<s.length){const c=s[i++];if(c==='"')return JSON.parse(s.slice(a,i));if(c==='\\')i++}fail()}
 function value(depth){if(depth>12)fail();ws();const c=s[i];if(c==='"')return str();if(c==='{'||c==='['){i++;ws();const obj=c==='{',o=obj?Object.create(null):[],end=obj?'}':']';if(s[i]===end){i++;return o}while(true){ws();if(obj){if(s[i]!=='"')fail();const k=str();if(Object.hasOwn(o,k))fail();ws();if(s[i++]!==':')fail();o[k]=value(depth+1)}else{o.push(value(depth+1));if(o.length>5000)fail()}ws();if(s[i]===end){i++;return o}if(s[i++]!==',')fail()}}
 for(const [k,v] of [['true',true],['false',false],['null',null]])if(s.startsWith(k,i)){i+=k.length;return v}
 fail()}
 const out=value(0);ws();if(i!==s.length)fail();return out;
}
