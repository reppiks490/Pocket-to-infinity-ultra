import assert from 'node:assert/strict';
import {meridianSensorCompute as compute} from './stability.mjs';
const checks = [];
const close=(actual,expected,atol=1e-12,rtol=1e-10)=>assert.ok(Number.isFinite(actual)&&Math.abs(actual-expected)<=atol+rtol*Math.abs(expected),`${actual} != ${expected}`);
function test(name, fn){try{fn();checks.push({name,result:"PASS"})}catch(e){checks.push({name,result:"FAIL",error:String(e.message)})}}
const length=1024;
for(const [offset,slope,rate] of [[0,1,1e-6],[900000,2**-20,1e8],[-900000,-(2**-20),4],[0,-.25,8]]){
  test(`linear ramp n=1024 offset=${offset} slope=${slope} rate=${rate}`,()=>{
    const values=Array.from({length},(_,i)=>offset+slope*i);
    const levels=compute('sensor.allan',{values,sampleRate:rate}).levels;
    assert.equal(levels.length,10);
    for(let k=0;k<levels.length;k++){const m=2**k,l=levels[k];assert.equal(l.blockSamples,m);assert.equal(l.pairs,length-2*m+1);close(l.tauSeconds,m/rate);close(l.deviation,Math.abs(slope)*m/Math.sqrt(2));}
  });
}
test('odd sample count n=1023: exact number of blocks and pairs',()=>{const n=1023;const levels=compute('sensor.allan',{values:Array.from({length:n},(_,i)=>i*.125),sampleRate:2}).levels;assert.equal(levels.length,9);for(const {blockSamples:m,pairs,deviation} of levels){assert.equal(pairs,n-2*m+1);close(deviation,m*.125/Math.sqrt(2));}});
test('maximum-length constant values: all deviations zero',()=>{const r=compute('sensor.allan',{values:Array(length).fill(-1000000),sampleRate:1e8});assert.equal(r.levels.length,10);assert.ok(r.levels.every(x=>x.deviation===0));});
test('one exact dyadic alternating component at large offset',()=>{const delta=2**-20,offset=900000;const x=Array.from({length},(_,i)=>offset+(i%2?delta:-delta));const r=compute('sensor.triaxial',{x,y:Array(length).fill(0),z:Array(length).fill(0)});assert.equal(r.peakIndex,1);close(r.dynamicRms,delta);assert.equal(r.axisMeans[0],offset);close(r.peak,offset+delta);});
test('three-axis all equal norm: earliest peak index and closed-form RMS',()=>{const r=compute('sensor.triaxial',{x:[3,-3,0,0],y:[4,-4,0,0],z:[0,0,5,-5]});assert.equal(r.peakIndex,0);assert.deepEqual(r.axisMeans,[0,0,0]);assert.deepEqual(r.values,[5,5,5,5]);close(r.dynamicRms,5);close(r.vectorRms,5);});
test('both endpoints and signed zero: equal maxima first index',()=>{const r=compute('sensor.triaxial',{x:[-1000000,1000000],y:[0,-0],z:[0,0]});assert.equal(r.peakIndex,0);close(r.dynamicRms,1000000);close(r.peak,1000000);});
for(const [name,route,args] of [
['non-finite input','sensor.allan',{values:[0,Infinity],sampleRate:1}],
['null input','sensor.allan',{values:[0,null],sampleRate:1}],
['below rate bound','sensor.allan',{values:[0,1],sampleRate:9e-7}],
['above rate bound','sensor.allan',{values:[0,1],sampleRate:100000001}],
['above length bound','sensor.allan',{values:Array(1025).fill(0),sampleRate:1}],
['misaligned axes','sensor.triaxial',{x:[1,2],y:[1,2],z:[1,2,3]}],
['unrecognized route','sensor.nonexistent',{}]
])test(name,()=>assert.throws(()=>compute(route,args)));
const result={suite:'Saffron S01 closed-form / boundary controls',targetCommit:'11d38a9568b4a4f63df75a8af23bee67620e5c3e',targetBlob:'369bba14304d8bc855f05873cfcbda8d44cb818f',nodeVersion:process.version,cases:checks.length,pass:checks.filter(x=>x.result==="PASS").length,fail:checks.filter(x=>x.result==="FAIL").length,checks};
console.log(JSON.stringify(result,null,2));if(result.fail)process.exitCode=1;
