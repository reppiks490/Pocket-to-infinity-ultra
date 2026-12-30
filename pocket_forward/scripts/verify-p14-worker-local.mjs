import assert from 'node:assert/strict';import{writeFileSync}from'node:fs';import{createHash}from'node:crypto';import worker from '../dist/server/index.js';
const email='p14@example.test',env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:email};const native=globalThis.fetch;let dispatch=0;globalThis.fetch=async()=>{dispatch++;throw Error('unexpected network')};
try{
 const req=new Request('https://pocket.test/mcp',{method:'POST',headers:{'oai-authenticated-user-id':'p14','oai-authenticated-user-email':email},body:JSON.stringify({jsonrpc:'2.0',id:1,method:'tools/call',params:{name:'pocket_execution',arguments:{operation:'execute',route:'math.summary',arguments:{values:[1,3]}}}})});
 const r=JSON.parse((await(await worker.fetch(req,env,{})).json()).result.content[0].text);assert.equal(r.status,'EXECUTED');assert.equal(r.evidence_grade,'bundled_or_local_compute');assert.equal(dispatch,0);
 const raw=JSON.stringify(r);writeFileSync('worker-local-receipt.json',raw);console.log(JSON.stringify({route:r.route,status:r.status,result_sha256:r.result_sha256,receipt_sha256:createHash('sha256').update(raw).digest('hex'),network_dispatch:dispatch}))
}finally{globalThis.fetch=native}
