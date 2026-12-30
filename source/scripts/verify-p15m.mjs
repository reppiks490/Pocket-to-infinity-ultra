import assert from 'node:assert/strict';import{execFileSync}from'node:child_process';import worker from '../dist/server/index.js';
const env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'};let id=0,calls=0;const old=globalThis.fetch;globalThis.fetch=async()=>{calls++;throw Error('network prohibited')};
async function call(args,auth=true){const q=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:auth?{'content-type':'application/json','oai-authenticated-user-email':'owner@example.test','oai-authenticated-user-id':'p15m-local'}:{'content-type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:++id,method:'tools/call',params:{name:'pocket_execution',arguments:args}})}),env,{});return JSON.parse((await q.json()).result.content[0].text)}
const py=JSON.parse(execFileSync('python3',['-c',`import json;from test_p15m import fixture,project;from pocket_executor import Executor;from workflow import run_workflow;e=Executor();s,o=fixture();r=run_workflow(e,s,'execute',{'outputs':o});p=run_workflow(e,s,'execute',{'max_new_steps':1,'outputs':o});s2,o2=fixture(506);f,_=fixture();f[0]['arguments']['value']={};print(json.dumps({'steps':s,'outputs':o,'run':project(r),'pause':project(p),'bad_steps':s2,'bad_outputs':o2,'partial_steps':f,'partial':project(run_workflow(e,f,'execute',{'outputs':o}))}))`],{cwd:new URL('../execution-bridge',import.meta.url),encoding:'utf8'}));
const project=r=>({status:r.status,outputs:r.outputs??null,steps:(r.steps??[]).map(x=>({id:x.id,status:x.receipt.status})),pending:r.pending??null});
const flow=(steps,controls,mode='execute',auth=true)=>call({operation:'workflow_'+mode,steps,controls},auth);
try{
 const plan=await flow(py.steps,{outputs:py.outputs},'plan');assert.equal(plan.status,'WORKFLOW_PLANNED');assert.equal(plan.attempted,false);
 const r=await flow(py.steps,{outputs:py.outputs});assert.deepEqual(project(r),py.run);
 const p=await flow(py.steps,{max_new_steps:1,outputs:py.outputs});assert.deepEqual(project(p),py.pause);
 const resume=await flow(py.steps,{checkpoint:p.checkpoint,outputs:py.outputs});assert.deepEqual(project(resume),py.run);
 const partial=await flow(py.partial_steps,{outputs:py.outputs});assert.deepEqual(project(partial),py.partial);
 for(const mode of ['plan','execute']){const bad=await flow(py.bad_steps,{outputs:py.bad_outputs},mode);assert.equal(bad.status,'REFUSED');assert.equal(bad.attempted,false)}
 const denied=await flow(py.steps,{outputs:py.outputs},'execute',false);assert.equal(denied.status,'REFUSED');assert.equal(denied.attempted,false);
 for(const n of [255,511,512]){const k='😀'.repeat(n);const r=await call({operation:'execute',route:'data.json_pointer',arguments:{value:{[k]:3},pointer:'/'+k}});assert.equal(r.status,n===512?'REFUSED':'EXECUTED');if(n!==512)assert.deepEqual(r.result,{value:3})}
 assert.equal(calls,0);console.log('11 actual local plan/execute/pause/resume/partial/path/authority checks PASS');
}finally{globalThis.fetch=old}
