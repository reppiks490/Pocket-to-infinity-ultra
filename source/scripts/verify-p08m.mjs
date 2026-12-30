import assert from 'node:assert/strict';import{writeFile}from'node:fs/promises';import worker from '../dist/server/index.js';
const env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'};let id=0,calls=0;
async function call(route,args,operation='execute',owner=true){const q=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:{'content-type':'application/json','oai-authenticated-user-email':owner?'owner@example.test':'other@example.test','oai-authenticated-user-id':'p08j-local'},body:JSON.stringify({jsonrpc:'2.0',id:++id,method:'tools/call',params:{name:'pocket_execution',arguments:{operation,route,arguments:args}}})}),env,{});return JSON.parse((await q.json()).result.content[0].text)}


const route='openlibrary.work_editions',args={id:'OL45804W',limit:2};
if(process.argv.includes('--live')){
 const receipt=await call(route,args);await writeFile('p08m-live-worker.json',JSON.stringify({route,arguments:args,receipt,observed_at:new Date().toISOString()},null,2));console.log(receipt.status,receipt.result_sha256);assert.equal(receipt.status,'EXECUTED');
}else{
 const old=globalThis.fetch,now=Date.now;let clock=now(),raw;Date.now=()=>clock;globalThis.fetch=async(url,opts)=>{calls++;assert.equal(new URL(url).origin,'https://openlibrary.org');assert.equal(opts.redirect,'error');assert.equal(opts.headers.Authorization,undefined);return new Response(JSON.stringify({entries:raw}),{headers:{'content-type':'application/json'}})};
 const a={key:'/books/OL2M',title:'Catalog edition',works:[{key:'/works/OL45804W'}],isbn_13:['9780142410349']},b={...a,key:'/books/OL3M'};
 raw=[{...a,description:'omit',covers:[1]},b,{...a,key:'/books/OL4M'}];clock+=3000;assert.deepEqual((await call(route,args)).result.records,[a,b]);
 for(const bad of [[{...a,key:'/books/OL2W'}],[{...a,works:[{key:'/works/OL2W'}]}],[{...a,works:[]}],[{...a,title:' '}],[a,a]]){raw=bad;clock+=3000;assert.equal((await call(route,args)).status,'PROVIDER_FAILED')}
 raw=[];clock+=3000;assert.deepEqual((await call(route,args)).result.records,[]);
 const before=calls;assert.equal((await call(route,args,'plan')).status,'READY_TO_TEST');assert.equal((await call(route,args,'execute',false)).status,'REFUSED');for(const bad of [{id:'OL2A'},{id:'../OL45804W'},{...args,url:'https://example.test'},{...args,limit:11}])assert.equal((await call(route,bad,'plan')).status,'REFUSED');assert.equal(calls,before);globalThis.fetch=old;Date.now=now;console.log('13 local controls PASS');
}
