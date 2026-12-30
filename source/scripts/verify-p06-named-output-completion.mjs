import assert from 'node:assert/strict';import worker from '../dist/server/index.js';import {execFileSync} from 'node:child_process';
const proof=JSON.parse(execFileSync('python3',['-c','import json;from test_p06_named_output_completion import STEPS,AVAILABLE,MISSING,PENDING;from pocket_executor import Executor;from workflow import run_workflow;cases=[{"outputs":[AVAILABLE]},{"outputs":[AVAILABLE,MISSING]},{"outputs":[MISSING]},{"outputs":[AVAILABLE,PENDING],"max_new_steps":1},{}];print(json.dumps({"steps":STEPS,"cases":cases,"results":[run_workflow(Executor(),STEPS,"execute",c) for c in cases]}))'],{cwd:new URL('../execution-bridge',import.meta.url),encoding:'utf8'}));
let calls=0,id=0;const old=globalThis.fetch;globalThis.fetch=async()=>{calls++;throw Error('no network')};
try{
 for(let i=0;i<proof.cases.length;i++){
  const b={operation:'workflow_execute',steps:proof.steps,controls:proof.cases[i]};
  const res=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:{'content-type':'application/json','oai-authenticated-user-email':'owner@example.test','oai-authenticated-user-id':'p06-test'},body:JSON.stringify({jsonrpc:'2.0',id:++id,method:'tools/call',params:{name:'pocket_execution',arguments:b}})}),{POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'},{});
  const out=JSON.parse((await res.json()).result.content[0].text),want=proof.results[i];
  for(const field of ['status','output_status','output_summary','outputs'])assert.deepEqual(out[field],want[field],field);
 }
 assert.equal(calls,0);console.log('5 exact Worker/Python ordinary named-output completion cases PASS, no provider calls');
}finally{globalThis.fetch=old}
