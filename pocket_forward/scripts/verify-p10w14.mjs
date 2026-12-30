import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import worker from '../dist/server/index.js';
const C=JSON.parse(await readFile('execution-bridge/p10w14-cases.json','utf8'));
const env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'};
let id=0,nums={positive:0,negative:0,owner:0};
const original=globalThis.fetch;globalThis.fetch=()=>{throw Error('Unexpected network request')};
async function call(operation,route,input,owner=true){
 const req=new Request('https://pocket.test/mcp',{method:'POST',headers:{'content-type':'application/json',...(owner?{'oai-authenticated-user-id':'test-owner','oai-authenticated-user-email':'owner@example.test'}:{})},body:JSON.stringify({id:++id,jsonrpc:'2.0',method:'tools/call',params:{name:'pocket_execution',arguments:{operation,route,arguments:input}}})});
 return JSON.parse((await(await worker.fetch(req,env,{})).json()).result.content[0].text);
}
try{
 for(const c of C.positive){const r=await call('execute',c.route,c.args);assert.equal(r.status,'EXECUTED',JSON.stringify({route:c.route,status:r.status,detail:r.detail}));assert.deepEqual(r.result,c.expected,c.route);nums.positive++}
 for(const c of C.negative){const r=await call('execute',c.route,c.args);assert.equal(r.status,'REFUSED',JSON.stringify({route:c.route,status:r.status,detail:r.detail}));assert.equal(r.attempted,false);nums.negative++}
 for(const c of new Map(C.positive.map(c=>[c.route,c])).values()){const r=await call('execute',c.route,c.args,false);assert.equal(r.status,'REFUSED');nums.owner++}
 const body=JSON.stringify({jsonrpc:'2.0',id:++id,method:'tools/call',params:{name:'pocket_execution',arguments:{operation:'workflow_execute',steps:C.workflow.steps}}});
 const req=new Request('https://pocket.test/mcp',{method:'POST',headers:{'content-type':'application/json','oai-authenticated-user-id':'test-owner','oai-authenticated-user-email':'owner@example.test'},body});
 const w=JSON.parse((await(await worker.fetch(req,env,{})).json()).result.content[0].text);
 assert.equal(w.status,'WORKFLOW_EXECUTED',JSON.stringify(w));const by=Object.fromEntries(w.steps.map(s=>[s.id,s.receipt.result]));assert.deepEqual(by.resolve.superseded_indices,[0]);assert.deepEqual(by.counts.groups,[{value:'closed',count:1},{value:'new',count:1}]);assert.equal(by.rejects.text,C.workflow.expected_rejects);
 assert.equal(by.csv.text,C.workflow.expected_csv);nums.workflow=5;
 console.log(JSON.stringify(nums));
}finally{globalThis.fetch=original}
