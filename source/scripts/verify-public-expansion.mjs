import assert from "node:assert/strict";
import {writeFile} from "node:fs/promises";
import worker from "../dist/server/index.js";
const env={POCKET_EXECUTION_ENABLED:"true",POCKET_EXECUTION_OWNER_EMAIL:"owner@example.test"},identity="local-test";
const repo="reppiks490/Icarus-engine",sha="a".repeat(40);let seq=0;
async function call(args){const res=await worker.fetch(new Request("https://pocket.test/mcp",{method:"POST",headers:{"content-type":"application/json","oai-authenticated-user-id":identity,"oai-authenticated-user-email":"owner@example.test"},body:JSON.stringify({jsonrpc:"2.0",id:++seq,method:"tools/call",params:{name:"pocket_execution",arguments:args}})}),env,{});return JSON.parse((await res.json()).result.content[0].text)}
const cases=[
 ["github.issue",{repo,number:336},{number:336,state:"open",title:"x",body:"not returned"},{number:336,state:"open",title:"x"}],
 ["github.branches",{repo,limit:2},[{name:"main",commit:{sha},protected:false}],[{name:"main",sha,protected:false}]],
 ["github.tags",{repo,limit:2},[{name:"v1",commit:{sha}}],[{name:"v1",sha}]],
 ["github.releases",{repo,limit:2},[{id:1,tag_name:"v1",draft:false,prerelease:false,body:"not returned"}],[{id:1,tag_name:"v1",draft:false,prerelease:false}]],
 ["github.workflow_runs",{repo,limit:2},{workflow_runs:[{id:1,head_sha:sha,status:"completed",conclusion:"success",name:"test"}]},[{id:1,head_sha:sha,status:"completed",conclusion:"success",name:"test"}]],
 ["github.check_runs",{repo,ref:sha,limit:2},{check_runs:[{id:1,head_sha:sha,status:"completed",conclusion:"success",name:"ci"}]},[{id:1,head_sha:sha,status:"completed",conclusion:"success",name:"ci"}]],
 ["huggingface.model_search",{query:"Qwen3",limit:2},[{id:"Qwen/Qwen3",private:false,downloads:1}],[{id:"Qwen/Qwen3",private:false,downloads:1}]],
 ["huggingface.dataset_search",{query:"fineweb",limit:2},[{id:"HuggingFaceFW/fineweb",private:false,downloads:1}],[{id:"HuggingFaceFW/fineweb",private:false,downloads:1}]]
];
const native=globalThis.fetch;let passed=0;
for(const [route,args,input,want] of cases){
 let calls=0;
 globalThis.fetch=async (url)=>{calls++;assert.ok(/^https:\/\/(api.github.com|huggingface.co)\//.test(url));return new Response(JSON.stringify(input),{headers:{"content-type":"application/json"}});};
 const res=await call({operation:"execute",route,arguments:args});assert.equal(res.status,"EXECUTED",JSON.stringify(res));assert.deepEqual(res.result,want);assert.equal(calls,1);passed++;
 const neg=await call({operation:"execute",route,arguments:{...args,url:"https://internal"}});assert.equal(neg.status,"REFUSED");assert.equal(calls,1);passed++;
 globalThis.fetch=async()=>new Response(JSON.stringify({error:"unavailable"}),{headers:{"content-type":"application/json"}});
 assert.equal((await call({operation:"execute",route,arguments:args})).status,"PROVIDER_FAILED");passed++;
}
globalThis.fetch=native;
const receipts=[];
for(const [route,args] of cases){
 if(route==="github.check_runs")args.ref="main";
 const r=await call({operation:"execute",route,arguments:args});
 const {result,...receipt}=r;receipts.push({...receipt,records:Array.isArray(result)?result.length:result?1:0});console.log(route,r.status,receipts.at(-1).records,r.detail??"");
}
// A live read feeding local computation and hashing without sending derived content out.
const flow=await call({operation:"workflow_execute",steps:[
 {id:"repo",route:"github.repository",arguments:{repo}},
 {id:"models",route:"huggingface.model_search",arguments:{query:"Qwen3",limit:2}},
 {id:"hash",route:"math.sha256",arguments:{text:{$ref:"repo",path:"/full_name"}}},
 {id:"model_ids",route:"data.json_pointer",arguments:{value:{$ref:"models",path:""},pointer:"/0/id"}},
 {id:"stats",route:"text.metrics",arguments:{text:{$ref:"model_ids",path:"/value"}}}
]});
const flowReceipts=flow.steps?.map(({id,receipt})=>({id,status:receipt.status,result_sha256:receipt.result_sha256}))??[];
await writeFile("public-expansion-receipts.json",JSON.stringify({fixture_controls:passed,actual_public_reads:receipts,workflow_status:flow.status,workflow_steps:flowReceipts},null,2)+"\n");
console.log("Fixture controls",passed,"/24; live public reads",receipts.filter(x=>x.status==="EXECUTED").length,"/8; live/dependent workflow",flow.status,JSON.stringify(flowReceipts));
