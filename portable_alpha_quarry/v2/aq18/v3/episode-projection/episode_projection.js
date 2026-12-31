"use strict";
// Fixed AQ08 scientific contrast projection, BigInt rational arithmetic.
const fs=require("node:fs");
const TOP="checks covariance_rank covariance_receipt diagonal_contributions difference_exact difference_order difference_sign k_exact left_value_exact margin_squared_exact margin_vs_threshold matrix_receipt measurement_names output_dimension pair_contributions right_value_exact schema scope standard_uncertainty_decimal_34sig threshold_squared_exact unit variance_dimension variance_exact zero_variance".split(" ");
const UNITS=["m","kg","s","A","K","mol","cd","1"];
function need(ok,e){if(!ok)throw Error(e);}
function shape(o,keys,e){need(o!==null&&typeof o==="object"&&!Array.isArray(o)&&Object.keys(o).length===keys.length&&keys.every(k=>Object.hasOwn(o,k)),e);}
function parse(raw){
 let i=0;const ws=()=>{while(i<raw.length&&/[ \t\r\n]/.test(raw[i]))i++;};
 function take(c){ws();need(raw[i++]===c,"invalid_request");}
 function str(){ws();need(raw[i]==='"',"invalid_request");const a=i++;while(i<raw.length){const c=raw[i++];if(c==="\\"){i++;continue;}if(c==='"'){try{const s=JSON.parse(raw.slice(a,i));need(!Array.from(s).some(c=>c.codePointAt(0)>=0xD800&&c.codePointAt(0)<=0xDFFF),"invalid_request");return s;}catch{break;}}}throw Error("invalid_request");}
 function val(depth){need(depth<=32,"invalid_request");ws();const c=raw[i];if(c==='"')return str();
  if(c==="{"){i++;const o=Object.create(null);ws();if(raw[i]==="}"){i++;return o;}for(;;){const k=str();take(":");const v=val(depth+1);need(!Object.hasOwn(o,k),"duplicate_json_key");o[k]=v;ws();if(raw[i]==="}"){i++;return o;}take(",");}}
  if(c==="["){i++;const a=[];ws();if(raw[i]==="]"){i++;return a;}for(;;){a.push(val(depth+1));ws();if(raw[i]==="]"){i++;return a;}take(",");}}
  for(const [t,v] of [["null",null],["true",true],["false",false]])if(raw.startsWith(t,i)){i+=t.length;return v;}
  const re=/-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?/y;re.lastIndex=i;const m=re.exec(raw);need(m!==null,"invalid_request");i=re.lastIndex;
  const t=m[0];need(!/[.eE]/.test(t)&&t.replace("-","").length<=16,"invalid_request");const n=Number(t);need(Number.isSafeInteger(n),"invalid_request");return n;}
 const r=val(0);ws();need(i===raw.length,"invalid_request");return r;}
