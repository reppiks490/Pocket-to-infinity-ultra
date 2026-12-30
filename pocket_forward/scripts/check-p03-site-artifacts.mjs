import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import worker from '../dist/server/index.js';
const fixtures=JSON.parse(execFileSync('python',['-B','-c',"import runpy,json;t=runpy.run_path('scripts/check-p03-site-artifacts.py');e=t['Executor']();print(json.dumps({'pos':[[r,a,e.run(r,a,'execute')['result']] for r,a in t['POS']],'bad':t['BAD']}))"],{encoding:'utf8'}));
let calls=0,id=0;globalThis.fetch=()=>{calls++;throw Error('network forbidden')};const env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'};
async function call(operation,route,args){const response=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:{'content-type':'application/json','oai-authenticated-user-id':'fixture','oai-authenticated-user-email':'owner@example.test'},body:JSON.stringify({jsonrpc:'2.0',id:++id,method:'tools/call',params:{name:'pocket_execution',arguments:{operation,route,arguments:args}}})}),env);return JSON.parse((await response.json()).result.content[0].text)}
for(const [r,a,expected] of fixtures.pos){assert.equal((await call('plan',r,a)).status,'READY_TO_TEST');const v=await call('execute',r,a);assert.equal(v.status,'EXECUTED',r);assert.deepEqual(v.result,expected,r);}
for(const [r,a] of fixtures.bad)assert.equal((await call('execute',r,a)).status,'REFUSED',r);
assert.equal(calls,0);console.log(JSON.stringify({exact_artifact_parity:fixtures.pos.length,negative_refusals:fixtures.bad.length,external_calls:calls}));
