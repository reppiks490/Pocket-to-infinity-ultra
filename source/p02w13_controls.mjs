import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import worker from './dist/server/index.js';
const pins=JSON.parse(await readFile('p02w13-candidates.json'));
const env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'};
let clock=Date.now(),calls=0,id=0,pass=0,raw,route,spec;
const save=globalThis.fetch,now=Date.now;Date.now=()=>clock;
globalThis.fetch=async(url,opts)=>{calls++;assert.equal(new URL(url).origin,spec.origin);assert.equal(opts.method,'GET');assert.equal(opts.redirect,'error');assert.equal(opts.headers.Authorization,undefined);assert.ok(!url.endsWith('.zip'));return new Response(JSON.stringify(raw),{headers:{'content-type':'application/json'}})};
async function call(op,input,owner=true){const req=new Request('https://pocket.test/mcp',{method:'POST',headers:{'content-type':'application/json',...(owner?{'oai-authenticated-user-id':'test','oai-authenticated-user-email':'owner@example.test'}:{})},body:JSON.stringify({jsonrpc:'2.0',id:++id,method:'tools/call',params:{name:'pocket_execution',arguments:{operation:op,route,arguments:input}}})});return JSON.parse((await(await worker.fetch(req,env,{})).json()).result.content[0].text)}
try{
for(const [r,p] of Object.entries(pins)){route=r;spec=p;const a=p.sample,before=calls;clock+=7000;
 assert.equal((await call('plan',a)).status,'READY_TO_TEST');pass++;assert.equal((await call('execute',{...a,token:'fake'})).status,'REFUSED');pass++;assert.equal((await call('execute',a,false)).status,'REFUSED');pass++;assert.equal(calls,before);
 const row={responseStatusCode:0,productId:14100287,releaseTime:a.date+'T08:30',ignored:'omit'},freq={frequencyCode:1,frequencyDescEn:'Daily',frequencyDescFr:'Quotidien',ignored:'omit'},link='https://www150.statcan.gc.ca/n1/tbl/csv/14100287-eng.zip';
 const good=r.endsWith('changed_tables')?{status:'SUCCESS',object:[row]}:r.endsWith('csv_locator')?{status:'SUCCESS',object:link}:{status:'SUCCESS',object:{frequency:[freq]}};
 raw=good;let z=await call('execute',a);assert.equal(z.status,'EXECUTED');assert.equal(z.result.source_attribution,'Statistics Canada');assert.ok(!JSON.stringify(z.result.records).includes('omit'));assert.equal(z.result.returned_count,1);pass++;
 z=await call('execute',a);assert.equal(z.status,'PROVIDER_FAILED');assert.equal(calls,before+1);pass++;
 let bad=[{status:'FAILURE',object:good.object},{status:'SUCCESS'}];
 if(r.endsWith('changed_tables')){bad.push({status:'SUCCESS',object:[{...row,responseStatusCode:1}]},{status:'SUCCESS',object:[{...row,releaseTime:'2000-01-01T08:30'}]},{status:'SUCCESS',object:[{}]});assert.equal((await call('execute',{...a,date:'2024-02-30'})).status,'REFUSED');pass++;
 for(const obj of [[],[[row]]]){clock+=7000;raw={status:'SUCCESS',object:obj};z=await call('execute',a);assert.equal(z.status,'EXECUTED');assert.equal(z.result.returned_count,obj.length);pass++}}
 if(r.endsWith('csv_locator')){bad.push(...[link.replace('14100287','14100288'),link.replace('https://','http://'),link+'?x=1'].map(object=>({status:'SUCCESS',object})));clock+=7000;raw={status:'SUCCESS',object:link.replace('-eng','-fra')};z=await call('execute',{...a,language:'fr'});assert.equal(z.status,'EXECUTED');assert.equal(z.result.records.language,'fr');pass++;}
 for(const q of bad){clock+=7000;raw=q;z=await call('execute',a);assert.equal(z.status,'PROVIDER_FAILED');pass++}
}
console.log(JSON.stringify({pass,fixtureCalls:calls,physicalNetworkCalls:0}));
}finally{Date.now=now;globalThis.fetch=save}
