import assert from "node:assert/strict";
import {writeFile} from "node:fs/promises";
import worker from "../dist/server/index.js";
const env={POCKET_EXECUTION_ENABLED:"true",POCKET_EXECUTION_OWNER_EMAIL:"owner@example.test"},identity="local-verification-only";
const observations=[];
let seq=0;
async function call(args,enabled=env,auth=true) {
 const headers={"content-type":"application/json","accept":"application/json"};
 if(auth){headers["oai-authenticated-user-id"]=identity;headers["oai-authenticated-user-email"]="owner@example.test";}
 const response=await worker.fetch(new Request("https://pocket-to-infinity.test/mcp",{method:"POST",headers,body:JSON.stringify({jsonrpc:"2.0",id:++seq,method:"tools/call",params:{name:"pocket_execution",arguments:args}})}),enabled,{});
 assert.match(response.headers.get("cache-control"),/no-store/);
 const rpc=await response.json();const r=JSON.parse(rpc.result.content[0].text);return r;
}
const realFetch=globalThis.fetch;
const good=()=>new Response(JSON.stringify({full_name:"test/repo",private:false}),{headers:{"content-type":"application/json"}});
const request={operation:"execute",route:"github.repository",arguments:{repo:"test/repo"}};
// Concurrency: keep the two approved requests in flight; third must not reach provider.
let count=0,release;
const gate=new Promise(r=>release=r);
globalThis.fetch=async()=>{count++;await gate;return good();};
const first=call(request),second=call(request);
for(let i=0;i<100&&count!==2;i++)await new Promise(r=>setTimeout(r,5));
assert.equal(count,2);
const third=await call(request);assert.equal(third.attempted,false);assert.match(third.detail,/concurrency/);assert.equal(count,2);
release();assert.equal((await first).status,"EXECUTED");assert.equal((await second).status,"EXECUTED");
observations.push({test:"bounded in-flight provider requests",pass:true,provider_calls:count,suppressed_calls:1});
// Provider failure: 429 opens a short circuit; second attempt must not call.
count=0;globalThis.fetch=async()=>{count++;return new Response("busy",{status:429});};
const rate=await call(request),cool=await call(request);
assert.equal(rate.status,"PROVIDER_FAILED");assert.match(rate.detail,/429/);assert.equal(cool.attempted,false);assert.match(cool.detail,/cooling/);assert.equal(count,1);
observations.push({test:"429 cooldown no repeated calls",pass:true,provider_calls:1,suppressed_calls:1});
const later=Date.now;Date.now=()=>later()+31000;globalThis.fetch=async()=>good();const recovered=await call(request);Date.now=later;assert.equal(recovered.status,"EXECUTED");observations.push({test:"provider recovery after bounded cooldown",pass:true,clock:"fixture advanced 31 seconds"});
// Redirect/network rejection, three consecutive errors open an origin circuit.
count=0;globalThis.fetch=async()=>{count++;throw new Error("network unreachable");};
for(let i=0;i<3;i++)assert.equal((await call(request)).status,"PROVIDER_FAILED");
const suppressed=await call(request);assert.equal(suppressed.attempted,false);assert.equal(count,3);
observations.push({test:"network failure circuit",pass:true,provider_calls:3,suppressed_calls:1});
// Inject a valid model result, then oversized stream and invalid JSON from separate provider.
const model={operation:"execute",route:"huggingface.model",arguments:{model:"test/model"}};
globalThis.fetch=async()=>new Response(new Uint8Array(2000001).fill(32),{headers:{"content-type":"application/json"}});
const oversized=await call(model);assert.equal(oversized.status,"PROVIDER_FAILED");assert.match(oversized.detail,/bound/);
observations.push({test:"oversized response rejected",pass:true});
globalThis.fetch=async()=>new Response("{",{headers:{"content-type":"application/json"}});
assert.equal((await call(model)).status,"PROVIDER_FAILED");observations.push({test:"malformed JSON refused",pass:true});
globalThis.fetch=async()=>new Response(JSON.stringify({id:"test/model",private:true}),{headers:{"content-type":"application/json"}});
assert.equal((await call(model)).status,"PROVIDER_FAILED");observations.push({test:"private provider response refused",pass:true});
globalThis.fetch=async()=>new Response(JSON.stringify({id:"test/model",private:false}),{headers:{"content-type":"application/json"}});
assert.equal((await call(model)).status,"EXECUTED");observations.push({test:"clean response resumes service",pass:true});
globalThis.fetch=async()=>{throw new Error("must not run");};
for(const [label,args,enabled,auth] of [
 ["disabled execution",request,{},true],["unauthenticated request",request,env,false],
 ["unbound route",{operation:"execute",route:"shell.exec",arguments:{}},env,true],
 ["URL injection",{operation:"execute",route:"github.repository",arguments:{repo:"a/b?url=http://localhost"}},env,true],
 ["excessive inputs",{operation:"execute",route:"math.summary",arguments:{values:Array(1001).fill(1)}},env,true]
]){const r=await call(args,enabled,auth);assert.equal(r.attempted,false);assert.ok(["REFUSED","UNBOUND"].includes(r.status));observations.push({test:label,pass:true});}
globalThis.fetch=realFetch;
const status=await call({operation:"catalog_status"});assert.equal(status.catalog_records,3484);assert.equal(status.exact_name_count,3484);assert.equal(status.unbound_original_provider_records,3484);
observations.push({test:"all real catalog identities retained",pass:true,records:3484});
const r=await call({operation:"execute",route:"math.sha256",arguments:{text:"abc"}});assert.equal(r.result.sha256,"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad");observations.push({test:"local compute survives provider failure",pass:true});
await writeFile("worker-durability-receipts.json",JSON.stringify({context:"local built Worker, fault injections using mocked network; separate prior actual live tests",observations},null,2));
console.log("DURABILITY",observations.length,"/",observations.length,"PASS");
