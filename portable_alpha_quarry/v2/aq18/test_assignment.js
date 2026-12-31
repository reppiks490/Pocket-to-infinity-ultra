"use strict";
const fs=require("node:fs"),assert=require("node:assert/strict"),cp=require("node:child_process"),path=require("node:path");
const runtime=require("./assignment.js");
const fixture=JSON.parse(fs.readFileSync(path.join(__dirname,"parity.json"),"utf8"));
let optimal=0,infeasible=0,invalid=0,oracle=0;
for(const c of fixture.cases){
 const p=cp.spawnSync(process.execPath,[path.join(__dirname,"cli.js")],{input:c.raw,encoding:"utf8",timeout:15000});
 assert.equal(p.status,c.exit,c.raw);assert.deepEqual(JSON.parse(p.stdout),c.expected,c.raw);
 let out;try{out=runtime.solveJSON(c.raw);}catch{out={error:"invalid_request"};}
 assert.deepEqual(out,c.expected);
 if(c.exit===2){invalid++;continue;}
 const a=JSON.parse(c.raw).costs;
 if(out.status==="optimal"){
  optimal++;
  assert.equal(out.columns.length,a.length);assert.equal(new Set(out.columns).size,a.length);
  assert(out.columns.every((j,i)=>a[i][j]!==null));assert.equal(out.columns.reduce((s,j,i)=>s+a[i][j],0),out.cost);
 }else{
  infeasible++;
  const w=out.witness,neighbors=[...new Set(w.rows.flatMap(i=>a[i].map((v,j)=>v===null?-1:j).filter(j=>j>=0)))].sort((x,y)=>x-y);
  assert.deepEqual(neighbors,w.neighbor_columns);assert.equal(w.deficiency,w.rows.length-neighbors.length);assert(w.deficiency>0);
 }
 if(a.length<=5&&a[0].length<=6){
  // independent enumeration of permutations, ascending order first on ties.
  let best=null,chosen=null;
  function walk(cols,cost){
   if(cols.length===a.length){if(best===null||cost<best){best=cost;chosen=cols;}return;}
   for(let j=0;j<a[0].length;j++)if(!cols.includes(j)&&a[cols.length][j]!==null)walk([...cols,j],cost+a[cols.length][j]);
  }
  walk([],0);oracle++;
  if(best===null)assert.equal(out.status,"infeasible");
  else assert.deepEqual(out,{status:"optimal",cost:best===0?0:best,columns:chosen});
 }
}
const oversized=cp.spawnSync(process.execPath,[path.join(__dirname,"cli.js")],{input:Buffer.alloc(runtime.MAX_BYTES+1,32),encoding:"utf8"});
assert.equal(oversized.status,2);
const badUtf=cp.spawnSync(process.execPath,[path.join(__dirname,"cli.js")],{input:Buffer.from([255]),encoding:"utf8"});
assert.equal(badUtf.status,2);
console.log(JSON.stringify({parity_cases:fixture.cases.length,optimal,infeasible,invalid,independent_brute_oracle:oracle,extra_byte_and_UTF8_refusals:2}));
