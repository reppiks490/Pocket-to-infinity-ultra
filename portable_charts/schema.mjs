// One bounded JSON contract is shared by workers, MCP, CLI and the touch UI.
export const number = (minimum=-1e12,maximum=1e12)=>({type:'number',minimum,maximum})
export const integer = (minimum=0,maximum=1e6)=>({type:'integer',minimum,maximum})
export const text = (maxLength=65536,minLength=1)=>({type:'string',minLength,maxLength})
export const choice = (...values)=>({type:'string',enum:values})
export const list = (items,minItems=1,maxItems=4096)=>({type:'array',items,minItems,maxItems})
export const tuple = (...items)=>({type:'array',minItems:items.length,maxItems:items.length,prefixItems:items})
export const boolean = {type:'boolean'}
export const real = {type:'number'}, string = {type:'string'}, count = {type:'integer',minimum:0}
export const object = {type:'object'}, array = {type:'array'}, json = {}
export const nullable = s=>({...s,type:[s.type,'null']})
export const vec=(n=4096,min=1)=>list(number(),min,n)
export const point=list(number(),2,2), point3=list(number(),3,3)
export const record = (spec,closed=true)=>{
 const properties={},required=[]
 for(const [key,shape] of Object.entries(spec)){
  const name=key.replace(/\?$/,'')
  if(!/^[A-Za-z][A-Za-z0-9_]*$/.test(name)||Object.hasOwn(properties,name)||['prototype','constructor'].includes(name)||!shape)throw Error('Invalid field '+key)
  properties[name]=shape
  if(key===name)required.push(name)
 }
 return {type:'object',properties,required,additionalProperties:!closed}
}
export const fileSchema=record({name:text(180),mime:text(150),base64:text(15_000_000,0)})
export const inputFile=(accept,limit=10_000_000)=>({...text(limit),accept,encoding:'base64'})
export function requireInput(condition,message='Invalid input'){
 if(!condition){const e=Error(message);e.code='INPUT_INVALID';throw e}
}
export function kit(add,domain,provider='Pocket'){
 return (name,title,input,output,example,run,options={})=>{
  const id=domain+'.'+name
  if(!title||!Object.keys(output).length||!example||!run)throw Error('Incomplete tool '+id)
  add({id,title,description:options.description||title,provider:options.provider||provider,
   permission:'local_compute',input:record(input),output:record(output),example,run,
   validate:options.validate,verify:options.verify,tags:options.tags||[]})
 }
}
export const sum=xs=>xs.reduce((a,b)=>a+b,0)
export const mean=xs=>sum(xs)/xs.length
export const round=(x,p=6)=>Number(x.toFixed(p))
export const unique=xs=>[...new Set(xs)]
export const utf8=s=>new TextEncoder().encode(s)
export function encode(bytes){
 let s=''
 for(let i=0;i<bytes.length;i+=16384)s+=String.fromCharCode(...bytes.subarray(i,i+16384))
 return btoa(s)
}
export function decode(payload,maxBytes=8_000_000){
 requireInput(typeof payload==='string'&&payload.length<=Math.ceil(maxBytes/3)*4&&payload.length%4===0&&/^[A-Za-z0-9+/]*={0,2}$/.test(payload),'Invalid base64 length or alphabet')
 const s=atob(payload)
 requireInput(s.length<=maxBytes&&btoa(s)===payload,'Invalid or oversized payload')
 return Uint8Array.from(s,c=>c.charCodeAt(0))
}
export function file(name,mime,contents){
 return {name,mime,base64:encode(typeof contents==='string'?utf8(contents):contents)}
}
export const escape=x=>String(x).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
export const svg=(name,body,width=960,height=600)=>file(name+'.svg','image/svg+xml',
 '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 '+width+' '+height+'" width="'+width+'" height="'+height+'">'+body+'</svg>')
