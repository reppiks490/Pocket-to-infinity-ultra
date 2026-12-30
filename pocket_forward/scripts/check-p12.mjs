import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import worker from '../dist/server/index.js';
const rows=JSON.parse(readFileSync('execution-bridge/p12-reference.json','utf8'));
const email='owner@example.test',env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:email};
async function call(route,args,auth=true){
 const body=JSON.stringify({id:1,jsonrpc:'2.0',method:'tools/call',params:{name:'pocket_execution',arguments:{operation:'execute',route,arguments:args}}});
 const r=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:auth?{'oai-authenticated-user-id':'local-check','oai-authenticated-user-email':email}:{},body}),env,{});
 return JSON.parse((await r.json()).result.content[0].text)
}
function match(actual,want){
 if(typeof want==='number')assert.ok(Number.isFinite(actual)&&Math.abs(actual-want)<=1e-8*Math.max(1,Math.abs(want)),actual+' vs '+want)
 else if(want&&typeof want==='object'){assert.deepEqual(Object.keys(actual).sort(),Object.keys(want).sort());for(const k of Object.keys(want))match(actual[k],want[k])}
 else assert.equal(actual,want)
}
for(const row of rows){const r=await call(row.route,row.args);assert.equal(r.status,'EXECUTED',JSON.stringify(r));match(r.result,row.expected);assert.equal((await call(row.route,row.args,false)).status,'REFUSED')}
const neg=[
 ['stats.robust_location',{values:[true]}],['stats.robust_location',{values:Array(257).fill(0)}],
 ['stats.robust_location',{values:[1e13]}],['stats.robust_location',{values:[1],extra:1}],
 ['stats.bootstrap_mean_ci',{values:[1,2],alpha:.1,replicates:100,seed:2**32}],
 ['stats.permutation_mean',{x:Array(128).fill(1),y:Array(129).fill(2),replicates:100,seed:1}],
 ['forecast.conformal_radius',{actual:[1],predicted:[1],alpha:.1}],['forecast.interval_score',{actual:[1],lower:[2],upper:[1],alpha:.1}],
 ['forecast.rolling_origin_naive',{values:[1,2,3],min_train:2,horizon:1.5}],['stats.binary_calibration',{actual:[1],predicted:[1.1],bins:2}]];
for(const [route,args] of neg)assert.equal((await call(route,args)).status,'REFUSED');
const span=n=>Array.from({length:n},(_,i)=>i);const stress=[
 ['stats.bootstrap_mean_ci',{values:span(256),alpha:.1,replicates:2000,seed:2**32-1}],
 ['stats.permutation_mean',{x:span(128),y:span(128).map(i=>i+1),replicates:2000,seed:2**32-1}],
 ['stats.hodges_lehmann',{values:span(256)}],['stats.theil_sen',{x:span(256),y:span(256).map(i=>2*i+1)}]];
for(const [route,args] of stress){const r=await call(route,args),rr=await call(route,args);assert.equal(r.status,'EXECUTED');assert.equal(r.result_sha256,rr.result_sha256)}
console.log('P12 Worker independent refs',rows.length,', owner-gate refusals',rows.length,', malformed input refusals',neg.length,', max-bound repeatability',stress.length);
