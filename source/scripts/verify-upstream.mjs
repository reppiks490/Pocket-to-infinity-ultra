import assert from "node:assert/strict";
import {readFile,writeFile} from "node:fs/promises";
import worker from "../dist/server/index.js";
const pins=JSON.parse(await readFile(new URL("../worker/upstream-pins.json",import.meta.url)));
const env={POCKET_EXECUTION_ENABLED:"true",POCKET_EXECUTION_OWNER_EMAIL:"owner@example.test"};
let id=0;const original=globalThis.fetch;
async function call(args,owner=true){
 const r=await worker.fetch(new Request("https://pocket.test/mcp",{method:"POST",headers:{"content-type":"application/json","oai-authenticated-user-email":owner?"owner@example.test":"other@example.test","oai-authenticated-user-id":"verified-local-test"},body:JSON.stringify({jsonrpc:"2.0",id:++id,method:"tools/call",params:{name:"pocket_execution",arguments:args}})}),env,{});
 return JSON.parse((await r.json()).result.content[0].text);
}
const cases={
 "openai.search_docs":{query:"MCP tool schema",limit:2},"openai.list_docs":{limit:2},"openai.fetch_doc":{url:"https://developers.openai.com/learn/docs-mcp"},"openai.list_api_endpoints":{},"openai.get_openapi_spec":{url:"https://api.openai.com/v1/responses",languages:["python"],codeExamplesOnly:true},
 "microsoft.search_docs":{query:"Python Azure Functions quickstart"},"microsoft.fetch_doc":{url:"https://learn.microsoft.com/en-us/azure/azure-functions/functions-overview"},"microsoft.search_code":{query:"Azure Functions HTTP trigger",language:"python"},
 "context7.resolve_library":{libraryName:"React",query:"useEffect cleanup"},"context7.query_docs":{libraryId:"/reactjs/react.dev",query:"useEffect cleanup",language:"javascript"}
};
let calls=0,execs=0,mode="ok",lastName="";
globalThis.fetch=async (url,opts)=>{
 calls++;const req=JSON.parse(opts.body);const provider=Object.values(pins).find(x=>x.endpoint===url)?.provider;assert.ok(provider);assert.equal(opts.redirect,"error");assert.ok(!opts.headers.Authorization);
 if(req.method==="notifications/initialized")return new Response(null,{status:202});
 let result;
 if(req.method==="initialize")result={protocolVersion:"2025-11-25",capabilities:{tools:{}}};
 else if(req.method==="tools/list")result={tools:Object.values(pins).filter(x=>x.provider===provider).map(x=>({name:x.name,inputSchema:mode==="drift"?{type:"object"}:x.schema,annotations:{readOnlyHint:mode==="write"?false:x.reviewedMissingHint?undefined:true}}))};
 else if(req.method==="tools/call"){execs++;lastName=req.params.name;result={content:[{type:"text",text:"Verified fixture data"}]};}
 else throw new Error("Unexpected");
 const payload=JSON.stringify({jsonrpc:"2.0",id:mode==="bad_id"?"mismatch":req.id,result});
 return new Response("event: message\ndata: "+payload+"\n\n",{headers:{"content-type":"text/event-stream"}});
};
let passed=0;
for(const [route,args] of Object.entries(cases)){
 const n=execs,r=await call({operation:"execute",route,arguments:args});
 assert.equal(r.status,"EXECUTED",r.detail);assert.equal(lastName,pins[route].name);assert.equal(execs,n+1);assert.equal(r.evidence_grade,"observed_direct_public_mcp");passed++;
 const p=await call({operation:"plan",route,arguments:args});assert.equal(p.status,"READY_TO_TEST");assert.equal(execs,n+1);passed++;
}
for(const modeName of ["drift","write","bad_id"]){mode=modeName;let before=execs;const r=await call({operation:"execute",route:"openai.search_docs",arguments:{query:"MCP"}});assert.equal(r.status,"PROVIDER_FAILED");assert.equal(execs,before);passed++;}
mode="ok";
for(const args of [{operation:"execute",route:"openai.fetch_doc",arguments:{url:"https://evil.example/a"}},{operation:"execute",route:"context7.resolve_library",arguments:{libraryName:"React",query:"hooks",token:"x"}},{operation:"execute",route:"microsoft.fetch_doc",arguments:{url:"https://learn.microsoft.com@evil.example/a"}}]){
 const before=calls,r=await call(args);assert.equal(r.status,"REFUSED");assert.equal(calls,before);passed++;
}
{const before=calls,r=await call({operation:"execute",route:"openai.search_docs",arguments:{query:"MCP"}},false);assert.equal(r.status,"REFUSED");assert.equal(calls,before);passed++;}
{const w=await call({operation:"workflow_execute",workflow_json:JSON.stringify([{id:"a",route:"math.dot",arguments:{x:[2,3],y:[4,5]}},{id:"b",route:"math.summary",arguments:{values:[{$ref:"a",path:"/value"},7]}}])});assert.equal(w.status,"WORKFLOW_EXECUTED");assert.equal(w.steps[1].receipt.result.mean,15);passed++;}
globalThis.fetch=original;
const status=await call({operation:"list"});assert.equal(status.routes.length,720);assert.equal(status.catalog.direct_public_mcp_route_count,60);passed++;
console.log("FIXTURE+WORKFLOW",passed,"PASS");
const receipts=[];
if(process.env.POCKET_TEST_LIVE==="1"){
 for(const [route,args] of Object.entries(cases)){
  const r=await call({operation:"execute",route,arguments:args});receipts.push({route,status:r.status,detail:r.detail,provider:r.result?.provider,upstream_tool:r.result?.upstream_tool,result_sha256:r.result_sha256,bytes:JSON.stringify(r.result??{}).length});console.log(route,r.status,r.detail??"",receipts.at(-1).bytes);
 }
}
await writeFile("upstream-verification.json",JSON.stringify({fixture_controls:passed,live:receipts},null,2)+"\n");
