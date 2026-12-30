import assert from'node:assert/strict';import{execFileSync}from'node:child_process';import{writeFile}from'node:fs/promises';import{createHash}from'node:crypto';import worker from '../dist/server/index.js';
const env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'};let id=0,network=0;const old=globalThis.fetch;globalThis.fetch=async()=>{network++;throw Error('network prohibited')};
async function call(args,auth=true){const q=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:auth?{'content-type':'application/json','oai-authenticated-user-email':'owner@example.test','oai-authenticated-user-id':'external-doc-local'}:{'content-type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:++id,method:'tools/call',params:{name:'pocket_execution',arguments:args}})}),env,{});return JSON.parse((await q.json()).result.content[0].text)}
const py=JSON.parse(execFileSync('python3',['-c',`import json;from test_external_doc_csv import PARSES,MATRICES,BAD_PARSE,BAD_WRITE,view,workflow_fixture,workflow_view;from pocket_executor import Executor;from workflow import run_workflow;e=Executor();s,o=workflow_fixture();cases=[{'route':'doc.csv_parse','arguments':{'csv':p}} for p,_ in PARSES]+[{'route':'doc.csv_write','arguments':{'rows':m}} for m in MATRICES]+[{'route':'doc.csv_parse','arguments':a} for a in BAD_PARSE]+[{'route':'doc.csv_write','arguments':a} for a in BAD_WRITE];print(json.dumps({'cases':[dict(x,expected=view(e.run(x['route'],x['arguments'],'execute'))) for x in cases],'steps':s,'outputs':o,'workflow':workflow_view(run_workflow(e,s,'execute',{'outputs':o}))}))`],{cwd:new URL('../execution-bridge',import.meta.url),encoding:'utf8'}));
const receipts=[];
try{
 for(const c of py.cases){const r=await call({operation:'execute',route:c.route,arguments:c.arguments});assert.deepEqual({status:r.status,result:r.result??null},c.expected);const e={route:c.route,status:r.status,result_sha256:r.result_sha256??null};if(r.result?.file){const bytes=Buffer.from(r.result.file.base64,'base64');e.artifact_sha256=createHash('sha256').update(bytes).digest('hex');e.artifact_bytes=bytes.length}receipts.push(e)}
 for(const route of ['doc.csv_parse','doc.csv_write']){
  const args=py.cases.find(c=>c.route===route).arguments;
  const r=await call({operation:'plan',route,arguments:args});assert.equal(r.status,'READY_TO_TEST');assert.equal(r.attempted,false);
  const d=await call({operation:'execute',route,arguments:args},false);assert.equal(d.status,'REFUSED');assert.equal(d.attempted,false)
 }
 const p=await call({operation:'workflow_plan',steps:py.steps,controls:{outputs:py.outputs}});assert.equal(p.status,'WORKFLOW_PLANNED');assert.equal(p.attempted,false);
 const r=await call({operation:'workflow_execute',steps:py.steps,controls:{outputs:py.outputs}});
 assert.deepEqual({status:r.status,outputs:r.outputs,states:r.steps.map(s=>[s.id,s.receipt.status])},py.workflow);
 assert.equal(network,0);await writeFile('external-doc-csv-proof.json',JSON.stringify({receipts,workflow:py.workflow,network_calls:network,plan_and_authority_controls:5},null,2));console.log({parity_cases:receipts.length,local_workflow:'PASS',network_calls:network})
}finally{globalThis.fetch=old}
