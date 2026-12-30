import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import worker from '../dist/server/index.js';
const {positive,negative}=JSON.parse(readFileSync('execution-bridge/p10w2-cases.json','utf8'));
const samples=Array.from(new Map(positive.map(c=>[c.route,c])).values());
const originalFetch=globalThis.fetch;globalThis.fetch=()=>{throw Error('Unexpected network dispatch')};
const email="owner@example.test", env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:email};
async function call(operation,route,input,auth=true){
 const body=JSON.stringify({id:1,jsonrpc:"2.0",method:"tools/call",params:{name:'pocket_execution',arguments:{operation,route,arguments:input}}});
 const req=new Request('https://pocket.test/mcp',{method:'POST',headers:auth?{'oai-authenticated-user-id':'local-check','oai-authenticated-user-email':email}:{},body});
 const r=await worker.fetch(req,env,{});return JSON.parse((await r.json()).result.content[0].text)
}
for(const c of positive){
 const out=await call('execute',c.route,c.args);assert.equal(out.status,'EXECUTED',c.route+' '+out.detail);assert.deepEqual(out.result,c.expected,c.route);
}
for(const c of negative){
 const out=await call('execute',c.route,c.args);assert.equal(out.status,'REFUSED',c.route+' '+out.detail);assert.equal(out.attempted,false,c.route)
}
for(const c of samples){const out=await call('execute',c.route,c.args,false);assert.equal(out.status,'REFUSED')}
globalThis.fetch=originalFetch;
console.log('P10 wave2 built Worker positive',positive.length,'negative',negative.length,'owner gate',samples.length)
