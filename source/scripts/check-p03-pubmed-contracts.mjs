import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import worker from '../dist/server/index.js';
const cases=JSON.parse(execFileSync('python',['-B','-c',"import json,runpy;t=runpy.run_path('scripts/check-p03-pubmed-contracts.py');print(json.dumps({'pos':t['POS'],'bad':t['BAD']}))"],{encoding:'utf8'}));
const pins=JSON.parse(readFileSync('worker/upstream-pins.json'));
const env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'};
let calls=0,id=0;globalThis.fetch=()=>{calls++;throw Error('network forbidden')};
async function call(args){
 const response=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:{'content-type':'application/json','oai-authenticated-user-id':'fixture','oai-authenticated-user-email':'owner@example.test'},body:JSON.stringify({jsonrpc:'2.0',id:++id,method:'tools/call',params:{name:'pocket_execution',arguments:args}})}),env);
 return JSON.parse((await response.json()).result.content[0].text);
}
for(const [r,a] of cases.pos){
 const plan=await call({operation:'plan',route:r,arguments:a});assert.equal(plan.status,'READY_TO_TEST',r);assert.equal(plan.attempted,false);
 const recommendation=await call({operation:'recommend',query:r,arguments:{allow_public:true,route_arguments:a}});
 assert.equal(recommendation.status,'MATCH_READY',r);assert.equal(recommendation.selected,r);assert.equal(recommendation.attempted,false);
 const c=recommendation.candidates.find(x=>x.route===r);assert.deepEqual(c.argument_hints.required_fields.slice().sort(),pins[r].publicInputSchema.required.slice().sort());
 assert.deepEqual(c.argument_hints.fields.map(f=>f.name).sort(),Object.keys(pins[r].publicInputSchema.properties).sort());
}
for(const [r,a] of cases.bad){const plan=await call({operation:'plan',route:r,arguments:a});assert.equal(plan.status,'REFUSED',r+':'+JSON.stringify(a));assert.equal(plan.attempted,false);}
assert.equal(calls,0);console.log(JSON.stringify({positive_plans:cases.pos.length,positive_hints:cases.pos.length,negative_plans:cases.bad.length,external_calls:calls}));
