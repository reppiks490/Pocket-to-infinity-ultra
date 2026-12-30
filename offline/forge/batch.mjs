// One workflow template over caller-owned rows. A row can only fill argument values.
// No interpolation of tool names, selectors, expectations or execution policy.
import {check,hash} from '../engine.mjs'
import {pointer,verifyChain} from './composer.mjs'
import {operation,closed} from './mcp-schemas.mjs'
import {record,list,choice,integer,object} from './schema.mjs'

const job=record({steps:list(operation,1,8),rows:list(object,1,32),'retries?':integer(0,2),
 'failure?':choice('continue','stop'),'timeoutMs?':integer(500,180000)})
export const batchSchema=closed({mode:choice('plan','execute','verify'),job,checkpoint:object},['mode','job'])
export const batchTool={name:'offline.batch',description:'Plan, run or verify a local workflow across up to 32 rows. Use {"$row":"/field"} only inside step args. Resume from your checkpoint with the same job. Only verified successes can be reused.',inputSchema:batchSchema}
const bytes=x=>new TextEncoder().encode(JSON.stringify(x)).length
function requireThat(ok,why){if(!ok)throw Error(why)}
function bind(args,row,budget){
 if(!args||typeof args!=='object')return args
 if(Array.isArray(args))return args.map(x=>bind(x,row,budget))
 if(Object.hasOwn(args,'$literal')||Object.hasOwn(args,'$ref'))return args
 if(Object.hasOwn(args,'$row')){
  requireThat(Object.keys(args).length===1&&typeof args.$row==='string','Use one JSON pointer per row field')
  const value=pointer(row,args.$row)
  budget.left-=bytes(value)
  requireThat(budget.left>=0,'Expanded row data exceeds 4 MB')
  // Cells may themselves contain text or objects resembling workflow references.
  return {$literal:value}
 }
 return Object.fromEntries(Object.entries(args).map(([k,v])=>[k,bind(v,row,budget)]))
}
async function prepare(j,runtime){
 check(j,job)
 requireThat(j.steps.length*j.rows.length<=128,'At most 128 step instances per batch')
 requireThat(bytes(j)<=1000000&&bytes(j.steps)<=100000,'Keep the job under 1 MB and the template under 100 KB')
 const budget={left:4000000},seen=new Map(),runs=[]
 let index=0
 for(const row of j.rows){
  const input={steps:j.steps.map(step=>({...step,args:bind(step.args,row,budget)})),retries:j.retries??0,timeoutMs:j.timeoutMs??90000}
  const plan=runtime.workflow.plan(input)
  const fingerprint=await hash(input)
  const source=seen.get(fingerprint)??index
  if(source===index)seen.set(fingerprint,index)
  runs.push({index,source,input,plan,fingerprint})
  index++
 }
 const used=[...new Set(runs[0].plan.steps.map(x=>x.pack+'.bin'))].sort()
 const components=Object.fromEntries(used.map(k=>[k,runtime.hashes[k]]))
 requireThat(used.every(k=>/^[0-9a-f]{64}$/.test(components[k])),'Missing component digest')
 const plan={status:'PREFLIGHTED',dispatches:0,job_sha256:await hash({j,components}),rows:runs.length,
  distinct:seen.size,steps:runs[0].plan.steps,components,maximumDispatches:seen.size*j.steps.length*(1+(j.retries??0)),
  timeoutMs:j.timeoutMs??90000,failure:j.failure??'stop'}
 return {plan,runs}
}

async function seal(plan,results,reason){
 const successful=results.filter(x=>x.status==='EXECUTED').length
 const failed=results.length-successful
 const pending=plan.rows-results.length
 const status=reason?'STOPPED':failed?'PARTIAL':'EXECUTED'
 const body={job_sha256:plan.job_sha256,status,reason,successful,failed,pending,results}
 return {...body,checkpoint_sha256:await hash(body)}
}
const statuses=new Set(['INPUT_INVALID','REFERENCE_INVALID','EXECUTION_FAILED','DISPATCH_FAILED','RECEIPT_INVALID',
 'BUDGET_EXCEEDED','CANCELLED','DEADLINE_EXCEEDED','EXPECTATION_FAILED','CHECK_FAILED','OUTPUT_INVALID'])
