import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import worker from '../dist/server/index.js';
const rows=JSON.parse(readFileSync('execution-bridge/p12c-reference.json','utf8'));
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
const neg=rows.map(r=>[r.route,r.invalid]);for(const [route,args]of neg)assert.equal((await call(route,args)).status,'REFUSED');
const stress=[['stats.beta_binomial',{alpha:.001,beta:10000,trials:10000,successes:9999,future_trials:256}],['stats.roc_auc',{actual:Array.from({length:256},(_,i)=>i%2),predicted:Array(256).fill(1)}],['stats.average_precision',{actual:Array.from({length:256},(_,i)=>i%2),predicted:Array(256).fill(0)}],['stats.bh_adjust',{values:Array.from({length:256},(_,i)=>i/255)}],['forecast.rolling_drift',{values:Array.from({length:256},(_,i)=>i*3),min_train:2,horizon:128}]];
for(const [route,args]of stress){const r=await call(route,args),s=await call(route,args);assert.equal(r.status,'EXECUTED',JSON.stringify(r));assert.equal(r.result_sha256,s.result_sha256)}
console.log('P12c Worker independent refs',rows.length,', owner refusals',rows.length,', invalid refusals',neg.length,', maximum stress',stress.length);
const matrix=JSON.parse(readFileSync('execution-bridge/p12c-matrix.json','utf8'));for(const row of matrix){const r=await call(row.route,row.args);assert.equal(r.status,'EXECUTED',JSON.stringify(r));match(r.result,row.expected)}console.log('Independent matrix',matrix.length,'PASS')
