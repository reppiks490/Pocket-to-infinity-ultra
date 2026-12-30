import assert from 'node:assert/strict';import{readFile,writeFile}from'node:fs/promises';
const source=await readFile(new URL('../dist/stream.js',import.meta.url),'utf8');
const {profileCsv}=await import('data:text/javascript;base64,'+Buffer.from(source+'\nexport {profileCsv};\n').toString('base64'));
const encoder=new TextEncoder(),results=[],failure=[];
function file(text,n=65536){const bytes=encoder.encode(text);let at=0;return {size:bytes.length,stream:()=>new ReadableStream({pull(c){if(at===bytes.length)c.close();else{const end=Math.min(at+n,bytes.length);c.enqueue(bytes.subarray(at,end));at=end}}})}}
async function check(name,fn){try{await fn();results.push(name)}catch(e){failure.push({name,error:String(e)})}}
const approx=(x,y,t=1e-12)=>assert(Math.abs(x-y)<=t*Math.max(1,Math.abs(y)),[x,y].join(' vs '));
for(const n of [1,2,7,65536])await check('multiline escaped '+n,async()=>{
 const r=await profileCsv(file('a,b,c\r\n1,2,"line\nbreak"\r\n2,4,"two ""quotes"""\r\n3,,y',n));assert.equal(r[0].records,3);assert.equal(r[1].mean,3);assert.equal(r[1].standard_deviation,1);assert.equal(r[1].missing,1);assert.equal(r[2].text,3);
});
await check('180000 exact rows',async()=>{
 const n=180000,r=await profileCsv(file('id,value,note\r\n'+'1,2,"hello,\nworld"\r\n2,4,"two ""quotes"""\r\n'.repeat(n/2)));assert.equal(r[0].records,n);approx(r[1].mean,3);approx(r[1].standard_deviation,1);assert.equal(r[2].text,n);
});
for(const [name,text,mean,sd] of [
 ['opposite huge','v\n1e308\n-1e308',0,1e308],['huge same','v\n1e308\n1e308',1e308,0],['variance huge','v\n1e200\n-1e200',0,1e200],['tiny variance','v\n1e-200\n-1e-200',0,1e-200],['scale grows','v\n1\n1e200',5e199,5e199]
])await check(name,async()=>{const r=(await profileCsv(file(text,2)))[0];assert(Number.isFinite(r.mean));assert(Number.isFinite(r.standard_deviation));if(mean===0)assert.equal(r.mean,0);else approx(r.mean/mean,1);if(sd===0)assert.equal(r.standard_deviation,0);else approx(r.standard_deviation/sd,1)});
await check('oversized field rejected before summary',async()=>assert.rejects(profileCsv(file('x\n'+'a'.repeat(1048577))),/field.*limit/i));
await check('oversized header column count rejected',async()=>{const h=Array.from({length:1025},(_,i)=>'h'+i).join(',');await assert.rejects(profileCsv(file(h+'\n'+Array(1025).fill('1').join(','))),/column.*limit/i)});
await check('oversized row aggregate rejected',async()=>{const s='x'.repeat(900000);await assert.rejects(profileCsv(file('a,b,c,d,e\n'+Array(5).fill(s).join(','))),/record.*limit/i)});
await check('ordinary max field accepted',async()=>{const r=await profileCsv(file('x\n'+'a'.repeat(1048576)));assert.equal(r[0].text,1)});
for(const text of ['a,b\n1','a,a\n1,2','a\n"open','a\n"close"x'])await check('malformed '+text.length,async()=>assert.rejects(profileCsv(file(text,1))));
await check('abort during pending read',async()=>{
 const controller=new AbortController();let c,underlyingCancel=0;const f={size:1,stream:()=>new ReadableStream({start(x){c=x},cancel(){underlyingCancel++}})};
 const promise=profileCsv(f,()=>{},controller.signal);controller.abort();
 const observed=await Promise.race([promise.then(()=>({ok:true}),e=>({error:String(e)})),new Promise(resolve=>setTimeout(()=>resolve({timeout:true}),100))]);
 if(observed.timeout){c.close();await promise.catch(()=>{})}
 assert.match(observed.error??'',/cancelled/i);assert.equal(underlyingCancel,1);
});
await check('abort after last read before finish',async()=>{
 const controller=new AbortController();const bytes=encoder.encode('a\n1');let phase=0;const f={size:bytes.length,stream:()=>new ReadableStream({pull(c){if(phase++===0)c.enqueue(bytes);else {controller.abort();c.close()}}})};
 await assert.rejects(profileCsv(f,()=>{},controller.signal),/cancelled/i)
});

console.log({passed:results.length,failed:failure.length,failures:failure});assert.equal(failure.length,0);
