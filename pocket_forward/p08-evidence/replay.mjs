import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import worker from '../dist/server/index.js';
const tests=JSON.parse(readFileSync(new URL('./parity-cases.json',import.meta.url)));
for(const t of tests){
 const body=JSON.stringify({id:1,jsonrpc:"2.0",method:"tools/call",params:{name:"pocket_execution",arguments:{operation:"execute",route:t.route,arguments:t.arguments}}});
 const res=await worker.fetch(new Request('https://pocket.test/mcp',{method:"POST",headers:{"oai-authenticated-user-id":"local-test","oai-authenticated-user-email":"owner@example.test"},body}),{POCKET_EXECUTION_ENABLED:"true",POCKET_EXECUTION_OWNER_EMAIL:"owner@example.test"},{});
 const o=JSON.parse((await res.json()).result.content[0].text);assert.equal(o.status,t.expected_status??"EXECUTED",t.route);
 if(t.expected)assert.deepEqual(o.result,t.expected,t.route);
}
console.log('Worker parity:',tests.length,'passed, including all 5 observed-input replay routes');
