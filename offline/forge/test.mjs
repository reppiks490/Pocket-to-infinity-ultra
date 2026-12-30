import {readFileSync,writeFileSync,readdirSync} from 'node:fs'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
import {create} from '../engine.mjs'
import {fileURLToPath} from 'node:url'
import {join} from 'node:path'
import {check,canonical,hash} from '../engine.mjs'
import {checkPlanReceipt} from './composer.mjs'
import {createGuide} from './guide.mjs'
import {exactID,workflowSchema} from './mcp-schemas.mjs'
check('ultra.validation.point',exactID)
assert.throws(()=>check('bad route',exactID),/pattern/)
assert.throws(()=>check({steps:[{name:'BAD',tool:'ultra.validation.point',args:{}}]},workflowSchema),/pattern/)
assert.throws(()=>check({steps:[{name:'ok',tool:'ultra.validation.point',args:{}}],idempotencyKey:'bad key'},workflowSchema),/pattern/)
check('prefix abc suffix',{type:'string',pattern:'abc'})
console.log('Declared string-pattern controls PASS')
const alternatives={oneOf:[
 {type:'object',properties:{sheet:{type:'string'}},required:['sheet'],additionalProperties:false},
 {type:'object',properties:{rows:{type:'array',items:{type:'number'}}},required:['rows'],additionalProperties:false}
]}
check({sheet:'fixture'},alternatives)
check({rows:[1,2]},alternatives)
assert.throws(()=>check({},alternatives),/exactly one/)
assert.throws(()=>check({sheet:'fixture',rows:[1]},alternatives),/exactly one/)
assert.throws(()=>check('x',{oneOf:[{type:'string'},{type:'string',minLength:1}]}),/exactly one/)
assert.throws(()=>check('x',{type:'number',oneOf:[{type:'string'},{type:'integer'}]}),/must be/)
assert.throws(()=>check({}, {oneOf:[]}),/invalid oneOf/)
const objectBounds={type:'object',minProperties:1,maxProperties:2}
check({a:1},objectBounds)
check({a:1,b:2},objectBounds)
assert.throws(()=>check({},objectBounds),/property count/)
assert.throws(()=>check({a:1,b:2,c:3},objectBounds),/property count/)
assert.throws(()=>check({},{type:'object',maxProperties:-1}),/invalid property bounds/)
assert.throws(()=>check({},{type:'object',minProperties:3,maxProperties:2}),/invalid property bounds/)
console.log('Object property count controls PASS')
console.log('Exclusive schema branch controls PASS')
const planTool={id:'ultra.fixture',pack:'fixture',input:{type:'object'},output:{type:'object'}}
const planArgs={x:1}
const planReceipt={status:'SHAPE_CHECKED',route:planTool.id,pack:planTool.pack,mode:'plan',permission:'local_compute',offline:true,attempt_count:0,retry_count:0,request_id:'fixture',input_sha256:await hash(planArgs)}
await checkPlanReceipt(planReceipt,planTool,planArgs)
for(const changed of [{input_sha256:'0'.repeat(64)},{route:'ultra.other'},{mode:'execute'},{attempt_count:1},{result:{}},{result_sha256:'0'.repeat(64)},{validated_output:true},{bytes:0}]){
 await assert.rejects(()=>checkPlanReceipt({...planReceipt,...changed},planTool,planArgs),/could not be verified/)
}
console.log('Plan receipt binding controls PASS')
const guideFixture=createGuide([{id:'ultra.fixture.one',title:'Fixture',pack:'fixture',permission:'local_compute',
 input:{type:'object',properties:{left:{type:'number'},right:{type:'number'}},oneOf:[{required:['left']},{required:['right']}],maxProperties:1},
 output:{type:'object'}}])
