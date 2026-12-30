// One real stdio client plus isolated CLI invocations. No external services.
import assert from 'node:assert/strict'
import {spawn,spawnSync} from 'node:child_process'
import {once} from 'node:events'
import {createHash} from 'node:crypto'
import {createInterface} from 'node:readline'
import {fileURLToPath} from 'node:url'
import {crc32} from 'node:zlib'
import {catalog,execute} from '../engine.mjs'

const cli=fileURLToPath(new URL('../cli.mjs',import.meta.url))
const wire=x=>JSON.parse(JSON.stringify(x))
const sha=bytes=>createHash('sha256').update(bytes).digest('hex')
const sorted=x=>Array.isArray(x)?x.map(sorted):x&&typeof x==='object'
 ?Object.fromEntries(Object.entries(x).sort(([a],[b])=>a<b?-1:a>b?1:0).map(([k,v])=>[k,sorted(v)])):x
const digest=x=>sha(JSON.stringify(sorted(x)))
const counts={catalog:catalog.length,parity:0,unknownFields:0,wrongTypes:0,protocolRefusals:0,
 toolRefusals:0,oldClients:0,cancellations:0,cliRefusals:0,archiveMembers:0,checkedDigests:0}

// Independent traversal of the schema subset advertised on the wire. The
// server's validator and serializer must agree on every value, including zero.
function contract(schema,value,where){
 switch(schema.type){
  case 'object':
   assert.ok(value&&typeof value==='object'&&!Array.isArray(value),where)
   assert.equal(schema.additionalProperties,false,where)
   for(const k of schema.required)assert.ok(Object.hasOwn(value,k),where+' missing '+k)
   for(const [k,v] of Object.entries(value)){
    assert.ok(Object.hasOwn(schema.properties,k),where+' unknown '+k)
    contract(schema.properties[k],v,where+'.'+k)
   }
   break
  case 'array':
   assert.ok(Array.isArray(value)&&value.length>=schema.minItems&&value.length<=schema.maxItems,where)
   value.forEach((item,i)=>contract(schema.items,item,where+'['+i+']'))
   break
  case 'string':
   assert.equal(typeof value,'string',where)
   if(schema.enum)assert.ok(schema.enum.includes(value),where)
   else assert.ok([...value].length>=schema.minLength&&[...value].length<=schema.maxLength,where)
   break
  case 'integer':case 'number':
   if(schema.type==='integer')assert.ok(Number.isSafeInteger(value),where)
   assert.ok(Number.isFinite(value)&&value>=schema.minimum&&value<=schema.maximum,where)
   break
  case 'boolean':assert.equal(typeof value,'boolean',where);break
  default:assert.fail('Unsupported schema at '+where)
 }
}

const rpc=(method,id,params={})=>JSON.stringify({jsonrpc:'2.0',method,id,params})+'\n'
const init=protocolVersion=>rpc('initialize',1,{protocolVersion,clientInfo:{name:'maker-proof',version:'1'},capabilities:{}})
const ready=rpc('notifications/initialized')
const call=(id,name,args)=>rpc('tools/call',id,{name,arguments:args})
const cancel=id=>rpc('notifications/cancelled',undefined,{requestId:id})
const small=id=>call(id,'sketch.polygon',{sides:4,radius:10})
const probe='marker-394-hidden'
const server=spawn(process.execPath,[cli,'mcp'],{env:{},timeout:120000})
const lines=createInterface({input:server.stdout})[Symbol.asyncIterator]()
let stderr=''
server.stderr.on('data',chunk=>{stderr+=chunk})
async function receive(id){
 const line=await lines.next()
 assert.ok(!line.done,'Server ended before reply '+id+' '+stderr.slice(-200))
 assert.ok(!line.value.includes(probe),'Input marker leaked')
 const reply=JSON.parse(line.value)
 assert.equal(reply.jsonrpc,'2.0')
 assert.equal(reply.id,id)
 return reply
}
async function send(data,id){
 if(!server.stdin.write(data))await once(server.stdin,'drain')
 return receive(id)
}
async function refusal(data,id,code){
 const response=await send(data,id)
 assert.equal(response.error?.code,code)
 assert.equal(response.result,undefined)
 counts.protocolRefusals++
}
function toolFailure(response){
 assert.equal(response.result?.isError,true)
 assert.equal(response.result.structuredContent,undefined)
 assert.equal(response.result.content[0].type,'text')
}
function readResult(reply){
 assert.ok(reply.result&&!reply.result.isError,JSON.stringify(reply.error||reply.result?.content?.[0]).slice(0,200))
 const {structuredContent,content}=reply.result
 assert.equal(content[0].type,'text')
 assert.deepEqual(JSON.parse(content[0].text),structuredContent)
 return structuredContent
}

