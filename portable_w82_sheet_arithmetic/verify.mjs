import fs from 'node:fs';
import assert from 'node:assert/strict';
import {computeSheet,toolNames} from './sheet_math.mjs';
assert.equal(toolNames.length,9);
const cases=[...JSON.parse(fs.readFileSync(new URL('./fixtures.json',import.meta.url),'utf8')),...JSON.parse(fs.readFileSync(0,'utf8'))];
let pos=0,neg=0;
for(const c of cases){
 if(c.status==='REFUSED'){assert.throws(()=>computeSheet(c.route,c.arguments));neg++;}
 else {const x=computeSheet(c.route,c.arguments);assert.equal(x.formula,c.result.formula);assert(Number.isFinite(x.value)&&Math.abs(x.value-c.result.value)<=1e-12+1e-9*Math.max(Math.abs(x.value),Math.abs(c.result.value)));pos++;}
}
console.log(JSON.stringify({js_positive:pos,js_refused:neg}));
