import assert from 'node:assert/strict';
import worker from '../dist/server/index.js';
const route='clinicaltrials.study',args={nct_id:'NCT04368728'}, env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'};
let fixture=null, count=0, id=0;
const original=globalThis.fetch,realNow=Date.now;let tick=1760000000000;Date.now=()=>tick;
globalThis.fetch=async function(url,opts){
 const u=new URL(url);assert.equal(u.origin,'https://clinicaltrials.gov');assert.equal(u.pathname,'/api/v2/studies/'+args.nct_id);
 assert.equal(opts.method??'GET','GET');count++;return new Response(JSON.stringify(fixture),{headers:{'content-type':'application/json'}});
};
function normal(){return {protocolSection:{identificationModule:{nctId:args.nct_id,briefTitle:'Example registration',officialTitle:'Not selected'},statusModule:{overallStatus:'COMPLETED'},designModule:{studyType:'INTERVENTIONAL',enrollmentInfo:{count:25}},conditionsModule:{conditions:['Example condition']}}}}
async function call(input=args,owner=true){tick+=120000;const req=new Request('https://pocket.test/mcp',{method:'POST',headers:{'content-type':'application/json',...(owner?{'oai-authenticated-user-id':'test-user','oai-authenticated-user-email':'owner@example.test'}:{})},body:JSON.stringify({id:++id,jsonrpc:'2.0',method:'tools/call',params:{name:'pocket_execution',arguments:{operation:'execute',route,arguments:input}}})});return JSON.parse((await(await worker.fetch(req,env,{})).json()).result.content[0].text)}
try{
 fixture=normal();let r=await call();assert.equal(r.status,'EXECUTED',JSON.stringify(r));assert.equal(r.result.records['protocolSection.identificationModule.nctId'],args.nct_id);assert.ok(!JSON.stringify(r.result).includes('Not selected'));
 const bad=[];for(const val of ['NCT00000001',null,123,'nct04368728']){const f=normal();f.protocolSection.identificationModule.nctId=val;bad.push(f)}{const f=normal();delete f.protocolSection.identificationModule.nctId;bad.push(f)}
 for(const val of ['', ' ',null,42,['Title']]){const f=normal();f.protocolSection.identificationModule.briefTitle=val;bad.push(f)}{const f=normal();delete f.protocolSection.identificationModule.briefTitle;bad.push(f)}
 for(const f of bad){fixture=f;r=await call();assert.equal(r.status,'PROVIDER_FAILED',JSON.stringify(r));assert.ok(!Object.hasOwn(r,'result'))}
 fixture=normal();fixture.protocolSection={identificationModule:fixture.protocolSection.identificationModule};r=await call();assert.equal(r.status,'EXECUTED');assert.deepEqual(Object.keys(r.result.records).sort(),['protocolSection.identificationModule.briefTitle','protocolSection.identificationModule.nctId']);
 const seen=count;for(const nct_id of ['NCT123','nct04368728','NCT04368728/'])assert.equal((await call({nct_id})).status,'REFUSED');assert.equal((await call(args,false)).status,'REFUSED');assert.equal(count,seen);
 console.log(JSON.stringify({positive:2,metadata_refusal:bad.length,invalid_arguments:3,owner_refusal:1,fixture_dispatches:count,physical_network:false}));
}finally{globalThis.fetch=original;Date.now=realNow}