const gf=args=>guideFixture.suggest({query:'ultra.fixture.one',args}).candidates[0]
assert.equal(gf({left:1}).fit,'shape_checked')
for(const args of [{},{left:1,right:2}]){
 assert.equal(gf(args).fit,'invalid')
 assert.equal(gf(args).contract_invalid,true)
}
console.log('Discovery root-contract controls PASS')
const root=fileURLToPath(new URL('../',import.meta.url))
globalThis.fetch=()=>{throw Error('Unexpected network access')}
const sha=bytes=>createHash('sha256').update(bytes).digest('hex')
const packs=process.argv.slice(2).length ? process.argv.slice(2) : readdirSync(join(root,'forge/packs')).filter(f=>f.endsWith('.mjs')).map(f=>f.slice(0,-4))
const log=[]
for(const pack of packs){
 assert.match(pack,/^[a-z][a-z0-9_]+$/)
 const bytes=readFileSync(join(root,'forge/packs/'+pack+'.mjs'))
 const {register}=await import('./packs/'+pack+'.mjs')
 const {call}=create(register,pack)
 const tools=await call({mode:'list'})
 const known=new Map(tools.map(t=>[t.id,t]))
 const covered=new Set()
 async function run(id,args){
  assert(known.has(id),'No binding '+id)
  const plan=await call({mode:'plan',id,args})
  assert.equal(plan.status,'SHAPE_CHECKED',id+' plan '+plan.detail)
  assert.equal(plan.attempt_count,0)
  const r=await call({mode:'execute',id,args})
  assert.equal(r.status,'EXECUTED',id+' execution '+r.detail)
  assert.equal(r.validated_output,true,id)
  check(r.result,known.get(id).output)
  assert.equal(sha(canonical(args)),r.input_sha256,id+' input')
  assert.equal(sha(canonical(r.result)),r.result_sha256,id+' result')
  if(r.result.file){
   const payload=Buffer.from(r.result.file.base64,'base64')
   assert.ok(payload.length>0,id+' empty file')
   assert.equal(sha(payload),r.file_sha256,id)
   assert.equal(payload.length,r.bytes,id)
  }
  return r
 }
 async function rejects(id,args,code='REFUSED'){
  const r=await call({mode:'execute',id,args})
  assert.equal(r.status,code,id+' should refuse invalid input. '+r.detail)
  assert.ok(!('result' in r)&&!('result_sha256' in r))
  return r
 }
 const near=(a,b,epsilon=1e-7)=>assert.ok(Number.isFinite(a)&&Math.abs(a-b)<=epsilon*Math.max(1,Math.abs(b)),String(a)+' expected '+String(b))
 const body=r=>Buffer.from(r.file.base64,'base64')
 for(const t of tools){
  const args=await call({mode:'example',id:t.id})
  await run(t.id,args)
  await rejects(t.id,null)
  const extra=await rejects(t.id,{...args,unknownFieldInTest:true})
  assert.equal(extra.attempt_count,0)
 }
 async function test(id,args,expected,bad){
  const r=await run(id,args)
  assert.notDeepEqual(args,await call({mode:'example',id}),id+' needs an independent case')
  if(typeof expected==='function'){
    const v=await expected(r.result)
    assert.notEqual(v,false,id+' result predicate')
  }else assert.deepEqual(r.result,expected,id)
  if(bad===undefined){const key=known.get(id).input.required[0];assert.ok(key);bad={...args,[key]:null}}
  const invalid=await rejects(id,bad)
  covered.add(id)
  const {result,...receipt}=r
  log.push({...receipt,independent:true,implementation_sha256:sha(bytes),negative_status:invalid.status})
  return r.result
 }
 const suite=await import('./tests/'+pack+'.mjs')
 await suite.default({test,run,rejects,near,body,assert,call})
 assert.deepEqual([...known.keys()].filter(id=>!covered.has(id)),[],'Unverified routes in '+pack)
 console.log(pack,tools.length,'examples, independent checks, null, unknown-field and negative cases PASS')
}
if(process.env.POCKET_CASE_LEDGER)writeFileSync(process.env.POCKET_CASE_LEDGER,JSON.stringify(log,null,2)+'\n')
