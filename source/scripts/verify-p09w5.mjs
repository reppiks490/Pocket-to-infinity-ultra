import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {execFileSync} from 'node:child_process';
import {writeFileSync} from 'node:fs';
import worker from '../dist/server/index.js';
const require=createRequire(import.meta.url),semver=require('semver');
const route='dev.npm_range_select',vs=[];
for(let x=0;x<4;x++)for(let y=0;y<4;y++)for(let z=0;z<3;z++){let v=x+'.'+y+'.'+z;vs.push(v,v+'-0',v+'-alpha.1',v+'-beta.2')}
const ranges=['*','0','1','2.x','1.X.*','1.3','0.2.x','2.2.*','^0.0.1','^0.1.2','^1.2.3','~1.3.0','>=1.0.0 <2.0.0','1.0.0 - 1.3.2','1.0.0 || 2.1.0','>=1.2.0-beta.2 <2.0.0','>=1.2.0-0 <1.3.0','^1.2.0-beta.2','~1.2.0-beta.2','>1.2.0-0 <=1.2.0','0.1.x || 2.3.x','1.2.3+build'];
for(let i=0;i<4;i++)for(let j=0;j<4;j++)for(let k=0;k<3;k++){let v=i+'.'+j+'.'+k;ranges.push('^'+v,'~'+v,'>='+v+'-alpha.1 <'+(i+1)+'.0.0')}
const matrix=ranges.map(range=>{let versions=vs.slice().reverse(),matching=versions.filter(v=>semver.satisfies(v,range)).sort((a,b)=>semver.rcompare(a,b)||(a<b?-1:a>b?1:0));return [{versions,range},{selected:matching[0]??null,matching}]});
const negative=['','1.2.x.x','||1.0.0','1.0.0||','git+https://example.test/x','npm:foo@1','latest','>= 1.0.0','^1.2','1.2.3 - 2','01.2.3','1.0.0,2.0.0'].map(range=>({versions:['1.0.0'],range}));negative.push({versions:['1.0.0','1.0.0'],range:'*'},{versions:[{}],range:'*'});
let email='p09@example.test',env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:email},id=0;
async function call(operation,a,auth=true){const req=new Request('https://pocket.test/mcp',{method:'POST',headers:auth?{'oai-authenticated-user-id':'p09','oai-authenticated-user-email':email}:{},body:JSON.stringify({id:++id,jsonrpc:'2.0',method:'tools/call',params:{name:'pocket_execution',arguments:{operation,route,arguments:a}}})});let r=await(await worker.fetch(req,env,{})).json();return JSON.parse(r.result.content[0].text)}
const py=JSON.parse(execFileSync('python3',['-c',`import sys,json;from pocket_executor import Executor;e=Executor();print(json.dumps([e.run('dev.npm_range_select',a,'execute') for a in json.load(sys.stdin)]))`],{cwd:new URL('../execution-bridge',import.meta.url),input:JSON.stringify([...matrix.map(x=>x[0]),...negative]),encoding:'utf8',maxBuffer:32*1024*1024}));
let native=globalThis.fetch,calls=0;globalThis.fetch=async()=>{calls++;throw Error('network forbidden')};
try{
 for(let i=0;i<matrix.length;i++){let[a,want]=matrix[i],w=await call('execute',a);assert.equal(w.status,'EXECUTED',JSON.stringify(w));assert.deepEqual(w.result,want,a.range);assert.deepEqual(py[i].result,want,a.range);assert.equal((await call('plan',a)).status,'READY_TO_TEST')}
 for(let i=0;i<negative.length;i++){assert.equal((await call('execute',negative[i])).status,'REFUSED',JSON.stringify(negative[i]));assert.equal(py[matrix.length+i].status,'REFUSED')}
 assert.equal((await call('execute',matrix[0][0],false)).status,'REFUSED');assert.equal(calls,0);
}finally{globalThis.fetch=native}
const result={oracle:'installed node-semver '+require('semver/package.json').version,reference_cases:matrix.length,candidate_versions:vs.length,comparisons:matrix.length*vs.length,negative:negative.length,network_dispatch:calls};
console.log(JSON.stringify(result));writeFileSync(new URL('../p09w5-reference.json',import.meta.url),JSON.stringify({result,matrix,negative}));
