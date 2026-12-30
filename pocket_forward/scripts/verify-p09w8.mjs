import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {createRequire} from 'node:module';
import {createHash} from 'node:crypto';
import {writeFileSync,mkdtempSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import worker from '../dist/server/index.js';
const semver=createRequire(import.meta.url)('semver'),C='dev.checksum_list_parse',L='dev.lock_version_inventory',matrix=[],neg=[];
const tmp=mkdtempSync(join(tmpdir(),'p09-gnu-'));try {
 for(let i=0;i<70;i++) {
  let algorithm=i%2?'sha256':'sha512',n=i%7+1,entries=[],lines=[];
  for(let j=0;j<n;j++){const path='artifact-'+j+'.bin',raw=Buffer.from(Array.from({length:i+j+1},(_,k)=>(k*31+i+j)%256));writeFileSync(join(tmp,path),raw);const mode=j%2?'binary':'text';
   const rawLine=execFileSync(algorithm+'sum',['--'+mode,path],{cwd:tmp,encoding:'utf8'}).trimEnd();
   const digest=createHash(algorithm).update(raw).digest('hex');assert.equal(rawLine,digest+' '+(mode==='binary'?'*':' ')+path);
   lines.unshift(j%3===0?digest.toUpperCase()+rawLine.slice(digest.length):rawLine);
   entries.push({path,digest,mode});
  }
  matrix.push([C,{algorithm,lines},{algorithm,entries,count:n,bytes_verified:false}]);
 }
} finally {rmSync(tmp,{recursive:true,force:true})}
matrix.push([C,{algorithm:'sha256',lines:[]},{algorithm:'sha256',entries:[],count:0,bytes_verified:false}]);
const versions=['0.0.0','1.0.0-alpha','1.0.0-alpha.1','1.0.0','1.0.0+a','1.0.0+b','1.0.1','2.0.0'];
const lex=(a,b)=>a<b?-1:a>b?1:0;
let state=3761;const rnd=n=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return (state>>>8)%n};
function oracle(entries){
 const packages=[...new Set(entries.map(x=>x[1]))].sort().map(name=>({name,versions:[...new Set(entries.filter(x=>x[1]===name).map(x=>x[2]))].sort((a,b)=>semver.compare(a,b)||lex(a,b)).map(version=>{const rows=entries.filter(x=>x[1]===name&&x[2]===version);return {version,locations:rows.map(x=>x[0]).sort(),integrities:[...new Set(rows.map(x=>x[3]))].sort()}})}));
 return {occurrences:entries.length,packages,multiple_exact_versions:packages.filter(p=>p.versions.length>1).map(p=>p.name),same_version_integrity_disagreements:packages.flatMap(p=>p.versions.filter(v=>v.integrities.length>1).map(v=>({name:p.name,version:v.version,integrities:v.integrities}))),bytes_verified:false};
}
for(let i=0;i<160;i++){const entries=Array.from({length:i===159?256:rnd(35)},(_,j)=>['dir'+j+'/pkg',['pkg','@x/p','z'][rnd(3)],versions[rnd(versions.length)],'integrity-'+rnd(4)]);matrix.push([L,{entries},oracle(entries)]);}
const digest='0'.repeat(64);for(const lines of [[digest+'  ../x'],[digest+'  /x'],[digest+' x'],['bad  x'],[digest+'  a b'],[digest+'  x',digest+' *x'],[digest+'  x\n'],[digest+'  x\\y'],[{}]])neg.push([C,{algorithm:'sha256',lines}]);
neg.push([C,{algorithm:'md5',lines:[]}],[C,{algorithm:'sha512',lines:[digest+'  x']}]);
for(const entries of [[['x','a','1.0.0','i'],['x','b','1.0.1','j']],[['../x','a','1.0.0','i']],[['x','a','1.0','i']],[['x','a','1.0.0','']], [['x','bad name','1.0.0','i']],[['x','a','1.0.0']],Array.from({length:257},(_,i)=>['x'+i,'a','1.0.0','i'])])neg.push([L,{entries}]);
const py=JSON.parse(execFileSync('python3',['-c',`import json,sys;from pocket_executor import Executor;e=Executor();print(json.dumps([e.run(r,a,'execute') for r,a in json.load(sys.stdin)]))`],{cwd:new URL('../execution-bridge',import.meta.url),input:JSON.stringify([...matrix.map(x=>x.slice(0,2)),...neg]),encoding:'utf8',maxBuffer:32*1024*1024}));
const email='p09@example.test',env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:email};let id=0;
async function call(operation,route,args,auth=true){let req=new Request('https://pocket.test/mcp',{method:'POST',headers:auth?{'oai-authenticated-user-id':'p09','oai-authenticated-user-email':email}:{},body:JSON.stringify({id:++id,jsonrpc:'2.0',method:'tools/call',params:{name:'pocket_execution',arguments:{operation,route,arguments:args}}})});let r=await(await worker.fetch(req,env,{})).json();return JSON.parse(r.result.content[0].text)}
let native=globalThis.fetch,calls=0;globalThis.fetch=async()=>{calls++;throw Error('network forbidden')};
try{for(let i=0;i<matrix.length;i++){const[r,a,want]=matrix[i],w=await call('execute',r,a);assert.equal(w.status,'EXECUTED',JSON.stringify(w));assert.deepEqual(w.result,want);assert.deepEqual(py[i].result,want);assert.equal((await call('plan',r,a)).status,'READY_TO_TEST');assert.equal((await call('execute',r,a,false)).status,'REFUSED')}
for(let i=0;i<neg.length;i++){const[r,a]=neg[i];assert.equal((await call('execute',r,a)).status,'REFUSED',JSON.stringify(a));assert.equal(py[matrix.length+i].status,'REFUSED')}assert.equal(calls,0)}finally{globalThis.fetch=native}
const result={checksum_cases:matrix.filter(x=>x[0]===C).length,lock_inventory_cases:matrix.filter(x=>x[0]===L).length,negative:neg.length,owner_refusals:matrix.length,network_dispatch:calls,oracle:'GNU sha256sum/sha512sum and Node OpenSSL; independent grouping with installed node-semver'};console.log(JSON.stringify(result));writeFileSync(new URL('../p09w8-reference.json',import.meta.url),JSON.stringify({result,matrix,neg})+'\n');