let listed
try{
 await refusal(rpc('tools/list',9),9,-32002)
 await refusal(rpc('initialize',0,{}),0,-32602)
 const version='2025-11-25'
 const hello=(await send(init(version),1)).result
 assert.equal(hello.protocolVersion,version)
 assert.equal(hello.serverInfo.name,'pocket-maker')
 await refusal(rpc('tools/list',2),2,-32002)
 listed=(await send(ready+rpc('tools/list',3),3)).result.tools
 assert.deepEqual(listed.map(t=>t.name),catalog.map(t=>t.id))
 assert.equal(new Set(listed.map(t=>t.name)).size,catalog.length)
 await refusal(init(version),1,-32600)
 for(const [i,t] of catalog.entries()){
  const {name,inputSchema,outputSchema}=listed[i]
  assert.equal(name,t.id)
  assert.deepEqual(inputSchema,wire(t.input),name)
  assert.deepEqual(outputSchema,wire(t.output),name)
  contract(inputSchema,t.example,name+' input')
  const id='test-'+i
  const result=readResult(await send(call(id,name,t.example),id))
  contract(outputSchema,result,name+' output')
  assert.deepEqual(result,wire(execute(name,wire(t.example))),name)
  counts.parity++
  toolFailure(await send(call(id,name,{...t.example,extraMakerField:probe}),id))
  counts.unknownFields++
  const key=Object.keys(inputSchema.properties)[0]
  if(key){
   toolFailure(await send(call(id,name,{...t.example,[key]:null}),id))
   counts.wrongTypes++
  }
 }
 // Duplicate names, nested keys, broken or oversized frames and invalid UTF-8.
 await refusal('{"jsonrpc":"2.0","id":1,"method":"ping","m\\u0065thod":"ping"}\n',null,-32700)
 await refusal(small(3).replace('"radius":10','"radius":10,"radius":9'),null,-32700)
 await refusal('not-json\n',null,-32700)
 await refusal(Buffer.from([0x22,0xc3,0x28,0x22,0x0a]),null,-32700)
 await refusal('['.repeat(40)+'0'+']'.repeat(40)+'\n',null,-32700)
 await refusal(' '.repeat(4194305)+'\n'+rpc('ping','after-limit'),null,-32600)
 assert.deepEqual((await receive('after-limit')).result,{})
 await refusal(rpc('files/write',22),22,-32601)
 await refusal(rpc('ping',false),null,-32600)
 await refusal(call(23,'../cli.mjs',{}),23,-32602)
 await refusal(call(24,'solid.audit',[]),24,-32602)
 await refusal(rpc('tools/call',25,{name:'solid.audit',command:probe}),25,-32602)
 for(const data of [
  small(26).replace('"radius":10','"radius":1e999'),
  call(26,'solid.audit',{mesh:{vertices:[[0,0,0],[1,0,0],[0,1,0]],faces:[[0,1,3]]}}),
  call(26,'sketch.star',{tips:5,outer:4,inner:5}),
  call(26,'cad.read_obj',{text:probe}),
  call(26,'cad.read_stl',{base64:'AAAA'})
 ]){
  toolFailure(await send(data,26))
  counts.toolRefusals++
 }
 // Send concurrent requests together to keep cancellation deterministic.
 await refusal(small(30)+small(30)+cancel(30)+rpc('ping',31),null,-32600)
 assert.deepEqual((await receive(31)).result,{})
 counts.cancellations++
 assert.equal(readResult(await send(small(30),30)).profile.length,4)
 const ids=[32,33,34]
 const busy=await send(ids.map(small).join('')+small(35)+ids.map(cancel).join('')+rpc('ping',36),35)
 toolFailure(busy)
 assert.match(busy.result.content[0].text,/busy/i)
 counts.cancellations+=ids.length
 assert.deepEqual((await receive(36)).result,{})
 assert.equal(readResult(await send(small(35),35)).profile.length,4)
 const exit=once(server,'close')
 server.stdin.end('{"jsonrpc":')
 assert.equal((await receive(null)).error.code,-32700)
 counts.protocolRefusals++
 assert.ok((await lines.next()).done)
 assert.equal((await exit)[0],0)
 assert.equal(stderr,'')
}finally{server.kill()}

