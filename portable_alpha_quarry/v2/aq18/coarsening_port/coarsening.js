(function(root){
"use strict";
const MAX_BYTES=8*1024*1024,MAX_ROWS=100000,MAX_BINS=10000,MAX_SECONDS=86400*366;
const NUM=Symbol("number");
function fail(reason="invalid_request"){throw new Error(reason);}
function parse(raw){
 if(typeof raw!=="string")fail();
 if(new TextEncoder().encode(raw).length>MAX_BYTES)fail("input_limit");
 let i=0;
 function ws(){while(i<raw.length&&/[ \t\r\n]/.test(raw[i]))i++;}
 function tok(c){ws();if(raw[i]!==c)fail();i++;}
 function str(){ws();if(raw[i]!=='"')fail();const start=i++;
  while(i<raw.length){if(raw[i]==="\\"){i+=2;continue;}if(raw[i++]==='"'){try{return JSON.parse(raw.slice(start,i));}catch{fail();}}}fail();
 }
 function val(depth){
  if(depth>128)fail();ws();
  const c=raw[i];
  if(c==='"')return str();
  if(c==="["){i++;ws();const a=[];if(raw[i]==="]"){i++;return a;}while(true){a.push(val(depth+1));ws();if(raw[i]==="]"){i++;return a;}tok(",");}}
  if(c==="{"){i++;ws();const o=Object.create(null);if(raw[i]==="}"){i++;return o;}
   while(true){const k=str();tok(":");const v=val(depth+1);if(Object.hasOwn(o,k))fail("duplicate_json_key");o[k]=v;ws();if(raw[i]==="}"){i++;return o;}tok(",");}}
  for(const [s,v] of [["null",null],["true",true],["false",false]])if(raw.startsWith(s,i)){i+=s.length;return v;}
  for(const s of ["NaN","Infinity","-Infinity"])if(raw.startsWith(s,i))fail("nonfinite");
  const regex=/-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?/y;regex.lastIndex=i;const m=regex.exec(raw);if(!m)fail();
  i=regex.lastIndex;
  if(!/[.eE]/.test(m[0])&&m[0].replace("-","").length>4300)fail();
  return {[NUM]:m[0]};
 }
 const result=val(0);ws();if(i!==raw.length)fail();return result;
}
function isObj(x){return x!==null&&typeof x==="object"&&!Array.isArray(x)&&!Object.hasOwn(x,NUM);}
function keys(x,expected){return isObj(x)&&Object.keys(x).length===expected.length&&expected.every(k=>Object.hasOwn(x,k));}
function numToken(x){return x!==null&&typeof x==="object"&&Object.hasOwn(x,NUM)?x[NUM]:null;}
function positive(x){const t=numToken(x);if(t===null||!/^[0-9]+$/.test(t))return null;const v=Number(t);return Number.isInteger(v)&&v>=1&&v<=MAX_SECONDS?v:null;}
function gcd(a,b){a=a<0n?-a:a;while(b){const r=a%b;a=b;b=r;}return a;}
function rat(n,d=1n){const g=gcd(n,d);return [n/g,d/g];}
function add(a,b){return rat(a[0]*b[1]+b[0]*a[1],a[1]*b[1]);}
function cmp(a,b){const x=a[0]*b[1]-b[0]*a[1];return x<0n?-1:x>0n?1:0;}
function repr(a){return a===null?null:a[1]===1n?a[0].toString():a[0]+"/"+a[1];}
function decimal(x){
 const t=numToken(x);if(t===null)fail("numeric_required");
 const m=/^(-?)([0-9]+)(?:\.([0-9]+))?(?:[eE]([+-]?[0-9]+))?$/.exec(t);
 const fractional=m[3]||"",scientific=m[4]||"0",digits=(m[2]+fractional).replace(/^0+(?=\d)/,"");
 let exp=Number(scientific)-fractional.length;
 if(!Number.isSafeInteger(exp)||Math.abs(exp)>100||digits.length>50)fail("numeric_limit");
 const coeff=BigInt(digits)*(m[1]?-1n:1n);
 return exp>=0?rat(coeff*10n**BigInt(exp)):rat(coeff,10n**BigInt(-exp));
}
function instant(s){
 if(typeof s!=="string"||!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/.test(s))fail("timestamp_requires_utc_seconds");
 const p=[+s.slice(0,4),+s.slice(5,7),+s.slice(8,10),+s.slice(11,13),+s.slice(14,16),+s.slice(17,19)],d=new Date(0);
 if(p[0]===0)fail("timestamp_invalid");
 d.setUTCFullYear(p[0],p[1]-1,p[2]);d.setUTCHours(p[3],p[4],p[5],0);
 if(!Number.isFinite(d.getTime())||d.toISOString().replace(".000Z","Z")!==s)fail("timestamp_invalid");
 return d.getTime()/1000;
}
function fmt(t){return new Date(t*1000).toISOString().replace(".000Z","Z");}
function aggregateParsed(q){
 if(!keys(q,["start","end","source_seconds","target_seconds","null_policy","missing_policy","observations"]))fail("request_schema");
 const src=positive(q.source_seconds),tgt=positive(q.target_seconds);
 if(src===null||tgt===null)fail("resolution_invalid");
 if(tgt<src||tgt%src)fail("resolution_not_coarser_multiple");
 const nullp=q.null_policy,missp=q.missing_policy;
 if(!["skip","reject"].includes(nullp)||!["count","reject"].includes(missp))fail("policy_invalid");
 const start=instant(q.start),end=instant(q.end);
 if(end<=start||start%tgt||end%tgt)fail("range_alignment");
 const count=(end-start)/tgt;if(count>MAX_BINS)fail("bin_limit");
 const rows=q.observations;if(!Array.isArray(rows))fail("observations_schema");
 if(rows.length>MAX_ROWS)fail("row_limit");
 const bins=Array.from({length:count},()=>[]),seen=new Set();let input_sum=rat(0n),input_valid=0,input_null=0;
 for(const row of rows){
  if(!keys(row,["timestamp","value"]))fail("observation_schema");
  const ts=instant(row.timestamp);
  if(ts<start||ts>=end)fail("observation_outside_range");
  if(ts%src)fail("source_misalignment");
  if(seen.has(ts))fail("timestamp_duplicate");seen.add(ts);
  let value=row.value;
  if(value===null){if(nullp==="reject")fail("null_rejected");input_null++;}
  else {value=decimal(value);input_valid++;input_sum=add(input_sum,value);}
  bins[Math.floor((ts-start)/tgt)].push([ts,value]);
 }
 const per=tgt/src,expected=count*per;
 if(missp==="reject"&&seen.size!==expected)fail("missing_rejected");
 let output_sum=rat(0n),output_valid=0,output_missing=0,output_null=0,output_observed=0;
 const out=bins.map((group,i)=>{
  const vals=group.filter(r=>r[1]!==null).sort((a,b)=>a[0]-b[0]).map(r=>r[1]);
  let total=rat(0n),min=null,max=null;
  for(const v of vals){total=add(total,v);if(min===null||cmp(v,min)<0)min=v;if(max===null||cmp(v,max)>0)max=v;}
  const missing=per-group.length,nulls=group.length-vals.length;
  output_sum=add(output_sum,total);output_valid+=vals.length;output_missing+=missing;output_null+=nulls;output_observed+=group.length;
  return {start:fmt(start+i*tgt),end:fmt(start+(i+1)*tgt),expected:per,observed:group.length,count:vals.length,null_count:nulls,missing_count:missing,sum:repr(vals.length?total:null),min:repr(min),max:repr(max),mean:repr(vals.length?rat(total[0],total[1]*BigInt(vals.length)):null),first:repr(vals.length?vals[0]:null),last:repr(vals.length?vals[vals.length-1]:null)};
 });
 const checks={sum_exact:cmp(output_sum,input_sum)===0,count_exact:output_valid===input_valid,null_exact:output_null===input_null,observed_exact:output_observed===rows.length,grid_exact:output_missing+output_observed===expected,observed_partition_exact:output_valid+output_null===output_observed};
 if(!Object.values(checks).every(Boolean))fail("conservation_failure");
 return {bins:out,source_seconds:src,target_seconds:tgt,null_policy:nullp,missing_policy:missp,summary:{expected,observed:rows.length,count:input_valid,null_count:input_null,missing_count:output_missing,input_sum:repr(input_sum),output_sum:repr(output_sum),checks}};
}
function aggregateJSON(raw){return aggregateParsed(parse(raw));}
function canonical(x){if(Array.isArray(x))return "["+x.map(canonical).join(",")+"]";if(x!==null&&typeof x==="object")return "{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+canonical(x[k])).join(",")+"}";return JSON.stringify(x);}
const api={aggregateJSON,canonical,MAX_BYTES};
if(typeof module==="object"&&module.exports)module.exports=api;
else root.CoarseningRuntime=api;
})(typeof globalThis!=="undefined"?globalThis:this);
