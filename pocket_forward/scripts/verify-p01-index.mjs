import assert from 'node:assert/strict';
import {writeFile} from 'node:fs/promises';
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';
const worker=(await import(pathToFileURL(resolve(process.argv[2]??'dist/server/index.js')).href)).default;
const env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'};
let id=0;
async function call(packageName){const b={jsonrpc:'2.0',id:++id,method:'tools/call',params:{name:'pocket_execution',arguments:{operation:'execute',route:'pypi.index',arguments:{package:packageName}}}};const r=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:{'content-type':'application/json','oai-authenticated-user-id':'local-p01','oai-authenticated-user-email':'owner@example.test'},body:JSON.stringify(b)}),env,{});return JSON.parse((await r.json()).result.content[0].text)}
const base=process.argv[2]!=null,rows=[];
if(!base){const old=globalThis.fetch;let raw='',touch=0;globalThis.fetch=async (url,opts)=>{touch++;assert.equal(url,'https://pypi.org/simple/numpy/');assert.equal(opts.redirect,'error');assert.equal(opts.headers.Authorization,undefined);return new Response(raw,{headers:{'content-type':'application/vnd.pypi.simple.v1+json'}})};
raw='{"files":[{"ignored":"'+ 'x'.repeat(3000000)+'"}],"name":"numpy","versions":["1.0","2.0"],"meta":{"api-version":"1.4"}}';const r=await call('numpy');assert.equal(r.status,'EXECUTED',JSON.stringify(r));assert.deepEqual(r.result.records,{name:'numpy',versions:['1.0','2.0'],meta:{'api-version':'1.4'}});
for(const s of ['[]','{"name":"x","files":[1,]}','{"name":"x","name":"y"}','{"name":"x","meta":{"v":1,"v":2}}','{"files":[]}','{"name":"x","files":[]','{"name":"x","versions":["'+'x'.repeat(2100000)+'"]}']){raw=s;const r=await call('numpy');assert.equal(r.status,'PROVIDER_FAILED',JSON.stringify(r))}
const pre=touch;assert.equal((await call('../evil')).status,'REFUSED');assert.equal(touch,pre);globalThis.fetch=old;console.log('Worker 9 fixture/adverse checks PASS')}
for(const name of ['numpy','httpx']){const r=await call(name);rows.push({package:name,status:r.status,detail:r.detail,hash:r.result_sha256,versions:r.result?.records?.versions?.length,result:r.result});console.log(name,r.status,r.detail??'',r.result_sha256??'');}
await writeFile(base?'p01c-worker-baseline.json':'p01c-worker-live.json',JSON.stringify(rows,null,2)+'\n');if(!base&&rows.some(r=>r.status!=='EXECUTED'))process.exitCode=1;
