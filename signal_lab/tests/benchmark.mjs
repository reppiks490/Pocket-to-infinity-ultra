// Transparent, task-specific baselines. This is not a language model evaluation.
import assert from 'node:assert/strict'
import {dispatch} from '../core.mjs'

const seq=(n,f)=>Array.from({length:n},(_,i)=>f(i))
function naiveDFT(x,span){
 const fs=(x.length-1)/span
 let max=-1,best=0
 for(let f=4;f<=36;f+=.25){
  let a=0,b=0
  x.forEach((v,i)=>{const w=i*f*2*Math.PI/fs;a+=v*Math.cos(w);b+=v*Math.sin(w)})
  const power=a*a+b*b
  if(power>max){max=power;best=f}
 }
 return best
}
const cases=[]
for(let j=0;j<12;j++){
 // Include three regular controls. Other cases sample more densely in the first half.
 const times=seq(128,i=>i/64*(j<3?1:.68+.32*i/127))
 const f=7+j*1.5
 const values=times.map(t=>Math.cos(2*Math.PI*f*t+.1*j))
 cases.push({task:'frequency_Hz',expected:f,tolerance:.125,
  id:'spectrum.lomb_scargle',args:{values,times,minFrequency:4,maxFrequency:36,steps:129},
  read:r=>r.frequency,baseline:()=>naiveDFT(values,times.at(-1))})
 const delay=j-5
 const wave=i=>Math.cos(.2*i+.0009*i*i+.1*j)+.3*Math.sin(.8*i)
 const reference=seq(256,wave),response=seq(256,i=>.7*wave(i-delay)+.1)
 // An unrelated impulse is present in eight of twelve response channels.
 if(j>=4)response[30+5*j]+=4
 cases.push({task:'lag_samples',expected:delay,tolerance:0,id:'signal.delay',
  args:{values:response,reference,sampleRate:128,maxLag:12},read:r=>r.lag,
  baseline:()=>response.indexOf(Math.max(...response))-reference.indexOf(Math.max(...reference))})
 const a=j+1,b=j%4===0?0:2*j
 // One-hour linear ramp from +a to -b watts. Positive area is a triangle.
 cases.push({task:'delivered_Wh',expected:a*a/(2*(a+b)),tolerance:1e-10,
  id:'sensor.energy',args:{times:[0,3600],values:[a,-b],maxGap:3600},read:r=>r.deliveredWh,
  baseline:()=>(Math.max(0,a)+Math.max(0,-b))/2})
}
const output={cases:cases.length,directProviderChargesUSD:0,externalRequests:0}
for(const pocket of [false,true]){
 const details=[],start=performance.now()
 for(const c of cases){
  const row={task:c.task,expected:c.expected,tolerance:c.tolerance}
  try{
   if(pocket){
    const {result,receipt}=await dispatch(c.id,c.args)
    row.observed=c.read(result);row.outputHash=receipt.outputHash
   }else row.observed=c.baseline()
   row.pass=Math.abs(row.expected-row.observed)<=row.tolerance
  }catch{row.pass=false;row.error=true}
  details.push(row)
 }
 const elapsedMs=Number((performance.now()-start).toFixed(3))
 const correct=details.filter(r=>r.pass).length
 const failed=details.filter(r=>r.error).length
 output[pocket?'signalLab':'simpleMethods']={elapsedMs,completed:details.length-failed,failed,correct,
  wrong:details.length-correct-failed,details}
}
assert.equal(output.signalLab.correct,cases.length)
if(process.argv.includes('--proof'))console.log(JSON.stringify(output,null,2))
else console.log('Synthetic tasks passed • '+output.signalLab.correct+'/'+cases.length+
 ' within tolerance vs '+output.simpleMethods.correct+'/'+cases.length+' with simple methods')
