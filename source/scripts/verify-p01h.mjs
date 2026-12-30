import assert from 'node:assert/strict';import{writeFile}from'node:fs/promises';import worker from '../dist/server/index.js';
const env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'};let id=0,calls=0,make;const old=globalThis.fetch,realNow=Date.now;let fake=realNow();Date.now=()=>fake;
globalThis.fetch=async(url,opts)=>{calls++;assert.equal(opts.redirect,'error');assert.equal(opts.headers.Authorization,undefined);return make()};
async function call(route,args){const r=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:{'content-type':'application/json','oai-authenticated-user-email':'owner@example.test','oai-authenticated-user-id':'p01h-local'},body:JSON.stringify({jsonrpc:'2.0',id:++id,method:'tools/call',params:{name:'pocket_execution',arguments:{operation:'execute',route,arguments:args}}})}),env,{});return JSON.parse((await r.json()).result.content[0].text)}
const out=[],failures=[];
function verify(ok,label){if(!ok)failures.push(label)}
for(const [label,status,mime,route,args] of [['404',404,'application/json','pypi.index',{package:'httpx'}],['429',429,'application/json','pypi.index',{package:'httpx'}],['non-json',200,'text/html','pypi.index',{package:'httpx'}],['npm wrong subtype',200,'application/vnd.npm.install-v1+json-x','npm.release_index',{package:'react'}]]){
 fake+=601000;let cancelled=0;
 make=()=>new Response(new ReadableStream({start(c){c.enqueue(new TextEncoder().encode('{"name":"stub"}'))},cancel(){cancelled++;return new Promise(()=>{})}}),{status,headers:{'content-type':mime}});
 // Wrong subtype used a complete body in old implementation so that the red case does not hang.
 if(label==='npm wrong subtype'&&process.argv.includes('--baseline'))make=()=>new Response(JSON.stringify({name:'react','dist-tags':{latest:'1.0.0'},versions:{'1.0.0':{}}}),{status,headers:{'content-type':mime}});
 const r=await call(route,args);verify(r.status==='PROVIDER_FAILED',label+' status');verify(cancelled===1,label+' cancel');out.push({label,status:r.status,cancelled});
}
const body=JSON.stringify({message:{id:78,'primary-name':'fixture',prefix:[],counts:{}}}),n=new TextEncoder().encode(body).length;
for(const [label,headers,want] of [['truncated',{'content-length':String(n+1)},'PROVIDER_FAILED'],['mime spoof',{'content-type':'text/html; marker=json'},'PROVIDER_FAILED'],['exact',{'content-length':String(n)},'EXECUTED'],['compressed-decoded',{'content-length':'7','content-encoding':'gzip'},'EXECUTED']]){
 fake+=601000;make=()=>new Response(body,{headers:{'content-type':'application/json',...headers}});const r=await call('crossref.member',{id:'78'});verify(r.status===want,label+' status');out.push({label,status:r.status});
}
for(const atom of ['1e-999','-1e-999','0.01e-999','0e-999','1e-300']){
 fake+=601000;make=()=>new Response('{"name":"httpx","meta":{"num":'+atom+'}}',{headers:{'content-type':'application/vnd.pypi.simple.v1+json'}});const r=await call('pypi.index',{package:'httpx'}),want=['0e-999','1e-300'].includes(atom)?'EXECUTED':'PROVIDER_FAILED';verify(r.status===want,'underflow '+atom);out.push({label:atom,status:r.status});
}
Date.now=realNow;globalThis.fetch=old;await writeFile(process.argv.includes('--baseline')?'p01h-worker-red.json':'p01h-worker-proof.json',JSON.stringify({checks:out,failures,calls},null,2));console.log(JSON.stringify({checks:out.length,failures,calls}));assert.equal(failures.length,0);
