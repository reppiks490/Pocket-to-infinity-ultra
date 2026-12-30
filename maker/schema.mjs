// Portable JSON Schema subset used by both the offline page and stdio.
export const num=(minimum=-1e9,maximum=1e9)=>({type:'number',minimum,maximum})
export const int=(minimum=-1e9,maximum=1e9)=>({...num(minimum,maximum),type:'integer'})
export const str=(minLength=0,maxLength=500000)=>({type:'string',minLength,maxLength})
export const bool={type:'boolean'}
export const choice=(...options)=>({type:'string',enum:options})
export const arr=(items,minItems=0,maxItems=4096)=>({type:'array',items,minItems,maxItems})
export const obj=(properties,optional=[])=>({type:'object',properties,
 required:Object.keys(properties).filter(k=>!optional.includes(k)),additionalProperties:false})
export const point=arr(num(),2,2),path=arr(point,2,4096),vec=arr(num(),3,3)
export const mesh=obj({vertices:arr(vec,3,12000),faces:arr(arr(int(0,11999),3,3),1,24000)})
export function check(ok,why='Check dimensions and limits'){if(!ok)throw new Error(why)}
export const tool=(id,title,description,input,output,example,run)=>({id,title,description,input,output,example,run})

export function validate(s,v,at='input'){
 const fail=detail=>check(false,at+' '+detail)
 switch(s.type){
 case 'array':
  if(!Array.isArray(v)||v.length<s.minItems||v.length>s.maxItems)fail('needs '+s.minItems+'–'+s.maxItems+' entries')
  v.forEach((x,i)=>validate(s.items,x,at+'['+i+']'))
  break
 case 'object':
  if(!v||typeof v!=='object'||Array.isArray(v))fail('must be an object')
  for(const key of s.required)if(!Object.hasOwn(v,key))fail('requires '+key)
  for(const key of Object.keys(v)){
   if(!Object.hasOwn(s.properties,key))fail('has an unknown field')
   validate(s.properties[key],v[key],at+'.'+key)
  }
  if(s===mesh)for(const f of v.faces)if(f.some(i=>i>=v.vertices.length))fail('has an invalid vertex index')
  break
 case 'boolean':if(typeof v!=='boolean')fail('requires true or false'); break
 case 'string':
  if(typeof v!=='string'||v.length<s.minLength||v.length>s.maxLength||s.enum&&!s.enum.includes(v)||/[\uD800-\uDFFF]/u.test(v))fail('requires valid text or an allowed choice')
  break
 case 'number':
 case 'integer':
  if(!Number.isFinite(v)||s.type==='integer'&&!Number.isSafeInteger(v)||v<s.minimum||v>s.maximum)fail('must be a '+s.type+' between '+s.minimum+' and '+s.maximum)
  break
 default:fail('has an unsupported schema')
 }
 return v
}
