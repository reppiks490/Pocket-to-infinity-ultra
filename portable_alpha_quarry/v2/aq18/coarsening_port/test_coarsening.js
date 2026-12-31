"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),cp=require("node:child_process"),path=require("node:path"),a=require("./coarsening.js");
const p=JSON.parse(fs.readFileSync(path.join(__dirname,"parity.json"),"utf8"));
let valid=0,refusals=0,oracle=0;
function gcd(x,y){x=Math.abs(x);while(y){let r=x%y;x=y;y=r;}return x;}
function rational(x,d=100){let g=gcd(x,d);return d/g===1?String(x/g):x/g+"/"+d/g;}
for(const c of p.cases){
 const r=cp.spawnSync(process.execPath,[path.join(__dirname,"cli.js")],{input:c.raw,encoding:"utf8",timeout:15000});
 assert.equal(r.status,c.exit,c.raw);assert.equal(r.stdout.trim(),c.expected,c.raw);
 let result;try{result=a.aggregateJSON(c.raw);}catch(e){result={error:e.message};}
 assert.equal(a.canonical(result),c.expected);
 if(c.exit===2){refusals++;continue;}valid++;
 if(c.oracle){
  oracle++;const o=c.oracle;
  for(let i=0;i<o.bins;i++){
   const rows=o.values.filter(([ts])=>ts>=o.start+i*o.tgt&&ts<o.start+(i+1)*o.tgt).sort((x,y)=>x[0]-y[0]);
   const vals=rows.map(x=>x[1]).filter(x=>x!==null),sum=vals.reduce((s,v)=>s+v,0),b=result.bins[i];
   assert.equal(b.observed,rows.length);assert.equal(b.count,vals.length);assert.equal(b.null_count,rows.length-vals.length);
   assert.equal(b.missing_count,o.tgt/o.src-rows.length);
   assert.equal(b.sum,vals.length?rational(sum):null);assert.equal(b.mean,vals.length?rational(sum,100*vals.length):null);
   for(const [key,v] of [["min",Math.min(...vals)],["max",Math.max(...vals)],["first",vals[0]],["last",vals[vals.length-1]]])assert.equal(b[key],vals.length?rational(v):null);
  }
  assert(Object.values(result.summary.checks).every(Boolean));
 }
}
for(const [input,error] of [[Buffer.alloc(a.MAX_BYTES+1,32),"input_limit"],[Buffer.from([255]),"invalid_request"]]){
 const r=cp.spawnSync(process.execPath,[path.join(__dirname,"cli.js")],{input,encoding:"utf8"});assert.equal(r.status,2);assert.deepEqual(JSON.parse(r.stdout),{error});
}
const stamp=s=>new Date(s*1000).toISOString().replace(".000Z","Z");
const limit={start:stamp(0),end:stamp(10000),source_seconds:1,target_seconds:1,null_policy:"skip",missing_policy:"count",observations:[]};
assert.equal(a.aggregateJSON(JSON.stringify(limit)).bins.length,10000);
assert.throws(()=>a.aggregateJSON(JSON.stringify({...limit,end:stamp(10001)})),/bin_limit/);
const many={...limit,observations:Array.from({length:100001},()=>({timestamp:stamp(0),value:null}))};
assert.throws(()=>a.aggregateJSON(JSON.stringify(many)),/row_limit/);
console.log(JSON.stringify({parity_cases:p.cases.length,valid,refusals,independent_seeded_grids:oracle,byte_and_UTF8_refusals:2,max_bins:10000,bin_and_row_overlimit_refusals:2}));
