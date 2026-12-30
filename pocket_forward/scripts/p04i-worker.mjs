import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import worker from '../dist/server/index.js';
const cases=JSON.parse(readFileSync('p04i-references.json','utf8'));
const email='owner@example.test',env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:email}, headers={'oai-authenticated-user-id':'local-check','oai-authenticated-user-email':email};
async function go(route,input,operation='execute',auth=true){
 const body=JSON.stringify({id:1,jsonrpc:'2.0',method:'tools/call',params:{name:'pocket_execution',arguments:{operation,route,arguments:input}}});
 const r=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',body,headers:auth?headers:{}}),env,{});
 return JSON.parse((await r.json()).result.content[0].text)
}
function match(a,b){
 if(typeof b==='number')assert.ok(Number.isFinite(a)&&Math.abs(a-b)<=Math.max(1e-10,1e-8*Math.abs(b)),a+' != '+b);
 else if(b&&typeof b==='object'){assert.deepEqual(Object.keys(a).sort(),Object.keys(b).sort());for(const k of Object.keys(b))match(a[k],b[k])}
 else assert.equal(a,b);
}
let start=performance.now();
for(const x of cases.valid){let r=await go(x.route,x.args);assert.equal(r.status,'EXECUTED',JSON.stringify(r));match(r.result,x.expected);match(r.result,x.python_result)}
for(const x of cases.invalid){assert.equal((await go(x.route,x.args)).status,'REFUSED');assert.equal((await go(x.route,x.args,'plan')).status,'REFUSED')}
let denied=await go(cases.valid[0].route,cases.valid[0].args,'execute',false);assert.equal(denied.status,'REFUSED')
console.log('Hosted Worker MCP:',cases.valid.length,'independent/parity positives;',cases.invalid.length*2+1,'negative and owner gate checks; elapsed ms',Math.round(performance.now()-start),'PASS')
const workflows=JSON.parse(readFileSync('p04i-workflows.json','utf8'));
async function workflow(steps,operation='workflow_execute'){
 const body=JSON.stringify({id:2,jsonrpc:'2.0',method:'tools/call',params:{name:'pocket_execution',arguments:{operation,steps}}});
 return JSON.parse((await(await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',body,headers}),env,{})).json()).result.content[0].text)
}
for(const group of ['signal','heat']){
 const p=await workflow(workflows[group],'workflow_plan');assert.equal(p.status,'WORKFLOW_PLANNED');assert.equal(p.attempted,false);
 const r=await workflow(workflows[group]);assert.equal(r.status,'WORKFLOW_EXECUTED',JSON.stringify(r));match(r.steps.at(-1).receipt.result,workflows[group+'_expected']);
 if(group==='signal'){const result=r.steps.find(x=>x.id==='response').receipt.result;match(result,workflows.filter_response);assert.ok(result.magnitude[0]>.95&&result.magnitude[1]<.01)}
}
console.log('Actual Worker 4-step anti-alias telemetry and 2-step thermal profile summary chains; measured 4Hz gain >.95, 28Hz gain <.01 PASS');
