import assert from "node:assert/strict";
import {writeFile,readFile} from "node:fs/promises";
import worker from "../dist/server/index.js";
import {createHash} from "node:crypto";
let seq=0;
const env={POCKET_EXECUTION_ENABLED:"true",POCKET_EXECUTION_OWNER_EMAIL:"owner@example.test"};
const identity="local-verification-only";
async function rpc(w,method,params={},enabled=env,authenticated=true) {
 const headers={"content-type":"application/json",accept:"application/json"};
 if(authenticated){headers["oai-authenticated-user-id"]=identity;headers["oai-authenticated-user-email"]="owner@example.test";}
 const response=await w.fetch(new Request("https://pocket-to-infinity.test/mcp",{method:"POST",headers,body:JSON.stringify({jsonrpc:"2.0",id:++seq,method,params})}),enabled,{});
 return response.json();
}
async function call(args,enabled=env,authenticated=true) {
 const r=await rpc(worker,"tools/call",{name:"pocket_execution",arguments:args},enabled,authenticated);
 const data=JSON.parse(r.result.content[0].text);return {data,isError:r.result.isError};
}
const updated=await worker.fetch(new Request("https://pocket-to-infinity.test/classic"),{},{});
assert.equal(createHash("sha256").update(await updated.text()).digest("hex"),(await readFile(new URL("../original-rendered-html.sha256",import.meta.url),"utf8")).trim(),"Original rendered HTML must be byte-identical");
const l=await rpc(worker,"tools/list");
assert.deepEqual(l.result.tools.map(x=>x.name),["pocket_to_infinity","pocket_execution","pocket_task"]);
const list=await call({operation:"list"});assert.equal(list.data.routes.length,720);assert.equal(list.data.catalog.catalog_records,3484);assert.equal(list.data.catalog.exact_name_count,3484);
assert.equal(list.data.catalog.full_original_provider_calls_verified,0);
assert.equal(list.data.catalog.unbound_original_provider_records,3484);
const plan=await call({operation:"plan",route:"github.repository",arguments:{repo:"reppiks490/Icarus-engine"}});
assert.equal(plan.data.status,"READY_TO_TEST");assert.equal(plan.data.attempted,false);
for(const [args,enabled,authenticated,want] of [
 [{operation:"execute",route:"math.summary",arguments:{values:[1,2]}},{},true,"REFUSED"],
 [{operation:"execute",route:"math.summary",arguments:{values:[1,2]}},env,false,"REFUSED"],
 [{operation:"execute",route:"github.repository",arguments:{repo:"http://internal/secret"}},env,true,"REFUSED"],
 [{operation:"execute",route:"github.push",arguments:{}},env,true,"UNBOUND"],
 [{operation:"execute",route:"math.summary",arguments:{values:[true]}},env,true,"REFUSED"],
 [{operation:"execute",route:"math.summary",arguments:{values:[1],command:"rm"}},env,true,"REFUSED"]
]){
 const r=await call(args,enabled,authenticated);assert.equal(r.data.status,want);assert.equal(r.data.attempted,false);assert.equal(r.isError,true);
}
const cases=[
 ["pocket.overview",{}],
 ["pocket.search",{query:"Serena",kind:"adapter",limit:2}],
 ["pocket.get",{query:"Serena",kind:"adapter"}],
 ["github.repository",{repo:"reppiks490/Icarus-engine"}],
 ["github.commit",{repo:"reppiks490/Icarus-engine",ref:"main"}],
 ["github.pull_request",{repo:"reppiks490/Icarus-engine",number:336}],
 ["huggingface.model",{model:"Qwen/Qwen3-0.6B"}],
 ["huggingface.dataset",{dataset:"HuggingFaceFW/fineweb"}],
 ["math.summary",{values:[1,2,3,4,5]}],
 ["math.sha256",{text:"Pocket to Infinity v8 execution candidate"}]
];
const receipts=[];
const livePublic=process.argv.includes("--live-public");
for(const [route,args] of cases){
 if(!livePublic&&(route.startsWith("github.")||route.startsWith("huggingface.")))continue;
 const r=await call({operation:"execute",route,arguments:args});
 const x=r.data;let proof={};
 if(x.status==="EXECUTED"){
  assert.equal(r.isError,false);assert.match(x.result_sha256,/^[a-f0-9]{64}$/);
  const keys=["name","counts","query","count","full_name","sha","number","state","id","mean","sha256"];
  proof=Object.fromEntries(keys.filter(k=>Object.hasOwn(x.result,k)).map(k=>[k,x.result[k]]));
 } else assert.equal(r.isError,true);
 const {result,...rest}=x;receipts.push({...rest,proof});console.log(route,x.status,JSON.stringify(proof));
}
const out={base_sha:"263452647c40c4dcbf17b476974648a15c329aad",test_context:"local built Worker MCP handler with simulated Site authentication and operator enablement, actual real local routines; external public HTTPS reads only with explicit --live-public; not deployed",checks:{original_html_byte_identical:true,original_registry_counts_preserved:true,three_mcp_tools:true,negative_controls:6},receipts,verified:receipts.filter(r=>r.status==="EXECUTED").length};
await writeFile("worker-execution-receipts.json",JSON.stringify(out,null,2)+"\n");
console.log("Worker actual routes",out.verified,"/",receipts.length);
