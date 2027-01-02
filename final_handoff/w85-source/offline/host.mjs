// Newline-delimited stdio. No transport other than stdin/stdout.
import {once} from 'node:events'
import {catalog,dispatch,gateways} from './runtime.mjs'

const limit=12_000_000,active=new Map()
const failed=r=>['STOPPED','FAILED','REFUSED','PARTIAL'].includes(r.status)
async function emit(r){
 const line=JSON.stringify(r)+'\n'
 if(Buffer.byteLength(line)>36_000_000)throw Error('Response too large')
 if(!process.stdout.write(line))await once(process.stdout,'drain')
}
function reject(id,code,message){return emit({jsonrpc:'2.0',id,error:{code,message}})}
function safeError(e){
 const code=['RECEIPT_INVALID','KEY_CONFLICT','REPLAY_TOO_LARGE','BUSY','DEADLINE_EXCEEDED','CANCELLED'].includes(e.code)?e.code:'INPUT_INVALID'
 return {status:'REFUSED',error_code:code,detail:'Check the local tool ID, schema, constraints and receipt digests.'}
}
async function rpc(msg){
 if(!msg||msg.jsonrpc!=='2.0'||typeof msg.method!=='string')return reject(null,-32600,'Invalid Request')
 const {id,method,params}=msg
 if(id===undefined){
  if(method==='notifications/cancelled')active.get(params?.requestId)?.controller.abort()
  return
 }
 if(!(Number.isSafeInteger(id)||typeof id==='string'&&id.length<256))return reject(null,-32600,'Invalid request ID')
 if(active.has(id))return reject(id,-32600,'Duplicate pending request ID')
 const reply=result=>emit({jsonrpc:'2.0',id,result})
 if(method==='initialize'){
  const versions=['2025-11-25','2025-06-18','2025-03-26','2024-11-05']
  return reply({protocolVersion:versions.includes(params?.protocolVersion)?params.protocolVersion:versions[0],
   capabilities:{tools:{}},serverInfo:{name:'pocket-ultra-offline',version:'1.0.0'}})
 }
 if(method==='ping')return reply({})
 if(method==='tools/list')return reply({tools:gateways})
 if(method!=='tools/call')return reject(id,-32601,'Method not found')
 if(!gateways.some(g=>g.name===params?.name))return reject(id,-32602,'Unknown tool')
 if(active.size>=4)return reject(id,-32000,'Four concurrent calls allowed')
 const controller=new AbortController()
 const task=(async()=>{
  let result
  try{result=await dispatch(params.name,params.arguments,{signal:controller.signal})}
  catch(e){result=safeError(e)}
  if(controller.signal.aborted)result=safeError({code:'CANCELLED'})
  return reply({content:[{type:'text',text:JSON.stringify(result)}],structuredContent:result,isError:failed(result)})
 })()
 active.set(id,{controller,task})
 try{await task}finally{active.delete(id)}
}
async function main(){
 const mode=process.argv[2]
 if(mode==='manifest')return emit(catalog)
 const mcp=mode==='mcp'
 let chunks=[],bytes=0,skip=false
 async function frame(){
  if(skip||bytes>limit){
   if(mcp)return reject(null,-32600,'Frame too large')
   throw Error('Frame too large')
  }
  if(!bytes)return
  let msg
  try{msg=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(Buffer.concat(chunks)))}
  catch{if(mcp)return reject(null,-32700,'Parse error');throw Error('Invalid JSON')}
  if(mcp){rpc(msg).catch(()=>reject(null,-32603,'Internal error'));return}
  const result=await dispatch(msg.name,msg.args)
  if(failed(result))process.exitCode=3
  await emit(result)
 }
 for await(const chunk of process.stdin){
  let i=0
  while(i<chunk.length){
   const pos=mcp?chunk.indexOf(10,i):-1,end=pos<0?chunk.length:pos
   bytes+=end-i
   if(bytes<=limit)chunks.push(chunk.subarray(i,end))
   else skip=true
   if(pos<0)break
   await frame()
   chunks=[];bytes=0;skip=false;i=end+1
  }
 }
 if(bytes)await frame()
 await Promise.allSettled([...active.values()].map(x=>x.task))
}
main().catch(async e=>{process.exitCode=3;await emit(safeError(e))})
