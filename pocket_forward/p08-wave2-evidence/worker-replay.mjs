import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import worker from '../dist/server/index.js';
const cases=JSON.parse(readFileSync(new URL('./parity.json',import.meta.url)));
async function call(t,auth=true){const body=JSON.stringify({id:1,jsonrpc:"2.0",method:"tools/call",params:{name:"pocket_execution",arguments:{operation:"execute",route:t.route,arguments:t.arguments}}});
 const res=await worker.fetch(new Request('https://pocket.test/mcp',{method:"POST",headers:auth?{"oai-authenticated-user-id":"local-test","oai-authenticated-user-email":"owner@example.test"}:{},body}),{POCKET_EXECUTION_ENABLED:"true",POCKET_EXECUTION_OWNER_EMAIL:"owner@example.test"},{});
 return JSON.parse((await res.json()).result.content[0].text)}
for(const t of cases){const o=await call(t);assert.equal(o.status,t.expected_status??"EXECUTED",JSON.stringify(t));if(t.expected){assert.deepEqual(o.result,t.expected,t.route);assert.equal((await call(t,false)).status,"REFUSED",t.route)}}
console.log("P08 Wave2 Worker parity:",cases.length,"cases; owner refusal for all",cases.filter(t=>t.expected).length,"positives.");
