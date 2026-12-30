import assert from "node:assert/strict";
import {readFile,writeFile} from "node:fs/promises";
import worker from "../dist/server/index.js";
const cases=JSON.parse(await readFile(new URL("../execution-bridge/power-cases.json",import.meta.url)));
let seq=0;const env={POCKET_EXECUTION_ENABLED:"true",POCKET_EXECUTION_OWNER_EMAIL:"owner@example.test"};
async function call(args,enabled=env,authenticated=true){
 const headers={"content-type":"application/json",accept:"application/json"};
 if(authenticated){headers["oai-authenticated-user-id"]="local-verification-only";headers["oai-authenticated-user-email"]="owner@example.test";}
 const r=await worker.fetch(new Request("https://pocket.test/mcp",{method:"POST",headers,body:JSON.stringify({jsonrpc:"2.0",id:++seq,method:"tools/call",params:{name:"pocket_execution",arguments:args}})}),enabled,{});
 const v=await r.json();return JSON.parse(v.result.content[0].text);
}
function compare(a,b){
 if(typeof b==="number")assert.ok(Math.abs(a-b)<=1e-10,"numeric mismatch: "+a+" vs "+b);
 else if(Array.isArray(b)){assert.equal(a.length,b.length);b.forEach((v,i)=>compare(a[i],v));}
 else if(b&&typeof b==="object")Object.entries(b).forEach(([k,v])=>compare(a[k],v));
 else assert.equal(a,b);
}
const outcomes=[];
for(const c of cases){
 const r=await call({operation:"execute",route:c.route,arguments:c.args});
 try{assert.equal(r.status,c.status);if(c.status==="EXECUTED")compare(r.result,c.expected);else assert.equal(r.attempted,false);outcomes.push({id:c.id,status:"PASS"});}
 catch(e){outcomes.push({id:c.id,status:"FAIL",error:String(e).slice(0,300)});}
}
const workflows=[
 {name:"dependency",steps:[{id:"a",route:"math.summary",arguments:{values:[2,4]}},{id:"b",route:"math.quantile",arguments:{values:[{$ref:"a",path:"/mean"},7],q:0.5}}],status:"WORKFLOW_EXECUTED",check:r=>assert.equal(r.steps[1].receipt.result.quantile,5)},
 {name:"cycle",steps:[{id:"a",route:"math.sha256",arguments:{text:{$ref:"b",path:"/sha256"}}},{id:"b",route:"math.sha256",arguments:{text:{$ref:"a",path:"/sha256"}}}],status:"REFUSED"},
 {name:"unknown",steps:[{id:"a",route:"math.summary",arguments:{values:[2]}},{id:"b",route:"unknown",arguments:{}}],status:"REFUSED"},
 {name:"missing-reference",steps:[{id:"a",route:"math.summary",arguments:{values:[2]}},{id:"b",route:"math.sha256",arguments:{text:{$ref:"a",path:"/missing"}}},{id:"c",route:"text.metrics",arguments:{text:"ok"}}],status:"WORKFLOW_PARTIAL",check:r=>assert.equal(r.steps.find(x=>x.id==="b").receipt.status,"REFERENCE_FAILED")},
 {name:"cross-provider-reference",steps:[{id:"a",route:"text.metrics",arguments:{text:"a"}},{id:"b",route:"github.repository",arguments:{repo:{$ref:"a",path:"/bytes"}}}],status:"REFUSED"},
];
for(const w of workflows){const r=await call({operation:"workflow_execute",steps:w.steps});try{assert.equal(r.status,w.status);w.check?.(r);outcomes.push({id:w.name,status:"PASS"});}catch(e){outcomes.push({id:w.name,status:"FAIL",error:String(e)});}}
for(const w of [{name:"workflow-plan",op:"workflow_plan",env:{},auth:false,status:"WORKFLOW_PLANNED"},{name:"workflow-disabled",op:"workflow_execute",env:{},auth:true,status:"REFUSED"},{name:"workflow-no-auth",op:"workflow_execute",env,auth:false,status:"REFUSED"}]){
 const r=await call({operation:w.op,steps:workflows[0].steps},w.env,w.auth);
 try{assert.equal(r.status,w.status);outcomes.push({id:w.name,status:"PASS"});}catch(e){outcomes.push({id:w.name,status:"FAIL",error:String(e)});}
}
const deep=Array.from({length:128},(_,i)=>({id:"s"+i,route:"math.sha256",arguments:{text:i?{$ref:"s"+(i-1),path:"/sha256"}:"start"}}));
const deepResult=await call({operation:"workflow_execute",steps:deep.reverse()});
try{assert.equal(deepResult.status,"WORKFLOW_EXECUTED");assert.equal(deepResult.steps.length,128);outcomes.push({id:"128-step-dependency-chain",status:"PASS"});}catch(e){outcomes.push({id:"128-step-dependency-chain",status:"FAIL",error:String(e)});}
const cycle=deep.map(x=>({...x}));cycle.at(-1).arguments={text:{$ref:"s127",path:"/sha256"}};
const cycleResult=await call({operation:"workflow_execute",steps:cycle});try{assert.equal(cycleResult.status,"REFUSED");outcomes.push({id:"128-step-cycle-refusal",status:"PASS"});}catch(e){outcomes.push({id:"128-step-cycle-refusal",status:"FAIL",error:String(e)});}
await writeFile("power-worker-results.json",JSON.stringify(outcomes,null,2)+"\n");
const failed=outcomes.filter(x=>x.status==="FAIL");console.log(JSON.stringify({cases:outcomes.length,passed:outcomes.length-failed.length,failed:failed.length,firstFailures:failed.slice(0,5)}));if(failed.length)process.exitCode=1;
