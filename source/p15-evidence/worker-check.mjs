import assert from 'node:assert/strict';
import worker from '../dist/server/index.js';
const env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'};
let calls=0;
const realFetch=globalThis.fetch;
globalThis.fetch=async ()=>{calls++;return new Response('{"error":"synthetic-fault"}',{status:502,headers:{"content-type":"application/json"}})};
const STEPS=[
 {id:"means",route:"math.summary",arguments:{values:[2,4,6]}},
 {id:"text",route:"text.metrics",arguments:{text:"hello world"}},
 {id:"combined",route:"math.quantile",arguments:{values:[{$ref:"means",path:"/mean"},{$ref:"text",path:"/words"}],q:0.5}},
 {id:"hash",route:"math.sha256",arguments:{text:"done"},when:{$ref:"text",path:"/words",equals:2}},
 {id:"other",route:"math.sha256",arguments:{text:"not used"},when:{$ref:"text",path:"/words",equals:3}},
 {id:"skip",route:"text.metrics",arguments:{text:{$ref:"other",path:"/sha256"}}}
];
async function call(args,auth=true){
 const body=JSON.stringify({id:1,jsonrpc:"2.0",method:"tools/call",params:{name:"pocket_execution",arguments:args}});
 const res=await worker.fetch(new Request("https://pocket.test/mcp",{method:"POST",headers:auth?{"oai-authenticated-user-id":"local","oai-authenticated-user-email":"owner@example.test"}:{},body}),env,{});
 return JSON.parse((await res.json()).result.content[0].text);
}
const run=(steps,controls,auth=true)=>call({operation:"workflow_execute",steps,...(controls?{controls}:{})},auth);
const plan=await call({operation:"workflow_plan",steps:STEPS},false);
assert.equal(plan.status,"WORKFLOW_PLANNED");assert.deepEqual(plan.levels,[["means","text"],["combined","hash","other"],["skip"]]);assert.equal(calls,0);
const full=await run(STEPS);assert.equal(full.status,"WORKFLOW_EXECUTED");
const by=Object.fromEntries(full.steps.map(x=>[x.id,x.receipt]));
assert.equal(by.combined.result.quantile,3);assert.equal(by.other.status,"BRANCH_SKIPPED");assert.equal(by.skip.status,"DEPENDENCY_SKIPPED");
const first=await run(STEPS,{max_new_steps:2});assert.equal(first.status,"WORKFLOW_PAUSED");assert.equal(first.steps.length,2);
const second=await run(STEPS,{max_new_steps:2,checkpoint:first.checkpoint});assert.equal(second.status,"WORKFLOW_PAUSED");assert.equal(second.replayed_steps,2);assert.equal(second.steps.length,4);
const last=await run(STEPS,{checkpoint:second.checkpoint});assert.equal(last.status,"WORKFLOW_EXECUTED");assert.equal(last.replayed_steps,4);
const stable=o=>o.steps.map(({id,receipt:r})=>({id,status:r.status,result:r.result??null,result_sha256:r.result_sha256??null}));
assert.deepEqual(stable(last),stable(full));
const clone=structuredClone(first.checkpoint);clone.completed[0].result_sha256="f".repeat(64);
assert.equal((await run(STEPS,{checkpoint:clone})).status,"REFUSED");
const body={runtime:clone.runtime,workflow_sha256:clone.workflow_sha256,completed:clone.completed};
const canonical=x=>Array.isArray(x)?"["+x.map(canonical).join(",")+"]":x&&typeof x==="object"?"{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+canonical(x[k])).join(",")+"}":JSON.stringify(x);
clone.checkpoint_sha256=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(canonical(body)))),x=>x.toString(16).padStart(2,"0")).join("");
// Rehashing is insufficient: prefix must replay to the exact result.
const forged=await run(STEPS,{checkpoint:clone});assert.equal(forged.status,"REFUSED");assert.equal(forged.attempted,true);
assert.equal((await run([...STEPS.slice(0,-1),{...STEPS.at(-1),id:"new"}],{checkpoint:first.checkpoint})).status,"REFUSED");
assert.equal((await run(STEPS,{checkpoint:first.checkpoint},false)).status,"REFUSED");
const g={id:"g",route:"github.repository",arguments:{repo:"pallets/flask"}};
assert.equal((await run([g],{max_new_steps:1})).status,"REFUSED");
assert.equal((await run([g],{cancel:true})).status,"WORKFLOW_CANCELLED");
assert.equal((await run([STEPS[1],{...g,when:{$ref:"text",path:"/words",equals:2}}])).status,"REFUSED");
assert.equal((await run([g,{id:"bad",route:"text.metrics",arguments:{text:{$ref:"g",path:"/foo~2"}}}])).status,"REFUSED");
assert.equal(calls,0);
const f=await run([g,{id:"d",route:"text.metrics",arguments:{text:{$ref:"g",path:"/description"}}}]);
assert.equal(f.status,"WORKFLOW_PARTIAL");assert.equal(calls,1);assert.equal(f.steps[1].receipt.status,"DEPENDENCY_FAILED");
globalThis.fetch=realFetch;
console.log("P15 Worker: plan, branch, two checkpoints + resume, forged rehash refusal, changed-plan, auth, external controls, pointer preflight, single fault attempt PASS; 1 synthetic network fixture only");
const partial=await run([{id:"first",route:"math.summary",arguments:{values:[1,2]}},{id:"bad",route:"math.sha256",arguments:{text:{$ref:"first",path:"/missing"}}},{id:"pending",route:"math.sha256",arguments:{text:{$ref:"bad",path:"/sha256"}}}],{max_new_steps:2});
assert.equal(partial.status,"WORKFLOW_PARTIAL");assert.equal(partial.checkpoint,undefined);assert.equal(partial.steps[1].receipt.status,"REFERENCE_FAILED");assert.deepEqual(partial.pending,["pending"]);
console.log("P15 wave2 failed-prefix terminal/refusal PASS");
