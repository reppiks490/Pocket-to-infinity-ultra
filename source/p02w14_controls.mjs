import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import worker from './dist/server/index.js';
const pins=JSON.parse(await readFile('p02w14-candidates.json'));
const env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'};
let clock=Date.now(),calls=0,id=0,pass=0,raw,route,spec;
const save=globalThis.fetch,now=Date.now;Date.now=()=>clock;
globalThis.fetch=async(url,opts)=>{calls++;assert.equal(new URL(url).origin,spec.origin);assert.equal(opts.method,'GET');assert.equal(opts.redirect,'error');assert.equal(opts.headers.Authorization,undefined);assert.ok(!url.includes('/user/'));return new Response(JSON.stringify(raw),{headers:{'content-type':'application/json'}})};
async function call(op,input,owner=true){const req=new Request('https://pocket.test/mcp',{method:'POST',headers:{'content-type':'application/json',...(owner?{'oai-authenticated-user-id':'test','oai-authenticated-user-email':'owner@example.test'}:{})},body:JSON.stringify({jsonrpc:'2.0',id:++id,method:'tools/call',params:{name:'pocket_execution',arguments:{operation:op,route,arguments:input}}})});return JSON.parse((await(await worker.fetch(req,env,{})).json()).result.content[0].text)}
try{
for(const [r,p] of Object.entries(pins)){route=r;spec=p;const a=p.sample,before=calls;clock+=7000;
 assert.equal((await call('plan',a)).status,'READY_TO_TEST');pass++;assert.equal((await call('execute',{...a,token:'fake'})).status,'REFUSED');pass++;assert.equal((await call('execute',a,false)).status,'REFUSED');pass++;assert.equal(calls,before);
 const good=r.endsWith('feed_ids')?[5,3,9]:{id:a.id,type:'story',title:'Example title',time:1200000000,score:0,descendants:0,by:'omit',kids:[123],url:'https://example.org',text:'omit'};
 raw=good;let z=await call('execute',a);assert.equal(z.status,'EXECUTED');assert.ok(!JSON.stringify(z.result.records).includes('omit'));if(r.endsWith('feed_ids'))assert.deepEqual(z.result.records,[5,3,9].map((id,i)=>({id,feed:a.feed,rank:i+1})));else assert.deepEqual(z.result.records,{id:a.id,type:'story',title:'Example title',time:1200000000,score:0,descendants:0,discussion_url:'https://news.ycombinator.com/item?id='+a.id});pass++;
 z=await call('execute',a);assert.equal(z.status,'PROVIDER_FAILED');assert.equal(calls,before+1);pass++;
 let bad;
 if(r.endsWith('feed_ids')){bad=[[5,5],['5'],[true],[-1],null,{id:3},Array.from({length:501},(_,i)=>i+1)];for(const feed of ['item','user','updates','https://example.org']){assert.equal((await call('execute',{...a,feed})).status,'REFUSED');pass++}
 clock+=7000;raw=[];z=await call('execute',a);assert.equal(z.status,'EXECUTED');assert.equal(z.result.returned_count,0);pass++}
 else {bad=[null,{...good,id:a.id+1},{...good,type:'comment'},{...good,dead:true},{...good,deleted:true},{...good,time:'1200000000'},{...good,title:''},{...good,score:-1},{...good,descendants:true}];clock+=7000;raw={...good,type:'job'};delete raw.score;delete raw.descendants;z=await call('execute',a);assert.equal(z.status,'EXECUTED');assert.equal(z.result.records.type,'job');assert.equal(Object.hasOwn(z.result.records,'score'),false);pass++;}
 for(const q of bad){clock+=7000;raw=q;z=await call('execute',a);assert.equal(z.status,'PROVIDER_FAILED');pass++}
}
console.log(JSON.stringify({pass,fixtureCalls:calls,physicalNetworkCalls:0}));
}finally{Date.now=now;globalThis.fetch=save}
