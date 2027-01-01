import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {auditScoreCoverage} from './score_coverage.mjs';
const sample=()=>JSON.parse(readFileSync(new URL('./example.json',import.meta.url),'utf8'));
test('exact mixed sample',()=>{
 assert.deepEqual(auditScoreCoverage(sample()),JSON.parse(readFileSync(new URL('./example.expected.json',import.meta.url),'utf8')));
});
test('max and ordered zero/no observations',()=>{
 const a={items:Array.from({length:500},(_,i)=>({id:'i'+String(i).padStart(3,'0'),maximum:10,weight:i+1})),observations:Array.from({length:500},(_,i)=>({id:'i'+String(i).padStart(3,'0'),earned:10})),threshold_percent:'100',places:0,mode:'half_up'};
 const b=auditScoreCoverage(a);assert.equal(b.summary.total_weight,125250);assert.equal(b.summary.threshold_state,'guaranteed_meets');
 a.items.reverse();a.observations.reverse();assert.deepEqual(auditScoreCoverage(a),b);
 a.observations=[];assert.equal(auditScoreCoverage(a).summary.observed_score,null);assert.equal(auditScoreCoverage(a).summary.upper_percent,'100');
 a.items=[];assert.equal(auditScoreCoverage(a).summary.lower_percent,null);
});
test('refusals',()=>{
 for(const change of [a=>a.items[0].weight=0,a=>a.items.push(a.items[0]),a=>a.observations.push(a.observations[0]),a=>a.observations[0].id='x',a=>a.threshold_percent='101',a=>a.observations[0].earned=NaN,a=>a.items[0].id='a\n']){const a=sample();change(a);assert.throws(()=>auditScoreCoverage(a));}
 const a=sample();a.observations[0].earned=false;assert.equal(auditScoreCoverage(a).items[0].status,'invalid');
});
test('bounded aggregate exact refusal',()=>{
 let primes=[],k=1000000007;
 while(primes.length<500){let good=true;for(let d=3;d*d<=k;d+=2)if(k%d===0){good=false;break}if(good)primes.push(k);k+=2}
 const a={items:primes.map((p,i)=>({id:'p'+i,maximum:p,weight:1})),observations:primes.map((_,i)=>({id:'p'+i,earned:1})),threshold_percent:'1',places:6,mode:'half_even'};
 assert.throws(()=>auditScoreCoverage(a),/exact aggregate exceeds 1000-digit bound/);
});
