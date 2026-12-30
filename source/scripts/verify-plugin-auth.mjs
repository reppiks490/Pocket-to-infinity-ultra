import assert from "node:assert/strict";
import worker from "../dist/server/index.js";
const env={POCKET_EXECUTION_ENABLED:"true",POCKET_EXECUTION_OWNER_EMAIL:"owner@example.test"};
let id=0;
async function call(email,identity=true,config=env,operation="execute"){
 const headers={"content-type":"application/json"};if(identity)headers["oai-authenticated-user-id"]="verified-local-test";if(email)headers["oai-authenticated-user-email"]=email;
 const args=operation==="workflow_execute"?{operation,steps:[{id:"a",route:"math.sha256",arguments:{text:"x"}}]}:{operation,route:"math.sha256",arguments:{text:"x"}};
 const rs=await worker.fetch(new Request("https://pocket.test/mcp",{method:"POST",headers,body:JSON.stringify({jsonrpc:"2.0",id:++id,method:"tools/call",params:{name:"pocket_execution",arguments:args}})}),config,{});
 return JSON.parse((await rs.json()).result.content[0].text)
}
for(const op of ["execute","workflow_execute"]){
 assert.ok(["EXECUTED","WORKFLOW_EXECUTED"].includes((await call("owner@example.test",true,env,op)).status));
 for(const [email,identity,config] of [["not-owner@example.test",true,env],[null,true,env],["owner@example.test",false,env],["owner@example.test",true,{POCKET_EXECUTION_ENABLED:"true"}],["owner@example.test",true,{}]])assert.equal((await call(email,identity,config,op)).status,"REFUSED");
}
console.log("Plugin owner authentication: 12/12 passed");
