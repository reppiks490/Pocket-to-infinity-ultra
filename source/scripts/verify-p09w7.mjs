import assert from 'node:assert/strict';import{createRequire}from'node:module';import{execFileSync}from'node:child_process';import{writeFileSync}from'node:fs';import worker from '../dist/server/index.js';
const semver=createRequire(import.meta.url)('semver'),L='dev.lock_closure',V='dev.semver_change',matrix=[],neg=[];
let state=78345;const rnd=n=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state%n};
const sorts=(a,b)=>a<b?-1:a>b?1:0,scopes=['runtime','dev','peer','optional'];
function closureOracle(a){
 const paths=new Map(),known=new Set(a.packages),selected=new Set(a.scopes);
 // Enumerate all simple paths independently; choose shortest then lexicographic path.
 function visit(path){const end=path.at(-1),p=paths.get(end);if(!p||path.length<p.length||path.length===p.length&&JSON.stringify(path)<JSON.stringify(p))paths.set(end,path);
  for(const [src,dst,scope]of a.dependencies)if(src===end&&selected.has(scope)&&known.has(dst)&&!path.includes(dst))visit([...path,dst])}
 for(const root of a.roots)visit([root]);
 const reachable=[...paths].sort((a,b)=>sorts(a[0],b[0])).map(([package_,p])=>({package:package_,distance:p.length-1,via:p.length===1?null:p.at(-2),root:p[0]}));
 const missing=a.dependencies.filter(([src,dst,scope])=>paths.has(src)&&!known.has(dst)&&selected.has(scope)).map(([consumer,dependency,scope])=>({consumer,dependency,scope,root:paths.get(consumer)[0],distance:paths.get(consumer).length})).sort((a,b)=>sorts(a.consumer,b.consumer)||sorts(a.dependency,b.dependency)||sorts(a.scope,b.scope));
 return {reachable,unreachable:a.packages.filter(x=>!paths.has(x)).sort(),missing,all_reachable_selected_targets_present:missing.length===0}
}
for(let k=0;k<150;k++){let n=3+rnd(5),packages=Array.from({length:n},(_,i)=>'p'+i),deps=[];
 for(let i=0;i<n;i++)for(let j=0;j<n+2;j++)if(rnd(4)===0)deps.push([packages[i],j<n?packages[j]:'missing'+j,scopes[rnd(4)]]);
 let a={packages,roots:packages.filter((_,i)=>i===0||rnd(5)===0),dependencies:deps,scopes:scopes.filter((_,i)=>i===0||rnd(2)===0)};matrix.push([L,a,closureOracle(a)])}
const witness={packages:['app','b','c','d','orphan'],roots:['app'],dependencies:[['app','c','runtime'],['app','b','runtime'],['c','d','runtime'],['b','d','runtime'],['d','app','runtime'],['orphan','missing','runtime'],['d','missing','optional']],scopes:['runtime','optional']};matrix.push([L,witness,closureOracle(witness)]);
// A long chain proves bounded non-recursive traversal. Oracle closed form.
const big=Array.from({length:256},(_,i)=>'p'+String(i).padStart(3,'0')),a={packages:big,roots:[big[0]],dependencies:big.slice(1).map((x,i)=>[big[i],x,'runtime']),scopes:['runtime']};
matrix.push([L,a,{reachable:big.map((x,i)=>({package:x,distance:i,via:i?big[i-1]:null,root:big[0]})),unreachable:[],missing:[],all_reachable_selected_targets_present:true}]);
const versions=['0.0.0','0.1.0','1.0.0-0','1.0.0-alpha.1','1.0.0-alpha.2','1.0.0-rc.2','1.0.0','1.0.0+x','1.0.0+y','1.0.1','1.1.0','2.0.0','2.0.1-pre','3.0.0'];
for(const before of versions)for(const after of versions){const b=new semver.SemVer(before),c=new semver.SemVer(after),i=['major','minor','patch'].find(k=>b[k]!==c[k]),d=semver.compare(b,c);matrix.push([V,{before,after},{direction:d<0?'UPGRADE':d>0?'DOWNGRADE':'SAME_PRECEDENCE',core_change:i||'none',prerelease_changed:JSON.stringify(b.prerelease)!==JSON.stringify(c.prerelease),before_prerelease:b.prerelease.length>0,after_prerelease:c.prerelease.length>0,build_changed:JSON.stringify(b.build)!==JSON.stringify(c.build),exact_identity:before===after,compatibility_proven:false}])}
matrix.push([V,{before:'9007199254740993.0.0',after:'9007199254740994.0.0'},{direction:'UPGRADE',core_change:'major',prerelease_changed:false,before_prerelease:false,after_prerelease:false,build_changed:false,exact_identity:false,compatibility_proven:false}]);
for(const patch of [{packages:['app','app']},{roots:['missing']},{roots:['app','app']},{roots:[]},{dependencies:[['x','app','runtime']]},{dependencies:[['app','x','runtime'],['app','x','runtime']]},{dependencies:[['app','x','unknown']]},{scopes:['runtime','runtime']},{scopes:[]},{dependencies:[['app','x',{}]]}])neg.push([L,{packages:['app'],roots:['app'],dependencies:[],scopes:['runtime'],...patch}]);
for(const before of ['1','v1.0.0','1.0.0-01','01.0.0','1.0.0+',{},'1.0.0\n'])neg.push([V,{before,after:'1.0.0'}]);
const py=JSON.parse(execFileSync('python3',['-c',`import json,sys;from pocket_executor import Executor;e=Executor();print(json.dumps([e.run(r,a,'execute') for r,a in json.load(sys.stdin)]))`],{cwd:new URL('../execution-bridge',import.meta.url),input:JSON.stringify([...matrix.map(x=>x.slice(0,2)),...neg]),encoding:'utf8',maxBuffer:32*1024*1024}));
const email='p09@example.test',env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:email};let id=0;
async function call(operation,route,args,auth=true){let req=new Request('https://pocket.test/mcp',{method:'POST',headers:auth?{'oai-authenticated-user-id':'p09','oai-authenticated-user-email':email}:{},body:JSON.stringify({id:++id,jsonrpc:'2.0',method:'tools/call',params:{name:'pocket_execution',arguments:{operation,route,arguments:args}}})});let r=await(await worker.fetch(req,env,{})).json();return JSON.parse(r.result.content[0].text)}
let native=globalThis.fetch,calls=0;globalThis.fetch=async()=>{calls++;throw Error('network forbidden')};
try{for(let i=0;i<matrix.length;i++){const[r,a,want]=matrix[i],w=await call('execute',r,a);assert.equal(w.status,'EXECUTED',JSON.stringify(w));assert.deepEqual(w.result,want);assert.deepEqual(py[i].result,want);assert.equal((await call('plan',r,a)).status,'READY_TO_TEST');assert.equal((await call('execute',r,a,false)).status,'REFUSED')}
for(let i=0;i<neg.length;i++){const[r,a]=neg[i];assert.equal((await call('execute',r,a)).status,'REFUSED',JSON.stringify(a));assert.equal(py[matrix.length+i].status,'REFUSED')}assert.equal(calls,0)}finally{globalThis.fetch=native}
const result={closure_cases:matrix.filter(x=>x[0]===L).length,version_cases:matrix.filter(x=>x[0]===V).length,negative:neg.length,owner_refusals:matrix.length,network_dispatch:calls,oracle:'exhaustive simple paths and installed Node semver'};console.log(JSON.stringify(result));writeFileSync(new URL('../p09w7-reference.json',import.meta.url),JSON.stringify({result,matrix,neg})+'\n');