function invoke(parts,input){
 const r=spawnSync(process.execPath,[cli,...parts],{env:{},input,timeout:20000,maxBuffer:32000000})
 assert.ifError(r.error)
 return r
}
function output(parts,input){
 const r=invoke(parts,input)
 assert.equal(r.status,0,r.stderr.toString())
 assert.equal(r.stderr.length,0)
 return r.stdout
}
function refused(parts,input){
 const r=invoke(parts,input)
 assert.equal(r.status,1)
 assert.equal(r.stdout.length,0)
 assert.ok(!r.stderr.toString().includes(probe))
 assert.ok(JSON.parse(r.stderr).error)
 counts.cliRefusals++
}
for(const version of ['2024-11-05','2025-03-26','2025-06-18','unknown']){
 const messages=output(['mcp'],init(version)+ready+small(2)).toString().trim().split('\n').map(x=>JSON.parse(x))
 const negotiated=version==='unknown'?'2025-11-25':version
 assert.equal(messages[0].result.protocolVersion,negotiated)
 if(negotiated<'2025-06-18'){
  assert.equal(messages[1].result.structuredContent,undefined)
  assert.equal(JSON.parse(messages[1].result.content[0].text).profile.length,4)
  counts.oldClients++
 }else assert.equal(readResult(messages[1]).profile.length,4)
}
const json=(parts,data)=>JSON.parse(output(parts,JSON.stringify(data)))
assert.deepEqual(json(['list']),listed)
assert.equal(json(['describe','project.gear']).id,'project.gear')
assert.equal(json(['search','shelving'])[0].id,'project.bookcase')
assert.equal(json(['call','sketch.polygon'],{radius:10,sides:4}).profile.length,4)
const polygon={id:'sketch.polygon',args:{sides:4,radius:10}}
const extrude={id:'solid.extrude',args:{height:3},bind:{profile:'0.profile'}}
const audit={id:'solid.audit',bind:{mesh:'2'}}
const plan={steps:[polygon,{id:polygon.id,args:{radius:10,sides:4}},extrude,audit]}
const run=json(['chain'],plan)
assert.equal(run.result.closed,true)
assert.ok(Math.abs(run.result.signedVolume-600)<1e-8)
assert.deepEqual(run.receipts.map(s=>s.reused),[false,true,false,false])
assert.deepEqual(run.receipts.map(s=>s.id),plan.steps.map(s=>s.id))
assert.equal(run.receipts[0].inputHash,digest(polygon))
assert.equal(run.receipts[0].inputHash,run.receipts[1].inputHash)
assert.equal(run.receipts[0].outputHash,run.receipts[1].outputHash)
assert.equal(run.receipts.at(-1).outputHash,digest(run.result))
assert.deepEqual(json(['replay'],{plan,receipts:run.receipts}),run)
const damaged=structuredClone(run.receipts)
damaged[2].outputHash='0'.repeat(64)
refused(['replay'],JSON.stringify({plan,receipts:damaged}))
for(const steps of [
 [], Array(13).fill(polygon), [polygon,{id:'unknown'}], [polygon,{...extrude,bind:{profile:'1.profile'}}],
 [polygon,{...extrude,bind:{profile:'0.missing'}}],[polygon,{...extrude,bind:{profile:'0.__proto__'}}],
 [polygon,{...extrude,bind:{profile:'0'}}],[polygon,{...extrude,bind:{height:'0.profile'}}],
 [polygon,{...extrude,bind:{profile:'0.profile',height:'0.profile'}}],[{...polygon,command:probe}]
])refused(['chain'],JSON.stringify({steps}))
for(const input of ['{"sides":4,"r\\u0061dius":10,"radius":8}',Buffer.from([0xff]),' '.repeat(4194305),'{"sides":"4","radius":10}'])
 refused(['call',polygon.id],input)
