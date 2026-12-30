import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import worker from '../dist/server/index.js';
const email="p09-test@example.test",env={POCKET_EXECUTION_ENABLED:"true",POCKET_EXECUTION_OWNER_EMAIL:email};
async function call(operation,route,args,auth=true){
 const body=JSON.stringify({id:1,jsonrpc:"2.0",method:"tools/call",params:{name:"pocket_execution",arguments:{operation,route,arguments:args}}});
 const req=new Request("https://pocket.test/mcp",{method:"POST",headers:auth?{"oai-authenticated-user-id":"p09","oai-authenticated-user-email":email}:{},body});
 return JSON.parse((await (await worker.fetch(req,env,{})).json()).result.content[0].text)
}
const h="0".repeat(64),j="1".repeat(64),v="1.2.3";
const observed=JSON.parse(readFileSync("p09-live-npm-receipt.json","utf8")).result.records;
const cases=[
 ["dev.semver_compare",{left:"1.0.0-alpha",right:"1.0.0-alpha.1"},{order:-1}],
 ["dev.semver_compare",{left:"1.0.0-beta.2",right:"1.0.0-beta.11"},{order:-1}],
 ["dev.semver_compare",{left:"1.0.0-rc.1",right:"1.0.0"},{order:-1}],
 ["dev.semver_compare",{left:"12345678901234567890.0.0",right:"12345678901234567889.0.0"},{order:1}],
 ["dev.semver_compare",{left:v+"+a",right:v+"+b"},{order:0}],
 ["dev.semver_select",{versions:["1.0.0","1.5.0-beta","1.4.0","2.0.0"],constraints:[">=1.0.0","<2.0.0"],include_prerelease:false},{selected:"1.4.0",matching:["1.4.0","1.0.0"]}],
 ["dev.semver_select",{versions:["1.0.0+z","1.0.0+a"],constraints:["=1.0.0"],include_prerelease:false},{selected:"1.0.0+a",matching:["1.0.0+a","1.0.0+z"]}],
 ["dev.semver_select",{versions:["1.0.0"],constraints:[">2.0.0"],include_prerelease:false},{selected:null,matching:[]}],
 ["dev.semver_select",{versions:[observed.version],constraints:[">=4.0.0","<5.0.0"],include_prerelease:false},{selected:observed.version,matching:[observed.version]}],
 ["dev.license_policy",{expression:observed.license,allowed:["MIT"],denied:[]},{decision:"ALLOW",identifiers:["MIT"],unknown:[]}],
 ["dev.license_policy",{expression:"MIT OR GPL-3.0-only AND Unknown",allowed:["MIT"],denied:["GPL-3.0-only"]},{decision:"ALLOW",identifiers:["GPL-3.0-only","MIT","Unknown"],unknown:["Unknown"]}],
 ["dev.license_policy",{expression:"GPL-2.0-only WITH Classpath-exception-2.0",allowed:["GPL-2.0-only"],denied:[]},{decision:"REVIEW",identifiers:["GPL-2.0-only WITH Classpath-exception-2.0"],unknown:["GPL-2.0-only WITH Classpath-exception-2.0"]}],
 ["dev.license_policy",{expression:"MIT AND (GPL-2.0-only OR Unknown)",allowed:["MIT"],denied:["GPL-2.0-only"]},{decision:"REVIEW",identifiers:["GPL-2.0-only","MIT","Unknown"],unknown:["Unknown"]}],
 ["dev.dependency_audit",{installed:[["a",v],["b","2.0.0"]],requirements:[["a","b","<2.0.0"],["a","c",">=1.0.0"]]}, {checked:2,satisfied:0,findings:[{from:"a",dependency:"b",constraint:"<2.0.0",status:"VERSION_CONFLICT",installed:"2.0.0"},{from:"a",dependency:"c",constraint:">=1.0.0",status:"MISSING",installed:null}]}],
 ["dev.lock_diff",{before:[["a",v,"same"],["b",v,"old"]],after:[["a",v,"different"],["b","2.0.0","old"]]}, {added:[],removed:[],version_changed:["b"],integrity_changed:["a"],same_version_integrity_changed:["a"],unchanged:[]}],
 ["dev.manifest_verify",{expected:[["a",h],["b",j]],observed:[["a",j],["b",j],["c",h]]},{valid:false,matched:["b"],missing:[],unexpected:["c"],mismatched:["a"]}],
 ["dev.manifest_verify",{expected:[],observed:[]},{valid:true,matched:[],missing:[],unexpected:[],mismatched:[]}],
];
const negatives=[
 ["dev.semver_compare",{left:"1.01.0",right:v}],
 ["dev.semver_compare",{left:"1.0.0-01",right:v}],
 ["dev.semver_compare",{left:"1.0",right:v}],
 ["dev.semver_select",{versions:[v,v],constraints:[],include_prerelease:false}],
 ["dev.semver_select",{versions:[v],constraints:["^1.0.0"],include_prerelease:false}],
 ["dev.semver_select",{versions:[v],constraints:[],include_prerelease:1}],
 ["dev.dependency_audit",{installed:[["a",v],["a",v]],requirements:[]}],
 ["dev.dependency_audit",{installed:[["a",v]],requirements:[["b","a",">=1.0.0"]]}],
 ["dev.license_policy",{expression:"MIT OR",allowed:["MIT"],denied:[]}],
 ["dev.license_policy",{expression:"MIT",allowed:["MIT"],denied:["MIT"]}],
 ["dev.license_policy",{expression:"(MIT",allowed:["MIT"],denied:[]}],
 ["dev.lock_diff",{before:[["a",v,"x"],["a",v,"y"]],after:[]}],
 ["dev.manifest_verify",{expected:[["../a",h]],observed:[]}],
 ["dev.manifest_verify",{expected:[["a",h],["a",h]],observed:[]}],
 ["dev.manifest_verify",{expected:[["a","g".repeat(64)]],observed:[]}],
];
const py=JSON.parse(execFileSync("python",["-c",`import json,sys;sys.path.insert(0,'execution-bridge');from pocket_executor import Executor; e=Executor(); print(json.dumps([e.run(r,a,'execute') for r,a in json.load(sys.stdin)]))`],{input:JSON.stringify([...cases.map(c=>c.slice(0,2)),...negatives]),encoding:"utf8",env:{...process.env,PYTHONDONTWRITEBYTECODE:"1"}}));
for(let i=0;i<cases.length;i++){
 const [r,a,expected]=cases[i];const p=await call("plan",r,a);assert.equal(p.status,"READY_TO_TEST",r);
 const w=await call("execute",r,a);assert.equal(w.status,"EXECUTED",r);assert.deepEqual(w.result,expected,r);assert.equal(py[i].status,"EXECUTED",r);assert.deepEqual(py[i].result,expected,r);
 assert.equal((await call("execute",r,a,false)).status,"REFUSED",r);
}
for(let i=0;i<negatives.length;i++){const [r,a]=negatives[i];assert.equal((await call("execute",r,a)).status,"REFUSED",r);assert.equal(py[cases.length+i].status,"REFUSED",r)}
console.log(JSON.stringify({positive_reference_and_parity:cases.length,negative_both:negatives.length,owner_refusals:cases.length,real_metadata_package:observed.name,real_metadata_version:observed.version}));
