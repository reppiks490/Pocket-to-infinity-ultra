import {sensor} from './sensor.mjs'
import {temporal} from './temporal.mjs'
import {spectral} from './spectral.mjs'

// Closed, data-only boundary shared by the browser worker, API, CLI and MCP host.
const plain=x=>x!==null&&typeof x==='object'&&Object.getPrototypeOf(x)===Object.prototype
const requireValue=(ok,message)=>{if(!ok)throw Error(message)}
const own=(o,k)=>Object.hasOwn(o,k)
function deepFreeze(x){
 if(x&&typeof x==='object'&&!Object.isFrozen(x)){
  Object.freeze(x)
  Object.values(x).forEach(deepFreeze)
 }
 return x
}
export function validate(schema,value,at='input'){
 const s=schema,v=value
 switch(s.type){
  case 'object':
   requireValue(plain(v),at+' must be an object.')
   for(const k of s.required)requireValue(own(v,k),at+'.'+k+' is required.')
   for(const k of Object.keys(v)){
    requireValue(own(s.properties,k),at+' has an unknown field.')
    validate(s.properties[k],v[k],at+'.'+k)
   }
   break
  case 'array':
   requireValue(Array.isArray(v)&&v.length>=s.minItems&&v.length<=s.maxItems,
     at+' requires '+s.minItems+'–'+s.maxItems+' entries.')
   for(let i=0;i<v.length;i++)validate(s.items,v[i],at+'['+i+']')
   break
  case 'number':
  case 'integer':
   requireValue((s.type==='integer'?Number.isSafeInteger(v):Number.isFinite(v))&&
    !(v<s.minimum||v>s.maximum),at+' must be a finite '+s.type+' within bounds.')
   break
  case 'boolean': requireValue(typeof v==='boolean',at+' must be a boolean.');break
  case 'string':
   requireValue(typeof v==='string'&&!(v.length<s.minLength||v.length>s.maxLength),at+' must be a string within bounds.')
   break
  default: throw Error('Unsupported schema.')
 }
 if(s.enum)requireValue(s.enum.includes(v),at+' is outside its choices.')
}
function canonical(x){
 if(Array.isArray(x))return '['+x.map(canonical).join(',')+']'
 if(plain(x))return '{'+Object.keys(x).sort().map(k=>JSON.stringify(k)+':'+canonical(x[k])).join(',')+'}'
 return JSON.stringify(x)
}
export async function digest(x){
 const bytes=new TextEncoder().encode(canonical(x))
 const hash=await crypto.subtle.digest('SHA-256',bytes)
 return Array.from(new Uint8Array(hash),v=>v.toString(16).padStart(2,'0')).join('')
}
const entries=new Map()
function register(d){
 requireValue(!entries.has(d.id),'Duplicate operation.')
 entries.set(d.id,deepFreeze(d))
}
for(const d of [...sensor,...temporal,...spectral])register(d)
export function describe(id){
 const entry=entries.get(id)
 requireValue(entry,'Unknown Signal Lab tool.')
 const {run,...publicFields}=entry
 return publicFields
}
const fields=id=>describe(id).output.properties
const closed=(properties,optional=[])=>({type:'object',properties,required:Object.keys(properties).filter(k=>!optional.includes(k)),additionalProperties:false})
const boolean={type:'boolean'},number={type:'number'}
const receiptSchema=closed({id:{type:'string',maxLength:64},inputHash:{type:'string',minLength:64,maxLength:64},
 outputHash:{type:'string',minLength:64,maxLength:64},version:{type:'string',enum:['signal-lab/1']}})
const trail={type:'array',items:receiptSchema,minItems:1,maxItems:13}
export function plan(id,args){
 const tool=describe(id)
 validate(tool.input,args)
 return {id,permission:'local-compute',network:false,writes:false,checked:'schema',output:tool.output}
}
export async function dispatch(id,args){
 plan(id,args)
 const input=structuredClone(args)
 const tool=entries.get(id)
 const inputHash=await digest(input)
 const result=await tool.run(input)
 validate(tool.output,result,'output')
 const outputHash=await digest(result)
 return {result,receipt:{id,inputHash,outputHash,version:'signal-lab/1'}}
}

