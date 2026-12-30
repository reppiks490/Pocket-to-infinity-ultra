import assert from 'node:assert/strict';
import fs from 'node:fs';
import {computeInferenceMore,toolNames} from './inference_more.mjs';
function close(a,b){
 if(typeof a==='number'&&typeof b==='number'){assert(Number.isFinite(a)&&Number.isFinite(b)&&Math.abs(a-b)<=1e-12+1e-9*Math.max(Math.abs(a),Math.abs(b)));return;}
 if(Array.isArray(a)&&Array.isArray(b)){assert.equal(a.length,b.length);for(let i=0;i<a.length;i++)close(a[i],b[i]);return;}
 if(a&&b&&typeof a==='object'&&typeof b==='object'&&!Array.isArray(a)&&!Array.isArray(b)){assert.deepEqual(Object.keys(a).sort(),Object.keys(b).sort());for(const k of Object.keys(a))close(a[k],b[k]);return;}
 assert.deepEqual(a,b);
}
const original=JSON.parse(fs.readFileSync(new URL('./w82_inference_more/fixtures.json',import.meta.url),'utf8'));
const cases=JSON.parse(fs.readFileSync(0,'utf8')||'[]');
assert.equal(toolNames.length,9);
let matched=0,bad=0;
for(const c of [...original,...cases]){
 if(c.status==='EXECUTED'){close(computeInferenceMore(c.route,c.arguments),c.result);matched++;}
 else{assert.throws(()=>computeInferenceMore(c.route,c.arguments));bad++;}
}
console.log(JSON.stringify({tools:toolNames.length,original:original.length,independent:cases.length,within_tolerance:matched,refused:bad}));
