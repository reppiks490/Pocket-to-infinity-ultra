import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import worker from './dist/server/index.js';
const specs=JSON.parse(await readFile('atlas-mission-candidates.json','utf8'));
let id=0,touched=0,n=0;
globalThis.fetch=async()=>{touched++;throw Error('unexpected network')};
const env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'};
async function call(route,arguments_,owner=true,operation='execute'){
 const r=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:{'content-type':'application/json','oai-authenticated-user-email':owner?'owner@example.test':'other@example.test','oai-authenticated-user-id':'verified-fixture'},body:JSON.stringify({jsonrpc:'2.0',id:++id,method:'tools/call',params:{name:'pocket_execution',arguments:{operation,route,arguments:arguments_}}})}),env,{});
 return JSON.parse((await r.json()).result.content[0].text)
}
for(const [route,s] of Object.entries(specs)){
 assert.equal((await call(route,s.sample,true,'plan')).status,'READY_TO_TEST');n++;
 for(const bad of [{...s.sample,token:'fake'},{...s.sample,url:'https://evil.example'},{limit:21},{limit:true},{icao:'KORD,KJFK'},{date:'2026-99-00'}]){
  assert.equal((await call(route,bad)).status,'REFUSED');n++;
 }
 assert.equal((await call(route,s.sample,false)).status,'REFUSED');n++;
}
assert.equal(touched,0);console.log('Atlas Worker input/owner refusal controls:',n,'PASS no network');