const stopReasons=new Set(['ROW_FAILED','CANCELLED','DEADLINE_EXCEEDED','OUTPUT_LIMIT',null])
async function inspect(cp,plan,runs,runtime){
 requireThat(bytes(cp)<=9000000&&Array.isArray(cp.results)&&cp.results.length<=runs.length,'Invalid checkpoint')
 const {checkpoint_sha256,...body}=cp
 requireThat(await hash(body)===checkpoint_sha256&&plan.job_sha256===cp.job_sha256,'Checkpoint does not match this job and build')
 requireThat(stopReasons.has(cp.reason)&&(!cp.reason?cp.results.length===runs.length:true),'Invalid checkpoint status')
 const cache=new Map()
 for(const [i,row] of cp.results.entries()){
  const item=runs[i]
  requireThat(row.index===i&&row.input_sha256===item.fingerprint,'Row order or input changed')
  if(row.status==='EXECUTED'){
   if(Object.hasOwn(row,'reused')){
    requireThat(row.reused===item.source&&row.reused<i&&cache.has(item.source)&&!Object.hasOwn(row,'response'),'Invalid duplicate link')
   }else{
    requireThat(item.source===i,'Duplicate result must reference its source')
    await verifyChain(row.response,item.input,runtime.tools,runtime.hashes)
    cache.set(i,row)
   }
  }else{
   requireThat(row.status==='FAILED'&&statuses.has(row.error_code)&&!Object.hasOwn(row,'response')&&!Object.hasOwn(row,'reused'),'Invalid failed row')
  }
 }
 const check=await seal(plan,cp.results,cp.reason)
 requireThat(check.checkpoint_sha256===cp.checkpoint_sha256,'Incorrect checkpoint totals')
 return cache
}
export async function batch(request,runtime,{signal,progress}={}){
 check(request,batchSchema)
 const {job:j,mode,checkpoint}=structuredClone(request)
 requireThat(mode!=='verify'||checkpoint,'Supply the checkpoint to verify')
 const {plan,runs}=await prepare(j,runtime)
 const cache=checkpoint?await inspect(checkpoint,plan,runs,runtime):new Map()
 if(mode==='verify')return {status:'VERIFIED',job_sha256:plan.job_sha256,checkpoint_sha256:checkpoint.checkpoint_sha256,verifiedExecutions:cache.size,dispatches:0}
 if(mode==='plan')return {...plan,verifiedExecutions:cache.size}
 const results=[],failed=new Map()
 const clock=new AbortController(),cancel=()=>clock.abort('CANCELLED')
 const timer=setTimeout(()=>clock.abort('DEADLINE_EXCEEDED'),plan.timeoutMs)
 signal?.addEventListener('abort',cancel,{once:true})
 if(signal?.aborted)cancel()
 let reason=null,remaining=8000000
 try{
  for(const item of runs){
   if(clock.signal.aborted){reason=clock.signal.reason;break}
   const {index,source,input,fingerprint}=item
   let row={index,input_sha256:fingerprint,status:'EXECUTED'}
   if(cache.has(source)){
    if(index===source)row=cache.get(source)
    else row.reused=source
   }else if(failed.has(source)){
    row.status='FAILED';row.error_code=failed.get(source)
   }else{
    const response=await runtime.workflow.run(input,{signal:clock.signal})
    if(clock.signal.aborted){reason=clock.signal.reason;break}
    if(response.status==='EXECUTED'){
     await verifyChain(response,input,runtime.tools,runtime.hashes)
     row.response=response
     cache.set(index,row)
    }else{
     row.status='FAILED'
     row.error_code=statuses.has(response.error_code)?response.error_code:'EXECUTION_FAILED'
     failed.set(source,row.error_code)
    }
   }
   remaining-=bytes(row)
   if(remaining<0){reason='OUTPUT_LIMIT';break}
   results.push(row)
   progress?.({completed:index+1,total:runs.length,status:row.status})
   if(row.status==='FAILED'&&plan.failure==='stop'){reason='ROW_FAILED';break}
  }
  return await seal(plan,results,reason)
 }finally{clearTimeout(timer);signal?.removeEventListener('abort',cancel)}
}
