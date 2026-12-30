import assert from 'node:assert/strict';import{readFileSync}from'node:fs';import worker from '../dist/server/index.js';
const ref=JSON.parse(readFileSync('p09w12-reference.json','utf8')),env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'p09@example.test'};
let calls=0,id=0;const native=globalThis.fetch;globalThis.fetch=async()=>{calls++;throw Error('network forbidden')};
async function call(a,auth=true){const r=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:auth?{'oai-authenticated-user-email':'p09@example.test','oai-authenticated-user-id':'p09'}:{},body:JSON.stringify({jsonrpc:'2.0',id:++id,method:'tools/call',params:{name:'pocket_execution',arguments:a}})}),env,{});return JSON.parse((await r.json()).result.content[0].text)}
try{
 for(const [route,a,want]of ref.matrix){assert.equal((await call({operation:'plan',route,arguments:a})).status,'READY_TO_TEST');const r=await call({operation:'execute',route,arguments:a});assert.equal(r.status,'EXECUTED',JSON.stringify(r));assert.deepEqual(r.result,want);assert.equal((await call({operation:'execute',route,arguments:a},false)).status,'REFUSED')}
 for(const[route,a]of ref.negative)for(const operation of ['plan','execute'])assert.equal((await call({operation,route,arguments:a})).status,'REFUSED',JSON.stringify(a))
 const w=await call({operation:'workflow_execute',steps:ref.steps});assert.equal(w.status,'WORKFLOW_EXECUTED',JSON.stringify(w));assert.deepEqual(Object.fromEntries(w.steps.map(s=>[s.id,s.receipt.result])),ref.expected);assert.equal((await call({operation:'workflow_execute',steps:ref.steps},false)).status,'REFUSED');assert.equal(calls,0);
 console.log(JSON.stringify({positive:ref.matrix.length,jsonschema_oracles:ref.jsonschema_oracles,negative:2*ref.negative.length,owner_refusals:ref.matrix.length+1,workflow:'WORKFLOW_EXECUTED',network_dispatch:calls}));
}finally{globalThis.fetch=native}
