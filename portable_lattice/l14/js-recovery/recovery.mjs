// Pure async read-only L14-B recovery; Web Crypto, no spreadsheet or Node APIs.
export const MAX_WIRE=16*1024*1024;
const MAX_ROWS=4000,MAX_CHUNKS=128,MAX_COLS=64,MAX_TEXT=2048,
      MAX_CHUNK_ROWS=1000,MAX_CHUNK_TABLE=2*1024*1024,MAX_CHUNK_TRANSPORT=4*1024*1024,
      MAX_TABLE=4*1024*1024,MAX_TRANSPORT=12*1024*1024;
const encoder=new TextEncoder();
const fail=()=>{throw new Error('INVALID_INPUT')};
function keys(o,ks){
 if(o===null||typeof o!=='object'||Array.isArray(o)||![Object.prototype,null].includes(Object.getPrototypeOf(o)))fail();
 const own=Reflect.ownKeys(o);if(own.length!==ks.length||ks.some(k=>!Object.hasOwn(o,k)||!Object.hasOwn(Object.getOwnPropertyDescriptor(o,k),'value')))fail();
}
function int(v,lo,hi){if(!Number.isSafeInteger(v)||v<lo||v>hi)fail();return v}
function digest(v){if(typeof v!=='string'||!/^[0-9a-f]{64}$/.test(v))fail();return v}
function asciiString(v){return JSON.stringify(v).replace(/[\u007f-\uffff]/g,c=>'\\u'+c.charCodeAt(0).toString(16).padStart(4,'0'))}
function text(v){
 if(typeof v!=='string'||v.length>MAX_TEXT||encoder.encode(v).length>MAX_TEXT)fail();
 for(let i=0;i<v.length;i++){
  const c=v.charCodeAt(i);
  if(c>=0xd800&&c<=0xdbff){if(++i===v.length||v.charCodeAt(i)<0xdc00||v.charCodeAt(i)>0xdfff)fail()}
  else if(c>=0xdc00&&c<=0xdfff)fail();
 }
 return v;
}
// Canonical ASCII JSON for bounded bundle metadata (number fields are integers).
export function canonical(v){
 if(typeof v==='string')return asciiString(v);
 if(typeof v==='number'){if(!Number.isSafeInteger(v))fail();return String(v)}
 if(v===null||typeof v==='boolean')return JSON.stringify(v);
 if(Array.isArray(v))return '['+v.map(canonical).join(',')+']';
 if(v&&typeof v==='object')return '{'+Object.keys(v).sort().map(k=>asciiString(k)+':'+canonical(v[k])).join(',')+'}';
 fail();
}
export async function sha256(s){
 const d=await globalThis.crypto.subtle.digest('SHA-256',encoder.encode(s));
 return Array.from(new Uint8Array(d),n=>n.toString(16).padStart(2,'0')).join('');
}
function tokenDecode(token){
 if(typeof token!=='string'||token.length>MAX_TEXT*8+32||!/^L14_[A-Za-z0-9_-]+$/.test(token))fail();
 const encoded=token.slice(4), std=encoded.replace(/-/g,'+').replace(/_/g,'/');
 let raw;
 try{raw=atob(std+'='.repeat((4-std.length%4)%4))}catch{fail()}
 const re=btoa(raw).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
 if(re!==encoded||/[^\x00-\x7f]/.test(raw))fail();
 if(raw==='null')return {raw,tag:{type:'null',value:null}};
 if(raw==='true'||raw==='false')return {raw,tag:{type:'boolean',value:raw==='true'}};
 if(raw.startsWith('"')){
  let v;try{v=JSON.parse(raw)}catch{fail()}
  text(v);if(asciiString(v)!==raw)fail();
  return {raw,tag:{type:'string',value:v}};
 }
 if(/^-?(0|[1-9][0-9]*)$/.test(raw)){
  if(raw.length>312)fail();
  let v;try{v=BigInt(raw)}catch{fail()}
  if((v<0n?-v:v).toString(2).length>1024||String(v)!==raw)fail();
  return {raw,tag:{type:'integer',value:raw}};
 }
 // Explicit safe subset: finite dyadic increments 1/64, |v|<=1e9, decimal no exponent.
 // At this magnitude and grid, shortest exact decimal spelling is unambiguous.
 if(/^-?(0|[1-9][0-9]*)\.[0-9]+$/.test(raw)&&raw.length<=32){
  const v=Number(raw);
  if(!Number.isFinite(v)||Math.abs(v)>1e9||!Number.isInteger(v*64))fail();
  const repr=Object.is(v,-0)?'-0.0':Number.isInteger(v)?String(v)+'.0':String(v);
  if(repr!==raw)fail();
  return {raw,tag:{type:'real',value:raw}};
 }
 fail();
}
const rowRaw=row=>'['+row.map(x=>x.raw).join(',')+']';
const tableRaw=(h,rows)=>'{"headers":'+rowRaw(h)+',"rows":['+rows.map(rowRaw).join(',')+']}';

