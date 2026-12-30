import assert from 'node:assert/strict';import worker from '../dist/server/index.js';
const env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'test@example.test'};
const steps=[{id:'a',route:'math.summary',arguments:{values:[2,4,6]}},{id:'b',route:'math.summary',arguments:{values:[10,20]},when:{$ref:'a',path:'/mean',equals:999}}];
const A={name:'mean',step:'a',path:'/mean'},B={name:'skipped',step:'b',path:'/mean'};
const cases=[[[B],'workflow_execute',{},true,'WORKFLOW_EXECUTED','OUTPUTS_UNAVAILABLE'],[[A,B],'workflow_execute',{},false,'WORKFLOW_EXECUTED','OUTPUTS_PARTIAL'],[[A],'workflow_execute',{},false,'WORKFLOW_EXECUTED','OUTPUTS_COMPLETE'],[[B],'workflow_plan',{},false,'WORKFLOW_PLANNED',undefined],[[B],'workflow_execute',{max_new_steps:1},false,'WORKFLOW_PAUSED','OUTPUTS_PENDING']];
let failed=0;
for(const [outputs,operation,extra,flag,status,out] of cases){
 const req=new Request('https://pocket.test/mcp',{method:'POST',headers:{'oai-authenticated-user-email':'test@example.test','oai-authenticated-user-id':'test'},body:JSON.stringify({jsonrpc:'2.0',id:1,method:'tools/call',params:{name:'pocket_execution',arguments:{operation,steps,controls:{outputs,...extra}}}})});
 const r=(await (await worker.fetch(req,env,{})).json()).result,v=JSON.parse(r.content[0].text);
 assert.equal(v.status,status);assert.equal(v.output_status,out);assert.equal(v.production_write_authorized,false);assert.equal(v.paid_call_authorized,false);
 if(r.isError!==flag){console.error(status,out,'expected isError',flag,'observed',r.isError);failed++}
}
assert.equal(failed,0);console.log('5 actual Worker MCP envelopes PASS');
