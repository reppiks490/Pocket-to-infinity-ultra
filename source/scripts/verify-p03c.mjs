import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import worker from '../dist/server/index.js';
const read=f=>JSON.parse(readFileSync(f,'utf8')),cases=read('p03c-cases.json'),pins=read('worker/upstream-pins.json'),provider="https://mcp.siemens.com/mcp";
const env={POCKET_EXECUTION_ENABLED:"true",POCKET_EXECUTION_OWNER_EMAIL:"owner@example.test"};let i=0;
async function call(route,a,auth=true,operation='execute'){
 const body=JSON.stringify({id:++i,jsonrpc:'2.0',method:'tools/call',params:{name:'pocket_execution',arguments:{operation,route,arguments:a}}});
 const r=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:auth?{'oai-authenticated-user-id':'local','oai-authenticated-user-email':'owner@example.test'}:{},body}),env,{});
 return JSON.parse((await r.json()).result.content[0].text);
}
const live=globalThis.fetch;let kind='ok',dispatch=0,active='';
globalThis.fetch=async (url,opt)=>{
 assert.equal(url,provider);assert.equal(opt.redirect,'error');assert.equal(opt.headers.Authorization,undefined);
 const m=JSON.parse(opt.body);
 if(m.method==='notifications/initialized')return new Response(null,{status:202});
 const p=pins[active];let result;
 if(m.method==='initialize')result={protocolVersion:'2025-11-25',capabilities:{tools:{}}};
 else if(m.method==='tools/list')result={tools:[{name:p.name,inputSchema:p.schema,outputSchema:kind==='drift'?{}:p.outputSchema,annotations:{readOnlyHint:kind!=='write'}}]};
 else if(m.method==='tools/call'){dispatch++;result=read('p03c-evidence/'+p.name+'-probe.json');if(kind==='invalid'){const x=result.structuredContent;if(active.endsWith('geocode'))x.lat=91;else if(active.endsWith('places'))x.results[0].lng=true;else x.duration_min=-1}}
 return new Response(JSON.stringify({jsonrpc:"2.0",id:m.id,result}),{headers:{'content-type':'application/json'}});
};
for(const [route,args] of Object.entries(cases)){
 active=route;
 assert.equal((await call(route,args,false)).status,'REFUSED');
 assert.equal((await call(route,args,true,'plan')).status,'READY_TO_TEST');
 for(const k of ['ok','drift','write','invalid']){
  kind=k;const before=dispatch,r=await call(route,args);assert.equal(r.status,k==='ok'?'EXECUTED':'PROVIDER_FAILED',JSON.stringify(r));assert.equal(dispatch-before,['ok','invalid'].includes(k)?1:0);
  if(k==='ok'){const v=JSON.parse(r.result.content[0].text);assert.ok(!('embed_url'in v));if(v.results)assert.ok(!('address'in v.results[0]));if(route.endsWith('geocode'))assert.deepEqual(v,read('p03c-evidence/'+pins[route].name+'-probe.json').structuredContent);if(route.endsWith('route_estimate'))assert.equal(v.distance_km,80.3)}
 }
}
for(const [route,a] of [['siemens.public_geocode',{address:"123 Private Address",region:"DE"}],['siemens.public_places',{query:"Munich\n",region:"DE"}],['siemens.public_route_estimate',{origin:"Munich",destination:"Augsburg",mode:"flying"}],['siemens.public_geocode',{address:"Munich",region:"DE",password:"x"}],['siemens.public_route_estimate',{origin:"Munich",destination:"Augsburg",mode:"walking",waypoints:[]}]]){const before=dispatch;assert.equal((await call(route,a)).status,'REFUSED');assert.equal(dispatch,before)}
globalThis.fetch=live;
console.log('23 actual-schema fixture controls including invalid coordinates, owner refusal, drift/write hint, malicious arguments PASS');
if(process.argv.includes('--live')){
 const rows=[];for(const [route,args] of Object.entries(cases)){
  const result=await call(route,args);rows.push(result);console.log(route,result.status,result.detail??'');writeFileSync('p03c-evidence/worker-live.json',JSON.stringify(rows,null,2)+'\n');
  if(result.status!=='EXECUTED'){process.exitCode=1;break}
 }
}