function gcd(a,b){if(a<0n)a=-a;while(b)[a,b]=[b,a%b];return a;}
function frac(n,d=1n){if(d<0n){n=-n;d=-d;}const g=gcd(n,d);return [n/g,d/g];}
function fmt(a){return a[0]+"/"+a[1];}
function rat(s){need(typeof s==="string"&&s.length<=160&&/^-?(?:0|[1-9][0-9]*)\/[1-9][0-9]*$/.test(s)&&!/[\r\n\u2028\u2029]/.test(s),"rational_invalid");const [n,d]=s.split("/").map(BigInt);const a=frac(n,d);need(fmt(a)===s,"rational_noncanonical");return a;}
function add(a,b){return frac(a[0]*b[1]+b[0]*a[1],a[1]*b[1]);}
function neg(a){return [-a[0],a[1]];}
function sub(a,b){return add(a,neg(b));}
function mul(a,b){return frac(a[0]*b[0],a[1]*b[1]);}
function div(a,b){return frac(a[0]*b[1],a[1]*b[0]);}
function eq(a,b){return a[0]===b[0]&&a[1]===b[1];}
function cmp(a,b){return a[0]*b[1]-b[0]*a[1];}
function isarr(a,b){return Array.isArray(a)&&a.length===b.length&&a.every((x,i)=>x===b[i]);}
function mat(o,n){need(Array.isArray(o)&&o.length===n&&o.every(r=>Array.isArray(r)&&r.length===n),"matrix_shape");return o.map(r=>r.map(rat));}
function mateq(a,b){return a.every((r,i)=>r.every((x,j)=>eq(x,b[i][j])));}
const MAX=1024*1024,CAP=512,MAX_WIDTH=366*86400;
const EP_TOP="bins checks disagreement_receipt_sha256 episodes minimum_duration_seconds paired_receipt_sha256 rollup schema scope summary target_seconds tolerance_exact unit value_semantics".split(" ");
const STATS="above_seconds absolute_integral below_seconds common_seconds equal_seconds left_only_seconds neither_seconds nonqualifying_above_seconds qualifying_above_seconds right_only_seconds".split(" "),COUNTS=STATS.filter(k=>k!=="absolute_integral");
const SCOPE="Strict absolute discrepancy > tolerance on known common constant support only. Whole in-window episode qualifies at inclusive minimum duration, clipped per bin without requalification. Equality and unknown gaps break runs, no observations inferred beyond declared support/window and no prediction or alert action.";
function num(v,lo,hi,e){need(Number.isSafeInteger(v)&&v>=lo&&v<=hi,e);return v;}
function repr(a){return a[1]===1n?String(a[0]):fmt(a);}
function rational(s){need(typeof s==="string"&&s.length<=512&&/^-?(?:0|[1-9][0-9]*)(?:\/[1-9][0-9]*)?$/.test(s)&&!/[\r\n\u2028\u2029]/.test(s),"rational_invalid");const [n,d="1"]=s.split("/");const a=frac(BigInt(n),BigInt(d));need(repr(a)===s,"rational_noncanonical");return a;}
function dtstr(t){return new Date(t*1000).toISOString().replace(".000Z","Z");}
function instant(s){need(typeof s==="string"&&s.length===20&&/^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$/.test(s),"timestamp_invalid");const p=[+s.slice(0,4),+s.slice(5,7),+s.slice(8,10),+s.slice(11,13),+s.slice(14,16),+s.slice(17,19)],d=new Date(0);need(p[0]>0,"timestamp_invalid");d.setUTCFullYear(p[0],p[1]-1,p[2]);d.setUTCHours(p[3],p[4],p[5],0);need(Number.isFinite(d.getTime())&&dtstr(d.getTime()/1000)===s,"timestamp_invalid");return d.getTime()/1000;}
function stats(o,width,tol){
 const v=Object.fromEntries(COUNTS.map(k=>[k,num(o[k],0,width,"duration_invalid")]));const ab=rational(o.absolute_integral);v.absolute_integral=ab;
 const [c,lo,e,hi]=["common_seconds","below_seconds","equal_seconds","above_seconds"].map(k=>v[k]);
 need(lo+e+hi===c&&c+v.left_only_seconds+v.right_only_seconds+v.neither_seconds===width&&v.qualifying_above_seconds+v.nonqualifying_above_seconds===hi,"partition_mismatch");
 need(ab[0]>=0n&&(tol[0]>0n||lo===0),"absolute_integral_mismatch");
 const lower=mul(tol,frac(BigInt(e+hi)));
 need(hi?cmp(ab,lower)>0n:cmp(ab,lower)>=0n&&(lo?cmp(ab,mul(tol,frac(BigInt(e+lo))))<0n:eq(ab,lower)),"absolute_integral_mismatch");return v;
}
function sums(rows){const v={};for(const k of COUNTS)v[k]=rows.reduce((a,b)=>a+b[k],0);v.absolute_integral=rows.reduce((a,b)=>add(a,b.absolute_integral),frac(0n));return v;}
function statsEq(a,b){return COUNTS.every(k=>a[k]===b[k])&&eq(a.absolute_integral,b.absolute_integral);}
function ratio(n,d){return d?repr(frac(BigInt(n),BigInt(d))):null;}
function epProjection(o){
 shape(o,EP_TOP,"receipt_schema");need(o.schema==="aq04.constant-exceedance-episodes.v1"&&o.value_semantics==="constant","receipt_schema");need(o.scope===SCOPE,"scope_invalid");
 const unit=o.unit;need(typeof unit==="string"&&/^[A-Za-z0-9_./%*^ -]{1,48}$/.test(unit)&&!/[\r\n\u2028\u2029]/.test(unit),"unit_invalid");
 for(const k of ["disagreement_receipt_sha256","paired_receipt_sha256"])need(typeof o[k]==="string"&&o[k].length===64&&/^[0-9a-f]{64}$/.test(o[k]),"digest_invalid");
 const w=num(o.target_seconds,1,MAX_WIDTH,"resolution_invalid"),minimum=num(o.minimum_duration_seconds,1,MAX_WIDTH,"duration_threshold_invalid"),tol=rational(o.tolerance_exact);need(tol[0]>=0n,"tolerance_negative");
 const B=o.bins;need(Array.isArray(B)&&B.length>=1&&B.length<=CAP,"bin_limit");let a=null;const values=B.map((x,i)=>{shape(x,[...STATS,"start","end"],"bin_schema");const s=instant(x.start),e=instant(x.end);if(a===null)a=s;need(a%w===0&&s===a+i*w&&e===s+w,"grid_invalid");return stats(x,w,tol);});
 const end=a+B.length*w,window=end-a,episodes=o.episodes;need(Array.isArray(episodes)&&episodes.length<=4000,"episode_limit");
 const clipped=B.map(()=>[0,0]);let last=null,qualcount=0;const durations=[];
 for(const x of episodes){shape(x,["start","end","duration_seconds","qualifies"],"episode_schema");let s=instant(x.start);const e=instant(x.end);need(a<=s&&s<e&&e<=end,"episode_range");need(last===null||s>last,"episode_separation");
  const n=num(x.duration_seconds,1,window,"episode_duration");need(n===e-s,"episode_duration");const q=n>=minimum;need(x.qualifies===q,"episode_qualification");durations.push(n);if(q)qualcount++;last=e;
  while(s<e){const i=Math.floor((s-a)/w),z=Math.min(e,a+(i+1)*w);clipped[i][0]+=z-s;if(q)clipped[i][1]+=z-s;s=z;}}
 need(values.every((x,i)=>x.above_seconds===clipped[i][0]&&x.qualifying_above_seconds===clipped[i][1]),"episode_clipping_mismatch");
 const total=sums(values),summary=o.summary;shape(summary,[...STATS,"episode_count","qualifying_episode_count","longest_episode_seconds"],"summary_schema");need(statsEq(stats(summary,window,tol),total)&&summary.episode_count===episodes.length&&summary.qualifying_episode_count===qualcount&&summary.longest_episode_seconds===Math.max(0,...durations),"summary_mismatch");
 const roll=o.rollup,checks=["above_episodes_conserved","absolute_integrals_exact","episode_separation","known_support_exact","per_bin_partition_conserved","qualified_duration_conserved","upstream_checks_true"];
 if(roll!==null){checks.push("rollup_conserved");shape(roll,["target_seconds","bins"],"rollup_schema");const W=num(roll.target_seconds,1,MAX_WIDTH,"rollup_grid");need(W>w&&W%w===0&&a%W===0&&window%W===0,"rollup_grid");const f=W/w,rb=roll.bins;need(Array.isArray(rb)&&rb.length===B.length/f,"rollup_grid");rb.forEach((x,i)=>{shape(x,[...STATS,"start","end"],"rollup_schema");need(instant(x.start)===a+i*W&&instant(x.end)===a+(i+1)*W,"rollup_grid");need(statsEq(stats(x,W,tol),sums(values.slice(i*f,(i+1)*f))),"rollup_mismatch");});}
 shape(o.checks,checks,"checks_invalid");need(Object.values(o.checks).every(x=>x===true),"checks_invalid");
 return {schema:"aq18.episode-projection.v1",unit,window_seconds:window,common_fraction_of_window_exact:ratio(total.common_seconds,window),above_fraction_of_common_exact:ratio(total.above_seconds,total.common_seconds),
 qualifying_fraction_of_above_exact:ratio(total.qualifying_above_seconds,total.above_seconds),qualifying_fraction_of_window_exact:ratio(total.qualifying_above_seconds,window),bins:B.map((x,i)=>({start:x.start,end:x.end,qualifying_fraction_of_bin_exact:ratio(values[i].qualifying_above_seconds,w)})),
 scope:"Selected receipt consistency only; non-touching episodes and aggregate duration/absolute-integral constraints verified, but gap/equality positions and raw observations not recoverable. Fractions are descriptive known support durations, not probabilities or alert actions."};
}
function canonical(x){if(Array.isArray(x))return "["+x.map(canonical).join(",")+"]";if(x!==null&&typeof x==="object")return "{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+canonical(x[k])).join(",")+"}";return JSON.stringify(x);}
try{const chunks=[];let n=0;for(;;){const b=Buffer.alloc(Math.min(16384,MAX+1-n));const len=fs.readSync(0,b,0,b.length,null);if(!len)break;chunks.push(b.subarray(0,len));n+=len;need(n<=MAX,"input_limit");}let raw;try{raw=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(Buffer.concat(chunks));}catch{throw Error("invalid_request");}process.stdout.write(canonical(epProjection(parse(raw)))+"\n");}catch(e){process.stdout.write(canonical({error:e.message||"invalid_request"})+"\n");process.exitCode=2;}
