import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';
const worker=(await import(pathToFileURL(resolve(process.argv[2]??'dist/server/index.js')).href)).default;
const pin=JSON.parse(readFileSync('worker/upstream-pins.json'))['openai.list_docs'];const env={POCKET_EXECUTION_ENABLED:"true",POCKET_EXECUTION_OWNER_EMAIL:"owner@example.test"};let seq=0;
async function run(options={}){
 let count=0,invocations=0;const headersSent=[];
 const original=globalThis.fetch;
 globalThis.fetch=async (url,opt)=>{
  assert.equal(url,pin.endpoint);assert.equal(opt.redirect,'error');assert.equal(opt.headers.Authorization,undefined);
  const q=JSON.parse(opt.body),method=q.method;count++;headersSent.push({method,session:opt.headers['Mcp-Session-Id']});
  let session=method==='initialize'?(Object.hasOwn(options,'initial')?options.initial:'pin-1'):options.later;
  if(options.driftAt===method)session='new-session';
  const h={'content-type':'application/json'};if(session!==undefined&&session!==null)h['mcp-session-id']=session;
  if(method==='notifications/initialized')return new Response(null,{status:202,headers:h});
  let result;
  if(method==='initialize')result={protocolVersion:'2025-11-25',capabilities:{tools:{}}};
  else if(method==='tools/list')result={tools:[{name:pin.name,inputSchema:pin.schema,annotations:{readOnlyHint:true}}],...(Object.hasOwn(options,'cursor')?{nextCursor:options.cursor}:{})};
  else if(method==='tools/call'){invocations++;result={content:[{type:'text',text:'ok'}]}}
  return new Response(JSON.stringify({jsonrpc:'2.0',id:q.id,result}),{headers:h});
 };
 try{
  const r=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:{'oai-authenticated-user-id':'local','oai-authenticated-user-email':'owner@example.test'},body:JSON.stringify({jsonrpc:'2.0',id:++seq,method:'tools/call',params:{name:'pocket_execution',arguments:{operation:'execute',route:'openai.list_docs',arguments:{limit:1}}}})}),env,{});
  return {result:JSON.parse((await r.json()).result.content[0].text),count,invocations,headersSent};
 }finally{globalThis.fetch=original}
}
const expect=async(opts,status,callCount,dispatch)=>{const o=await run(opts);assert.equal(o.result.status,status,JSON.stringify(opts));assert.equal(o.count,callCount,JSON.stringify(opts));assert.equal(o.invocations,dispatch,JSON.stringify(opts));return o}
for(const bad of ['', 'hello world','x'.repeat(1025)])await expect({initial:bad},'PROVIDER_FAILED',1,0);
await expect({driftAt:'notifications/initialized'},'PROVIDER_FAILED',2,0);
await expect({driftAt:'tools/list'},'PROVIDER_FAILED',3,0);
await expect({initial:null,driftAt:'tools/list'},'PROVIDER_FAILED',3,0);
await expect({driftAt:'tools/call'},'PROVIDER_FAILED',4,1);
for(const cursor of [0,[],{},'x'.repeat(4097)])await expect({cursor},'PROVIDER_FAILED',3,0);
await expect({cursor:'repeat'},'PROVIDER_FAILED',4,0);
for(const opts of [{},{later:'pin-1'},{initial:null}]){
 const o=await expect(opts,'EXECUTED',4,1);
 if(opts.initial!==null)assert.ok(o.headersSent.slice(1).every(x=>x.session==='pin-1'));
}
console.log('P06 session/late assignment/cursor integrity: 15 Worker controls PASS; fresh valid session recovery and no automatic retry');
