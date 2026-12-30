import assert from "node:assert/strict";
import {execFileSync} from "node:child_process";
import worker from "../dist/server/index.js";
let seq=0;
const env={POCKET_EXECUTION_ENABLED:"true",POCKET_EXECUTION_OWNER_EMAIL:"owner@example.test"};
const pin=await worker.fetch(new Request("https://pocket.test/mcp",{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({jsonrpc:"2.0",id:++seq,method:"tools/list"})}),env,{});
const list=await pin.json();assert.ok(list.result.tools.find(t=>t.name==="pocket_execution").inputSchema.properties.operation.enum.includes("recommend"));
async function execute(args,authorized=true){
 const headers={"content-type":"application/json",accept:"application/json"};
 if(authorized){headers["oai-authenticated-user-id"]="fixture";headers["oai-authenticated-user-email"]="owner@example.test"}
 const r=await worker.fetch(new Request("https://pocket.test/mcp",{method:"POST",headers,body:JSON.stringify({jsonrpc:"2.0",id:++seq,method:"tools/call",params:{name:"pocket_execution",arguments:args}})}),env,{});
 const p=await r.json();if(p.error&&args.operation==="recommend"&&args.query.length>512&&p.error.code===-32602)return {status:"REFUSED",selected:null,attempted:false,protocol_refusal:true};if(!p.result)throw Error(JSON.stringify({args,p}));return JSON.parse(p.result.content[0].text);
}
const cases=JSON.parse(execFileSync("python3",["-c","import json;from test_routing import CASES;print(json.dumps(CASES))"],{cwd:new URL("../execution-bridge",import.meta.url),encoding:"utf8"}));
let n=0;for(const [query,options,status,selected] of cases){
 const r=await execute({operation:"recommend",query,arguments:options});
 assert.equal(r.status,status,query+": "+JSON.stringify(r));assert.equal(r.selected,selected,query);assert.equal(r.attempted,false,query);n++;
}
const a=await execute({operation:"recommend",query:"mean median",arguments:{route_arguments:{values:[3,4,5]}}});
const b=await execute({operation:"recommend",query:"hash text",arguments:{route_arguments:{text:"Pocket"}}});
const w=await execute({operation:"workflow_execute",steps:[{id:"one",route:a.selected,arguments:{values:[3,4,5]}},{id:"two",route:b.selected,arguments:{text:"Pocket"}}]});
assert.equal(w.status,"WORKFLOW_EXECUTED",JSON.stringify(w));assert.equal(w.steps[0].receipt.result.mean,4);
const denied=await execute({operation:"execute",route:"math.summary",arguments:{values:[1]}},false);
assert.equal(denied.status,"REFUSED");assert.equal(denied.attempted,false);
const unchanged=await execute({operation:"list"});assert.equal(unchanged.routes.length,720);
console.log(JSON.stringify({worker_cases:n,workflow:w.status,guard:denied.status,route_count:unchanged.routes.length}));
