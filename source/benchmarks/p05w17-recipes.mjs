import assert from 'node:assert/strict';import{readFileSync}from'node:fs';import worker from '../dist/server/index.js';
const ref=JSON.parse(readFileSync('p05w17-python.json','utf8')),env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'p05@example.test'};let calls=0,id=0;
const native=globalThis.fetch;globalThis.fetch=async()=>{calls++;throw Error('network forbidden')};
async function call(a,auth=true){const r=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:auth?{'oai-authenticated-user-email':'p05@example.test','oai-authenticated-user-id':'p05'}:{},body:JSON.stringify({jsonrpc:'2.0',id:++id,method:'tools/call',params:{name:'pocket_execution',arguments:a}})}),env,{});return JSON.parse((await r.json()).result.content[0].text)}
const compare=(a,b)=>{for(const k of ['status','attempted','requires_explicit_execute','recipe_id','recipe_candidates','missing_fields','invalid_fields','steps','controls','plan','scope'])assert.deepEqual(a[k],b[k],k)};
function match(a,b){if(typeof b==="number"){assert.ok(typeof a==="number"&&Math.abs(a-b)<=1e-10*Math.max(1,Math.abs(b)));return}if(b&&typeof b==="object"){assert.deepEqual(Object.keys(a).sort(),Object.keys(b).sort());for(const k of Object.keys(b))match(a[k],b[k]);return}assert.equal(a,b)}
try{
 const result=[];
 for(const x of ref.results){const c=x.case,p=await call({operation:'recommend',query:c.query,arguments:c.options});compare(p,x.plan);const u=await call({operation:'recommend',query:c.query,arguments:c.options},false);compare(u,x.plan);
  const w=await call({operation:'workflow_execute',steps:p.steps,controls:p.controls});assert.equal(w.status,'WORKFLOW_EXECUTED');match(w.outputs,x.receipt.outputs);
  assert.equal((await call({operation:'workflow_execute',steps:p.steps,controls:p.controls},false)).status,'REFUSED');result.push({id:c.id,plan:p,receipt:w})}
 for(const[q,o,want,p]of ref.controls){const w=await call({operation:'recommend',query:q,arguments:o});assert.equal(w.status,want,q);compare(w,p)}
 assert.equal(calls,0);console.log(JSON.stringify({summary:{...ref.summary,owner_refusals:ref.results.length,network_dispatch:calls},result},null,2))
}finally{globalThis.fetch=native}
