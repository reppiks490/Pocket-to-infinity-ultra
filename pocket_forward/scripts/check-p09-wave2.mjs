import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import worker from '../dist/server/index.js';
const email='p09-test@example.test',env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:email};
async function call(operation,route,args,auth=true){let req=new Request('https://pocket.test/mcp',{method:'POST',headers:auth?{'oai-authenticated-user-id':'p09','oai-authenticated-user-email':email}:{},body:JSON.stringify({id:1,jsonrpc:'2.0',method:'tools/call',params:{name:'pocket_execution',arguments:{operation,route,arguments:args}}})});let r=await(await worker.fetch(req,env,{})).json();return JSON.parse(r.result.content[0].text)}
let cases=[];const add=(r,a,x)=>cases.push([r,a,x]);
const p='dev.patch_lines',d='dev.declaration_diff',api='dev.api_contract_diff';
add(p,{source:['a','b','c'],hunks:[{start:1,remove:['b'],insert:['B','x']}]},{lines:['a','B','x','c'],removed:1,inserted:2});
add(p,{source:['a','b','c'],hunks:[{start:0,remove:['a'],insert:[]},{start:3,remove:[],insert:['end','']}]},{lines:['b','c','end',''],removed:1,inserted:2});
add(p,{source:[],hunks:[{start:0,remove:[],insert:['\tcode']}]},{lines:['\tcode'],removed:0,inserted:1});
add(p,{source:['same'],hunks:[]},{lines:['same'],removed:0,inserted:0});
add(d,{before:[['runtime','a','^1'],['dev','b','2']],after:[['runtime','a','^2'],['runtime','b','2']]},{added:[['runtime','b','2']],removed:[['dev','b','2']],changed:[['runtime','a','^1','^2']],unchanged:[]});
add(d,{before:[['peer','@scope/pkg','>=1'],['runtime','@scope/pkg','1']],after:[['runtime','@scope/pkg','1'],['peer','@scope/pkg','>=1']]},{added:[],removed:[],changed:[],unchanged:[['peer','@scope/pkg','>=1'],['runtime','@scope/pkg','1']]});
add(api,{before:[['read','function','(id)'],['old','constant','number']],after:[['read','function','(id,options)'],['new','constant','string']]},{added:['new'],removed:['old'],changed:['read'],unchanged:[],compatibility:'REVIEW_REQUIRED'});
add(api,{before:[['read','function','(id)']],after:[['read','function','(id)'],['new','type','X']]},{added:['new'],removed:[],changed:[],unchanged:['read'],compatibility:'NO_REMOVAL_OR_CHANGE_OBSERVED'});
add(api,{before:[['read','function','(id)']],after:[['read','method','(id)']]},{added:[],removed:[],changed:['read'],unchanged:[],compatibility:'REVIEW_REQUIRED'});
const neg=[ [p,{source:['a'],hunks:[{start:0,remove:['bad'],insert:[]}]}],[p,{source:['a'],hunks:[{start:0,remove:[],insert:[]}]}],[p,{source:['a'],hunks:[{start:true,remove:['a'],insert:[]}]}],[p,{source:['a'],hunks:[{start:0,remove:[],insert:['x']},{start:0,remove:[],insert:['y']}]}],[p,{source:['a','b'],hunks:[{start:0,remove:['a','b'],insert:[]},{start:1,remove:['b'],insert:[]}]}],[p,{source:['a'],hunks:[{start:2,remove:[],insert:['x']}]}],[p,{source:['a\nb'],hunks:[]}],[p,{source:['a'],hunks:[{start:0,remove:[],insert:['x'],path:'../outside'}]}],[d,{before:[['runtime','a','1'],['runtime','a','2']],after:[]}],[d,{before:[['unknown','a','1']],after:[]}],[d,{before:[['runtime','a','']],after:[]}],[api,{before:[['a','type','x'],['a','function','()']],after:[]}],[api,{before:[['a','exec','x']],after:[]}],[api,{before:[],after:[['a','type','']] }]];
neg.push([d,{before:[['runtime','a','1\n']],after:[]}],[api,{before:[['a','type','x\n']],after:[]}],[p,{source:['a'],hunks:[{start:0,remove:[],insert:['x\n']}]}]);
const py=JSON.parse(execFileSync('python',['-c',`import json,sys;sys.path.insert(0,'execution-bridge');from pocket_executor import Executor; e=Executor(); print(json.dumps([e.run(r,a,'execute') for r,a in json.load(sys.stdin)]))`],{input:JSON.stringify([...cases.map(c=>c.slice(0,2)),...neg]),encoding:'utf8'}));
for(let i=0;i<cases.length;i++){let [r,a,x]=cases[i],w=await call('execute',r,a);assert.equal(w.status,'EXECUTED',JSON.stringify(w));assert.deepEqual(w.result,x);assert.equal(py[i].status,'EXECUTED');assert.deepEqual(py[i].result,x);assert.equal((await call('plan',r,a)).status,'READY_TO_TEST');assert.equal((await call('execute',r,a,false)).status,'REFUSED')}
for(let i=0;i<neg.length;i++){let [r,a]=neg[i],w=await call('execute',r,a);assert.equal(w.status,'REFUSED',JSON.stringify(w));assert.equal(py[cases.length+i].status,'REFUSED')}
console.log(JSON.stringify({reference_and_parity:cases.length,negative_both:neg.length,owner_denial:cases.length}));
