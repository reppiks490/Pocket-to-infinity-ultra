import assert from 'node:assert/strict';import{readFileSync}from'node:fs';import worker from '../dist/server/index.js';
const ref=JSON.parse(readFileSync('p09w10-reference.json','utf8')),env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'p09@example.test'};
let calls=0,id=0;const native=globalThis.fetch;globalThis.fetch=async()=>{calls++;throw Error('network forbidden')};
async function call(a,auth=true){const r=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:auth?{'oai-authenticated-user-email':'p09@example.test','oai-authenticated-user-id':'p09'}:{},body:JSON.stringify({jsonrpc:'2.0',id:++id,method:'tools/call',params:{name:'pocket_execution',arguments:a}})}),env,{});return JSON.parse((await r.json()).result.content[0].text)}
try{
 for(const [route,a,want]of ref.matrix){assert.equal((await call({operation:'plan',route,arguments:a})).status,'READY_TO_TEST');const r=await call({operation:'execute',route,arguments:a});assert.equal(r.status,'EXECUTED',JSON.stringify(r));assert.deepEqual(r.result,want);assert.equal((await call({operation:'execute',route,arguments:a},false)).status,'REFUSED')}
 for(const[route,a]of ref.negative)assert.equal((await call({operation:'execute',route,arguments:a})).status,'REFUSED',JSON.stringify(a))
 const p=await call({operation:'recommend',query:'Build and validate API migration',arguments:ref.workflow_intents});assert.equal(p.status,'INTENT_WORKFLOW_PLANNED');assert.deepEqual(p.steps,ref.workflow_steps);
 const r=await call({operation:'workflow_execute',steps:p.steps});assert.equal(r.status,'WORKFLOW_EXECUTED');for(let i=0;i<r.steps.length;i++)assert.deepEqual(r.steps[i].receipt.result,ref.workflow_receipt.steps[i].receipt.result);
 assert.equal((await call({operation:'workflow_execute',steps:p.steps},false)).status,'REFUSED');assert.equal(calls,0);
 console.log(JSON.stringify({positive:ref.matrix.length,negative:ref.negative.length,owner_refusals:ref.matrix.length+1,workflow:'WORKFLOW_EXECUTED',network_dispatch:calls}));
}finally{globalThis.fetch=native}