// Keep the clock provenance with the signal. Never put unapproved interpolations on a spectrum.
async function analyze({source,repair=false,maxGap,referenceColumn}){
 const steps=[]
 const use=async(id,args)=>{
  const {result,receipt}=await dispatch(id,args)
  steps.push(receipt)
  return result
 }
 requireValue(referenceColumn!==source.channel,'Choose a different column as the reference.')
 const {values:raw,times:original,columns,...clock}=await use('sensor.read',source)
 requireValue(raw.length>=16,'Use at least 16 samples for a chart. Smaller tables work in sensor.read.')
 const {sampleRate}=clock
 let times=original,before=raw
 if(!clock.uniform){
  requireValue(maxGap!==undefined,'Irregular timing. Set a maximum gap in seconds to allow interpolation or use spectrum.lomb_scargle.')
  const grid=await use('signal.resample',{values:raw,times:original,sampleRate,maxGap})
  const timing=await use('sensor.clock',{times:grid.times})
  requireValue(timing.uniform&&grid.values.length===raw.length,'Insufficient time precision. Subtract the start time first.')
  before=grid.values;times=grid.times
 }
 const {values,indices}=repair?await use('signal.hampel',{values:before,radius:4,threshold:5}):{values:before,indices:[]}
 const levels=await use('sensor.levels',{values})
 const input={values,sampleRate}
 const psd=await use('spectrum.psd',input)
 const {peaks}=await use('spectrum.peaks',{...input,count:6,relativeFloor:1e-5})
 const frameSize=Math.min(256,2**Math.max(3,Math.floor(Math.log2(values.length/4))))
 const map=await use('spectrum.spectrogram',{...input,frameSize,hopSize:frameSize/4})
 const report={times,before,values,indices,clock,interpolated:!clock.uniform,levels,psd,peaks,map,steps}
 if(referenceColumn!==undefined){
  const secondary=await use('sensor.read',{...source,channel:referenceColumn})
  let reference=secondary.values
  if(!clock.uniform){
   const grid=await use('signal.resample',{values:reference,times:secondary.times,sampleRate,maxGap})
   requireValue(grid.times.length===times.length&&grid.times.every((v,i)=>v===times[i]),'Reference alignment failed.')
   reference=grid.values
  }
  const ref=repair?await use('signal.hampel',{values:reference,radius:4,threshold:5}):{values:reference,indices:[]}
  const pairInput={...input,reference:ref.values}
  const coherence=await use('spectrum.coherence',{...pairInput,frameSize,hopSize:frameSize/2})
  const maxLag=Math.min(256,Math.floor(values.length/4))
  report.pair={referenceColumn,reference:ref.values,replaced:ref.indices,coherence,maxLag}
  if(levels.peakToPeak>0&&ref.values.some(v=>v!==ref.values[0]))
   report.pair.delay=await use('signal.delay',{...pairInput,maxLag})
 }
 return report
}
const {values,times,columns,...timing}=fields('sensor.read')
register({
 id:'lab.report',title:'Analyze a recording',
 description:'Analyze a CSV channel with an optional second, zero-based referenceColumn for lag and coherence. Check timing, optionally interpolate irregular data onto the mean-rate grid when maxGap (seconds) is supplied, optionally repair spikes, then measure levels, dominant frequencies and a spectrogram. Use at least 16 samples. Map times are relative to the start.',
 input:closed({source:describe('sensor.read').input,repair:boolean,referenceColumn:describe('sensor.read').input.properties.channel,
  maxGap:{...number,minimum:1e-12,maximum:2e12}},['repair','maxGap','referenceColumn']),
 output:closed({times,before:values,values,indices:fields('signal.hampel').indices,clock:closed(timing),interpolated:boolean,
  levels:describe('sensor.levels').output,psd:describe('spectrum.psd').output,peaks:fields('spectrum.peaks').peaks,
  map:describe('spectrum.spectrogram').output,steps:trail,
  pair:closed({referenceColumn:describe('sensor.read').input.properties.channel,reference:values,replaced:fields('signal.hampel').indices,
   coherence:describe('spectrum.coherence').output,maxLag:{type:'integer',minimum:1,maximum:256},delay:describe('signal.delay').output},['delay'])
 },['pair']),
 example:{source:{csv:'1\n0\n-1\n0\n'.repeat(8),channel:0,separator:'comma',header:false,sampleRate:32}},run:analyze
})
export const catalog=deepFreeze([...entries.keys()].map(describe))

