import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {dispatch,plan,catalog,digest,validate,workflow,describe} from '../core.mjs'

const serial=x=>JSON.stringify(x,(_,v)=>v&&typeof v==='object'&&!Array.isArray(v)?
 Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v)
const hash=x=>createHash('sha256').update(serial(x)).digest('hex')
assert.equal(catalog.length,new Set(catalog.map(d=>d.id)).size)
const proofs=[]
for(const {id,input,output,example} of catalog){
 assert.equal('run' in describe(id),false)
 assert.equal(plan(id,example).network,false)
 const {result,receipt}=await dispatch(id,example)
 assert.equal(receipt.outputHash,hash(result))
 assert.equal(receipt.inputHash,hash(example))
 const reverse=Object.fromEntries(Object.entries(example).reverse())
 assert.deepEqual((await dispatch(id,reverse)).receipt,receipt)
 proofs.push(receipt)
 assert.throws(()=>plan(id,{...example,extra:1}),/unknown field/)
 assert.throws(()=>plan(id,{}),/required/)
 assert.throws(()=>validate(output,{...result,unexpected:true},'output'),/unknown field/)
 const missing={...result}
 delete missing[output.required[0]]
 assert.throws(()=>validate(output,missing,'output'),/required/)
 assert.equal(input.additionalProperties,false)
 assert.equal(output.additionalProperties,false)
}
for(const values of [[NaN,0],[1,2,Infinity],[false,1],['2',3],new Array(2),[],Array(8193).fill(0)])
 await assert.rejects(dispatch('sensor.levels',{values}))
for(const id of ['constructor','toString','__proto__','sensor.fake',5])assert.throws(()=>describe(id))
assert.throws(()=>plan('sensor.levels',JSON.parse('{"values":[1,2],"__proto__":{"ok":true}}')))
const partial={values:[1,2,3]}
const run=dispatch('sensor.levels',partial)
partial.values[0]=80
assert.equal((await run).result.mean,2)
const n=1024,fs=256
const tone=i=>Math.sin(i*2*Math.PI*32/fs)+.1*Math.cos(i*2*Math.PI*81/fs)
const times=Array.from({length:n},(_,i)=>i/fs)
function source(t=times){
 return {csv:'time,amplitude\n'+t.map((v,i)=>[v,tone(i)+(i===150?20:0)].join(',')).join('\n'),channel:1,timeColumn:0,header:true,separator:'comma'}
}
const args={source:source(),repair:true}
const {result:r,receipt}=await dispatch('lab.report',args)
assert.ok(Math.abs(r.peaks[0].frequency-32)<.02)
assert.ok(r.indices.includes(150))
assert.equal(r.times.length,n)
assert.equal(r.clock.uniform,true)
assert.equal(r.steps.at(-1).outputHash,hash(r.map))
assert.equal(r.steps[0].inputHash,hash(args.source))
assert.equal(r.map.times.length,r.map.density.length)
assert.equal(receipt.outputHash,hash(r))
assert.notEqual(await digest({...r,indices:[]}),receipt.outputHash)
const dirty=times.slice()
dirty[123]+=.0025
const irregular=source(dirty)
await assert.rejects(dispatch('lab.report',{source:irregular}),/Irregular/)
await assert.rejects(dispatch('lab.report',{source:irregular,maxGap:.005}),/gap exceeds/)
const corrected=(await dispatch('lab.report',{source:irregular,maxGap:.01})).result
assert.equal(corrected.interpolated,true)
assert.deepEqual(corrected.times,times)
assert.equal((await dispatch('lab.report',{source:{csv:'0\n'.repeat(64),channel:0,header:false,separator:'comma',sampleRate:32}})).result.peaks.length,0)
const maximum={source:{csv:'1\n0\n-1\n0\n'.repeat(2048),channel:0,sampleRate:4096,header:false,separator:'comma'}}
assert.equal((await dispatch('lab.report',maximum)).result.peaks[0].frequency,1024)
const step=(id,args)=>({id,args}),read=step('sensor.read',args.source),ref=(from,field='values')=>({from,field})
const clean=step('signal.hampel',{values:ref(0),radius:4,threshold:5})
const psd=step('spectrum.psd',{values:ref(1),sampleRate:ref(0,'sampleRate')})
const w=await workflow([read,clean,psd,psd])
assert.deepEqual(w.result,r.psd)
assert.deepEqual(w.receipts.map(r=>r.reused),[false,false,false,true])
for(const steps of [
 [],Array(13).fill(read),[clean],[{...read,extra:5}],[read,step('sensor.levels',{values:ref(0,'__proto__')})],
 [read,step('sensor.levels',{values:ref(0,'sampleRate')})],
 [read,step('spectrum.psd',{values:ref(0),sampleRate:2000})],
 [read,step('signal.resample',{values:ref(0),times:dirty,sampleRate:fs,maxGap:.1})],
 [step('sensor.read',irregular),clean,psd]
])await assert.rejects(workflow(steps))
assert.equal((await workflow([step('sensor.read',irregular),
 step('signal.resample',{values:ref(0),times:ref(0,'times'),sampleRate:fs,maxGap:.01}),psd])).result.binWidth,.25)
