import assert from "node:assert/strict";
import {execFileSync} from "node:child_process";
import worker from "../dist/server/index.js";
let seq=0;
const env={POCKET_EXECUTION_ENABLED:"true",POCKET_EXECUTION_OWNER_EMAIL:"owner@example.test"};
async function execute(args){
 const res=await worker.fetch(new Request("https://pocket.test/mcp",{method:"POST",headers:{"content-type":"application/json","oai-authenticated-user-id":"fixture","oai-authenticated-user-email":"owner@example.test"},body:JSON.stringify({jsonrpc:"2.0",id:++seq,method:"tools/call",params:{name:"pocket_execution",arguments:args}})}),env,{});
 return JSON.parse((await res.json()).result.content[0].text);
}
const {cases,workflow}=JSON.parse(execFileSync("python3",["-c","import json;from test_routing_v3 import MATRIX,signature,WORKFLOW;from pocket_executor import Executor;from routing import recommendation;e=Executor();print(json.dumps(dict(cases=[[q,o,s,r,signature(recommendation(e,q,o))] for q,o,s,r in MATRIX],workflow=WORKFLOW)))"],{cwd:new URL("../execution-bridge",import.meta.url),encoding:"utf8"}));
const net=globalThis.fetch;globalThis.fetch=async()=>{throw Error("Unexpected external dispatch")};
try{
 for(const [q,o,status,route,expected] of cases){
  const r=await execute({operation:"recommend",query:q,arguments:o});assert.equal(r.status,status,q);assert.equal(r.selected??null,route,q);assert.equal(r.attempted,false,q);
  assert.deepEqual({status:r.status,attempted:r.attempted,selected:r.selected??null,top:r.candidates?.[0]?.route??null},expected,q)
 }
 const p=await execute({operation:"recommend",query:"Local coin analysis",arguments:workflow});
 assert.equal(p.status,"INTENT_WORKFLOW_PLANNED");assert.equal(p.attempted,false);
 const r=await execute({operation:"workflow_execute",steps:p.steps});assert.equal(r.status,"WORKFLOW_EXECUTED");assert.equal(r.steps[1].receipt.result.mean,3);
 assert.equal((await execute({operation:"list"})).routes.length,720);
}finally{globalThis.fetch=net}
console.log(JSON.stringify({parity:cases.length,local_workflow:"PASS",network:"NONE",routes:720}));
