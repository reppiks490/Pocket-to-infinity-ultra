import assert from 'node:assert/strict';import{execFileSync}from'node:child_process';import worker from '../dist/server/index.js';
const env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'};let id=0,dispatch=0;
async function call(a,auth=true){const x=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:auth?{'oai-authenticated-user-email':'owner@example.test','oai-authenticated-user-id':'p05','Content-Type':'application/json'}:{'Content-Type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:++id,method:'tools/call',params:{name:'pocket_execution',arguments:a}})}),env,{});return JSON.parse((await x.json()).result.content[0].text)}
const py=JSON.parse(execFileSync('python3',['-c',`import json;from pocket_executor import Executor;from routing import recommendation;from workflow import run_workflow;from test_routing_v7 import MATRIX,WORKFLOW;e=Executor();p=recommendation(e,'Local workflow',WORKFLOW);print(json.dumps({'rows':[[q,o,s,r,recommendation(e,q,o)] for q,o,s,r in MATRIX],'plan':p,'workflow':WORKFLOW,'executed':run_workflow(e,p['steps'],'execute')}))`],{cwd:new URL('../execution-bridge',import.meta.url),encoding:'utf8'}));
const net=globalThis.fetch;globalThis.fetch=async()=>{dispatch++;throw Error('network forbidden')};let plans=0;
try{
 for(const[q,o,s,selected,p] of py.rows){
  const w=await call({operation:'recommend',query:q,arguments:o});assert.equal(w.status,s,q);assert.equal(w.selected??null,selected,q);assert.equal(w.attempted,false);
  assert.deepEqual(w.candidates||[],p.candidates||[],q);assert.deepEqual(w.reference_lookup,p.reference_lookup,q);
  const u=await call({operation:'recommend',query:q,arguments:o},false);assert.equal(u.status,s);assert.deepEqual(u.reference_lookup,w.reference_lookup);
  if(selected){const denied=await call({operation:'execute',route:selected,arguments:o.route_arguments},false);assert.equal(denied.status,'REFUSED')}
  if(w.reference_lookup){const p=w.reference_lookup;assert.equal(p.existence_verified,false);assert.equal(p.execution_binding_verified,false);assert.equal(p.host_arguments.operation,'search');assert.equal('operation'in p.portable_arguments,false);plans++}
 }
 const p=await call({operation:'recommend',query:'Local workflow',arguments:py.workflow});assert.equal(p.status,'INTENT_WORKFLOW_PLANNED');assert.deepEqual(p.steps,py.plan.steps);const x=await call({operation:'workflow_execute',steps:p.steps});assert.equal(x.status,'WORKFLOW_EXECUTED');assert.deepEqual(x.steps.map(s=>s.receipt.result),py.executed.steps.map(s=>s.receipt.result));
 const nope=await call({operation:'recommend',query:'Local workflow',arguments:{workflow_intents:[{id:'a',intent:'catalog:skill:Serena',arguments:{}}]}});assert.equal(nope.status,'INTENT_WORKFLOW_NEEDS_INPUT');assert.deepEqual(nope.steps,[]);
 assert.equal(dispatch,0);
}finally{globalThis.fetch=net}
console.log(JSON.stringify({cases:py.rows.length,reference_plans:plans,local_workflow:'PASS',reference_workflow_refused:true,network_dispatch:dispatch}));
