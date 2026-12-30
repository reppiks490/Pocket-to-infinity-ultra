import assert from "node:assert/strict";
import worker from "../worker/index.js";
const env={POCKET_EXECUTION_ENABLED:"true",POCKET_EXECUTION_OWNER_EMAIL:"owner@example.test"};
const headers={"content-type":"application/json","oai-authenticated-user-email":"owner@example.test","oai-authenticated-user-id":"fixture"};
const url="https://pocket.test";
const ping='{"jsonrpc":"2.0","id":1,"method":"ping"}';
const good='{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"pocket_execution","arguments":{"operation":"execute","route":"math.summary","arguments":{"values":[1,3]}}}}';
const cases=[
 ["duplicate top-level",'{"jsonrpc":"2.0","id":1,"method":"ping","method":"tools/list"}'],
 ["duplicate escaped key",'{"jsonrpc":"2.0","id":1,"method":"ping","\\u006dethod":"ping"}'],
 ["duplicate nested object",'{"jsonrpc":"2.0","id":1,"method":"ping","params":{"x":1,"x":2}}'],
 ["wrong version",'{"jsonrpc":"1.0","id":1,"method":"ping"}'],
 ["invalid params",'{"jsonrpc":"2.0","id":1,"method":"ping","params":[]}'],
 ["nonfinite numeric",'{"jsonrpc":"2.0","id":1,"method":"ping","params":{"number":1e400}}'],
 ["deep JSON",'{"jsonrpc":"2.0","id":1,"method":"ping","params":{"v":'+'['.repeat(70)+'0'+']'.repeat(70)+'}}'],
 ["invalid UTF-8",new Uint8Array([...new TextEncoder().encode('{"jsonrpc":"2.0","id":1,"method":"ping","params":{"v":"'),0xff,...new TextEncoder().encode('"}}')])],
 ["oversized body"," ".repeat(65537)+ping],
];
let failures=0;
async function check(name,fn){try{await fn();console.log("PASS",name);}catch(e){console.error("FAIL",name,e.message);failures++;}}
async function post(path,body,h=headers){return worker.fetch(new Request(url+path,{method:"POST",headers:h,body}),env,{});}
for(const [name,body]of cases)await check(name,async()=>{const r=await post("/mcp",body);assert.equal(r.status,400);const j=await r.json();assert.ok(j.error);assert.equal(j.id,null);assert.match(r.headers.get("cache-control"),/no-store/);});
await check("valid nesting and escaped string",async()=>{const r=await post("/mcp",JSON.stringify({jsonrpc:"2.0",method:"ping",id:1,params:{a:{x:'say "x" }'},b:{x:1}}}));assert.equal(r.status,200);assert.deepEqual((await r.json()).result,{});});
await check("valid owner execution",async()=>{const r=await post("/mcp",good);assert.equal(JSON.parse((await r.json()).result.content[0].text).result.mean,2);});
await check("anonymous execution remains refused",async()=>{const r=await post("/mcp",good,{"content-type":"application/json"});const d=JSON.parse((await r.json()).result.content[0].text);assert.equal(d.status,"REFUSED");assert.equal(d.attempted,false);});
await check("public POST lookup no-store",async()=>{const r=await post("/api/invoke",'{"operation":"overview"}',{"content-type":"application/json"});assert.equal(r.status,200);assert.match(r.headers.get("cache-control"),/no-store/);});
await check("public GET lookup no-store",async()=>{const r=await worker.fetch(new Request(url+"/api/search?q=math"),env,{});assert.equal(r.status,200);assert.match(r.headers.get("cache-control"),/no-store/);});
await check("invalid JSON error does not echo source",async()=>{const r=await post("/mcp",'{"jsonrpc":"2.0",bad-PRIVATE-FIXTURE}');assert.equal(r.status,400);assert.ok(!(await r.text()).includes("PRIVATE-FIXTURE"));});
await check("valid ping after refusals",async()=>{assert.equal((await post("/mcp",ping)).status,200);});
if(failures)process.exitCode=1;
// Run only planning: no network provider dispatch in these path tests.
for (const [name,uri] of [
 ["literal dot paths","https://api.openai.com/v1/../private"],
 ["encoded dot paths","https://api.openai.com/v1/%2e%2e/private"],
 ["encoded separator","https://api.openai.com/v1/a%2fb"],
 ["double encoded separator","https://api.openai.com/v1/%252e%252e/private"],
 ["normalizing port","https://api.openai.com:443/v1/models"],
 ["embedded control","https://api.openai.com/v1/mo\tdels"],
 ["bad percent","https://api.openai.com/v1/%XX"]
]) await check(name,async()=>{
 const r=await post("/mcp",JSON.stringify({jsonrpc:"2.0",id:3,method:"tools/call",params:{name:"pocket_execution",arguments:{operation:"plan",route:"openai.get_openapi_spec",arguments:{url:uri}}}}));
 const d=JSON.parse((await r.json()).result.content[0].text);assert.equal(d.status,"REFUSED");assert.equal(d.attempted,false);
});
await check("public v1 path remains plannable",async()=>{
 const r=await post("/mcp",JSON.stringify({jsonrpc:"2.0",id:4,method:"tools/call",params:{name:"pocket_execution",arguments:{operation:"plan",route:"openai.get_openapi_spec",arguments:{url:"https://api.openai.com/v1/models"}}}}));
 assert.equal(JSON.parse((await r.json()).result.content[0].text).status,"READY_TO_TEST");
});
await check("workflow string duplicate rejected",async()=>{
 const input='[{"id":"a","id":"b","route":"math.summary","arguments":{"values":[1,3]}}]';
 const r=await post("/mcp",JSON.stringify({jsonrpc:"2.0",id:5,method:"tools/call",params:{name:"pocket_execution",arguments:{operation:"workflow_plan",workflow_json:input}}}));
 assert.equal(JSON.parse((await r.json()).result.content[0].text).status,"REFUSED");
});
if(failures)process.exitCode=1;
await check("UTF8 BOM refused",async()=>{const body=new Uint8Array([239,187,191,...new TextEncoder().encode(ping)]);assert.equal((await post("/mcp",body)).status,400)});
await check("lone surrogate value/key refused",async()=>{
 for(const payload of ['{"jsonrpc":"2.0","id":1,"method":"ping","params":{"x":"\\ud800"}}','{"jsonrpc":"2.0","id":1,"method":"ping","params":{"\\udfff":1}}'])assert.equal((await post("/mcp",payload)).status,400)
});
await check("paired Unicode surrogate accepted",async()=>{const payload='{"jsonrpc":"2.0","id":1,"method":"ping","params":{"x":"\\ud83d\\ude00"}}';assert.equal((await post("/mcp",payload)).status,200)});
await check("no-id notification never dispatches provider",async()=>{
 const before=globalThis.fetch;let calls=0;globalThis.fetch=async()=>{calls++;throw Error("network")};
 try{
 const payload=JSON.stringify({jsonrpc:"2.0",method:"tools/call",params:{name:"pocket_execution",arguments:{operation:"execute",route:"github.repository",arguments:{repo:"owner/repo"}}}});
 const r=await post("/mcp",payload);assert.equal(r.status,202);assert.match(r.headers.get("cache-control"),/no-store/);assert.equal(calls,0)
 }finally{globalThis.fetch=before}
});
await check("length mismatch refused",async()=>{const r=await post("/mcp",ping,{...headers,"content-length":"1"});assert.equal(r.status,400)});
await check("nested workflow controls preserved",async()=>{
 const r=await post("/mcp",JSON.stringify({jsonrpc:"2.0",id:6,method:"tools/call",params:{name:"pocket_execution",arguments:{operation:"workflow_execute",steps:[{id:"a",route:"math.summary",arguments:{values:[1,2]}}],controls:{max_new_steps:1}}}}));
 const d=JSON.parse((await r.json()).result.content[0].text);assert.equal(d.status,"WORKFLOW_EXECUTED")
});
if(failures)process.exitCode=1;
