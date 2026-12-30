import assert from 'node:assert/strict';import{readFile,writeFile,mkdtemp,rm}from'node:fs/promises';import {tmpdir}from'node:os';import{join}from'node:path';import{pathToFileURL}from'node:url';import worker from '../dist/server/index.js';
const env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'};let id=0,calls=0,next;const old=globalThis.fetch;
globalThis.fetch=async(url,opts)=>{calls++;assert.equal(url,'https://pypi.org/simple/package/');assert.equal(opts.redirect,'error');return next()};
async function call(){const q=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:{'content-type':'application/json','oai-authenticated-user-email':'owner@example.test','oai-authenticated-user-id':'p01f-local'},body:JSON.stringify({jsonrpc:'2.0',id:++id,method:'tools/call',params:{name:'pocket_execution',arguments:{operation:'execute',route:'pypi.index',arguments:{package:'package'}}}})}),env,{});return JSON.parse((await q.json()).result.content[0].text)}
const body='{"name":"package","versions":["1.0"]}',n=new TextEncoder().encode(body).length;
const controls=[
 ['exact',body,{'content-length':String(n)},'EXECUTED'],
 ['truncated',body,{'content-length':String(n+20)},'PROVIDER_FAILED'],
 ['overshoot',body,{'content-length':String(n-1)},'PROVIDER_FAILED'],
 ['ambiguous',body,{'content-length':String(n),'transfer-encoding':'chunked'},'PROVIDER_FAILED'],
 ['malformed',body,{'content-length':'7,7'},'PROVIDER_FAILED'],
 ['compressed_decoded',body,{'content-length':'12','content-encoding':'gzip'},'EXECUTED'],
 ['no_length',body,{},'EXECUTED'],
 ['declared_impossible',body,{'content-length':'67108865'},'PROVIDER_FAILED'],
 ['large_single_chunk','{"files":[{"ignored":"'+'x'.repeat(65512)+'😀'+'z'.repeat(3000000)+'"}],"name":"package","versions":["1.0"]}',{},'EXECUTED'],
];
const outcomes=[];for(const [name,raw,headers,want] of controls){next=()=>new Response(raw,{headers:{'content-type':'application/vnd.pypi.simple.v1+json',...headers}});const r=await call();assert.equal(r.status,want,name);if(want==='EXECUTED')assert.deepEqual(r.result.records,{name:'package',versions:['1.0']});else assert.equal(r.result,undefined);outcomes.push({name,status:r.status})}
let cancel=0;next=()=>new Response(new ReadableStream({start(c){c.enqueue(new TextEncoder().encode(body));},cancel(){cancel++}}),{headers:{'content-type':'application/json','content-length':String(n-1)}});const bad=await call();assert.equal(bad.status,'PROVIDER_FAILED');assert.equal(cancel,1);assert.equal(calls,10);globalThis.fetch=old;
const dir=await mkdtemp(join(tmpdir(),'p01f-')),path=join(dir,'reviewed-parser.mjs');let timeoutCancel=0;
try{await writeFile(path,(await readFile(new URL('../worker/pypi-stream.module.js',import.meta.url),'utf8'))+'\nexport {readPyPIInfo};\n');const {readPyPIInfo}=await import(pathToFileURL(path).href);
 const stream=new ReadableStream({start(c){c.enqueue(new TextEncoder().encode('{"name":"package",'));},cancel(){timeoutCancel++}});const start=Date.now();await assert.rejects(readPyPIInfo(new Response(stream),['name'],{topLevel:true,deadline:start+50}),/deadline/i);assert(Date.now()-start<500);assert.equal(timeoutCancel,1);
 await writeFile('../p01f-proof.json',JSON.stringify({controls:outcomes,actual_built_worker_route_dispatches:calls,fixture_only:true,overshoot_cancel_count:cancel,read_deadline_cancel_count:timeoutCancel,deadline_elapsed_ms:Date.now()-start},null,2));
}finally{await rm(dir,{recursive:true,force:true})}
console.log('Worker 10 actual route fixture controls + standalone 50ms deadline, exactly once cancellation, no public provider calls PASS');
