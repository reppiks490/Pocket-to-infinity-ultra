import assert from 'node:assert/strict';import{readFile,writeFile,mkdtemp,rm}from'node:fs/promises';import{tmpdir}from'node:os';import{join}from'node:path';import{pathToFileURL}from'node:url';
const dir=await mkdtemp(join(tmpdir(),'p01l-')),path=join(dir,'parser.mjs');
try{
 await writeFile(path,await readFile(new URL('../worker/pypi-stream.module.js',import.meta.url),'utf8')+'\nexport {PyPIProjectedJSON,readPyPIInfo};\n');const {PyPIProjectedJSON,readPyPIInfo}=await import(pathToFileURL(path).href);
 const good=['{"name":"ok","ignored":"\\ud83d\\ude00"}','{"name":"ok","ignored":{"\\udbff\\udfff":"\\u00e9"}}','{"name":"ok","ignored":"\\\\ud800"}','{"name":"ok","ignored":"😀"}'];
 const bad=['{"name":"ok","ignored":"\\ud800"}','{"name":"ok","ignored":"\\udc00"}','{"name":"ok","ignored":"\\ud800x"}','{"name":"ok","ignored":"\\ud800\\n"}','{"name":"ok","ignored":"\\ud800\\u0041"}','{"name":"ok","ignored":"\\ud800\\ud800"}','{"name":"ok","ignored":{"\\udc00":1}}','{"name":"ok","ignored":["\\ud800",1]}'];
 const enc=new TextEncoder(),controls=[],failures=[];function stream(text,n){const b=enc.encode(text);let offset=0;return new ReadableStream({pull(c){if(offset===b.length)c.close();else{const next=Math.min(offset+n,b.length);c.enqueue(b.subarray(offset,next));offset=next}}})}
 for(const [i,t]of [...good,...bad].entries())for(const n of [1,2,3,7,31,65536]){const want=i<good.length;let actual=false;try{const got=await readPyPIInfo(new Response(stream(t,n)),['name'],{topLevel:true});assert.equal(got.result.name,'ok');actual=true}catch{}if(actual!==want)failures.push({i,n,want,actual});controls.push({i,n,want,actual})}
 let cancelled=0;const stalled=new ReadableStream({start(c){c.enqueue(enc.encode('{"name":"ok","ignored":"\\ud800x'))},cancel(){cancelled++}});
 try{await assert.rejects(readPyPIInfo(new Response(stalled),['name'],{topLevel:true,deadline:Date.now()+100}),/surrogate/i);assert.equal(cancelled,1)}catch(e){failures.push({early:String(e)})}
 const selected=await readPyPIInfo(new Response(stream('{"name":"\\ud83d\\ude00"}',1)),['name'],{topLevel:true});assert.equal(selected.result.name,'😀');
 const out={controls,failures,cancelled,actual_external_calls:0};await writeFile(process.argv.includes('--baseline')?'p01l-worker-red.json':'p01l-worker-proof.json',JSON.stringify(out,null,2));console.log(JSON.stringify({cases:controls.length,failed:failures.length,cancelled}));assert.equal(failures.length,0);
}finally{await rm(dir,{recursive:true,force:true})}
