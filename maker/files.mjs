// Binary encoders shared by the offline worker, CLI and MCP.
const encoder=new TextEncoder()
export const utf8=text=>encoder.encode(text)
export function base64(bytes){
 let s=''
 for(let n=0;n<bytes.length;n+=8192)s+=String.fromCharCode(...bytes.subarray(n,n+8192))
 return btoa(s)
}
export function binary(s){
 const raw=atob(s)
 if(btoa(raw)!==s)throw Error('Expected canonical base64')
 return Uint8Array.from(raw,c=>c.charCodeAt(0))
}
export function file(name,body){
 const bytes=typeof body==='string'?utf8(body):body
 return {name,bytes:bytes.length,base64:base64(bytes)}
}
const crcTable=Uint32Array.from({length:256},(_,n)=>{
 for(let k=0;k<8;k++)n=(n>>>1)^((n&1)?0xedb88320:0)
 return n
})
function crc(data){
 let v=0xffffffff
 for(const b of data)v=(v>>>8)^crcTable[(v^b)&255]
 return (v^0xffffffff)>>>0
}
// Store method only. Names are fixed by the producing code, never caller paths.
export function archive(entries){
 let offset=0
 const local=[],central=[]
 for(const [name,body] of Object.entries(entries)){
  const label=utf8(name),data=typeof body==='string'?utf8(body):body
  const sum=crc(data)
  function header(index){
   const start=index?46:30
   const bytes=new Uint8Array(start+label.length),v=new DataView(bytes.buffer)
   const set=(i,n)=>v.setUint16(i,n,true),long=(i,n)=>v.setUint32(i,n,true)
   long(0,index?0x02014b50:0x04034b50)
   if(index){set(4,20);long(42,offset)}
   const k=index?6:4
   set(k,20);set(k+2,2048);set(k+8,33)
   long(k+10,sum);long(k+14,data.length);long(k+18,data.length);set(k+22,label.length)
   bytes.set(label,start)
   return bytes
  }
  const first=header(false)
  local.push(first,data);central.push(header(true))
  offset+=first.length+data.length
 }
 const size=central.reduce((n,x)=>n+x.length,0)
 const result=new Uint8Array(offset+size+22)
 let pos=0
 for(const chunk of [...local,...central]){result.set(chunk,pos);pos+=chunk.length}
 const end=new DataView(result.buffer,pos)
 end.setUint32(0,0x06054b50,true)
 end.setUint16(8,central.length,true);end.setUint16(10,central.length,true)
 end.setUint32(12,size,true);end.setUint32(16,offset,true)
 return result
}
