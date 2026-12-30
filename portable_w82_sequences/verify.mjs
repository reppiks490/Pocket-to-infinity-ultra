import fs from 'node:fs';import assert from 'node:assert/strict';import {compute} from './sequence.mjs';
function close(a,b){if(typeof a==='number'&&typeof b==='number'){assert(Number.isFinite(a)&&Math.abs(a-b)<=1e-12+1e-9*Math.max(Math.abs(a),Math.abs(b)));return;}if(Array.isArray(a)&&Array.isArray(b)){assert.equal(a.length,b.length);a.forEach((x,i)=>close(x,b[i]));return;}if(a&&b&&typeof a==='object'&&typeof b==='object'){assert.deepEqual(Object.keys(a).sort(),Object.keys(b).sort());for(const k of Object.keys(a))close(a[k],b[k]);return;}assert.deepEqual(a,b);}
let positive=0,refusal=0;
for(const c of [...JSON.parse(fs.readFileSync(new URL('sequence_fixtures.json',import.meta.url))),...JSON.parse(fs.readFileSync(process.argv[2]))]){
 if(c.status==='REFUSED'){assert.throws(()=>compute(c.route,c.arguments));refusal++;}else{close(compute(c.route,c.arguments),c.result);positive++;}
}console.log({positive,refusal});
