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
function project(o){
 shape(o,TOP,"receipt_schema");need(o.schema==="aq08.two-measurement-contrast.v1"&&o.difference_order==="left_minus_right","receipt_schema");
 const names=o.measurement_names;need(Array.isArray(names)&&names.length===2&&names.every(x=>typeof x==="string"&&/^[A-Za-z][A-Za-z0-9_-]{0,31}$/.test(x)&&!/[\r\n\u2028\u2029]/.test(x))&&names[0]!==names[1],"name_invalid");
 const unit=o.unit;need(UNITS.includes(unit),"unit_invalid");const dim=UNITS.slice(0,7).map(u=>Number(unit===u));need(isarr(o.output_dimension,dim)&&isarr(o.variance_dimension,dim.map(x=>2*x)),"dimension_mismatch");
 const [a,b,d,k,v,m,t]=["left_value_exact","right_value_exact","difference_exact","k_exact","variance_exact","margin_squared_exact","threshold_squared_exact"].map(x=>rat(o[x]));
 need(eq(d,sub(a,b))&&o.difference_sign===(d[0]>0n?"positive":d[0]<0n?"negative":"zero"),"difference_mismatch");
 need(k[0]>=0n&&v[0]>=0n&&eq(m,mul(d,d))&&eq(t,mul(mul(k,k),v))&&o.zero_variance===(v[0]===0n),"threshold_mismatch");
 const r=cmp(m,t),relation=r>0n?"above":r<0n?"below":"equal";need(o.margin_vs_threshold===relation,"threshold_mismatch");
 const ds=o.diagonal_contributions,ps=o.pair_contributions;need(Array.isArray(ds)&&ds.length===2&&Array.isArray(ps)&&ps.length===1,"contribution_schema");
 for(const e of ds)shape(e,["input","variance_exact"],"contribution_schema");shape(ps[0],["inputs","variance_exact"],"contribution_schema");
 need(isarr(ds.map(e=>e.input),names)&&isarr(ps[0].inputs,names),"contribution_identity");
 const [u,w,cross]=[...ds,...ps].map(x=>rat(x.variance_exact));need(u[0]>=0n&&w[0]>=0n&&eq(add(add(u,w),cross),v),"contribution_mismatch");
 const c=div(neg(cross),frac(2n));need(cmp(mul(u,w),mul(c,c))>=0n,"covariance_not_psd");
 const C=o.covariance_receipt,M=o.matrix_receipt;need(C&&typeof C==="object"&&M&&typeof M==="object"&&C.schema==="aq08.covariance-input.v1"&&isarr(C.input_names,names)&&isarr(M.input_names,names)&&isarr(M.output_names,["left_value","right_value","contrast"]),"receipt_identity");
 need(mateq(mat(C.covariance_exact,2),[[u,c],[c,w]]),"matrix_mismatch");need(mateq(mat(M.covariance_exact,3),[[u,c,sub(u,c)],[c,w,sub(c,w)],[sub(u,c),sub(c,w),v]]),"matrix_mismatch");
 const rank=cmp(mul(u,w),mul(c,c))>0n?2:u[0]||w[0]?1:0;need([o.covariance_rank,C.covariance_rank,M.input_covariance_rank,M.output_covariance_rank].every(x=>Number.isSafeInteger(x)&&x===rank),"rank_mismatch");
 return {schema:"aq18.contrast-projection.v1",unit,measurement_names:names,signed_variance_terms_exact:[u,w,cross].map(fmt),signed_variance_shares_exact:v[0]?[u,w,cross].map(x=>fmt(div(x,v))):null,squared_margin_slack_exact:fmt(sub(m,t)),relation,variance_exact:fmt(v),covariance_rank:rank,scope:"Exact selected-field consistency and descriptive signed shares only; zero variance shares undefined. No confidence or authenticity claim."};}
function canonical(x){if(Array.isArray(x))return "["+x.map(canonical).join(",")+"]";if(x!==null&&typeof x==="object")return "{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+canonical(x[k])).join(",")+"}";return JSON.stringify(x);}
try{const chunks=[];let n=0;for(;;){const b=Buffer.alloc(Math.min(16384,65537-n));const len=fs.readSync(0,b,0,b.length,null);if(!len)break;chunks.push(b.subarray(0,len));n+=len;need(n<=65536,"input_limit");}let raw;try{raw=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(Buffer.concat(chunks));}catch{throw Error("invalid_request");}process.stdout.write(canonical(project(parse(raw)))+"\n");}catch(e){process.stdout.write(canonical({error:e.message||"invalid_request"})+"\n");process.exitCode=2;}
