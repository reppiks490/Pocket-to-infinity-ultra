import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {capacityAudit,parseRequest} from './capacity.mjs';
const here=fileURLToPath(new URL('.',import.meta.url));
const ROOT=fileURLToPath(new URL('../../../',import.meta.url));
const row=(id,start,end,weight)=>({id,start,end,weight});
const sample=()=>JSON.parse(readFileSync(here+'example.json','utf8'));
const N=2147483647;
function python(cases){
  let p=spawnSync('python3',['-B',here+'parity.py'],{cwd:ROOT,input:JSON.stringify(cases),encoding:'utf8',maxBuffer:32*1024*1024});
  assert.equal(p.status,0,p.stderr);
  return JSON.parse(p.stdout);
}
test('generated cross-language parity 140 independent plus 8 boundary fixtures',()=>{
  let state=198172;const rand=n=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state%n};
  const ids=['雪','𐀀','\uE000','a','é'];
  const cases=[];
  for(let n=0;n<140;n++){
    const lo=rand(8)-4,hi=lo+rand(14),capacity=rand(9);
    const intervals=Array.from({length:rand(20)},(_,i)=>{let a=rand(24)-10,b=a+rand(15);return row(ids[i%ids.length]+i,a,b,rand(9));});
    cases.push({window:[lo,hi],capacity,intervals});
  }
  cases.push(sample(),{window:[-2147483648,N],capacity:N,intervals:[row('big',-2147483648,N,N),row('other',-2147483648,N,N)]},
    {window:[0,0],capacity:0,intervals:[]},{window:[0,3],capacity:0,intervals:[row('zero',1,2,0)]},
    {window:[0,4],capacity:2,intervals:[row('left',0,2,2),row('right',2,4,2)]},
    {window:[0,3],capacity:2,intervals:Array.from({length:20},(_,i)=>row(String(i),0,3,i))},
    {window:[0,1],capacity:N,intervals:Array.from({length:2000},(_,i)=>row(String(i),0,1,N))},
    {window:[0,1],capacity:1,intervals:[row('𐀀',0,1,1),row('\uE000',0,1,1)]});
  const expected=python(cases);
  cases.forEach((c,i)=>assert.deepEqual(capacityAudit(c),expected[i],`case ${i}`));
});
test('independent small lattice brute oracle 100 cases',()=>{
  for(let i=0;i<100;i++){
    const intervals=[row('a',i%4-2,i%4+1,i%7),row('b',1,i%5+1,i%3)];
    const req={window:[0,5],capacity:i%6,intervals};
    const loads=Array.from({length:5},(_,i)=>intervals.filter(x=>x.start<=i&&i<x.end).reduce((s,x)=>s+x.weight,0));
    let r=capacityAudit(req);
    assert.equal(r.unit_time.demand_inside,String(loads.reduce((s,x)=>s+x,0)));
    assert.equal(r.unit_time.overload,String(loads.reduce((s,x)=>s+Math.max(0,x-req.capacity),0)));
    assert.equal(r.unit_time.unused_capacity,String(loads.reduce((s,x)=>s+Math.max(0,req.capacity-x),0)));
  }
});
test('Python-compatible Unicode ID and negative zero boundary',()=>{
  const req={window:[-0,1],capacity:-0,intervals:[row('\uFEFF',-0,1,1),row('\u0085a',0,1,2)]};
  assert.deepEqual(capacityAudit(req),python([req])[0]);
  for(const value of ['\u0085','\u001c',' '])assert.throws(()=>capacityAudit({window:[0,1],capacity:1,intervals:[row(value,0,1,1)]}));
});
test('strict API refusal',()=>{
  for (const req of [{window:[2,1],capacity:0,intervals:[]},{window:[0,1],capacity:true,intervals:[]},
    {window:[0,1],capacity:1,intervals:[row('a',0,1,1.1)]},{window:[0,1],capacity:1,intervals:[row('a',0,1,1),row('a',0,1,2)]},
    {window:[0,1],capacity:1,intervals:[row('\uD800',0,1,1)]},{window:[0,1],capacity:N+1,intervals:[]},
    {window:[0,1],capacity:1,intervals:[row('x',0,1,-1)]},{window:[0,1],capacity:1,intervals:Array.from({length:2001},(_,i)=>row(String(i),0,1,1))}])
    assert.throws(()=>capacityAudit(req));
});
test('strict lexical duplicate and noninteger refusal',()=>{
  for(const s of ['{"x":1,"x":2}','{"x":1.0}','{"x":1e0}','{"x":NaN}','{"x":2147483648}','{"x":01}','{"x":1,"\\u0078":2}','{"x":2} trailing','['.repeat(100)])
    assert.throws(()=>parseRequest(s));
});
test('exact fixed Node CLI and refusal',()=>{
  const cli=b=>spawnSync(process.execPath,[here+'cli.mjs'],{input:b,encoding:'utf8'});
  const good=cli(readFileSync(here+'example.json'));
  assert.equal(good.status,0);assert.equal(good.stderr,'');assert.equal(good.stdout,readFileSync(here+'example.expected.json','utf8'));
  for(const s of ['{}','{"window":[0,1],"capacity":1.0,"intervals":[]}','{"window":[0,1],"capacity":1,"capacity":2,"intervals":[]}',Buffer.from([0xff]),' '.repeat(1048577)]){
    const p=cli(s);assert.equal(p.status,2);assert.equal(p.stdout,'');assert.equal(JSON.parse(p.stderr).error.code,'INVALID_INPUT');
  }
});
