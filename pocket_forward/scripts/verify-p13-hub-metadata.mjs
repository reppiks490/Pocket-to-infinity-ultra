import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import worker from '../dist/server/index.js';
const cases=JSON.parse(await readFile('execution-bridge/p13-hub-metadata-cases.json','utf8'));
const env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'};let body,calls=0,id=0,n=0;
globalThis.fetch=async(url,opts)=>{calls++;assert.equal(new URL(url).origin,'https://huggingface.co');assert.equal(opts.method,'GET');assert.equal(opts.redirect,'error');return new Response(JSON.stringify(body),{headers:{'content-type':'application/json'}})};
async function run(route,args,operation='execute'){
 const r=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:{'content-type':'application/json','oai-authenticated-user-email':'owner@example.test','oai-authenticated-user-id':'fixture'},body:JSON.stringify({jsonrpc:'2.0',id:++id,method:'tools/call',params:{name:'pocket_execution',arguments:{operation,route,arguments:args}}})}),env,{});return JSON.parse((await r.json()).result.content[0].text)
}
for(const c of cases){const {route,args,body:b,good}=c;body=b;const start=calls;assert.equal((await run(route,args,'plan')).status,'READY_TO_TEST');assert.equal(calls,start);n++;const r=await run(route,args);assert.equal(calls,start+1);assert.equal(r.attempted,true);assert.equal(r.status,good?'EXECUTED':'PROVIDER_FAILED',JSON.stringify({route,good,body:b,status:r.status}));assert.equal('result' in r,good);assert.equal('result_sha256' in r,good);if(good)assert.deepEqual(r.result,c.expected);n++}
console.log(JSON.stringify({controls:n,network:false}));
