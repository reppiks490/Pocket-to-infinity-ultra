import assert from 'node:assert/strict';import{readFileSync}from'node:fs';import{execFileSync}from'node:child_process';import worker from '../dist/server/index.js';
const pins=JSON.parse(readFileSync('worker/upstream-pins.json')),examples=JSON.parse(readFileSync('galaxy/examples.json')),routes=Object.keys(pins).filter(r=>pins[r].publicInputSchema),bad=JSON.parse(execFileSync('python3',['-B','-c','import json;from test_p03n import BAD;print(json.dumps(BAD))'],{cwd:'execution-bridge',encoding:'utf8'}));
const env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'};let calls=0;
const original=globalThis.fetch;globalThis.fetch=async()=>{calls++;throw Error('No provider calls')};let seq=0;
async function call(args,auth=true){const req=new Request('https://pocket.test/mcp',{method:'POST',headers:auth?{'oai-authenticated-user-id':'fixture','oai-authenticated-user-email':'owner@example.test'}:{},body:JSON.stringify({jsonrpc:'2.0',id:++seq,method:'tools/call',params:{name:'pocket_execution',arguments:args}})});return JSON.parse((await(await worker.fetch(req,env,{})).json()).result.content[0].text)}
try{
 for(const route of routes){
  const expected=pins[route].publicInputSchema;
  const r=await call({operation:'recommend',query:route,arguments:{allow_public:true,route_arguments:examples[route]}});
  assert.equal(r.status,'MATCH_READY',JSON.stringify(r));const c=r.candidates[0];assert.equal(c.route,route);assert.equal(c.arguments_state,'VALIDATED');assert.deepEqual(c.required_fields,[...expected.required].sort());assert.deepEqual(c.argument_hints.fields.map(x=>x.name).sort(),Object.keys(expected.properties).sort());assert.equal(c.argument_hints.schema_review.issues.length,0);assert.equal(r.attempted,false);
  const reject=await call({operation:'plan',route,arguments:bad[route]});assert.equal(reject.status,'REFUSED');assert.equal(reject.attempted,false);
  const x=await call({operation:'recommend',query:route,arguments:{allow_public:true,route_arguments:{...examples[route],context:'not allowed'}}});assert.equal(x.status,'NEEDS_INPUT');assert.ok(x.candidates[0].argument_hints.schema_review.issues.some(z=>z.path==='/context'&&z.rule==='additionalProperties'));
 }
 assert.equal(calls,0);
}finally{globalThis.fetch=original}
console.log(JSON.stringify({narrowed_contracts:routes.length,actual_worker_recommendations:routes.length,normal_invalid_plans:routes.length,extra_field_diagnostics:routes.length,network_calls:calls}));