refused(['pack'],JSON.stringify({steps:[polygon,{id:'unknown'}]}))

// Independently decode the central directory and verify stored bytes with
// Node zlib's CRC32. Check both local and central records plus the SHA ledger.
function unpack(buf){
 const u16=i=>buf.readUInt16LE(i),u32=i=>buf.readUInt32LE(i),end=buf.length-22
 assert.equal(u32(end),0x06054b50)
 let pos=u32(end+16),offset=0
 const files=new Map()
 for(let i=0;i<u16(end+10);i++){
  assert.equal(u32(pos),0x02014b50)
  assert.equal(u32(pos+42),offset)
  assert.equal(u32(offset),0x04034b50)
  assert.equal(u16(pos+10),0)
  assert.equal(u16(offset+8),0)
  const name=buf.toString('utf8',pos+46,pos+46+u16(pos+28))
  assert.equal(buf.toString('utf8',offset+30,offset+30+u16(offset+26)),name)
  assert.ok(!files.has(name)&&/^[A-Za-z0-9_-]+\.[a-z0-9]+$/.test(name))
  const start=offset+30+u16(offset+26)+u16(offset+28)
  const size=u32(pos+24)
  assert.equal(u32(pos+20),size)
  assert.equal(u32(offset+22),size)
  const bytes=buf.subarray(start,start+size)
  assert.equal(crc32(bytes),u32(pos+16))
  assert.equal(crc32(bytes),u32(offset+14))
  files.set(name,bytes)
  offset=start+size
  pos+=46+u16(pos+28)+u16(pos+30)+u16(pos+32)
 }
 assert.equal(pos,end)
 assert.equal(offset,u32(end+16))
 return files
}
const packed={steps:[polygon,extrude]}
const data=JSON.stringify(packed)
const buf=output(['pack'],data)
assert.ok(buf.equals(output(['pack'],data)))
const files=unpack(buf)
assert.ok(files.has('part.stl')&&files.has('part.3mf')&&files.has('inspection.json'))
assert.deepEqual(JSON.parse(files.get('project.json')),packed)
assert.ok(JSON.parse(files.get('inspection.json')).closed)
const ledger=JSON.parse(files.get('receipt.json'))
assert.deepEqual(ledger.skipped,[])
assert.deepEqual(Object.keys(ledger.hashes).sort(),[...files.keys()].filter(k=>k!=='receipt.json').sort())
for(const [name,h] of Object.entries(ledger.hashes)){
 assert.equal(sha(files.get(name)),h)
 counts.checkedDigests++
}
counts.archiveMembers=files.size
assert.deepEqual(json(['replay'],{plan:packed,receipts:ledger.receipts}).result,JSON.parse(files.get('result.json')))
console.log(JSON.stringify({...counts,packSha256:sha(buf),reuse:true,receiptTamperRefused:true,oversizeRecovery:true}))
