import assert from 'node:assert/strict';
import worker from '../dist/server/index.js';
const env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'};
let body,status=200,calls=0,id=0,clock=Date.now();
const real=globalThis.fetch,now=Date.now;Date.now=()=>clock;
globalThis.fetch=async(url,opts)=>{calls++;assert.equal(opts.method,'GET');assert.equal(opts.redirect,'error');assert.ok(!opts.headers.Authorization);assert.ok(['https://registry.npmjs.org','https://api.github.com'].includes(new URL(url).origin));return new Response(body,{status,headers:{'content-type':'application/json'}})};
async function call(route,args,operation='execute',auth=true){
 const request=new Request('https://pocket.test/mcp',{method:'POST',headers:{'content-type':'application/json',...(auth?{'oai-authenticated-user-id':'fixture-owner','oai-authenticated-user-email':'owner@example.test'}:{})},body:JSON.stringify({jsonrpc:'2.0',id:++id,method:'tools/call',params:{name:'pocket_execution',arguments:{operation,route,arguments:args}}})});
 return JSON.parse((await(await worker.fetch(request,env,{})).json()).result.content[0].text);
}
const specs=[['npm.latest',{package:'lodash'},'name','lodash'],['github.repository',{repo:'pallets/flask'},'full_name','pallets/flask']];
let passes=0;
try{
 for(const [route,args,field,value] of specs){
  const before=calls;body=JSON.stringify({[field]:value});
  assert.equal((await call(route,args,'plan')).status,'READY_TO_TEST');assert.equal(calls,before);passes++;
  assert.equal((await call(route,args,'execute',false)).status,'REFUSED');assert.equal(calls,before);passes++;
  // Exact raw duplicate including escaped alias, overflow, invalid UTF-8, explicit lone surrogate, deep/tree width.
  const alias='\\u'+field.charCodeAt(0).toString(16).padStart(4,'0')+field.slice(1);
  const bad=[
   '{"'+field+'":"first","'+field+'":"second"}',
   '{"'+field+'":"first","'+alias+'":"second"}',
   '{"'+field+'":1e400}',
   '{"'+field+'":"\\ud800"}',
   Buffer.concat([Buffer.from('{"'+field+'":"'),Buffer.from([0xff]),Buffer.from('"}')]),
   '{"'+field+'":'+ '['.repeat(65)+'0'+']'.repeat(65)+'}',
   '{"'+field+'":"ok","ignored":['+'0,'.repeat(262144)+'0]}',
   '{"'+field+'":"ok","ignored":{"x":1,"x":2}}'
  ];
  for(const b of bad){
   clock+=600000;body=route==="github.repository"?(typeof b==="string"?'{"private":false,'+b.slice(1):Buffer.concat([Buffer.from('{"private":false,'),b.subarray(1)])):b;
   const count=calls,r=await call(route,args);assert.equal(r.status,'PROVIDER_FAILED',JSON.stringify({route,b:typeof b==='string'?b.slice(0,90):'invalid-utf8',r}));assert.equal(r.attempted,true);assert.equal(calls,count+1);assert.equal('result' in r,false);passes++;
  }
  clock+=600000;body=JSON.stringify({[field]:value,private:false,description:'valid café 😀',ignored:{nested:[1,2]}});
  const r=await call(route,args);assert.equal(r.status,'EXECUTED',JSON.stringify(r));assert.ok(r.result_sha256);passes++;
 }
 console.log(JSON.stringify({provider_boundary_controls:passes,fetches:calls,fixture_network:false}));
}finally{globalThis.fetch=real;Date.now=now}
