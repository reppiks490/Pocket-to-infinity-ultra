import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import worker from "../dist/server/index.js";
const env={POCKET_EXECUTION_ENABLED:"true",POCKET_EXECUTION_OWNER_EMAIL:"p11@example.test"};
async function call(operation,route,input,auth=true){
 const body=JSON.stringify({id:1,jsonrpc:"2.0",method:"tools/call",params:{name:"pocket_execution",arguments:{operation,route,arguments:input}}});
 const req=new Request("https://pocket.test/mcp",{method:"POST",headers:auth?{"oai-authenticated-user-id":"p11-check","oai-authenticated-user-email":"p11@example.test"}:{},body});
 return JSON.parse((await(await worker.fetch(req,env,{})).json()).result.content[0].text);
}
const cases=JSON.parse(readFileSync("p11-graph8-parity.json","utf8"));let n=0,red=0;
for(const c of cases){
 const plan=await call("plan",c.route,c.args);const r=await call("execute",c.route,c.args);
 assert.equal(r.status,c.status,c.route+" "+JSON.stringify(r));
 if(c.status==="EXECUTED"){assert.equal(plan.status,"READY_TO_TEST");assert.deepEqual(r.result,c.result,c.route);n++}
 else{assert.equal(plan.status,"REFUSED");assert.equal(r.attempted,false);red++}
}
const distinct=[...new Set(cases.map(x=>x.route))];
for(const route of distinct){const c=cases.find(x=>x.route===route&&x.status==="EXECUTED");assert.equal((await call("execute",route,c.args,false)).status,"REFUSED")}
console.log("Worker parity:",n,"exact results,",red,"semantic refusals,",distinct.length,"owner gates");
