// Run the public Python -> stdio -> worker path, never import individual handlers.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {spawn} from 'node:child_process'
import {readFileSync} from 'node:fs'
import {createInterface} from 'node:readline'
import {fileURLToPath} from 'node:url'
import {once} from 'node:events'

const root=fileURLToPath(new URL('../',import.meta.url))
const load=f=>JSON.parse(readFileSync(root+f))
const manifest=load('offline/manifest.json')
const sha=bytes=>createHash('sha256').update(bytes).digest('hex')
const normalize=v=>Array.isArray(v)?v.map(normalize):v&&typeof v==='object'?
 Object.fromEntries(Object.keys(v).sort().map(k=>[k,normalize(v[k])])):v
const digest=x=>sha(JSON.stringify(normalize(x)))
assert.equal(digest(manifest.files),manifest.digest)
const child=spawn('python3',['-I','-B','pocket.py','mcp'],{cwd:root,stdio:['pipe','pipe','inherit']})
const closed=once(child,'close')
const replies=createInterface({input:child.stdout})[Symbol.asyncIterator]()
let serial=0
async function rpc(method,params){
 const id=++serial
 child.stdin.write(JSON.stringify({jsonrpc:'2.0',id,method,params})+'\n')
 const reply=JSON.parse((await replies.next()).value)
 assert.equal(reply.id,id)
 assert.equal(reply.error,undefined)
 return reply.result
}
async function call(name,args,error=false){
 const r=await rpc('tools/call',{name,arguments:args})
 assert.equal(r.isError,error,JSON.stringify(r.structuredContent).slice(0,180))
 return r.structuredContent
}
const rows=[]
try{
 await rpc('initialize',{protocolVersion:'2025-06-18',capabilities:{},clientInfo:{name:'pocket-sweep',version:'1'}})
 child.stdin.write('{"jsonrpc":"2.0","method":"notifications/initialized"}\n')
 for(const tool of manifest.tools){
  const {id,pack}=tool
  const spec=await call('offline.describe',{id})
  assert.equal(spec.permission,'local_compute')
  const args=spec.example
  const plan=await call('offline.call',{id,args,mode:'plan'})
  assert.equal(plan.status,'SHAPE_CHECKED')
  assert.equal(plan.attempt_count,0)
  const r=await call('offline.call',{id,args,mode:'execute'})
  assert.equal(r.status,'EXECUTED',id)
  assert.ok(r.offline&&r.validated_output&&r.attempt_count===1)
  assert.equal(digest(args),r.input_sha256)
  assert.equal(digest(r.result),r.result_sha256)
  assert.equal(digest({digest:manifest.digest,pack}),r.bundle_sha256)
  if(r.result.file)assert.equal(sha(Buffer.from(r.result.file.base64,'base64')),r.file_sha256)
  const bad=await call('offline.call',{id,args:{...args,unexpected_probe:true},mode:'execute'},true)
  assert.equal(bad.status,'REFUSED')
  assert.equal(bad.attempt_count,0)
  assert.ok(!Object.hasOwn(bad,'result'))
  rows.push({id,input:r.input_sha256,output:r.result_sha256,negative:bad.status})
 }
 assert.equal(new Set(rows.map(r=>r.id)).size,83)
 const workflow=load('examples/compare.json')
 const response=await call('offline.workflow',{mode:'execute',workflow})
 assert.equal(response.steps.length,5)
 assert.equal((await call('offline.verify_workflow',{workflow,response})).status,'VERIFIED')
 const scores=response.steps.slice(2).map(s=>s.receipt.result)
 assert.ok(Math.abs(scores[0].mae-scores[1].mae-scores[2].meanDifference)<1e-9)
 const stock=load('examples/stock.json')
 assert.equal((await call('offline.batch',stock)).dispatches,0)
 const checkpoint=await call('offline.batch',{...stock,mode:'execute'})
 assert.equal(checkpoint.successful,3)
 assert.equal((await call('offline.batch',{...stock,mode:'verify',checkpoint})).verifiedExecutions,2)
 const report={source_sha256:manifest.digest,executed:rows.length,refused:rows.length,
  comparison:{lastMAE:scores[0].mae,driftMAE:scores[1].mae,paired:scores[2]},
  stock:{rows:3,distinct:2,orders:checkpoint.results.slice(0,2).map(x=>x.response.steps[0].receipt.result.order)},rows}
 console.log(JSON.stringify(report,null,2))
}finally{
 child.stdin.end()
 const [code]=await closed
 assert.equal(code,0)
}
