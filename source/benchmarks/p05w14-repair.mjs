import assert from'node:assert/strict';import{readFileSync}from'node:fs';import worker from'../dist/server/index.js';
const d=JSON.parse(readFileSync('p05w14-python.json','utf8')),env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'p05@example.test'};let id=0,calls=0;
globalThis.fetch=async()=>{calls++;throw Error('no network')};
async function call(a,auth=true){const r=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:auth?{'oai-authenticated-user-email':'p05@example.test','oai-authenticated-user-id':'p05'}:{},body:JSON.stringify({jsonrpc:'2.0',id:++id,method:'tools/call',params:{name:'pocket_execution',arguments:a}})}),env,{});return JSON.parse((await r.json()).result.content[0].text)}
const compare=(a,b)=>{for(const k of Object.keys(b))assert.deepEqual(a[k],b[k],k)};
for(const x of d.cases){compare(await call({operation:'recommend',query:x.q,arguments:x.broken},false),x.plan);const p=await call({operation:'recommend',query:x.q,arguments:x.fixed});compare(p,x.good);
const a={operation:'workflow_execute',steps:p.steps,controls:p.controls};assert.deepEqual((await call(a)).outputs,x.outputs);assert.equal((await call(a,false)).status,'REFUSED')}
for(const [q,o,r]of d.controls)compare(await call({operation:'recommend',query:q,arguments:o}),r);
assert.equal(calls,0);console.log(JSON.stringify({repair_workflows:d.cases.length,controls:d.controls.length,owner_denials:d.cases.length,network_calls:calls},null,2));
