import {performance} from 'node:perf_hooks';
import {meridianSensorCompute as old} from './old.mjs';
import {meridianSensorCompute as fixed} from './fixed.mjs';
import assert from 'node:assert/strict';
const results=[];
for(const n of [128,512,1024]){
 const values=Array.from({length:n},(_,i)=>((i%17)-8)*.25);
 const args={values,sampleRate:32};
 const a=old('sensor.allan',args),b=fixed('sensor.allan',args);
 assert.equal(a.levels.length,b.levels.length);
 const maxDiff=Math.max(...a.levels.map((l,i)=>Math.abs(l.deviation-b.levels[i].deviation)));
 assert.ok(maxDiff<=1e-10);
 for(let j=0;j<3;j++){old('sensor.allan',args);fixed('sensor.allan',args)}
 const times={old:[],fixed:[]};
 for(let j=0;j<7;j++){for(const [id,fn] of (j%2? [['fixed',fixed],['old',old]] : [['old',old],['fixed',fixed]])){const start=performance.now();fn('sensor.allan',args);times[id].push(performance.now()-start)}}
 const median=a=>[...a].sort((x,y)=>x-y)[Math.floor(a.length/2)];
 results.push({caseId:'S01-perf-'+n,n,oldMs:times.old,fixedMs:times.fixed,oldMedian:median(times.old),fixedMedian:median(times.fixed),maxAbsOutputDifference:maxDiff});
}
console.log(JSON.stringify({base:'daefae5d82e2f06337748607a132e0c2f0482b16',oldBlob:'369bba14304d8bc855f05873cfcbda8d44cb818f',fixedBlob:'577f60fc562d8173820c25de46220bb2a5056e3d',node:process.version,scope:'isolated informational runtime sample; not mobile/production latency proof',results},null,2));
