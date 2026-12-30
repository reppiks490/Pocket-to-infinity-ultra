import assert from 'node:assert/strict';
import fs from 'node:fs';
import {computeCorpus,toolNames} from './corpus.mjs';
const fixtures=JSON.parse(fs.readFileSync(new URL('./retrieval-cases.json',import.meta.url),'utf8'));
assert.equal(toolNames.length,15);
for(const c of fixtures){
 assert.deepEqual(computeCorpus(c.route,c.args),c.expected);
 assert.throws(()=>computeCorpus(c.route,c.invalid));
}
const input=fs.readFileSync(0,'utf8');
const cases=JSON.parse(input||'[]');
for(const [route,args,result] of cases)assert.deepEqual(computeCorpus(route,args),result);
console.log(JSON.stringify({routes:toolNames.length,original_positive:fixtures.length,original_refusal:fixtures.length,independent_parity:cases.length}));
