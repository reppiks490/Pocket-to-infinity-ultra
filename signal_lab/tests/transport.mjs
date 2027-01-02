import assert from 'node:assert/strict'
import {spawn,spawnSync} from 'node:child_process'
import {createInterface} from 'node:readline'
import {once} from 'node:events'
import {catalog,dispatch} from '../core.mjs'
const server=new URL('../pocket-signal.mjs',import.meta.url).pathname
const start=()=>spawn(process.execPath,[decodeURIComponent(server),'mcp'],{env:{},timeout:30000})
const request=(method,id,params={})=>JSON.stringify({jsonrpc:'2.0',method,id,params})+'\n'
const init={protocolVersion:'2025-06-18',clientInfo:{name:'pocket-test',version:'1'},capabilities:{}}
const ready=request('notifications/initialized')
const params=d=>({name:d.id,arguments:d.example})
const call=(id,d)=>request('tools/call',id,params(d))
const serve=start()
let stderr=''
serve.stderr.on('data',chunk=>{stderr+=chunk})
const lines=createInterface({input:serve.stdout})[Symbol.asyncIterator]()
const next=async id=>{
 const {value,done}=await lines.next()
 assert.equal(done,false)
 const msg=JSON.parse(value)
 assert.equal(msg.jsonrpc,'2.0')
 assert.equal(msg.id,id)
 return msg
}
async function send(data,id){
 serve.stdin.write(data)
 return next(id)
}
try{
 assert.equal((await send(request('tools/list',1),1)).error.code,-32002)
 assert.equal((await send(request('initialize',2,init),2)).result.protocolVersion,init.protocolVersion)
 const available=(await send(ready+request('tools/list',3),3)).result.tools
 assert.deepEqual(available.map(t=>t.name),catalog.map(d=>d.id))
 for(const [index,d] of catalog.entries()){
  assert.deepEqual(available[index].inputSchema,d.input)
  const id='call'+index
  const response=(await send(call(id,d),id)).result
  const actual=await dispatch(d.id,d.example)
  // MCP travels as JSON, collapsing negative zero.
  assert.deepEqual(response.structuredContent,JSON.parse(JSON.stringify(actual)))
  assert.deepEqual(JSON.parse(response.content[0].text),response.structuredContent)
  const bad={...d,example:{...d.example,badField:'must-never-echo-987'}}
  const badReply=await send(call(id,bad),id)
  assert.equal(badReply.result.isError,true)
  assert.ok(!JSON.stringify(badReply).includes('must-never-echo'))
 }
 const deep=request('tools/call',11,{name:'sensor.read',arguments:{bad:'REPLACE'}})
 assert.equal((await send(deep.replace('"REPLACE"','['.repeat(10000)+']'.repeat(10000)),null)).error.code,-32700)
 assert.equal((await send('{"jsonrpc":"2.0","id":1,"method":"ping","me\\u0074hod":"ping"}\n',null)).error.code,-32700)
 assert.equal((await send(request('tools/call',12,{...params(catalog[0]),target:'other'}),12)).error.code,-32602)
 assert.equal((await send('???\n',null)).error.code,-32700)
 assert.equal((await send(' '.repeat(4194305)+'\n',null)).error.code,-32600)
 assert.equal((await send(request('tools/call',4,{name:'no-such-tool'}),4)).error.code,-32602)
 assert.equal((await send(request('tools/call',5,{name:'sensor.read',arguments:null}),5)).error.code,-32602)
 assert.equal((await send(request('resources/read',6),6)).error.code,-32601)
 const d=catalog.at(-1)
 const cancel=request('notifications/cancelled',undefined,{requestId:7})
 const dup=await send(call(7,d)+call(7,d)+cancel+request('ping',8),null)
 assert.equal(dup.error.code,-32600)
 assert.deepEqual((await next(8)).result,{})
 assert.ok((await send(call(7,d),7)).result.structuredContent)
 const block=[1,2,3].map(i=>call(i,d)).join('')
 const clear=[1,2,3].map(i=>request('notifications/cancelled',undefined,{requestId:i})).join('')
 assert.match((await send(block+call(4,d)+clear,4)).result.content[0].text,/Busy/)
 assert.deepEqual((await send(request('ping',9),9)).result,{})
 const exit=once(serve,'exit')
 serve.stdin.end()
 assert.equal((await exit)[0],0)
 assert.equal(stderr,'')
}finally{serve.kill()}
const invoke=(parts,input)=>spawnSync(process.execPath,[decodeURIComponent(server),...parts],{env:{},input,encoding:'utf8',timeout:15000,maxBuffer:12_000_000})
const old=invoke(['mcp'],request('initialize',1,{...init,protocolVersion:'2024-11-05'})+ready+call(2,catalog[0]))
assert.equal(old.status,0)
assert.equal(JSON.parse(old.stdout.trim().split('\n')[1]).result.structuredContent,undefined)
const cli=(cmd,input)=>{const r=invoke(cmd,input); assert.equal(r.status,0,r.stderr);return JSON.parse(r.stdout)}
const example=cli(['example','sensor.read'])
assert.equal(cli(['list']).length,catalog.length)
assert.equal(cli(['describe','sensor.read']).id,'sensor.read')
assert.equal(cli(['plan','sensor.read'],JSON.stringify(example)).writes,false)
assert.equal(cli(['run','sensor.read',JSON.stringify(example)]).result.sampleRate,4)
const pipeline=[{id:'sensor.read',args:example},{id:'sensor.levels',args:{values:{from:0,field:'values'}}}]
assert.equal(cli(['chain'],JSON.stringify(pipeline)).result.peakToPeak,7)
assert.equal(invoke(['run','sensor.levels'],'{"values":[1,2],"values":[3,4]}').status,1)
assert.equal(invoke(['run','bad'],'{').status,1)
assert.equal(invoke(['run','sensor.read'],'a'.repeat(4194305)).status,1)
console.log('CLI + MCP stdio passed • '+catalog.length+' example results and '+catalog.length+' malformed calls, cancellation, duplicate and busy ids, framing, old client and recovery')
