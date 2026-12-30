// A pack exposes only its own local tools. No registry entry can register code.
const badKey = k => ['prototype','__proto__','constructor'].includes(k)
class SchemaMismatch extends Error {}
export function check(v,s={},path='input',depth=0) {
 const fail=msg=>{throw new SchemaMismatch(path+' '+msg)}
 if(depth>40)fail('too deeply nested')
 const minProps=s.minProperties??0,maxProps=s.maxProperties??Infinity
 if((s.minProperties!==undefined&&(!Number.isSafeInteger(s.minProperties)||s.minProperties<0))||
    (s.maxProperties!==undefined&&(!Number.isSafeInteger(s.maxProperties)||s.maxProperties<0))||
    minProps>maxProps)throw Error(path+' invalid property bounds')
 // Restricted exact-one alternative semantics for reviewed schemas only.
 // Invalid schemas are faults, not a silently nonmatching alternative.
 if(s.oneOf!==undefined){
  const choices=s.oneOf
  if(!Array.isArray(choices)||!choices.length||choices.length>16||choices.some(x=>!x||typeof x!=='object'||Array.isArray(x)))
   throw Error(path+' invalid oneOf schema')
  let matches=0
  for(const choice of choices){
   try{check(v,choice,path,depth+1);matches++}
   catch(e){if(!(e instanceof SchemaMismatch))throw e}
  }
  if(matches!==1)fail('must match exactly one schema alternative')
 }
 if(s.enum&&!s.enum.includes(v))fail('is outside the available choices')
 const type=Array.isArray(v)?'array':v===null?'null':typeof v
 if(s.type && ![s.type].flat().includes(type) && !([s.type].flat().includes('integer')&&Number.isSafeInteger(v)))fail('must be '+s.type)
 if(type==='string'){
  if(v.length<(s.minLength??0)||v.length>(s.maxLength??16000000))fail('has invalid length')
  // Patterns come only from reviewed first-party schemas, not caller data.
  if(s.pattern!==undefined&&(typeof s.pattern!=='string'||!new RegExp(s.pattern).test(v)))fail('does not match declared pattern')
 }
 if(type==='number'&&(!Number.isFinite(v)||v<s.minimum||v>s.maximum||v<=s.exclusiveMinimum||v>=s.exclusiveMaximum))fail('is outside numeric bounds')
 if(type==='array'){
   if(v.length<(s.minItems??0)||v.length>(s.maxItems??100000))fail('has invalid item count')
   v.forEach((x,i)=>check(x,s.prefixItems?.[i]??s.items,path+'['+i+']',depth+1))
 }
 if(type==='object'){
   if(Object.getPrototypeOf(v)!==Object.prototype&&Object.getPrototypeOf(v)!==null)fail('must be a plain JSON object')
   const count=Object.keys(v).length
   if(count<minProps||count>maxProps)fail('has invalid property count')
   for(const k of s.required||[])if(!Object.hasOwn(v,k))fail('is missing '+k)
   for(const [k,x] of Object.entries(v)){
     if(badKey(k))fail('contains a reserved property')
     if(s.additionalProperties===false&&!Object.hasOwn(s.properties||{},k))fail('has unknown field '+k)
     check(x,s.properties?.[k],path+'.'+k,depth+1)
   }
 }
 if(!['number','boolean','string','object','array','null'].includes(type))fail('is not JSON')
}
export function canonical(v){
 if(Array.isArray(v))return '['+v.map(canonical).join(',')+']'
 if(v&&typeof v==='object')return '{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}'
 return JSON.stringify(v)
}
export async function hash(data){
 const bytes=data instanceof Uint8Array?data:new TextEncoder().encode(canonical(data))
 if(bytes.length>16000000)throw Error('16 MB payload limit exceeded')
 return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),x=>x.toString(16).padStart(2,'0')).join('')
}
export function create(register,pack){
 const tools=new Map()
 register(t=>{
  if(tools.has(t.id)||!/^[a-z][a-z0-9_.-]+$/.test(t.id)||typeof t.run!=='function'||!t.example||!t.input)throw Error('Invalid tool '+t.id)
  tools.set(t.id,t)
 })
 async function call(q){
  if(q.mode==='list')return structuredClone([...tools.values()].map(({id,title,description,input,output,provider,permission,tags,guidance,inputSource})=>({
    id,title,description,input,pack,permission:permission||'local_compute',provider:provider||'Pocket • '+pack,
    tags:tags||[],inputSource:inputSource||'adapter_contract',...(output?{output}:{}),...(guidance?{guidance}:{})
   })))
  const t=tools.get(q.id)
  if(!t)throw Error('Not an offline capability')
  if(q.mode==='example')return structuredClone(t.example)
  const start=Date.now()
  const receipt={request_id:crypto.randomUUID(),route:q.id,mode:q.mode,pack,offline:true,attempt_count:0,retry_count:0,started_at:new Date(start).toISOString()}
  let phase='input'
  receipt.permission='local_compute'
  try{
   if(!['plan','execute'].includes(q.mode))throw Error('Unknown mode')
   const args=structuredClone(q.args)
   check(args,t.input)
   if(t.validate)await t.validate(args)
   receipt.input_sha256=await hash(args)
   receipt.input_source=t.inputSource||'adapter_contract'
   if(q.mode==='plan'){receipt.status='SHAPE_CHECKED';return receipt}
   phase='run'
   receipt.attempt_count=1
   const raw=await t.run(args)
   phase='output'
   if(raw===undefined)throw Error('Missing tool result')
   const result=JSON.parse(JSON.stringify(raw,(_,x)=>{
    if(typeof x==='number'&&!Number.isFinite(x))throw Error('Nonfinite result')
    return x
   }))
   if(t.output){
    check(result,t.output,'output')
    if(t.verify && (await t.verify(result,args))===false)throw Error('Result postcondition failed')
   }
   if(result?.file){
    const {name,mime,base64}=result.file
    if(typeof name!=='string'||!name||name.length>180||/[\\/\x00-\x1f]/.test(name)||name==='.'||name==='..'||typeof mime!=='string'||!/^[\w.+-]+\/[\w.+-]+(?:;[ a-zA-Z0-9=-]+)?$/.test(mime)||typeof base64!=='string'||base64.length>15000000)throw Error('Invalid export metadata')
    const binary=atob(base64)
    if(btoa(binary)!==base64)throw Error('Invalid export encoding')
    const bytes=Uint8Array.from(binary,c=>c.charCodeAt(0))
    receipt.file_sha256=await hash(bytes)
    receipt.bytes=bytes.length
   }
   receipt.result_sha256=await hash(result)
   receipt.validated_output=!!t.output
   receipt.result=result
   receipt.status='EXECUTED'
  }catch(e){
   delete receipt.file_sha256;delete receipt.bytes
   receipt.error_code=phase==='output'?'OUTPUT_INVALID':phase==='input'||e.code==='INPUT_INVALID'?'INPUT_INVALID':'EXECUTION_FAILED'
   receipt.status=receipt.error_code==='INPUT_INVALID'?'REFUSED':'FAILED'
   receipt.detail=String(e.message||e).slice(0,500)
  }finally{
   receipt.duration_ms=Math.max(0,Date.now()-start)
   receipt.finished_at=new Date().toISOString()
  }
  return receipt
 }
 return {call}
}
