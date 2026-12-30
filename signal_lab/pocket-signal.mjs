import {reportDocument} from './document.mjs'
import {strictJSON as parse} from './strict.mjs'
import {Worker,isMainThread,parentPort,workerData} from 'node:worker_threads'
import {once} from 'node:events'
import {catalog,plan,describe,dispatch,workflow} from './core.mjs'

const frameLimit=4_194_304
const line=x=>JSON.stringify(x)+'\n'
const send=async x=>{if(!process.stdout.write(line(x)))await once(process.stdout,'drain')}
const plain=v=>v!==null&&typeof v==='object'&&!Array.isArray(v)
const validId=x=>Number.isSafeInteger(x)||(typeof x==='string'&&x.length<=128)
async function input(arg){
 if(arg!==undefined&&arg!=='-'){
  if(Buffer.byteLength(arg)>frameLimit)throw Error('Input exceeds 4 MiB.')
  return parse(arg)
 }
 const data=[]
 let size=0
 for await(const part of process.stdin){
  size+=part.length
  if(size>frameLimit)throw Error('Input exceeds 4 MiB.')
  data.push(part)
 }
 return parse(Buffer.concat(data).toString('utf8'))
}
// Each host call has a fresh heap and deadline. Workers have no inherited env.
function task(job){
 const worker=new Worker(new URL(import.meta.url),{
  env:{},execArgv:[],workerData:job,resourceLimits:{maxOldGenerationSizeMb:128,maxYoungGenerationSizeMb:24}
 })
 let cancel
 const promise=new Promise(resolve=>{
  const finish=result=>{
   clearTimeout(timer)
   void worker.terminate()
   resolve(result)
  }
  const timer=setTimeout(()=>finish({error:'Calculation deadline exceeded.'}),10_000)
  cancel=()=>finish({error:'Cancelled.'})
  worker.once('message',finish)
  worker.once('error',()=>finish({error:'Worker failed.'}))
  worker.once('exit',()=>finish({error:'Worker stopped.'}))
 })
 return {promise,cancel}
}

async function cli([op,id,arg]){
 switch(op){
  case 'list': return send(catalog.map(({id,title,description})=>({id,title,description})))
  case 'describe': return send(describe(id))
  case 'example': return send(describe(id).example)
  case 'plan': return send(plan(id,await input(arg)))
  case 'document': {
   const reply=await task({op:'run',id:'lab.report',args:await input(id)}).promise
   if(reply.error)throw Error(reply.error)
   return send(reportDocument(reply.data))
  }
  case 'chain':
  case 'run': {
   const args=await input(op==='chain'?id:arg)
   const reply=await task({op,id,args}).promise
   if(reply.error)throw Error(reply.error)
   return send(reply.data)
  }
  case 'mcp': return serve()
  default: throw Error('Use list | describe ID | example ID | plan ID [JSON] | run ID [JSON] | chain [JSON] | document [JSON] | mcp. Omit JSON to read stdin.')
 }
}

const error=(id,code,message)=>send({jsonrpc:'2.0',id,error:{code,message}})
const success=(id,result)=>send({jsonrpc:'2.0',id,result})
const toolError=(id,text)=>success(id,{isError:true,content:[{type:'text',text}]})
const versions=['2025-11-25','2025-06-18','2025-03-26','2024-11-05']
const listing=catalog.map(({id:name,title,description,input:inputSchema})=>({
 name,title,description,inputSchema,
 annotations:{readOnlyHint:true,destructiveHint:false,idempotentHint:true,openWorldHint:false}
}))

async function serve(){
 const active=new Map()
 let state='new',version
 async function accept(text){
  let msg
  try{msg=parse(text)}catch{return error(null,-32700,'Invalid JSON.')}
  if(!plain(msg)||msg.jsonrpc!=='2.0'||typeof msg.method!=='string')return error(null,-32600,'Invalid request.')
  const {method,id,params={}}=msg
  if(id===undefined){
   if(method==='notifications/initialized'&&state==='starting')state='ready'
   if(method==='notifications/cancelled'&&validId(params?.requestId)){
    const job=active.get(params.requestId)
    if(job){active.delete(params.requestId);job.cancel()}
   }
   return
  }
  if(!validId(id))return error(null,-32600,'Invalid id.')
  if(active.has(id))return error(null,-32600,'Duplicate outstanding id.')
  if(!plain(params))return error(id,-32602,'Expected object parameters.')
  if(method==='ping')return success(id,{})
  if(method==='initialize'){
   if(state!=='new')return error(id,-32600,'Already initialized.')
   if(typeof params.protocolVersion!=='string'||!plain(params.capabilities)||!plain(params.clientInfo))
    return error(id,-32602,'Invalid initialization.')
   version=versions.includes(params.protocolVersion)?params.protocolVersion:versions[0]
   state='starting'
   return success(id,{protocolVersion:version,capabilities:{tools:{listChanged:false}},
    serverInfo:{name:'pocket-signal',version:'1.0.0'}})
  }
  if(state!=='ready')return error(id,-32002,'Complete initialization first.')
  if(method==='tools/list')return success(id,{tools:listing})
  if(method!=='tools/call')return error(id,-32601,'Method not found.')
  if(Object.keys(params).some(k=>!['name','arguments','_meta'].includes(k)))return error(id,-32602,'Invalid tool fields.')
  if(typeof params.name!=='string'||!plain(params.arguments??{})||params.arguments===null)
   return error(id,-32602,'Invalid tool request.')
  try{describe(params.name)}catch{return error(id,-32602,'Unknown tool.')}
  if(active.size>=3)return toolError(id,'Busy. Retry when another calculation finishes.')
  try{plan(params.name,params.arguments??{})}catch(e){return toolError(id,e.message)}
  let job
  try{job=task({op:'run',id:params.name,args:params.arguments??{}})}
  catch{return toolError(id,'Could not start a calculation worker.')}
  active.set(id,job)
  job.done=job.promise.then(async reply=>{
   if(active.get(id)!==job)return
   active.delete(id)
   if(reply.error)return toolError(id,reply.error)
   const content=[{type:'text',text:JSON.stringify(reply.data)}]
   return success(id,version>='2025-06-18'?{content,structuredContent:reply.data}:{content})
  })
 }
 // Drop oversized frames through the next LF and resume without allocating their contents.
 let parts=[],size=0
 for await(const buf of process.stdin){
  let start=0
  while(start<buf.length){
   const end=buf.indexOf(10,start)
   const chunk=buf.subarray(start,end<0?buf.length:end)
   size+=chunk.length
   if(size<=frameLimit)parts.push(chunk)
   if(end<0)break
   if(size>frameLimit)await error(null,-32600,'Frame exceeds 4 MiB.')
   else if(size)await accept(Buffer.concat(parts).toString('utf8'))
   parts=[];size=0;start=end+1
  }
 }
 if(size)await error(null,-32700,'Incomplete frame.')
 await Promise.all([...active.values()].map(v=>v.done))
}

if(!isMainThread){
 const {op,id,args}=workerData
 try{
  const data=op==='chain'?await workflow(args):await dispatch(id,args)
  parentPort.postMessage({data})
 }catch(e){parentPort.postMessage({error:e.message})}
}else{
 process.stdout.on('error',()=>process.exit(1))
 try{await cli(process.argv.slice(2))}catch(e){
  process.stderr.write(line({error:e.message}))
  process.exitCode=1
 }
}
