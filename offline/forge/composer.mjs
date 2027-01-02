// Shared workflow contracts. No arbitrary code, ambient host tools or URL interpretation.
import {check,hash,canonical} from '../engine.mjs'
const MiB=1024*1024
const names=/^[a-z][a-z0-9_-]{0,31}$/,identifiers=/^[a-z][a-z0-9_.-]{1,95}$/
const blocked=k=>['prototype','constructor','__proto__'].includes(k)
const safeRecord=v=>v!==null&&typeof v==='object'&&!Array.isArray(v)&&[null,Object.prototype].includes(Object.getPrototypeOf(v))
const requireThat=(ok,detail,code='INPUT_INVALID')=>{if(!ok)throw Object.assign(Error(detail),{code})}
const size=x=>new TextEncoder().encode(JSON.stringify(x)).length
const types=s=>s?.type?[s.type].flat():[]
const uint=(n,lo,hi)=>Number.isSafeInteger(n)&&n>=lo&&n<=hi
const keys=(o,fields,name)=>{
 requireThat(safeRecord(o),name+' must be an object')
 for(const k of Object.keys(o))requireThat(fields.includes(k),'Unknown field on '+name)
}
const allowed=t=>t&&identifiers.test(t.id)&&t.permission==='local_compute'&&/^[a-z][a-z0-9_]{1,31}$/.test(t.pack)&&!['python','lua'].includes(t.pack)
const digest=/^[a-f0-9]{64}$/
function tokens(pointer){
 requireThat(typeof pointer==='string'&&pointer.length<=512&&(!pointer||pointer.startsWith('/')),'Expected a bounded JSON Pointer')
 if(!pointer)return []
 return pointer.slice(1).split('/').map(part=>{
  requireThat(!/~(?![01])/.test(part),'Invalid JSON Pointer escape')
  const k=part.replace(/~1/g,'/').replace(/~0/g,'~')
  requireThat(!blocked(k),'Reserved pointer token')
  return k
 })
}
function arrayIndex(k){
 requireThat(/^(0|[1-9][0-9]*)$/.test(k)&&Number.isSafeInteger(Number(k)),'Invalid array index')
 return Number(k)
}
export function pointer(x,path){
 let cur=x
 for(const k of tokens(path)){
  if(Array.isArray(cur))arrayIndex(k)
  requireThat(cur!==null&&typeof cur==='object'&&Object.hasOwn(cur,k),'The referenced value is missing','REFERENCE_INVALID')
  cur=cur[k]
 }
 return cur
}
const envelope=tool=>({type:'object',additionalProperties:false,properties:{
 result:tool.output||{},route:{type:'string'},status:{type:'string'},input_sha256:{type:'string'},
 result_sha256:{type:'string'},file_sha256:{type:'string'},bytes:{type:'integer'},request_id:{type:'string'},
 started_at:{type:'string'},finished_at:{type:'string'},duration_ms:{type:'number'},mode:{type:'string'},offline:{type:'boolean'},
 permission:{type:'string'},attempt_count:{type:'integer'},retry_count:{type:'integer'},pack:{type:'string'},
 validated_output:{type:'boolean'},input_source:{type:'string'}
}})
function outputAt(tool,path){
 let s=envelope(tool)
 for(const k of tokens(path)){
  const known=types(s)
  if(!known.length)return {}
  if(known.includes('array')){
   const i=arrayIndex(k)
   requireThat(s.maxItems===undefined||i<s.maxItems,'Array index exceeds declared output')
   s=s.prefixItems?.[i]||s.items||{}
  }else if(known.includes('object')){
   const found=Object.hasOwn(s.properties||{},k)
   requireThat(found||s.additionalProperties!==false,'Reference is outside declared output')
   s=found?s.properties[k]:{}
  }else throw Error('Cannot index a scalar output')
 }
 return s
}
function compatible(actual,expected){
 const a=types(actual),e=types(expected)
 return !a.length||!e.length||a.some(t=>e.includes(t)||t==='integer'&&e.includes('number')||t==='number'&&e.includes('integer'))
}
function walk(x,s,ctx,path,depth=0){
 requireThat(depth<=40,'Workflow arguments exceed the nesting limit')
 if(safeRecord(x)&&Object.hasOwn(x,'$ref')){
  keys(x,['$ref','pointer'],'reference')
  const source=ctx.byName.get(x.$ref)
  requireThat(source&&typeof x.$ref==='string','Reference must name a prior workflow step')
  const p=x.pointer===undefined?'':x.pointer
  const result=outputAt(source,p)
  requireThat(compatible(result,s),'Input and output type mismatch at '+path)
  requireThat(ctx.bindings.length<128,'Too many references in one step')
  ctx.bindings.push({from:x.$ref,pointer:p,to:path,checked:!!(s.type&&result.type)})
  if(ctx.prior){
   const value=pointer(ctx.prior.get(x.$ref),p)
   ctx.bytes+=size(value)
   requireThat(ctx.bytes<=16000000,'Resolved input exceeds 16 MB','BUDGET_EXCEEDED')
   return value
  }
  return null
 }
 if(safeRecord(x)&&Object.hasOwn(x,'$literal')){
  keys(x,['$literal'],'literal')
  check(x.$literal,s,path)
  return x.$literal
 }
 if(Array.isArray(x)){
  check(x,{...s,items:undefined,prefixItems:undefined},path)
  return x.map((v,i)=>walk(v,s.prefixItems?.[i]||s.items||{},ctx,path+'/'+i,depth+1))
 }
 if(safeRecord(x)){
  if(s.type)requireThat(types(s).includes('object'),path+' expected '+s.type)
  for(const k of s.required||[])requireThat(Object.hasOwn(x,k),path+' missing '+k)
  const result={}
  for(const [k,v] of Object.entries(x)){
   requireThat(!blocked(k),'Reserved argument property')
   const found=Object.hasOwn(s.properties||{},k)
   requireThat(found||s.additionalProperties!==false,'Unknown argument at '+path)
   result[k]=walk(v,found?s.properties[k]:{},ctx,path+'/'+k.replaceAll('~','~0').replaceAll('/','~1'),depth+1)
  }
  return result
 }
 check(x,s,path)
 return x
}
function expectation(e,t){
 keys(e,['pointer','op','value','tolerance'],'expectation')
 requireThat(['exists','nonempty','equals','near','range','length'].includes(e.op),'Invalid expectation operator')
 requireThat(typeof e.pointer==='string'&&/^\/result(?:\/|$)/.test(e.pointer),'Expectations need a result pointer')
 outputAt(t,e.pointer)
 if(['exists','nonempty'].includes(e.op))requireThat(!Object.hasOwn(e,'value'),'Unexpected expectation value')
 else requireThat(Object.hasOwn(e,'value')&&size(e.value)<=65536,'Expected a bounded comparison value')
 if(e.op==='near')requireThat(Number.isFinite(e.value)&&Number.isFinite(e.tolerance)&&e.tolerance>=0,'Expected numeric target and nonnegative tolerance')
 else requireThat(!Object.hasOwn(e,'tolerance'),'Only near comparisons use a tolerance')
 if(e.op==='range')requireThat(Array.isArray(e.value)&&e.value.length===2&&e.value.every(Number.isFinite)&&e.value[0]<=e.value[1],'Invalid range')
 if(e.op==='length')requireThat(uint(e.value,0,16000000),'Invalid expected length')
}
function validateResult(receipt,checks){
 for(const e of checks||[]){
  let v
  try{v=pointer(receipt,e.pointer)}catch{requireThat(false,'Result does not contain the expected field','EXPECTATION_FAILED')}
  const match=e.op==='exists'||(e.op==='equals'&&canonical(v)===canonical(e.value))||
   (e.op==='near'&&Number.isFinite(v)&&Math.abs(v-e.value)<=e.tolerance)||
   (e.op==='range'&&Number.isFinite(v)&&v>=e.value[0]&&v<=e.value[1])||
   (e.op==='length'&&(typeof v==='string'||Array.isArray(v))&&v.length===e.value)||
   (e.op==='nonempty'&&(typeof v==='string'?v.trim().length:Array.isArray(v)?v.length:safeRecord(v)?Object.keys(v).length:false))
  requireThat(match,'Result failed a '+e.op+' check','EXPECTATION_FAILED')
 }
}
export function preflight(input,tools,externalOutput=undefined){
 keys(input,['steps','retries','timeoutMs','idempotencyKey'],'workflow')
 requireThat(Array.isArray(input.steps)&&uint(input.steps.length,1,32),'Workflow must contain 1 to 32 steps')
 requireThat(input.retries===undefined||uint(input.retries,0,2),'Retries must be between 0 and 2')
 requireThat(input.timeoutMs===undefined||uint(input.timeoutMs,100,180000),'Workflow timeout must be 100 to 180000 ms')
 requireThat(input.idempotencyKey===undefined||typeof input.idempotencyKey==='string'&&/^[A-Za-z0-9_.:-]{1,96}$/.test(input.idempotencyKey),'Invalid idempotency key')
 check(input)
 requireThat(size(input)<=16000000,'Workflow exceeds 16 MB')
 const index=new Map(tools.map(t=>[t.id,t])),byName=new Map(),steps=[]
 // Optional preflight schema for an approved upstream result. No handler or permission is added.
 if(externalOutput)byName.set('public',{output:externalOutput})
 for(const step of input.steps){
  keys(step,['name','tool','args','expect'],'workflow step')
  requireThat(typeof step.name==='string'&&names.test(step.name)&&!blocked(step.name),'Invalid step name')
  requireThat(!byName.has(step.name),'Duplicate step name')
  const t=index.get(step.tool)
  requireThat(allowed(t),'Unavailable tool or permission mismatch')
  requireThat(safeRecord(step.args),'Step needs an args object')
  if(step.expect!==undefined){
   requireThat(Array.isArray(step.expect)&&step.expect.length<=24,'Use up to 24 expectations')
   step.expect.forEach(e=>expectation(e,t))
  }
  const ctx={byName,bindings:[],bytes:0}
  walk(step.args,t.input,ctx,'')
  steps.push({name:step.name,tool:t.id,pack:t.pack,permission:t.permission,
   depends_on:[...new Set(ctx.bindings.map(b=>b.from))],bindings:ctx.bindings,
   input_source:t.inputSource,output_schema:!!t.output,checks:step.expect?.length||0})
  byName.set(step.name,t)
 }
 return {status:'PREFLIGHTED',dispatches:0,steps,retries:input.retries??0,timeout_ms:input.timeoutMs??90000}
}
export async function checkPlanReceipt(r,t,args){
 const ok=x=>requireThat(x,'The local plan receipt could not be verified','RECEIPT_INVALID')
 ok(safeRecord(r)&&r.offline===true&&r.pack===t.pack&&r.route===t.id&&r.permission==='local_compute'&&r.mode==='plan')
 ok(r.status==='SHAPE_CHECKED'&&typeof r.request_id==='string'&&r.request_id.length>0&&r.attempt_count===0&&r.retry_count===0)
 ok(!['result','result_sha256','validated_output','file_sha256','bytes'].some(k=>Object.hasOwn(r,k)))
 ok(digest.test(r.input_sha256)&&await hash(args)===r.input_sha256)
 check(args,t.input||{},'input')
 return true
}
export async function checkReceipt(r,t,args){
 const ok=(x)=>requireThat(x,'The local receipt could not be verified','RECEIPT_INVALID')
 ok(safeRecord(r)&&r.offline===true&&r.pack===t.pack&&r.route===t.id&&r.permission==='local_compute'&&r.mode==='execute')
 ok(r.status==='EXECUTED'&&typeof r.request_id==='string'&&r.request_id.length>0&&r.attempt_count===1&&r.retry_count===0&&r.validated_output===!!t.output)
 ok(digest.test(r.input_sha256)&&await hash(args)===r.input_sha256)
 check(r.result,t.output||{},'output')
 ok(digest.test(r.result_sha256)&&await hash(r.result)===r.result_sha256)
 if(r.result?.file){
  const f=r.result.file
  ok(safeRecord(f)&&typeof f.base64==='string'&&typeof f.mime==='string'&&typeof f.name==='string'&&f.name.length>0&&f.name.length<=180&&!/[\\/\x00-\x1f]/.test(f.name)&&!['.','..'].includes(f.name))
  const raw=atob(f.base64)
  ok(raw.length===r.bytes&&btoa(raw)===f.base64&&digest.test(r.file_sha256))
  ok(await hash(Uint8Array.from(raw,c=>c.charCodeAt(0)))===r.file_sha256)
 }else ok(!Object.hasOwn(r,'file_sha256')&&!Object.hasOwn(r,'bytes'))
 return true
}
const binding=(tool,hashes)=>{
 const h=hashes[tool.pack+'.bin']
 requireThat(digest.test(h),'No verified local component digest','MISSING_COMPONENT')
 return h
}
function resolve(step,t,byName,prior){
 const ctx={byName,prior,bindings:[],bytes:0}
 const args=walk(step.args,t.input,ctx,'')
 check(args,t.input)
 requireThat(size(args)<=16000000,'Step exceeds input budget','BUDGET_EXCEEDED')
 return structuredClone(args)
}
async function link(previous,item){
 const {chain_sha256,receipt,...meta}=item
 const {result,...details}=receipt
 return hash({previous,meta,receipt:details})
}
export async function verifyChain(response,input,tools,hashes){
 const plan=preflight(input,tools),index=new Map(tools.map(t=>[t.id,t])),byName=new Map(),prior=new Map()
 const ok=v=>requireThat(v,'Workflow receipt chain mismatch','RECEIPT_INVALID')
 ok(response.status==='EXECUTED'&&response.steps?.length===plan.steps.length)
 let previous=await hash(input)
 ok(previous===response.request_sha256)
 for(let i=0;i<input.steps.length;i++){
  const step=input.steps[i],item=response.steps[i],t=index.get(step.tool)
  ok(item.tool===step.tool&&item.name===step.name&&item.bundle_sha256===binding(t,hashes))
  ok(item.checked===plan.steps[i].checks&&uint(item.dispatch_retries,0,plan.retries))
  const args=resolve(step,t,byName,prior)
  await checkReceipt(item.receipt,t,args)
  validateResult(item.receipt,step.expect)
  ok(await link(previous,item)===item.chain_sha256)
  previous=item.chain_sha256;prior.set(step.name,item.receipt);byName.set(step.name,t)
 }
 ok(previous===response.chain_sha256)
 return true
}
const transient=new Set(['EAGAIN','EMFILE','ENFILE','EBUSY','ASSET_TEMPORARY'])
const abortError=controller=>Object.assign(Error('Workflow interrupted'),{code:controller.signal.reason==='timeout'?'DEADLINE_EXCEEDED':'CANCELLED'})
async function raceAbort(task,controller){
 if(controller.signal.aborted)throw abortError(controller)
 let interrupt
 const cancelled=new Promise((_,reject)=>{interrupt=()=>reject(abortError(controller));controller.signal.addEventListener('abort',interrupt,{once:true})})
 try{return await Promise.race([cancelled,task()])}
 finally{controller.signal.removeEventListener('abort',interrupt)}
}
function pause(ms,signal){
 return new Promise(resolve=>{
  const timer=setTimeout(done,ms)
  function done(){clearTimeout(timer);signal.removeEventListener('abort',done);resolve()}
  signal.addEventListener('abort',done,{once:true})
 })
}
function errorReceipt(code,t,attempted){
 return {route:t.id,pack:t.pack,offline:true,permission:'local_compute',mode:'execute',
  status:'FAILED',error_code:code,dispatch_started:attempted}
}
async function execute(ctx,input,request_sha256,plan,signal){
 const {index,hashes,invoke}=ctx,byName=new Map(),prior=new Map(),steps=[]
 let previous=request_sha256,outputBytes=0
 const start=Date.now(),controller=new AbortController(),cancel=()=>controller.abort('cancelled')
 const timer=setTimeout(()=>controller.abort('timeout'),plan.timeout_ms)
 signal?.addEventListener('abort',cancel,{once:true})
 if(signal?.aborted)cancel()
 const active=()=>{
  if(Date.now()-start>=plan.timeout_ms)controller.abort('timeout')
  if(controller.signal.aborted)throw abortError(controller)
 }
 try{
  for(const step of input.steps){
   const t=index.get(step.tool),name=step.name,bundle_sha256=binding(t,hashes)
   let dispatch_retries=0,started=false,r,code
   try{
    active()
    let args
    try{args=resolve(step,t,byName,prior)}
    catch(e){throw Object.assign(Error('Bound arguments refused'),{code:e.code==='BUDGET_EXCEEDED'?e.code:'REFERENCE_INVALID'})}
    for(;;){
     active()
     started=true
     try{
      r=await raceAbort(()=>invoke(t,{id:t.id,mode:'execute',args:structuredClone(args)},{signal:controller.signal}),controller)
      break
     }catch(e){
      active()
      if(e.beforeDispatch===true)started=false
      if(started||dispatch_retries>=plan.retries||!transient.has(e.code))throw Object.assign(Error('Local dispatch failed'),{code:'DISPATCH_FAILED'})
      await pause(20*2**dispatch_retries++,controller.signal)
     }
    }
    active()
    if(['REFUSED','FAILED'].includes(r?.status)){
     requireThat(r.route===t.id&&r.pack===t.pack&&r.offline===true&&!Object.hasOwn(r,'result')&&!Object.hasOwn(r,'result_sha256'),'Unverified refusal','RECEIPT_INVALID')
     // Do not include arbitrary input or exception text in a workflow failure.
     code=r.status==='REFUSED'?'INPUT_INVALID':'EXECUTION_FAILED'
     r={...errorReceipt(code,t,started),status:r.status,attempt_count:r.attempt_count}
    }else{
     try{await checkReceipt(r,t,args)}catch{requireThat(false,'Unverified result','RECEIPT_INVALID')}
     validateResult(r,step.expect)
     active()
     outputBytes+=size(r)+512
     requireThat(outputBytes<=18*MiB,'Workflow result budget exhausted','BUDGET_EXCEEDED')
    }
   }catch(e){
    code=e.code||'DISPATCH_FAILED'
    r=errorReceipt(code,t,started)
   }
   const item={name,tool:t.id,bundle_sha256,dispatch_retries,checked:code?0:step.expect?.length||0,receipt:r}
   item.chain_sha256=await link(previous,item)
   previous=item.chain_sha256;steps.push(item)
   if(code)return {request_sha256,chain_sha256:previous,steps,status:'STOPPED',failed_step:name,error_code:code}
   prior.set(name,r);byName.set(name,t)
  }
  return {request_sha256,chain_sha256:previous,steps,status:'EXECUTED'}
 }finally{
  clearTimeout(timer)
  signal?.removeEventListener('abort',cancel)
 }
}
export function compose({tools,hashes,invoke}){
 const index=new Map(tools.map(t=>[t.id,t])),entries=new Map()
 requireThat(index.size===tools.length,'Duplicate local tool')
 requireThat(typeof invoke==='function','Supply a local transport')
 const ctx={tools,index,hashes,invoke}
 const removeOld=()=>{
  const now=Date.now()
  for(const [k,row] of entries)if(row.until&&row.until<=now)entries.delete(k)
 }
 async function run(input,{signal}={}){
  if(signal?.aborted)throw abortError({signal})
  const plan=preflight(input,tools)
  for(const step of plan.steps)binding(index.get(step.tool),hashes)
  const snapshot=structuredClone(input),key=snapshot.idempotencyKey,fingerprint=await hash(snapshot)
  if(signal?.aborted)throw abortError({signal})
  if(!key)return execute(ctx,snapshot,fingerprint,plan,signal)
  removeOld()
  const stored=entries.get(key)
  if(stored){
   requireThat(stored.digest===fingerprint,'Idempotency key belongs to different work','KEY_CONFLICT')
   requireThat(stored.pending||stored.value,'Response too large to replay. Use a new idempotency key for an explicit rerun.','REPLAY_TOO_LARGE')
   // A replay has an independent caller and cancellation signal.
   const pending=stored.pending
   const value=pending?(signal?await raceAbort(()=>pending,{signal}):await pending):stored.value
   if(signal?.aborted)throw abortError({signal})
   return {...structuredClone(value),replayed:true}
  }
  requireThat(entries.size<128,'Session request limit. Retry after expiry.','BUSY')
  const entry={digest:fingerprint}
  entries.set(key,entry)
  entry.pending=execute(ctx,snapshot,fingerprint,plan,signal)
  try{
   const result=await entry.pending
   const n=size(result)
   if(n+Array.from(entries.values()).reduce((s,r)=>s+(r.bytes||0),0)<=24*MiB){
    entry.value=structuredClone(result);entry.bytes=n
   }
   return result
  }catch(e){entries.delete(key);throw e}
  finally{entry.until=Date.now()+300000;delete entry.pending}
 }
 return {run,plan:input=>preflight(input,tools),forget:()=>{for(const [k,r] of entries)if(!r.pending)entries.delete(k)}}
}
