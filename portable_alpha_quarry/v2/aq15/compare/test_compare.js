"use strict";
const assert=require("node:assert/strict"), fs=require("node:fs"), cp=require("node:child_process");
const {compare,toCSV}=require("./compare.js");
const model=require("./model_pinned.js").model;
function s(q=[2,4],c=[10],b=[1],f=5,title="Synthetic"){
 return {title,quantities:q,unit_cost_cents:c,batches:b,fixed_cost_cents:f};
}
function invoke(v){return cp.spawnSync(process.execPath,["compare_cli.js"],{input:JSON.stringify(v),encoding:"utf8",timeout:5000});}
function key(r){return [r.quantity_per_batch,r.unit_cost_cents,r.batches].join("/");}
let a=s(),b=s([4,6],[10],[1],8,"=synthetic fixture");
let result=compare({before:a,after:b});
assert.deepEqual(result.counts,{matched:1,added:1,removed:1,ambiguous:0});
assert.deepEqual(result.rows.map(r=>[key(r),r.status,r.before_total_cents,r.after_total_cents,r.delta_cents]),[
 ["2/10/1","removed",25,null,null],["4/10/1","matched",45,48,3],["6/10/1","added",null,68,null]]);
assert.equal(result.before_assumptions.title,"Synthetic");
assert.equal(result.after_assumptions.title,"=synthetic fixture");
const csv=toCSV(result);for(const line of csv.trim().split(/\r?\n/).slice(1))assert(line.split(",").every(x=>x===""||/^-?\d+$/.test(x)));
assert(!csv.includes("synthetic fixture"));
result=compare({before:s([2,2,4]),after:s([2,4,5])});
assert.deepEqual(result.counts,{matched:1,added:1,removed:0,ambiguous:1});
const amb=result.rows.find(r=>r.status==="ambiguous");assert.equal(key(amb),"2/10/1");assert.equal(amb.before_count,2);assert.equal(amb.after_count,1);assert.equal(amb.delta_cents,null);assert.equal(amb.before_total_cents,null);
result=compare({before:s([4,2],[11,10],[2,1],25),after:s([2,4],[10,11],[1,2],3)});
assert.equal(result.counts.matched,8);assert(result.rows.every(r=>r.delta_cents===-22));
// Independent direct-model oracle: use explicit key, never model sequential ID.
for(const left of [s([2,3],[4,20],[1,2],0),s([100000],[10000000],[999],99999999)])
 for(const right of [s([3,2],[20,4],[2,1],77),s([100000],[10000000],[999],0)]){
  const m=new Map(model(left).rows.map(r=>[key(r),r.total_cost_cents])),n=new Map(model(right).rows.map(r=>[key(r),r.total_cost_cents]));
  let o=compare({before:left,after:right});
  assert.equal(o.rows.length,new Set([...m.keys(),...n.keys()]).size);
  for(const row of o.rows){const k=key(row);assert.equal(row.before_total_cents,m.get(k)??null);assert.equal(row.after_total_cents,n.get(k)??null);assert.equal(row.delta_cents,m.has(k)&&n.has(k)?n.get(k)-m.get(k):null);}
 }
for(const v of [{before:s([],[]),after:b},{before:s([1.2]),after:b},{before:s([0]),after:b},{before:s(Array(31).fill(2)),after:b},{before:s(Array(30).fill(2),Array(30).fill(1)),after:b},{before:s([1],[1],[1],-1),after:b},{before:s(),after:b,extra:1}]){
 assert.throws(()=>compare(v));assert.equal(invoke(v).status,2);
}
const bound=s(Array.from({length:25},(_,i)=>i+1),[1,2,3,4],[1,2,3,4,5]);
assert.equal(compare({before:bound,after:bound}).counts.matched,500);
assert.throws(()=>compare({before:s(Array.from({length:26},(_,i)=>i+1),[1,2,3,4],[1,2,3,4,5]),after:b}));
const input={before:a,after:b};const p=invoke(input);assert.equal(p.status,0,p.stderr);assert.deepEqual(JSON.parse(p.stdout),compare(input));
const output=cp.spawnSync(process.execPath,["compare_cli.js","--csv"],{input:JSON.stringify(input),encoding:"utf8"});assert.equal(output.status,0,output.stderr);assert.equal(output.stdout,toCSV(compare(input)));
let duplicateBoth=compare({before:s([2,2],[1,1],[1]),after:s([2],[1],[1,1])});
assert.deepEqual(duplicateBoth.counts,{matched:0,added:0,removed:0,ambiguous:1});
assert.deepEqual([duplicateBoth.rows[0].before_count,duplicateBoth.rows[0].after_count,duplicateBoth.rows[0].before_total_cents,duplicateBoth.rows[0].after_total_cents],[4,2,null,null]);
for(const raw of ['{"before":{},"before":{},"after":{}}','{"before":{"quantities":[],"\\u0071uantities":[]},"after":{}}','{',Buffer.from([255])," ".repeat(1048577)]){
 const p=cp.spawnSync(process.execPath,["compare_cli.js"],{input:raw,encoding:"utf8",timeout:5000});assert.equal(p.status,2);assert.equal(JSON.parse(p.stdout).error,typeof raw==="string"&&raw.length>1048576?"input_limit":"invalid_request");
}
const html=fs.readFileSync("index.html","utf8");assert.match(html,/default-src 'none'/);
for(const id of ["save-a","save-b","compare","csv","json","status","comparison"])assert(html.includes('id="'+id+'"'));
assert(!/<script[^>]+src=|<link[^>]+href=|https?:\/\//i.test(html));assert(html.includes("44px"));
const code=html.match(/<script>([\s\S]*)<\/script>/)[1],hash=require("node:crypto").createHash("sha256").update(code).digest("base64");
assert(html.includes("script-src 'sha256-"+hash+"'"));
for(const slot of ["a","b"])for(const f of ["title","quantities","costs","batches","fixed"])assert(html.includes('for="'+f+"-"+slot+'"'));

const fixture=fs.readFileSync("synthetic_pair.json");
assert.equal(cp.spawnSync(process.execPath,["compare_cli.js"],{input:fixture,encoding:"utf8"}).stdout,fs.readFileSync("expected_comparison.json","utf8"));
assert.equal(cp.spawnSync(process.execPath,["compare_cli.js","--csv"],{input:fixture,encoding:"utf8"}).stdout,fs.readFileSync("expected_comparison.csv","utf8"));
const tmp=fs.mkdtempSync(require("node:path").join(require("node:os").tmpdir(),"aq15-pin-test-"));
try{
 for(const file of ["compare.js","compare_cli.js"])fs.copyFileSync(file,require("node:path").join(tmp,file));
 const altered=require("node:path").join(tmp,"model_pinned.js");
 for(const changed of [false,true]){
  if(changed)fs.writeFileSync(altered,"// inert altered model, not the pin");
  const r=cp.spawnSync(process.execPath,["compare_cli.js"],{cwd:tmp,input:fixture,encoding:"utf8"});
  assert.equal(r.status,2);assert.deepEqual(JSON.parse(r.stdout),{error:"invalid_request"});
 }
}finally{fs.rmSync(tmp,{recursive:true,force:true});}
console.log("all comparison model, CLI, duplicate-key, parity, bound and static UI checks passed");
