import assert from "node:assert/strict";
import {execFileSync} from "node:child_process";
import worker from "../dist/server/index.js";
let seq=0;
const env={POCKET_EXECUTION_ENABLED:"true",POCKET_EXECUTION_OWNER_EMAIL:"owner@example.test"};
async function execute(args){
 const res=await worker.fetch(new Request("https://pocket.test/mcp",{method:"POST",headers:{"content-type":"application/json","oai-authenticated-user-id":"fixture","oai-authenticated-user-email":"owner@example.test"},body:JSON.stringify({jsonrpc:"2.0",id:++seq,method:"tools/call",params:{name:"pocket_execution",arguments:args}})}),env,{});
 return JSON.parse((await res.json()).result.content[0].text);
}
const cases=JSON.parse(execFileSync("python3",["-c","import json;from test_routing_v2 import MATRIX,signature;from pocket_executor import Executor;from routing import recommendation;e=Executor();print(json.dumps([[q,o,s,signature(recommendation(e,q,o))] for q,o,s in MATRIX]))"],{cwd:new URL("../execution-bridge",import.meta.url),encoding:"utf8"}));
function signature(r){
 if(Object.hasOwn(r,"diagnostics"))return Object.fromEntries(["status","attempted","diagnostics","steps","plan"].map(k=>[k,r[k]??null]));
 return {status:r.status,attempted:r.attempted,selected:r.selected??null,top:r.candidates?.[0]?.route??null,hints:r.candidates?.[0]?.argument_hints??null};
}
const savedFetch=globalThis.fetch;globalThis.fetch=async()=>{throw Error("Unexpected external fetch")};
let parity=0, plans=0;
try{
 for(const [query,options,status,expected] of cases){
  const r=await execute({operation:"recommend",query,arguments:options});
  assert.equal(r.status,status,query+" "+JSON.stringify(r));assert.equal(r.attempted,false);
  assert.deepEqual(signature(r),expected,query+" "+JSON.stringify(options));parity++;
  if(r.status==="INTENT_WORKFLOW_PLANNED"){plans++;assert.ok(r.requires_explicit_execute);}
 }
 const result=await execute({operation:"recommend",query:"Local sample analysis",arguments:{workflow_intents:[
 {id:"one",intent:"math.normalize",arguments:{values:[10,20,30]}},
 {id:"two",intent:"mean median",arguments:{values:{$ref:"one",path:"/values"}}}]}});
 const run=await execute({operation:"workflow_execute",steps:result.steps});
 assert.equal(run.status,"WORKFLOW_EXECUTED");assert.equal(run.steps[1].receipt.result.mean,0.5);
 assert.equal((await execute({operation:"list"})).routes.length,720);
}finally{globalThis.fetch=savedFetch}
console.log(JSON.stringify({routing_v2_parity_cases:parity,explicit_plans:plans,actual_local_workflow:"PASS",network_dispatch:"NONE",routes:720}));