if(process.argv.includes('--proof'))console.log(JSON.stringify({examples:proofs,synthetic:{samples:n,sampleRate:fs,injectedHz:[32,81],spike:150,repaired:r.indices,peaks:r.peaks,receipt}},null,2))
const a=step('sensor.read',describe('lab.report').example.source)
const b=step('sensor.read',{...a.args,sampleRate:16})
for(const pair of [{values:ref(0),reference:ref(1)},{reference:ref(1),values:ref(0)}]){
 const warped=[a,b,step('signal.warp',{...pair,radius:1})]
 await assert.rejects(workflow([...warped,step('spectrum.psd',{values:ref(2),sampleRate:32})]),/rate differs/)
 await workflow([...warped,step('spectrum.psd',{values:ref(2),sampleRate:16})])
}
await assert.rejects(workflow([a,b,step('sensor.triaxial',{x:ref(0),y:ref(1),z:ref(0)})]),/Synchronize/)
await assert.rejects(workflow([read,step('sensor.read',source(times.map(t=>t+10))),
 step('spectrum.coherence',{values:ref(0),reference:ref(1),sampleRate:fs})]),/Synchronize/)
const regular=await dispatch('signal.resample',{times:Array.from({length:101},(_,i)=>i/10),values:Array(101).fill(5),sampleRate:10,maxGap:.1})
assert.equal(regular.result.values.length,101)
await assert.rejects(dispatch('signal.resample',{values:[2,3],times:[9e11,9e11+.003],sampleRate:6000,maxGap:.01}),/precision/)
await assert.rejects(workflow([step('signal.integrate',{times:dirty,values:times}),
 step('spectrum.psd',{values:ref(0),sampleRate:fs})]),/Regularize/)
await assert.rejects(workflow([step('signal.fir',describe('signal.fir').example),
 step('spectrum.psd',{values:ref(0),sampleRate:1000})]),/rate differs/)
const paired={source:{csv:times.map((t,i)=>[t,i,i*2].join(',')).join('\n'),timeColumn:0,channel:1,header:false,separator:'comma'},referenceColumn:2}
const pair=(await dispatch('lab.report',paired)).result.pair
assert.equal(pair.delay.lag,0)
assert.ok(Math.abs(pair.coherence.gain[1]-.5)<1e-9)
assert.ok(Math.abs(pair.coherence.coherence[1]-1)<1e-12)
const irregularPair=await dispatch('lab.report',{...paired,source:{...paired.source,csv:dirty.map((t,i)=>[t,i,i*2].join(',')).join('\n')},maxGap:.01,repair:true})
assert.equal(irregularPair.result.steps.length,13)
await assert.rejects(dispatch('lab.report',{...paired,referenceColumn:1}),/different/)
const flatPair=await dispatch('lab.report',{...paired,source:{...paired.source,csv:times.map((t,i)=>[t,i,0].join(',')).join('\n')}})
assert.equal(flatPair.result.pair.delay,undefined)
if(!process.argv.includes('--proof'))console.log('Core passed • '+proofs.length+' schemas, receipts, repeatability, type + clock checks, 8,192-row report, interpolation and chain failures')