// Static type and topological checks before any kernel runs. References may only
// address one entire declared result field of an earlier numbered step.
function compatible(from,to){
 return from.type===to.type?(to.type!=='array'||compatible(from.items,to.items)):
  from.type==='integer'&&to.type==='number'
}
function compile(steps){
 requireValue(Array.isArray(steps)&&steps.length>=1&&steps.length<=12,'Use 1–12 steps.')
 const outputs=[]
 return steps.map((s,i)=>{
  requireValue(plain(s)&&Object.keys(s).length===2&&own(s,'id')&&own(s,'args')&&plain(s.args),'Each step requires id and args.')
  const {input,output}=describe(s.id)
  const links=[]
  for(const k of input.required)requireValue(own(s.args,k),'Missing required step input.')
  for(const [k,v] of Object.entries(s.args)){
   requireValue(own(input.properties,k),'Unknown step input.')
   const target=input.properties[k]
   if(plain(v)&&own(v,'from')){
    requireValue(Object.keys(v).length===2&&Number.isInteger(v.from)&&v.from>=0&&v.from<i&&
     typeof v.field==='string'&&own(outputs[v.from],v.field),'Invalid step reference.')
    requireValue(compatible(outputs[v.from][v.field],target),'Incompatible step types.')
    links.push({k,from:v.from,field:v.field})
   }else validate(target,v,k)
  }
  outputs.push(output.properties)
  return {id:s.id,args:structuredClone(s.args),links}
 })
}
export async function workflow(steps){
 const program=compile(steps)
 const results=[],memo=new Map(),receipts=[],clocks=[]
 let bytes=0
 for(const {id,args,links} of program){
  for(const {k,from,field} of links){
   const r=results[from]
   args[k]=r[field]
  }
  plan(id,args)
  const clockByKey=Object.fromEntries(links.filter(l=>l.field==='values'||l.field==='before').map(l=>[l.k,clocks[l.from]]))
  const incoming=Object.values(clockByKey).filter(Boolean)
  if(['sensor.triaxial','signal.calibrate','signal.delay','spectrum.coherence'].includes(id)){
   for(const other of incoming.slice(1)){
    const first=incoming[0]
    requireValue(Math.abs(first.sampleRate/other.sampleRate-1)<=1e-6 &&
      (!first.times||!other.times||first.times.length===other.times.length&&first.times.every((v,i)=>v===other.times[i])),
      'Synchronize linked recordings before comparison.')
   }
  }
  for(const clock of incoming){
   if(id!=='signal.resample'&&own(args,'sampleRate')){
    requireValue(clock.uniform,'Regularize the recording before using a uniform sample rate.')
    requireValue(Math.abs(args.sampleRate/clock.sampleRate-1)<=1e-6,'Sample rate differs from linked recording.')
   }
   if(own(args,'times')&&clock.times)
    requireValue(args.times.length===clock.times.length&&args.times.every((v,i)=>v===clock.times[i]),'Timestamps differ from linked recording.')
  }
  const key=id+':'+await digest(args)
  const prior=memo.get(key)
  const {result,receipt}=prior??await dispatch(id,args)
  bytes+=new TextEncoder().encode(JSON.stringify(result)).length
  requireValue(bytes<=8_000_000,'Workflow exceeds 8 MB. Split the steps.')
  let clock=id==='signal.warp'?clockByKey.reference:clockByKey.values??incoming[0]
  if(!clock&&args.sampleRate&&result.values)clock={uniform:true,sampleRate:args.sampleRate}
  if(id==='sensor.read')clock=result
  if(id==='lab.report')clock={uniform:true,sampleRate:result.clock.sampleRate,times:result.times}
  if(id==='signal.resample')clock={uniform:true,sampleRate:args.sampleRate,times:result.times}
  if(id==='signal.integrate')clock={...entries.get('sensor.clock').run({times:args.times}),times:args.times}
  if(id==='signal.decimate')clock={uniform:true,sampleRate:result.sampleRate,times:clock?.times?.filter((_,i)=>i%args.factor===0)}
  clocks.push(clock)
  results.push(result)
  receipts.push({...receipt,reused:Boolean(prior)})
  if(!prior)memo.set(key,{result,receipt})
 }
 return {result:results.at(-1),receipts}
}
