import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {mkdirSync,readFileSync,writeFileSync} from 'node:fs';
import worker from '../dist/server/index.js';

const cases=JSON.parse(readFileSync('execution-bridge/galaxy-cases.json','utf8'));
const args=JSON.parse(readFileSync('galaxy/examples.json','utf8'));
const BASELINE_ARCHIVE_SHA256='10c5495176b283df0315601e4d0dd10d20eaf055b2d300cfee09ca330ef25a13';
const sha256=value=>createHash('sha256').update(value).digest('hex');
const email='owner@example.test',env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:email};

async function call(operation,route,input,auth=true){
 const body=JSON.stringify({id:1,jsonrpc:'2.0',method:'tools/call',params:{name:'pocket_execution',arguments:{operation,route,arguments:input}}});
 const req=new Request('https://pocket.test/mcp',{method:'POST',headers:auth?{'oai-authenticated-user-id':'local-check','oai-authenticated-user-email':email}:{},body});
 const r=await worker.fetch(req,env,{});return JSON.parse((await r.json()).result.content[0].text);
}
function match(actual,want,route){
 if(typeof want==='number')assert.ok(Number.isFinite(actual)&&Math.abs(actual-want)<1e-8*Math.max(1,Math.abs(want)),route+' '+actual+' vs '+want);
 else if(want&&typeof want==='object'){assert.deepEqual(Object.keys(actual).sort(),Object.keys(want).sort(),route);for(let k in want)match(actual[k],want[k],route);}
 else assert.equal(actual,want,route);
}

const list=await call('list');assert.equal(list.routes.length,720);
const local=list.routes.filter(x=>x.execution_binding==='bundled_or_local');assert.equal(local.length,484);
const publicRoutes=list.routes.filter(x=>x.execution_binding!=='bundled_or_local');assert.equal(publicRoutes.length,236);
const plans=new Map(),receipts=[],bad=[];
for(const r of list.routes){
 const check=await call('plan',r.id,args[r.id]);
 assert.equal(check.attempted,false,r.id+' plan dispatched');
 plans.set(r.id,check);
 if(check.status!=='READY_TO_TEST')bad.push([r.id,check.detail]);
}
if(bad.length){console.error(bad);process.exitCode=1;}

for(const r of publicRoutes){
 const planned=plans.get(r.id);
 assert.equal(planned.status,'READY_TO_TEST',r.id+' public plan');
 assert.equal(planned.attempted,false,r.id+' public plan dispatched');
 receipts.push({
  route:r.id,kind:'public_read',
  plan:{status:planned.status,attempted:false,input_sha256:sha256(JSON.stringify(args[r.id]))},
  execution:{status:'NOT_DISPATCHED',attempted:false}
 });
}

let localExecuted=0,fixtureMatches=0,malformedRefused=0,unauthorizedRefused=0;
for(const r of local){
 const result=await call('execute',r.id,args[r.id]);
 assert.equal(result.status,'EXECUTED',r.id+' '+result.detail);
 assert.equal(result.attempted,true,r.id+' execution not marked attempted');
 assert.match(result.result_sha256,/^[0-9a-f]{64}$/,r.id+' result digest');
 const receipt={
  route:r.id,kind:'local_compute',
  plan:{status:plans.get(r.id).status,attempted:false,input_sha256:sha256(JSON.stringify(args[r.id]))},
  execution:{status:result.status,attempted:true,result_sha256:result.result_sha256}
 };
 localExecuted++;
 const sample=cases.find(s=>s.route===r.id);
 if(sample){
  match(result.result,sample.expected,r.id);fixtureMatches++;
  const malformed=await call('execute',r.id,sample.invalid);
  assert.equal(malformed.status,'REFUSED',r.id+' malformed input');
  assert.equal(malformed.attempted,false,r.id+' malformed input dispatched');
  receipt.malformed_input={status:malformed.status,attempted:false};malformedRefused++;
  const unauthorized=await call('execute',r.id,sample.args,false);
  assert.equal(unauthorized.status,'REFUSED',r.id+' unauthorized input');
  assert.equal(unauthorized.attempted,false,r.id+' unauthorized input dispatched');
  receipt.unauthorized={status:unauthorized.status,attempted:false};unauthorizedRefused++;
 }
 receipts.push(receipt);
}

const zip=await worker.fetch(new Request('https://pocket.test/pocket.zip'),{},{});
const portableBytes=Buffer.from(await zip.arrayBuffer()),builtPortable=readFileSync('build-galaxy/pocket.zip');
assert.ok(portableBytes.equals(builtPortable));
const evidence={
 format:'pocket-route-execution-receipts-v1',
 baseline_archive_sha256:BASELINE_ARCHIVE_SHA256,
 worker_build_sha256:sha256(readFileSync('dist/server/index.js')),
 portable_build_sha256:sha256(builtPortable),
 generated_utc:new Date().toISOString(),
 runtime:{node:process.version},
 summary:{
  routes:list.routes.length,local_routes:local.length,local_executed:localExecuted,
  public_routes:publicRoutes.length,public_plan_only:true,public_dispatched:0,
  fixture_expected_outputs_matched:fixtureMatches,
  malformed_inputs_refused:malformedRefused,
  unauthorized_invocations_refused:unauthorizedRefused
 },
 routes:receipts
};
assert.equal(receipts.length,720);
assert.equal(new Set(receipts.map(x=>x.route)).size,720);
assert.equal(localExecuted,484);
assert.equal(publicRoutes.length,236);
const evidenceDir='build-galaxy/evidence';
mkdirSync(evidenceDir,{recursive:true});
writeFileSync(evidenceDir+'/route-execution-receipts.json',JSON.stringify(evidence,null,2)+'\n',{flag:'w'});
console.log('Routes',list.routes.length,'valid plans',list.routes.length-bad.length,'local calculations and catalog reads',local.length,'reference and refusal cases',cases.length);
console.log('Execution receipts',evidenceDir+'/route-execution-receipts.json',JSON.stringify(evidence.summary));
