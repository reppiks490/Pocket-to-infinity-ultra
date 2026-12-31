import {meridianSensorCompute as compute} from './stability.mjs';
import assert from 'node:assert/strict';
// Two otherwise identical halves, exact dyadic perturbation p on the first sample of the second half.
// At block 512, one pair exists and its expected deviation is |p|/(512*sqrt(2)).
function compensatedBlockDifference(values,m,i=0){
 let sum=0,correction=0;
 for(let k=0;k<m;k++){const d=values[i+m+k]-values[i+k],next=sum+d;correction+=Math.abs(sum)>=Math.abs(d)?(sum-next)+d:(d-next)+sum;sum=next;}
 return (sum+correction)/m;
}
const m=512, baseline=Array.from({length:m},(_,i)=>i===0?0:1e6),rows=[];
for(const exponent of [-10,-16,-20,-22,-23,-24,-25,-26,-28]){
 const p=2**exponent,values=[...baseline,...baseline];values[m]=p;
 const level=compute('sensor.allan',{values,sampleRate:1}).levels.at(-1);
 assert.equal(level.blockSamples,m);assert.equal(level.pairs,1);
 const expected=p/(m*Math.sqrt(2)),observed=level.deviation,absoluteError=Math.abs(expected-observed),relativeError=absoluteError/expected;
 const independent=Math.abs(compensatedBlockDifference(values,m))/Math.sqrt(2);assert.ok(Math.abs(independent-expected)<=1e-14*expected);
 rows.push({caseId:'S01-dynamic-range-'+exponent,p,expected,observed,independent,absoluteError,relativeError,withinUpstreamAbsoluteTolerance:absoluteError<=1e-10,nonzeroRetained:observed!==0});
}
const control=compute('sensor.allan',{values:[...baseline,...baseline],sampleRate:1}).levels.at(-1);
assert.equal(control.deviation,0);assert.ok(rows[0].relativeError<1e-8);
assert.ok(Math.abs(rows[0].p/m-rows[0].expected)>0.1*rows[0].expected); // deliberately wrong normalization cannot match oracle
const worst=rows.reduce((a,b)=>a.relativeError>=b.relativeError?a:b);
console.log(JSON.stringify({targetCommit:'984c723f39c75d13384b725b7fa137ade50141d9',targetBlob:'369bba14304d8bc855f05873cfcbda8d44cb818f',node:process.version,experiment:'exact dyadic perturbation on high-dynamic-range repeated blocks',caseCount:rows.length+1,zeroPerturbationControl:control.deviation,rows,worst},null,2));
