import assert from 'node:assert/strict';import{execFileSync}from'node:child_process';import{writeFile}from'node:fs/promises';import worker from '../dist/server/index.js';
const env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'};let id=0,calls=0;const old=globalThis.fetch;globalThis.fetch=async()=>{calls++;throw Error('network prohibited')};
async function call(args,auth=true){const q=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:auth?{'content-type':'application/json','oai-authenticated-user-email':'owner@example.test','oai-authenticated-user-id':'p08o-local'}:{'content-type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:++id,method:'tools/call',params:{name:'pocket_execution',arguments:{operation:'execute',route:'research.cutoff',arguments:args}}})}),env,{});return JSON.parse((await q.json()).result.content[0].text)}
const py=JSON.parse(execFileSync('python3',['-c',`import json;from test_p08o import arguments,CASES;from pocket_executor import Executor;a=arguments();print(json.dumps({'args':a,'cases':CASES,'result':Executor().run('research.cutoff',a,'execute')['result']}))`],{cwd:new URL('../execution-bridge',import.meta.url),encoding:'utf8'}));
const failures=[];let checked=0;
const check=(label,fn)=>{checked++;try{fn()}catch(e){failures.push({label,error:String(e)})}};
try{
 const r=await call(py.args);assert.equal(r.status,'EXECUTED');
 for(const [i,c] of py.cases.entries()){const [p,o,status,lo,hi]=c,a=r.result.assessments[i];check('interval '+i,()=>{assert.equal(a.status,status);assert.deepEqual(a.publication_interval,[lo??p,hi??p]);assert.equal(a.observed_at,o);assert.equal(a.publication_precision,lo===null?'exact_utc_seconds':'partial_calendar_date')})}
 check('Python parity',()=>assert.deepEqual(r.result,py.result));
 for(const p of ['2019-02-29','2020-13','0001','2020-02-30','2020-01-01T00:00:00+00:00']){const x=await call({cutoff:py.args.cutoff,observations:[{published_at:p,observed_at:py.args.cutoff}]});check('invalid '+p,()=>assert.equal(x.status,'REFUSED'))}
 const denied=await call(py.args,false);check('owner gate',()=>{assert.equal(denied.status,'REFUSED');assert.equal(denied.attempted,false)});
 assert.equal(calls,0);await writeFile(process.argv.includes('--baseline')?'p08o-red.json':'p08o-proof.json',JSON.stringify({checked,failures,network_calls:calls,result:r.result},null,2));console.log({checked,failed:failures.length});assert.equal(failures.length,0)
}finally{globalThis.fetch=old}
