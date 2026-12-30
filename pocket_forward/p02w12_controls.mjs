import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import worker from './dist/server/index.js';
const pins=JSON.parse(await readFile('p02w12-candidates.json'));
const env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'};
let clock=Date.now(),calls=0,id=0,pass=0,raw,route,spec;
const save=globalThis.fetch,now=Date.now;Date.now=()=>clock;
globalThis.fetch=async(url,opts)=>{calls++;assert.equal(new URL(url).origin,spec.origin);assert.equal(opts.method,'GET');assert.equal(opts.redirect,'error');assert.equal(opts.headers.Authorization,undefined);return new Response(JSON.stringify(raw),{headers:{'content-type':'application/json'}})};
async function call(op,input,owner=true){const req=new Request('https://pocket.test/mcp',{method:'POST',headers:{'content-type':'application/json',...(owner?{'oai-authenticated-user-id':'test','oai-authenticated-user-email':'owner@example.test'}:{})},body:JSON.stringify({jsonrpc:'2.0',id:++id,method:'tools/call',params:{name:'pocket_execution',arguments:{operation:op,route,arguments:input}}})});return JSON.parse((await(await worker.fetch(req,env,{})).json()).result.content[0].text)}
try{
for(const [r,p] of Object.entries(pins)){route=r;spec=p;const a=p.sample,before=calls;clock+=7000;
 assert.equal((await call('plan',a)).status,'READY_TO_TEST');pass++;assert.equal((await call('execute',{...a,token:'fake'})).status,'REFUSED');pass++;assert.equal((await call('execute',a,false)).status,'REFUSED');pass++;assert.equal(calls,before);
 const name=a.series,meta={label:'Fixture label',description:'Fixture description'},good=r.endsWith('metadata')?{seriesDetails:{name,...meta,unselected:'never copied'}}:{seriesDetail:{[name]:meta},observations:[{d:a.start,[name]:{v:'0.0000'}},{d:a.end,[name]:{v:null}}]};
 raw=good;let z=await call('execute',a);assert.equal(z.status,'EXECUTED');assert.ok(!JSON.stringify(z.result.records).includes('never copied'));if(r.endsWith('historical'))assert.deepEqual(z.result.records.map(x=>x.source_value),['0.0000',null]);pass++;
 z=await call('execute',a);assert.equal(z.status,'PROVIDER_FAILED');assert.equal(calls,before+1);pass++;
 const bad=[];
 if(r.endsWith('metadata'))for(const k of ['name','label','description']){const q=structuredClone(good);delete q.seriesDetails[k];bad.push(q)}
 else{
  for(const changes of [{start:'2024-02-30'},{end:'2024-01-22'},{start:'2024-01-06'},{series:'https://example.org'},{limit:15}]){assert.equal((await call('execute',{...a,...changes})).status,'REFUSED');pass++}
  for(let i=0;i<7;i++){const q=structuredClone(good);if(i===0)q.seriesDetail={};else if(i===1)q.observations[0].d='2020-01-01';else if(i===2)q.observations[0][name]={};else if(i===3)q.observations[0][name].v='bogus';else if(i===4)q.observations[0][name].v=0;else if(i===5)q.observations[1].d=a.start;else q.observations[0][name].v='1e9999';bad.push(q)}
  clock+=7000;raw={...good,observations:[]};z=await call('execute',a);assert.equal(z.status,'EXECUTED');assert.equal(z.result.returned_count,0);pass++;
 }
 for(const q of bad){clock+=7000;raw=q;z=await call('execute',a);assert.equal(z.status,'PROVIDER_FAILED');pass++}
}
console.log(JSON.stringify({pass,fixtureCalls:calls,physicalNetworkCalls:0}));
}finally{Date.now=now;globalThis.fetch=save}
