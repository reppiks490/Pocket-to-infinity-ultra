import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import worker from '../dist/server/index.js';
const cases=JSON.parse(readFileSync('p12o-references.json','utf8'));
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
for(const x of cases.valid){let r=await go(x.route,x.args);assert.equal(r.status,'EXECUTED',JSON.stringify(r));match(r.result,x.expected);match(r.result,x.python_result);if(x.route==="stats.fisher_combined_p")assert.ok(r.result.combined_p>0&&Math.abs(r.result.combined_p/x.expected.combined_p-1)<2e-9)}
for(const x of cases.invalid){assert.equal((await go(x.route,x.args)).status,'REFUSED');assert.equal((await go(x.route,x.args,'plan')).status,'REFUSED')}
let denied=await go(cases.valid[0].route,cases.valid[0].args,'execute',false);assert.equal(denied.status,'REFUSED')
console.log('Hosted Worker MCP:',cases.valid.length,'independent/parity positives;',cases.invalid.length*2+1,'negative and owner gate checks; elapsed ms',Math.round(performance.now()-start),'PASS')
const wf=cases.workflow;const body=JSON.stringify({id:99,jsonrpc:'2.0',method:'tools/call',params:{name:'pocket_execution',arguments:{operation:'workflow_execute',steps:wf.steps}}});const response=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',body,headers}),env,{});const chain=JSON.parse((await response.json()).result.content[0].text);assert.equal(chain.status,'WORKFLOW_EXECUTED');assert.equal(chain.steps.length,4);for(let i=0;i<4;i++){assert.equal(chain.steps[i].id,wf.python_result.steps[i].id);assert.equal(chain.steps[i].receipt.status,'EXECUTED');match(chain.steps[i].receipt.result,wf.python_result.steps[i].receipt.result)}console.log('Actual four-step Worker independent-study synthesis PASS');
