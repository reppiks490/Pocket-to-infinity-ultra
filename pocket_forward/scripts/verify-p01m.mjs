import assert from 'node:assert/strict';import{readFile,writeFile,mkdtemp,rm}from'node:fs/promises';import{tmpdir}from'node:os';import{join}from'node:path';import{pathToFileURL}from'node:url';
const dir=await mkdtemp(join(tmpdir(),'p01m-')),path=join(dir,'parser.mjs');
try{
 await writeFile(path,await readFile(new URL('../worker/pypi-stream.module.js',import.meta.url),'utf8')+'\nexport {PyPIProjectedJSON,readPyPIInfo};\n');
 const {PyPIProjectedJSON,readPyPIInfo}=await import(pathToFileURL(path).href);
 const data={name:'ok',ignored:'x'.repeat(200000),meta:{x:2}},raw=JSON.stringify(data),enc=new TextEncoder(),bytes=enc.encode(raw);
 function resp(){return new Response(new ReadableStream({start(c){c.enqueue(bytes);c.close()}}))}
 const now=Date.now,finish=PyPIProjectedJSON.prototype.finish,feed=PyPIProjectedJSON.prototype.feed;
 let clock=0,failed=0;
 try{
  Date.now=()=>clock;
  PyPIProjectedJSON.prototype.finish=function(){const r=finish.call(this);clock=2;return r};
  try{await assert.rejects(readPyPIInfo(resp(),['name'],{deadline:1,topLevel:true}),/deadline/i)}catch(e){failed++;console.log(String(e))}
  PyPIProjectedJSON.prototype.finish=finish;clock=0;
  const lengths=[];PyPIProjectedJSON.prototype.feed=function(t){lengths.push(t.length);return feed.call(this,t)};
  const r=await readPyPIInfo(resp(),['name','meta'],{deadline:1,topLevel:true});assert.deepEqual({...r.result},{name:data.name,meta:data.meta});assert.equal(r.metrics.bytes,bytes.length);assert(Math.max(...lengths)<=65536);
  clock=0;const calls=[];PyPIProjectedJSON.prototype.feed=function(t){calls.push(t.length);feed.call(this,t);clock=2};
  await assert.rejects(readPyPIInfo(resp(),['name'],{deadline:1,topLevel:true}),/deadline/i);assert.deepEqual(calls,[65536]);
 }finally{Date.now=now;PyPIProjectedJSON.prototype.finish=finish;PyPIProjectedJSON.prototype.feed=feed}
 console.log('3 offline deadline and bounded chunk controls, failures='+failed);assert.equal(failed,0);
}finally{await rm(dir,{recursive:true,force:true})}
