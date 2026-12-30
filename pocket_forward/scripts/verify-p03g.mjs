import assert from "node:assert/strict";import {readFileSync,writeFileSync} from "node:fs";import worker from "../dist/server/index.js";
const read=p=>JSON.parse(readFileSync(p,"utf8")),cases=read("p03g-cases.json"),pins=read("worker/upstream-pins.json"),env={POCKET_EXECUTION_ENABLED:"true",POCKET_EXECUTION_OWNER_EMAIL:"owner@example.test"};let id=0;
async function call(operation,route,args,auth=true){
 const body=JSON.stringify({jsonrpc:"2.0",id:++id,method:"tools/call",params:{name:"pocket_execution",arguments:{operation,route,arguments:args}}});
 const req=new Request("https://pocket.test/mcp",{method:"POST",headers:auth?{"oai-authenticated-user-email":"owner@example.test","oai-authenticated-user-id":"fixture"}:{},body});
 return JSON.parse((await(await worker.fetch(req,env,{})).json()).result.content[0].text)
}
let mode="ok",active="",dispatch=0;const original=globalThis.fetch;
globalThis.fetch=async(url,opt)=>{
 const pin=pins[active];assert.equal(url,pin.endpoint);assert.equal(opt.redirect,"error");assert.equal(opt.headers.Authorization,undefined);
 const msg=JSON.parse(opt.body);assert.equal(opt.headers["Mcp-Method"],msg.method);
 if(msg.method==="notifications/initialized")return new Response(null,{status:202});
 let result;
 if(msg.method==="initialize")result={protocolVersion:"2025-06-18",capabilities:{tools:{}}};
 else if(msg.method==="tools/list")result={tools:[{name:pin.name,inputSchema:mode==="drift"?{}:pin.schema,annotations:mode==="write"?{readOnlyHint:false}:pin.reviewedMissingHint?{}:{readOnlyHint:true}}]};
 else if(msg.method==="tools/call"){dispatch++;assert.equal(msg.params.name,pin.name);result=read("p03g-evidence/"+pin.name+".json");
  if(mode==="error")result.isError=true;
  if(mode==="bad"){if(active.startsWith("grep."))result.content[0].text=result.content[0].text.replace("Repository: pallets/flask","Repository: other/repo");else if(active.endsWith("list_sections"))result.content[0].text="- title: X, use_cases: y, path: ../secret";else result.content[0].text="## Wrong title\nwrong"}
 }
 return new Response(JSON.stringify({jsonrpc:"2.0",id:msg.id,result}),{headers:{"content-type":"application/json"}})
};
let checks=0;const parity={};
try{
 for(const [route,args] of Object.entries(cases)){active=route;assert.equal((await call("plan",route,args)).status,"READY_TO_TEST");assert.equal((await call("execute",route,args,false)).status,"REFUSED");checks+=2;
  for(const m of ["ok","drift","write","error","bad"]){mode=m;const before=dispatch,r=await call("execute",route,args);assert.equal(r.status,m==="ok"?"EXECUTED":"PROVIDER_FAILED",JSON.stringify(r));assert.equal(dispatch-before,["ok","error","bad"].includes(m)?1:0);if(m==="ok")parity[route]=JSON.parse(r.result.content[0].text);checks++}
 }
 for(const [route,args] of [["grep.public_code_locations",{query:"def route(",repo:"pallets/flask",language:["Python"],useRegexp:true}],["grep.public_code_locations",{query:"foo.*",repo:"pallets/flask",language:["Python"]}],["grep.public_code_locations",{query:"def route(",repo:"https://other.test",language:["Python"]}],["svelte.list_sections",{token:"x"}],["svelte.get_documentation",{section:"../secret"}],["svelte.get_documentation",{section:["ai/remote-setup"]}]]){const before=dispatch;assert.equal((await call("execute",route,args)).status,"REFUSED");assert.equal(dispatch,before);checks++}
}finally{globalThis.fetch=original}
writeFileSync("p03g-evidence/worker-fixture-projection.json",JSON.stringify(parity,null,2));
console.log("Worker exact schema and transport fixture controls",checks);
if(process.argv.includes("--live")){const rows=[];for(const [route,args] of Object.entries(cases)){let r=await call("execute",route,args);rows.push(r);writeFileSync("p03g-evidence/worker-live.json",JSON.stringify(rows,null,2));console.log("WORKER LIVE",route,r.status,r.detail??"");if(r.status!=="EXECUTED")process.exit(1)}}
