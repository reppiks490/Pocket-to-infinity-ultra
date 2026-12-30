import assert from "node:assert/strict";import {readFileSync,writeFileSync} from "node:fs";import worker from "../dist/server/index.js";
const read=p=>JSON.parse(readFileSync(p,"utf8")),cases=read("p03d-cases.json"),pins=read("worker/upstream-pins.json"),env={POCKET_EXECUTION_ENABLED:"true",POCKET_EXECUTION_OWNER_EMAIL:"owner@example.test"};let id=0;
async function call(operation,route,args,auth=true){
 const body=JSON.stringify({jsonrpc:"2.0",id:++id,method:"tools/call",params:{name:"pocket_execution",arguments:{operation,route,arguments:args}}});
 const req=new Request("https://pocket.test/mcp",{method:"POST",headers:auth?{"oai-authenticated-user-email":"owner@example.test","oai-authenticated-user-id":"fixture"}:{},body});
 return JSON.parse((await(await worker.fetch(req,env,{})).json()).result.content[0].text)
}
let mode="ok",active="",dispatch=0;const original=globalThis.fetch;
globalThis.fetch=async(url,opt)=>{
 assert.equal(url,"https://pubmed.caseyjhand.com/mcp");assert.equal(opt.redirect,"error");assert.equal(opt.headers.Authorization,undefined);
 const msg=JSON.parse(opt.body),pin=pins[active];assert.equal(opt.headers["Mcp-Method"],msg.method);
 if(msg.method==="notifications/initialized")return new Response(null,{status:202});
 let result;
 if(msg.method==="initialize")result={protocolVersion:"2025-11-25",capabilities:{tools:{}}};
 else if(msg.method==="tools/list")result={tools:[{name:pin.name,inputSchema:mode==="input_drift"?{}:pin.schema,outputSchema:mode==="output_drift"?{}:pin.outputSchema,annotations:{readOnlyHint:mode!=="write"}}]};
 else if(msg.method==="tools/call"){dispatch++;assert.equal(opt.headers["Mcp-Name"],pin.name);result=read("p03d-evidence/"+pin.name+"-probe.json");
  if(mode==="business_error")result.structuredContent={error:{code:1}};
  if(mode==="mismatch"){if(active.endsWith("spell_check"))result.structuredContent.original="wrong";else if(active.endsWith("mesh_lookup"))result.structuredContent.offset=99;else result.structuredContent.records[0].requestedId="wrong"}
  if(mode==="unresolved")result.structuredContent={records:[{requestedId:"PMC3531190",pmcid:"PMC3531190",errmsg:"not resolved"}],totalConverted:0,totalSubmitted:1};
 }
 return new Response(JSON.stringify({jsonrpc:"2.0",id:msg.id,result}),{headers:{"content-type":"application/json"}})
};
let checks=0;
try{
 for(const [route,args] of Object.entries(cases)){
  active=route;assert.equal((await call("plan",route,args)).status,"READY_TO_TEST");assert.equal((await call("execute",route,args,false)).status,"REFUSED");checks+=2;
  for(const m of ["ok","input_drift","output_drift","write","business_error","mismatch"]){mode=m;const before=dispatch,r=await call("execute",route,args);assert.equal(r.status,m==="ok"?"EXECUTED":"PROVIDER_FAILED",JSON.stringify(r));assert.equal(dispatch-before,["ok","business_error","mismatch"].includes(m)?1:0);checks++}
 }
 for(const [route,args] of [["pubmed.spell_check",{query:"alice@example.com"}],["pubmed.spell_check",{query:"x\n"}],["pubmed.mesh_lookup",{query:"Photosynthesis",includeDetails:true}],["pubmed.mesh_lookup",{query:"Photosynthesis",maxResults:50}],["pubmed.convert_ids",{ids:["PMC3531190\n"],idType:"pmcid"}],["pubmed.convert_ids",{ids:["PMC3531190","PMC3531190"],idType:"pmcid"}],["pubmed.convert_ids",{ids:["https://doi.org/10.1/a"],idType:"doi"}]]){const before=dispatch;assert.equal((await call("execute",route,args)).status,"REFUSED");assert.equal(dispatch,before);checks++}
 active="pubmed.convert_ids";mode="unresolved";const r=await call("execute",active,cases[active]);assert.deepEqual(JSON.parse(r.result.content[0].text).records,[{requestedId:"PMC3531190",status:"unresolved"}]);checks++
}finally{globalThis.fetch=original}
console.log("Worker exact schema and transport fixture controls",checks);
if(process.argv.includes("--live")){const rows=[];for(const [route,args] of Object.entries(cases)){let r=await call("execute",route,args);rows.push(r);writeFileSync("p03d-evidence/worker-live.json",JSON.stringify(rows,null,2));console.log("WORKER LIVE",route,r.status,r.detail??"");if(r.status!=="EXECUTED")process.exit(1)}}
