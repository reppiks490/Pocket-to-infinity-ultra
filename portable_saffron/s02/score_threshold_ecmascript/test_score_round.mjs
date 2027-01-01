import test from 'node:test';
import assert from 'node:assert/strict';
import {evaluateScore} from './score_round.mjs';
import {readFileSync} from 'node:fs';
const req=(earned,maximum,threshold_percent='90',places=2,mode='half_even')=>({earned,maximum,threshold_percent,places,mode});
test('exact threshold and display disagree independently',()=>{
 const v=evaluateScore(req(89995,100000));
 assert.deepEqual(v,JSON.parse(readFileSync(new URL('./example.expected.json',import.meta.url),'utf8')));
 assert.equal(evaluateScore(req(1,3,'33.333')).meets_display,false);
 assert.equal(evaluateScore(req(1,3,'33.333')).meets_exact,true);
});
test('ties and bounds',()=>{
 for(const [a,b] of [[req(885,1000,'89',0,'half_even'),'88'],[req(885,1000,'89',0,'half_up'),'89'],[req(895,1000,'89',0),'90'],[req(0,1,'0',4),'0.0000'],[req(1,1,'100',6),'100.000000']])assert.equal(evaluateScore(a).display_percent,b);
});
test('refusals',()=>{
 for(const a of [req(1,0),req(-1,3),req(4,3),req(true,3),req(1,3,'101'),req(1,3,'1e1'),req(1,3,'90\n'),req(1,3,'90',7),req(1,3,'90',2,'nearest'),req(1,1e12+1),{...req(1,3),extra:1}])assert.throws(()=>evaluateScore(a));
});
