import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import worker from './dist/server/index.js';
const specs=JSON.parse(await readFile('p02w9-candidates.json'));
const env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'};
let sequence=0,calls=0,clock=Date.now(),passes=0,active=null,mode='valid';
const real=globalThis.fetch,now=Date.now;
Date.now=()=>clock;
globalThis.fetch=async(url,opts)=>{
 calls++;const p=specs[active],u=new URL(url);
 assert.equal(u.origin,p.origin);assert.equal(opts.method,'GET');assert.equal(opts.redirect,'error');assert.equal(opts.headers.Authorization,undefined);
 if(mode==='malformed')return new Response(JSON.stringify({wrong:true}),{headers:{'content-type':'application/json'}});
 let obj={};
 for(const field of p.pick){let v=obj,parts=field.split('.');for(const k of parts.slice(0,-1))v=v[k]??={};v[parts.at(-1)]='fixture';}
 if(active==='govuk.content_metadata')obj.base_path='/'+p.sample.slug;
 if(active==='nws.zone_metadata')Object.assign(obj,{id:p.sample.zone,name:'Fixture zone',type:'forecast'});
 if(active==='nws.zone_forecast')Object.assign(obj,{number:1,name:'Today',detailedForecast:'Fixture forecast'});
 obj.unselected='must not leak';
 let leaf=p.kind==='list'?[obj]:obj;
 for(const part of p.pointer.split('/').slice(1).reverse())leaf=part==="0"?[leaf]:{[part]:leaf};
 return new Response(JSON.stringify(leaf),{headers:{'content-type':'application/json'}});
};
async function call(operation,route,input,auth=true){
 const req=new Request('https://pocket.test/mcp',{method:'POST',headers:{'content-type':'application/json',...(auth?{'oai-authenticated-user-id':'local-check','oai-authenticated-user-email':'owner@example.test'}:{})},body:JSON.stringify({id:++sequence,jsonrpc:'2.0',method:'tools/call',params:{name:'pocket_execution',arguments:{operation,route,arguments:input}}})});
 return JSON.parse((await (await worker.fetch(req,env,{})).json()).result.content[0].text);
}
try{
 for(const [route,p] of Object.entries(specs)){
  active=route;const before=calls;clock+=6000;
  assert.equal((await call('plan',route,p.sample)).status,'READY_TO_TEST');passes++;
  assert.equal((await call('execute',route,{...p.sample,evil_url:'https://evil.example'})).status,'REFUSED');passes++;
  assert.equal((await call('execute',route,p.sample,false)).status,'REFUSED');passes++;
  assert.equal(calls,before);
  mode='valid';let r=await call('execute',route,p.sample);assert.equal(r.status,'EXECUTED');assert.equal(r.result.returned_count,1);assert.equal(calls,before+1);assert.ok(!JSON.stringify(r.result.records).includes('must not leak'));passes++;
  r=await call('execute',route,p.sample);assert.equal(r.status,'PROVIDER_FAILED');assert.equal(calls,before+1);passes++;
  clock+=6000;mode='malformed';r=await call('execute',route,p.sample);assert.equal(r.status,'PROVIDER_FAILED');assert.equal(calls,before+2);passes++;
 }
 console.log(JSON.stringify({passes,fixtureOnly:true,routes:Object.keys(specs).length,physicalNetworkCalls:0}));
}finally{globalThis.fetch=real;Date.now=now;}
