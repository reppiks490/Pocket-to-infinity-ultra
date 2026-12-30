// Only these first-party modules can register operations. Never load files from a registry row.
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {isMainThread, parentPort, Worker, workerData} from 'node:worker_threads'
import {create,check,hash} from './engine.mjs'
import {createGuide,briefSchema} from './forge/guide.mjs'
import {compose,checkReceipt,checkPlanReceipt,verifyChain} from './forge/composer.mjs'
import {batch,batchTool} from './forge/batch.mjs'
import {closed,workflowMcp,exactID} from './forge/mcp-schemas.mjs'
import {register as calculus} from './forge/packs/calculus.mjs'
import {register as logistics} from './forge/packs/logistics.mjs'
import {register as reconcile} from './forge/packs/reconcile.mjs'
import {register as stroke} from './forge/packs/stroke.mjs'
import {register as synthesis} from './forge/packs/synthesis.mjs'
import {register as validation} from './forge/packs/validation.mjs'

globalThis.fetch=()=>{throw Error('Offline only')}
const modules={calculus,logistics,reconcile,stroke,synthesis,validation}
const sources=['engine','runtime','host',...[
 'batch','calculus','composer','curve','expression','guide','logistics-checks','logistics-flow',
 'logistics-planning','logistics-routing','mcp-schemas','office','penfiles','reconcile-core','schema',
 'synthesis','vector',...Object.keys(modules).map(p=>'packs/'+p)
].map(f=>'forge/'+f)].map(f=>f+'.mjs')
const files=Object.fromEntries(sources.map(f=>[f,createHash('sha256').update(readFileSync(new URL(f,import.meta.url))).digest('hex')]))
const digest=await hash(files)
const hashes={}, packs=new Map(),tools=[]
for(const [pack,register] of Object.entries(modules)){
 const component=create(add=>register(t=>add({...t,id:'ultra.'+t.id})),pack)
 packs.set(pack,component)
 hashes[pack+'.bin']=await hash({digest,pack})
 tools.push(...await component.call({mode:'list'}))
}
const byId=new Map(tools.map(t=>[t.id,t]))
if(tools.length!==byId.size||tools.some(t=>t.permission!=='local_compute'||!t.output))throw Error('Invalid component inventory')
const inventory=tools.map(({id,title,pack})=>({id,title,pack}))
export const catalog={digest,files,tools:inventory,inventory_digest:await hash(inventory)}

if(!isMainThread){
 const {request,expected}=workerData
 if(expected!==digest)throw Error('Runtime changed during dispatch')
 const t=byId.get(request.id)
 parentPort.postMessage(await packs.get(t.pack).call(request))
}
function invoke(t,request,{signal}={}){
 if(signal?.aborted)return Promise.reject(Object.assign(Error('Cancelled'),{code:'CANCELLED'}))
 return new Promise((resolve,reject)=>{
  let worker
  try{
   worker=new Worker(new URL(import.meta.url),{workerData:{request,expected:digest},resourceLimits:{maxOldGenerationSizeMb:128}})
  }catch(error){error.beforeDispatch=true;reject(error);return}
  const done=(err,data)=>{
   clearTimeout(timer)
   signal?.removeEventListener('abort',cancel)
   worker.terminate().catch(()=>{})
   if(err)reject(Object.assign(Error('Local worker stopped'),{code:err}))
   else resolve(data)
  }
  const timer=setTimeout(()=>done('DEADLINE_EXCEEDED'),30000)
  const cancel=()=>done('CANCELLED')
  signal?.addEventListener('abort',cancel,{once:true})
  worker.once('error',()=>done('EXECUTION_FAILED'))
  worker.once('message',data=>done(null,data))
  worker.once('exit',()=>{clearTimeout(timer);signal?.removeEventListener('abort',cancel);reject(Error('Worker exited'))})
 })
}
const guide=createGuide(tools)
const workflow=compose({tools,hashes,invoke})
const api={tools,hashes,workflow}
const callSchema=closed({id:exactID,mode:{type:'string',enum:['plan','execute']},args:{type:'object'}})
export const gateways=[
 {name:'offline.find',description:'Rank local tool IDs, required inputs and output fields. Never dispatches. Set maxBytes for a compact answer.',inputSchema:briefSchema},
 {name:'offline.describe',description:'Read a local input/output contract and runnable example.',inputSchema:closed({id:exactID})},
 {name:'offline.call',description:'Validate or execute one local calculation. No venv, registry or external access.',inputSchema:callSchema},
 ...workflowMcp,batchTool
]
export async function dispatch(name,args,options={}){
 const gateway=gateways.find(g=>g.name===name)
 if(!gateway)throw Error('Unavailable gateway')
 check(args,gateway.inputSchema)
 if(name==='offline.find')return args.maxBytes===undefined?guide.suggest(args):guide.compact(args)
 if(name==='offline.batch')return batch(args,api,options)
 if(name==='offline.verify_workflow'){
  await verifyChain(args.response,args.workflow,tools,hashes)
  return {status:'VERIFIED',dispatches:0,chain_sha256:args.response.chain_sha256}
 }
 if(name==='offline.workflow'){
  if(args.mode==='plan')return workflow.plan(args.workflow)
  const result=await workflow.run(args.workflow,options)
  if(result.status==='EXECUTED')await verifyChain(result,args.workflow,tools,hashes)
  return result
 }
 const t=byId.get(args.id)
 if(!t)throw Error('Unknown local tool')
 if(name==='offline.describe')return {...t,example:await packs.get(t.pack).call({id:t.id,mode:'example'})}
 const r=await invoke(t,args,options)
 if(r.status==='EXECUTED'||r.status==='SHAPE_CHECKED'){
  if(args.mode==='execute')await checkReceipt(r,t,args.args)
  else await checkPlanReceipt(r,t,args.args)
 }else if(!['STOPPED','FAILED','REFUSED','PARTIAL'].includes(r.status)){
  throw Object.assign(Error('Unrecognized worker receipt status'),{code:'RECEIPT_INVALID'})
 }
 return {...r,bundle_sha256:hashes[t.pack+'.bin']}
}