async function decodeChunk(ch){
 const m=ch.manifest;
 keys(m,['schema','rows','columns','transport_sha256','table_sha256']);
 if(m.schema!=='l14-inert-table-v1')fail();
 const nr=int(m.rows,0,MAX_CHUNK_ROWS),nc=int(m.columns,1,MAX_COLS);
 const th=digest(m.transport_sha256),kh=digest(m.table_sha256),tr=ch.transport;
 if(typeof tr!=='string'||tr.length>MAX_CHUNK_TRANSPORT||!tr.endsWith('\n')||/[^\x00-\x7f]/.test(tr))fail();
 if(await sha256(tr)!==th)fail();
 const lines=tr.slice(0,-1).split('\n');if(lines.length!==nr+1)fail();
 const rows=[];let budget=32;
 for(const line of lines){
  const tokens=line.split(',');if(tokens.length!==nc)fail();
  const cells=tokens.map(tokenDecode);
  for(const cell of cells){budget+=cell.raw.length+1;if(budget>MAX_CHUNK_TABLE)fail()}
  budget+=2;rows.push(cells);
 }
 const h=rows.shift();
 if(h.some(c=>c.tag.type!=='string')||new Set(h.map(c=>c.tag.value)).size!==h.length)fail();
 const full=tableRaw(h,rows);
 if(full.length>MAX_CHUNK_TABLE||await sha256(full)!==kh)fail();
 return {h,rows};
}

export async function recover(bundle){
 keys(bundle,['manifest','chunks']);
 const m=bundle.manifest;
 keys(m,['schema','max_chunk_rows','total_rows','columns','chunk_count','header_sha256','table_sha256']);
 if(m.schema!=='l14-ordered-row-chunks-v1')fail();
 const size=int(m.max_chunk_rows,1,MAX_CHUNK_ROWS),total=int(m.total_rows,0,MAX_ROWS),
       columns=int(m.columns,1,MAX_COLS),count=int(m.chunk_count,1,MAX_CHUNKS);
 if(count!==Math.max(1,Math.ceil(total/size))||!Array.isArray(bundle.chunks)||bundle.chunks.length!==count)fail();
 const hh=digest(m.header_sha256),fullHash=digest(m.table_sha256);
 let headers=null,headerRaw=null,rows=[],transportSum=0,budget=32;
 for(let i=0;i<count;i++){
  const ch=bundle.chunks[i];keys(ch,['index','offset','count','transport','manifest','chunk_sha256']);
  const offset=i*size,expected=Math.min(size,total-offset);
  if(int(ch.index,0,MAX_CHUNKS-1)!==i||int(ch.offset,0,MAX_ROWS)!==offset||int(ch.count,0,MAX_CHUNK_ROWS)!==expected)fail();
  const chunkHash=digest(ch.chunk_sha256);
  if(typeof ch.transport!=='string')fail();
  transportSum+=ch.transport.length;if(transportSum>MAX_TRANSPORT)fail();
  const table=await decodeChunk(ch);
  const body={index:ch.index,offset:ch.offset,count:ch.count,transport:ch.transport,manifest:ch.manifest};
  if(await sha256(canonical(body))!==chunkHash)fail();
  if(table.h.length!==columns||table.rows.length!==expected)fail();
  const hr=rowRaw(table.h);
  if(await sha256(hr)!==hh)fail();
  if(headers===null){headers=table.h;headerRaw=hr;budget+=headers.reduce((s,c)=>s+c.raw.length+1,0)}
  else if(hr!==headerRaw)fail();
  for(const row of table.rows){budget+=2+row.reduce((s,c)=>s+c.raw.length+1,0);if(budget>MAX_TABLE)fail()}
  rows.push(...table.rows);
 }
 const original=tableRaw(headers,rows);
 if(original.length>MAX_TABLE||rows.length!==total||await sha256(original)!==fullHash)fail();
 return {headers:headers.map(c=>c.tag.value),rows:rows.map(row=>row.map(c=>c.tag)),
         table_sha256:fullHash,header_sha256:hh,manifest_verified:true};
}

// Strict bounded metadata JSON parser: numeric tokens are nonnegative/integer metadata after shape validation.
export function parseRequest(s){
 if(typeof s!=='string'||encoder.encode(s).length>MAX_WIRE)fail();
 let i=0;const ws=()=>{while(i<s.length&&' \t\r\n'.includes(s[i]))i++};
 function str(){
  if(s[i]!=='"')fail();const start=i++;
  while(i<s.length){const c=s[i++];if(c==='\\'){if(i>=s.length)fail();i++}
   else if(c==='"'){try{return JSON.parse(s.slice(start,i))}catch{fail()}}}
  fail();
 }
 function read(depth){
  if(depth>32)fail();ws();const c=s[i];if(c==='"')return str();
  if(c==='{'){i++;ws();const o=Object.create(null),seen=new Set();if(s[i]==='}'){i++;return o}
   while(true){ws();const k=str();if(seen.has(k))fail();seen.add(k);ws();if(s[i++]!==':')fail();o[k]=read(depth+1);ws();
    if(s[i]==='}'){i++;return o}if(s[i++]!==',')fail()}}
  if(c==='['){i++;ws();const a=[];if(s[i]===']'){i++;return a}
   while(true){a.push(read(depth+1));ws();if(s[i]===']'){i++;return a}if(s[i++]!==',')fail()}}
  for(const [t,v] of [['true',true],['false',false],['null',null]])if(s.startsWith(t,i)){i+=t.length;return v}
  const m=/^-?(?:0|[1-9][0-9]*)/.exec(s.slice(i,i+18));
  if(!m||m[0].length>17)fail();i+=m[0].length;if(/[0-9.eE]/.test(s[i]??''))fail();
  const v=Number(m[0]);if(!Number.isSafeInteger(v))fail();return v===0?0:v;
 }
 const result=read(0);ws();if(i!==s.length)fail();return result;
}
