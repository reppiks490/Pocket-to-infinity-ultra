import assert from 'node:assert/strict';import{readFileSync}from'node:fs';import worker from '../dist/server/index.js';
const ref=JSON.parse(readFileSync('p05w11-python.json','utf8')),env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'p05@example.test'};let calls=0,id=0;
const native=globalThis.fetch;globalThis.fetch=async()=>{calls++;throw Error('network forbidden')};
async function call(a,auth=true){const r=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:auth?{'oai-authenticated-user-email':'p05@example.test','oai-authenticated-user-id':'p05'}:{},body:JSON.stringify({jsonrpc:'2.0',id:++id,method:'tools/call',params:{name:'pocket_execution',arguments:a}})}),env,{});return JSON.parse((await r.json()).result.content[0].text)}
function cmp(w,p){assert.equal(w.status,p.status);assert.equal(w.selected??null,p.selected??null);assert.equal(w.attempted,false);assert.deepEqual(w.schema_discovery,p.schema_discovery);if(w.schema_discovery)assert.deepEqual(w.candidates.map(x=>x.route).sort(),p.candidates.map(x=>x.route).sort())}
function checks(v,w){if(Array.isArray(w)){assert.equal(v.length,w.length);w.forEach((x,i)=>checks(v[i],x))}else if(w!==null&&typeof w==='object'){for(const[k,x]of Object.entries(w))checks(v[k],x)}else if(typeof w==='number')assert.ok(Math.abs(v-w)<=1e-9*Math.max(1,Math.abs(w)));else assert.equal(v,w)}
try{
 const evidence=[];
 for(const x of ref.rows){
  const c=x.case,args={route_arguments:c.arguments,discover_by_schema:true,limit:8},w=await call({operation:'recommend',query:c.prompt,arguments:args});
  cmp(w,x.fallback);const u=await call({operation:'recommend',query:c.prompt,arguments:args},false);cmp(u,x.fallback);
  const selected=await call({operation:'recommend',query:'route:'+c.route,arguments:{route_arguments:c.arguments}});assert.equal(selected.selected,c.route);
  const r=await call({operation:'execute',route:c.route,arguments:c.arguments});assert.equal(r.status,'EXECUTED');checks(r.result,c.expect);assert.equal((await call({operation:'execute',route:c.route,arguments:c.arguments},false)).status,'REFUSED');evidence.push({id:c.id,fallback:w,result:r});
 }
 for(const[q,o,want,p]of ref.controls){const w=await call({operation:'recommend',query:q,arguments:o});assert.equal(w.status,want,q);cmp(w,p)}
 const workflows=[];for(const x of ref.workflows){const r=await call({operation:'workflow_execute',steps:x.steps});assert.equal(r.status,'WORKFLOW_EXECUTED');checks(r.steps.at(-1).receipt.result,x.expected);assert.equal((await call({operation:'workflow_execute',steps:x.steps},false)).status,'REFUSED');workflows.push(r)}
 assert.equal(calls,0);console.log(JSON.stringify({summary:{...ref.summary,owner_refusals:ref.rows.length+ref.workflows.length,network_dispatch:calls},evidence,workflows},null,2));
}finally{globalThis.fetch=native}
