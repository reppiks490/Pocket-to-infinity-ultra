import assert from 'node:assert/strict';import{writeFile}from'node:fs/promises';import worker from '../dist/server/index.js';
const env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'};let id=0,calls=0;
async function call(route,args,operation='execute',owner=true){const q=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:{'content-type':'application/json','oai-authenticated-user-email':owner?'owner@example.test':'other@example.test','oai-authenticated-user-id':'p08j-local'},body:JSON.stringify({jsonrpc:'2.0',id:++id,method:'tools/call',params:{name:'pocket_execution',arguments:{operation,route,arguments:args}}})}),env,{});return JSON.parse((await q.json()).result.content[0].text)}



const route='gbif.dataset_metadata',args={key:'4fa7b334-ce0d-4e88-aaae-2e0c138d049e'};
if(process.argv.includes('--live')){
 const receipt=await call(route,args);await writeFile('p08n-live-worker.json',JSON.stringify({route,arguments:args,receipt,observed_at:new Date().toISOString()},null,2));console.log(receipt.status,receipt.result_sha256);assert.equal(receipt.status,'EXECUTED');
}else{
 const old=globalThis.fetch,now=Date.now;let clock=now(),raw;Date.now=()=>clock;globalThis.fetch=async(url,opts)=>{calls++;assert.equal(new URL(url).origin,'https://api.gbif.org');assert.equal(opts.redirect,'error');assert.equal(opts.headers.Authorization,undefined);return new Response(JSON.stringify(raw),{headers:{'content-type':'application/json'}})};
 const good={...args,title:'Catalog dataset',type:'OCCURRENCE',publishingOrganizationKey:'00000000-0000-0000-0000-000000000001',deleted:null,license:'CC_BY_4_0'};
 raw={...good,contacts:[{email:'omit'}],description:'omit',occurrences:[1]};clock+=3000;assert.deepEqual((await call(route,args)).result.records,good);
 for(const bad of [{...good,key:good.publishingOrganizationKey},{...good,publishingOrganizationKey:'invalid'},{...good,type:' '},{...good,title:null}]){raw=bad;clock+=3000;assert.equal((await call(route,args)).status,'PROVIDER_FAILED')}
 raw={...good,deleted:'2020-01-01T00:00:00Z'};clock+=3000;assert.deepEqual((await call(route,args)).result.records,raw);
 const before=calls;assert.equal((await call(route,args,'plan')).status,'READY_TO_TEST');assert.equal((await call(route,args,'execute',false)).status,'REFUSED');for(const bad of [{key:'../dataset'},{key:args.key.toUpperCase()},{...args,url:'https://example.test'}])assert.equal((await call(route,bad,'plan')).status,'REFUSED');assert.equal(calls,before);globalThis.fetch=old;Date.now=now;console.log('11 local controls PASS');
}
