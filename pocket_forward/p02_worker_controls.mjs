import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import worker from './dist/server/index.js';
const specs=JSON.parse(await readFile(new URL('./p02-candidates.json',import.meta.url)));
const email="owner@example.test", env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:email};
let seq=0, calls=0;
const real=globalThis.fetch;
globalThis.fetch=async(url,opts)=>{calls++;assert.ok(url.startsWith('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?'));assert.equal(opts.redirect,'error');return new Response(JSON.stringify({esearchresult:{count:'1',idlist:['42']}}),{status:200,headers:{'content-type':'application/json'}})};
async function call(operation,route,input,auth=true){
 const req=new Request('https://pocket.test/mcp',{method:'POST',headers:auth?{'content-type':'application/json','oai-authenticated-user-id':'local-check','oai-authenticated-user-email':email}:{'content-type':'application/json'},body:JSON.stringify({id:++seq,jsonrpc:'2.0',method:'tools/call',params:{name:'pocket_execution',arguments:{operation,route,arguments:input}}})});
 let r=await worker.fetch(req,env,{});return JSON.parse((await r.json()).result.content[0].text);
}
try{
 for(const [route,s] of Object.entries(specs)){
  assert.equal((await call('plan',route,s.sample)).status,'READY_TO_TEST',route);
  assert.equal((await call('execute',route,{...s.sample,evil_url:'https://evil.example'})).status,'REFUSED',route);
  assert.equal((await call('execute',route,s.sample,false)).status,'REFUSED',route);
 }
 const route='ncbi.entrez_search', args=specs[route].sample;
 // Invalid coordinates are refused before network dispatch.
 assert.equal((await call('execute','nws.point',{latitude:'91',longitude:'0'})).status,'REFUSED');
 assert.equal(calls,0);
 assert.equal((await call('execute',route,args)).status,'EXECUTED');
 const blocked=await call('execute',route,args);
 assert.equal(blocked.status,'PROVIDER_FAILED');assert.equal(calls,1);
 await new Promise(r=>setTimeout(r,700));
 assert.equal((await call('execute',route,args)).status,'EXECUTED');
 assert.equal(calls,2);
 console.log('Worker controls: 17 positive plans, 34 extra-field and owner refusals, invalid coordinates, rate floor and recovery; no real network dispatch in fixture.');
}finally{globalThis.fetch=real;}
