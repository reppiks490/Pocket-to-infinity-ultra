// Read only the bounded, uncompressed first plan. Never unpack caller paths or
// execute supplied code. Exact reproduction checks all output bytes and headers.
async function restore(bytes){
 const why='Choose an original Maker project ZIP.'
 check(bytes instanceof Uint8Array&&bytes.length>=64&&bytes.length<=24000000,why)
 const header=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength)
 check(header.getUint32(0,true)===0x04034b50&&header.getUint16(6,true)===2048&&
   header.getUint16(8,true)===0&&header.getUint16(26,true)===12&&header.getUint16(28,true)===0,why)
 const size=header.getUint32(18,true)
 check(size===header.getUint32(22,true)&&size<=2100000&&42+size<bytes.length,why)
 const decode=new TextDecoder('utf-8',{fatal:true})
 check(decode.decode(bytes.subarray(30,42))==='project.json',why)
 const restored=strictJSON(decode.decode(bytes.subarray(42,42+size)))
 const made=await deliver(restored)
 const same=bytes.length===made.download.bytes&&base64(bytes)===made.download.base64
 check(same,'ZIP did not reproduce exactly. Check the source or open a trusted project.json separately.')
 return {made,restored}
}
self.onmessage=async event=>{
 const {mode,data}=event.data
 try{
  if(mode==='catalog')return self.postMessage({value:catalog,icons:symbols})
  if(mode==='search')return self.postMessage({matches:search(data).map(t=>t.id),query:data})
  let plan=data
  if(mode==='parse'){
   check(typeof data==='string'&&data.length<=2100000,'Use a project up to 2.1 MB.')
   plan=strictJSON(data)
  }
  if(mode==='edit'){
   // Each control supplies a single value. A nested field cannot introduce
   // additional fields or steps through concatenated JSON syntax.
   const args=Object.fromEntries(data.fields.map(([key,raw])=>[key,strictJSON(raw)]))
   plan=data.plan
   plan.steps[data.index].args=args
  }
  const built=mode==='restore'?await restore(data):{made:await deliver(plan),plan}
  self.postMessage({...built,flat:drawing(built.made.result),model:surface(built.made.result)})
 }catch(e){self.postMessage({error:e.message})}
}
