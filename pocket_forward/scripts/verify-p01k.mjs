import assert from 'node:assert/strict';import{readFile,writeFile,mkdtemp,rm}from'node:fs/promises';import{tmpdir}from'node:os';import{join}from'node:path';import{pathToFileURL}from'node:url';
const dir=await mkdtemp(join(tmpdir(),'p01k-')),path=join(dir,'parser.mjs');
try{
 await writeFile(path,await readFile(new URL('../worker/pypi-stream.module.js',import.meta.url),'utf8')+'\nexport {PyPIProjectedJSON,FDAProjectedJSON,readPyPIInfo};\n');const {PyPIProjectedJSON,FDAProjectedJSON,readPyPIInfo}=await import(pathToFileURL(path).href);
 const checks=[],fails=[];const verify=(name,fn)=>{try{fn();checks.push(name)}catch(e){fails.push([name,String(e)])}};
 verify('token early byte refusal',()=>{const p=new PyPIProjectedJSON(['name'],20,64,true);assert.throws(()=>p.feed('{"name":"'+'😀'.repeat(5)),/bound/i)});
 verify('aggregate early byte refusal',()=>{const p=new PyPIProjectedJSON(['name','meta'],25,64,true);p.feed('{"name":"abcdef","meta":[');assert.throws(()=>p.feed('"'+ '😀'.repeat(4)),/bound/i)});
 const value={name:'😀😀',meta:['é','a']},raw=JSON.stringify(value),bytes=new TextEncoder().encode(raw).length;
 try{const got=await readPyPIInfo(new Response(raw),['name','meta'],{maxRetained:bytes,topLevel:true});assert.deepEqual({...got.result},value);const p=new PyPIProjectedJSON(["name","meta"],bytes,64,true);p.feed(raw);p.finish();assert.equal(p.retainedBytes,new TextEncoder().encode('"😀😀"["é","a"]').length);checks.push('exact result and byte metrics')}catch(e){fails.push(['exact result and byte metrics',String(e)])}
 try{await assert.rejects(readPyPIInfo(new Response(raw),['name','meta'],{maxRetained:bytes-1,topLevel:true}),/bound/i);checks.push('final exact one-byte refusal')}catch(e){fails.push(['final exact one-byte refusal',String(e)])}
 let cancelled=0;const stream=new ReadableStream({start(c){c.enqueue(new TextEncoder().encode('{"name":"'+'😀'.repeat(8)))},cancel(){cancelled++}});
 const start=Date.now();try{await assert.rejects(readPyPIInfo(new Response(stream),['name'],{topLevel:true,maxRetained:20,deadline:start+100}),/bound/i);assert.equal(cancelled,1);checks.push('early stream cancellation')}catch(e){fails.push(['early stream cancellation',String(e)])}
 const fda=JSON.stringify({results:[{id:'x',openfda:{generic_name:['é😀'],unused:'😀'.repeat(500)},ignored:'😀'.repeat(1000)}]});
 try{const got=await readPyPIInfo(new Response(fda),['id','openfda.generic_name'],{listLimit:1,maxRetained:100});assert.deepEqual(JSON.parse(JSON.stringify(got.result)),[{id:'x',openfda:{generic_name:['é😀']}}]);const p=new FDAProjectedJSON(["id","openfda.generic_name"],1,100);p.feed(fda);p.finish();assert(p.retainedBytes<30);checks.push('FDA nested and discarded text')}catch(e){fails.push(['FDA nested and discarded text',String(e)])}
 const out={checks,failures:fails,cancelled,external_calls:0};await writeFile(process.argv.includes('--baseline')?'p01k-worker-red.json':'p01k-worker-proof.json',JSON.stringify(out,null,2));console.log(JSON.stringify(out));assert.equal(fails.length,0);
}finally{await rm(dir,{recursive:true,force:true})}
