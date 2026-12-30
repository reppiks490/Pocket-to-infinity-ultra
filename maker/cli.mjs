import {isMainThread,parentPort,workerData} from 'node:worker_threads'
import {serve,send,task} from '../signal_lab/stdio.mjs'
import {strictJSON} from '../signal_lab/strict.mjs'
import {catalog,descriptors,chain,execute,handle,search} from './engine.mjs'
import {check,validate} from './schema.mjs'
import {binary} from './files.mjs'

const describe=id=>{
 const t=catalog.find(t=>t.id===id)
 check(t,'Unknown Maker operation')
 return t
}
async function input(){
 const chunks=[]
 let size=0
 for await(const chunk of process.stdin){
  size+=chunk.length
  check(size<=4194304,'Input exceeds 4 MiB')
  chunks.push(chunk)
 }
 return strictJSON(new TextDecoder('utf-8',{fatal:true}).decode(Buffer.concat(chunks)))
}

async function main([op,id,...rest]){
 if(op==='search')return send(search([id,...rest].join(' ')))
 check(!rest.length&&(['describe','call'].includes(op)?id!==undefined:id===undefined),'Unexpected command arguments')
 if(op==='list')return send(descriptors)
 if(op==='describe')return send(describe(id))
 if(op==='mcp')return serve({name:'pocket-maker',listing:descriptors,url:import.meta.url,
  describe,plan:(id,args)=>validate(describe(id).input,args)})
 check(['call','chain','pack','replay'].includes(op),'Use list, search QUERY, describe ID, call ID, chain, replay, pack or mcp')
 const response=await task(import.meta.url,{op,id,args:await input()}).promise
 if(response.error)throw Error(response.error)
 if(op==='pack')return process.stdout.write(binary(response.data.base64))
 return send(response.data)
}
if(isMainThread){
 process.stdout.on('error',()=>process.exit(1))
 try{await main(process.argv.slice(2))}catch(e){
  process.stderr.write(JSON.stringify({error:e.message})+'\n');process.exitCode=1
 }
}else{
 try{
  const {op,id,args}=workerData
  const data=op==='run'||op==='call'?execute(id,args):
    op==='pack'?(await handle('deliver',args)).download:await handle(op,args)
  parentPort.postMessage({data})
 }catch(e){parentPort.postMessage({error:e.message})}
}
