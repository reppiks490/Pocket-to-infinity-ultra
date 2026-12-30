import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import worker from '../dist/server/index.js';
const cases=JSON.parse(readFileSync('p08-v3-parity.json'));
const env={POCKET_EXECUTION_ENABLED:"true",POCKET_EXECUTION_OWNER_EMAIL:"owner@example.test"};
const net=globalThis.fetch;globalThis.fetch=async()=>{throw Error("Unexpected network call")};
async function call(operation,t,auth=true){
 const body=JSON.stringify({id:1,jsonrpc:"2.0",method:"tools/call",params:{name:"pocket_execution",arguments:{operation,route:t.route,arguments:t.arguments}}});
 const req=new Request('https://pocket.test/mcp',{method:"POST",headers:auth?{"oai-authenticated-user-id":"local-test","oai-authenticated-user-email":"owner@example.test"}:{},body});
 return JSON.parse((await(await worker.fetch(req,env,{})).json()).result.content[0].text)
}
try{
 for(const t of cases){
  const p=await call("plan",t),r=await call("execute",t);assert.equal(r.status,t.expected_status,t.route);
  if(t.expected){assert.equal(p.status,"READY_TO_TEST");assert.deepEqual(r.result,t.expected,t.route)}
  else{assert.equal(p.status,"REFUSED");assert.equal(r.attempted,false)}
 }
 for(const route of new Set(cases.map(x=>x.route)))assert.equal((await call("execute",cases.find(x=>x.route===route&&x.expected),false)).status,"REFUSED")
}finally{globalThis.fetch=net}
console.log("Worker exact parity",cases.length,"cases; 3 owner gates; no external calls");
