import assert from 'node:assert/strict';
import fs from 'node:fs';
import worker from '../dist/server/index.js';
const cases=JSON.parse(fs.readFileSync('execution-bridge/p02w11-observed-projections.json')),specs=JSON.parse(fs.readFileSync('p02w11-candidates.json'));
const realNow=Date.now,realFetch=globalThis.fetch,env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'};
let time=realNow(),seq=0,calls=0,mode='normal',active;
Date.now=()=>time;
globalThis.fetch=async(url,opts)=>{calls++;const p=specs[active.route];assert.equal(new URL(url).origin,p.origin);assert.equal(opts.method,'GET');assert.equal(opts.redirect,'error');const records=structuredClone(active.records);if(mode==='missing')delete records[0][Object.keys(records[0])[0]];return new Response(JSON.stringify({[p.pointer.slice(1)]:records}),{headers:{'content-type':'application/json'}})};
async function execute(c){time+=7000;const body=JSON.stringify({jsonrpc:'2.0',id:++seq,method:'tools/call',params:{name:'pocket_execution',arguments:{operation:'execute',route:c.route,arguments:c.args}}});return JSON.parse((await(await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',body,headers:{'content-type':'application/json','oai-authenticated-user-id':'fixture','oai-authenticated-user-email':'owner@example.test'}}),env,{})).json()).result.content[0].text)}
let good=0,bad=0;
try{for(const c of cases){active=c;mode='normal';let r=await execute(c);assert.equal(r.status,'EXECUTED',JSON.stringify(r));assert.deepEqual(r.result.records,c.records);good++;mode='missing';r=await execute(c);assert.equal(r.status,'PROVIDER_FAILED');assert.equal('result' in r,false);bad++}assert.equal(calls,good+bad);console.log(JSON.stringify({exact_observed_projection_replays:good,missing_identity_refusals:bad,physicalNetworkCalls:0}))}finally{Date.now=realNow;globalThis.fetch=realFetch}
