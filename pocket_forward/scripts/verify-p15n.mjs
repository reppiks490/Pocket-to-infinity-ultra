import assert from 'node:assert/strict';import{execFileSync}from'node:child_process';import{writeFile}from'node:fs/promises';import worker from '../dist/server/index.js';
const env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'};let id=0,calls=0;const old=globalThis.fetch;globalThis.fetch=async()=>{calls++;throw Error('network prohibited')};
async function call(args,auth=true){const q=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:auth?{'content-type':'application/json','oai-authenticated-user-email':'owner@example.test','oai-authenticated-user-id':'p15n-local'}:{'content-type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:++id,method:'tools/call',params:{name:'pocket_execution',arguments:args}})}),env,{});return JSON.parse((await q.json()).result.content[0].text)}
const py=JSON.parse(execFileSync('python3',['-c',`import json;from test_p15n import fixture,project,SEPARATORS;from pocket_executor import Executor;from workflow import run_workflow;e=Executor();s,o=fixture();r=run_workflow(e,s,'execute',{'outputs':o});p=run_workflow(e,s,'execute',{'max_new_steps':1,'outputs':o});s2,o2=fixture('one\\ufefftwo');cases=[{'text':t,'words':len(t.split())} for sep in SEPARATORS for t in ('a'+sep+'b',sep,sep+'a'+sep)];print(json.dumps({'steps':s,'outputs':o,'run':project(r),'pause':project(p),'skip_steps':s2,'skip_outputs':o2,'skip':project(run_workflow(e,s2,'execute',{'outputs':o2})),'cases':cases}))`],{cwd:new URL('../execution-bridge',import.meta.url),encoding:'utf8'}));
const project=r=>({status:r.status,outputs:r.outputs??null,steps:(r.steps??[]).map(x=>({id:x.id,status:x.receipt.status})),pending:r.pending??null});
const flow=(steps,controls,mode='execute',auth=true)=>call({operation:'workflow_'+mode,steps,controls},auth);
const failures=[];let checked=0;
const check=(label,fn)=>{checked++;try{fn()}catch(e){failures.push({label,error:String(e)})}};
try{
 for(const c of py.cases){const r=await call({operation:'execute',route:'text.metrics',arguments:{text:c.text}});check('unicode words '+JSON.stringify(c.text),()=>assert.equal(r.result.words,c.words))}
 const r=await flow(py.steps,{outputs:py.outputs});check('run',()=>assert.deepEqual(project(r),py.run));
 const p=await flow(py.steps,{max_new_steps:1,outputs:py.outputs});check('pause',()=>assert.deepEqual(project(p),py.pause));
 const resume=await flow(py.steps,{checkpoint:p.checkpoint,outputs:py.outputs});check('resume',()=>assert.deepEqual(project(resume),py.run));
 const skip=await flow(py.skip_steps,{outputs:py.skip_outputs});check('skip',()=>assert.deepEqual(project(skip),py.skip));
 const denied=await flow(py.steps,{outputs:py.outputs},'execute',false);check('owner denial',()=>{assert.equal(denied.status,'REFUSED');assert.equal(denied.attempted,false)});
 assert.equal(calls,0);await writeFile(process.argv.includes('--baseline')?'p15n-red.json':'p15n-proof.json',JSON.stringify({checked,failures,network_calls:calls,run:project(r),skip:project(skip)},null,2));
 console.log(JSON.stringify({checked,failed:failures.length}));assert.equal(failures.length,0)
}finally{globalThis.fetch=old}
