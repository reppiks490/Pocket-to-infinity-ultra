import {reportDocument} from './document.mjs'
import {strictJSON as parse} from './strict.mjs'
import {isMainThread,parentPort,workerData} from 'node:worker_threads'
import {send,serve,task} from './stdio.mjs'
import {catalog,plan,describe,dispatch,workflow} from './core.mjs'

const frameLimit=4_194_304
const line=x=>JSON.stringify(x)+'\n'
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
async function cli([op,id,arg]){
 switch(op){
  case 'list': return send(catalog.map(({id,title,description})=>({id,title,description})))
  case 'describe': return send(describe(id))
  case 'example': return send(describe(id).example)
  case 'plan': return send(plan(id,await input(arg)))
  case 'document': {
   const reply=await task(import.meta.url,{op:'run',id:'lab.report',args:await input(id)}).promise
   if(reply.error)throw Error(reply.error)
   return send(reportDocument(reply.data))
  }
  case 'chain':
  case 'run': {
   const args=await input(op==='chain'?id:arg)
   const reply=await task(import.meta.url,{op,id,args}).promise
   if(reply.error)throw Error(reply.error)
   return send(reply.data)
  }
  case 'mcp': return serve({name:'pocket-signal',listing,describe,plan,url:import.meta.url})
  default: throw Error('Use list | describe ID | example ID | plan ID [JSON] | run ID [JSON] | chain [JSON] | document [JSON] | mcp. Omit JSON to read stdin.')
 }
}

const listing=catalog.map(({id:name,title,description,input:inputSchema})=>({
 name,title,description,inputSchema,
 annotations:{readOnlyHint:true,destructiveHint:false,idempotentHint:true,openWorldHint:false}
}))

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
