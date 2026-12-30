import assert from 'node:assert/strict';import{execFileSync}from'node:child_process';import worker from '../dist/server/index.js';
const tests=JSON.parse(execFileSync('python3',['-c','import json;from test_routing_v10_concepts import MATRIX;print(json.dumps(MATRIX))'],{cwd:new URL('../execution-bridge',import.meta.url),encoding:'utf8'}));
const native=globalThis.fetch;let calls=0;globalThis.fetch=async()=>{calls++;throw Error('network forbidden')};
try{for(const [query,args,want] of tests){
 const req=new Request('https://pocket.test/mcp',{method:'POST',headers:{'oai-authenticated-user-email':'p05@example.test','oai-authenticated-user-id':'p05'},body:JSON.stringify({jsonrpc:'2.0',id:1,method:'tools/call',params:{name:'pocket_execution',arguments:{operation:'recommend',query,arguments:args}}})});
 const r=JSON.parse((await(await worker.fetch(req,{POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'p05@example.test'},{})).json()).result.content[0].text);assert.equal(r.status,want,query);assert.equal(r.selected??null,null);assert.equal(r.attempted,false)
}assert.equal(calls,0)}finally{globalThis.fetch=native}
console.log(JSON.stringify({controls:tests.length,network_dispatch:calls}));
