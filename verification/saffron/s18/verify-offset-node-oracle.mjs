import fs from 'node:fs';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
const raw=fs.readFileSync('gauge-offset-elapsed-result.json');
const prior=JSON.parse(raw);
assert.equal(crypto.createHash('sha256').update(raw).digest('hex'),'16850e2c3c10ec65dd8260a71d2dc3925e1045ee2bf312267f8865e355663047');
const cases=prior.cases.map(c=>{
 const t=c.explicit_offsets.map(x=>Date.parse(x));
 assert(t.every(Number.isFinite));
 const actual=(t[1]-t[0])/1000;
 const expected=c.input.samples[1].second;
 assert.equal(actual,expected);
 return {id:c.id,explicit_offsets:c.explicit_offsets,expected_elapsed_seconds:expected,actual_elapsed_seconds:actual,status:'REPLAY_PASS'};
});
assert.equal(cases[1].actual_elapsed_seconds,90000);assert.notEqual(cases[1].actual_elapsed_seconds,86400);
console.log(JSON.stringify({prior_receipt_sha256:'16850e2c3c10ec65dd8260a71d2dc3925e1045ee2bf312267f8865e355663047',prior_receipt_ref:'0e645f039d63727c7dd20ee8a56c3c0b8469f157',node:process.version,cases,countercontrol:'fixed-day assumption detected',scope:'Independent Node Date.parse oracle compared to Python explicit-offset elapsed inputs in S07; not ECMAScript implementation of gauge, native host or browser execution; existing vectors, no new cases'},null,2));
