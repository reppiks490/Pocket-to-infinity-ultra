import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {compose,parseRequest} from './compose.mjs';
const here=fileURLToPath(new URL('.',import.meta.url));
const ROOT=fileURLToPath(new URL('../../../',import.meta.url));
const rawFixture=()=>readFileSync(here+'example.json','utf8');
function raw(v){
 if(typeof v==='bigint')return String(v);
 if(typeof v==='number'){if(Object.is(v,-0))return '-0.0';const s=String(v);return /[.eE]/.test(s)?s:s+'.0'}
 if(Array.isArray(v))return '['+v.map(raw).join(',')+']';
 if(v&&typeof v==='object')return '{'+Object.keys(v).map(k=>JSON.stringify(k)+':'+raw(v[k])).join(',')+'}';
 return JSON.stringify(v);
}
function stage(a,b,loss=false){
 const edges=a.map((source,i)=>({source,target:b[i%b.length],version:'selected'}));
 if(loss)edges.push({source:'unknown',target:'unknown',version:'other'});
 return {source_vocab:a,target_vocab:b,selected_version:'selected',cardinality:a.length===b.length?'one_to_one':'many_to_one',edges};
}
function py(cases){
 const p=spawnSync('python3',['-B',here+'parity.py'],{cwd:ROOT,input:JSON.stringify(cases),encoding:'utf8',maxBuffer:32*1024*1024});
 assert.equal(p.status,0,p.stderr);return JSON.parse(p.stdout);
}
test('140 independent generated and 5 typed boundary Node/Python paired projections',()=>{
 let state=481;const rand=n=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state%n};
 const cases=[];
 const pool=[false,true,1n,2n,-10n,9007199254740992n,1.0,-0.0,2.5,'1','雪','𐀀','\uE000'];
 for(let i=0;i<140;i++){
  const shift=rand(pool.length),a=pool.slice(shift).concat(pool.slice(0,shift)).slice(0,4+rand(8));
  const b=Array.from({length:1+rand(a.length)},(_,i)=>'mid'+i);
  const c=Array.from({length:1+rand(b.length)},(_,i)=>'out'+i);
  const q={a_to_b:stage(a,b,true),b_to_c:stage(b,c)};
  if(i%2){q.a_to_b.source_vocab.reverse();q.b_to_c.edges.reverse()}
  cases.push(raw(q));
 }
 const big=(1n<<2048n)-1n;
 cases.push(rawFixture(),
  raw({a_to_b:stage([true,1n,1.0,'1'],[false,0n,0.0,'0']),b_to_c:stage([false,0n,-0.0,'0'],[true,1n,1.0,'x'])}),
  raw({a_to_b:stage([-big,big,9007199254740992n,9007199254740993n],['a','b','c','d']),b_to_c:stage(['a','b','c','d'],[big,-big])}),
  raw({a_to_b:stage(['𐀀','\uE000','é','e\u0301'],[1n,2n]),b_to_c:stage([2n,1n],[0.0])}),
  raw({a_to_b:stage([-0.0,0n,false,''],[1.0]),b_to_c:stage([1.0],[true])}));
 const exp=py(cases);
 cases.forEach((s,i)=>assert.deepEqual(compose(parseRequest(s)),exp[i],`case ${i}`));
});
test('typed identity, exact losses and bijection inverse',()=>{
 const r=compose(parseRequest(rawFixture()));
 assert.equal(r.counts.a_categories,4);
 assert.equal(r.counts.final_mappings,4);
 assert.equal(r.loss_groups.a_to_c[0].source_count,4);
 assert.equal(r.inverse,null);
 const q={a_to_b:stage([1n,1.0,true,'1'],['a','b','c','d']),b_to_c:stage(['a','b','c','d'],[1n,1.0,true,'1'])};
 assert.equal(compose(q).inverse.length,4);
});
test('invalid selected stages or exact middle identity',()=>{
 for(const f of [
  q=>q.a_to_b.source_vocab.push(q.a_to_b.source_vocab[0]),
  q=>q.a_to_b.edges.push(q.a_to_b.edges[0]),
  q=>q.a_to_b.edges.push({source:true,target:'mid',version:'A-approved'}),
  q=>q.a_to_b.edges.pop()&&q.a_to_b.edges.pop(),
  q=>q.a_to_b.selected_version='absent',
  q=>q.a_to_b.cardinality='one_to_one',
  q=>q.b_to_c.source_vocab[0]=0n]){
  const q=parseRequest(rawFixture());f(q);assert.throws(()=>compose(q));
 }
});
test('maximum vocab, version, edge limits and audit validity',()=>{
 const a=Array.from({length:256},(_,i)=>BigInt(i));
 const q={a_to_b:stage(a,['m']),b_to_c:stage(['m'],['c'])};
 for(let i=0;i<31;i++)q.a_to_b.edges.push({source:a[0],target:'m',version:'other'+i});
 const r=compose(q);assert.equal(r.counts.a_categories,256);assert.equal(r.stage_audits.a_to_b.other_invalid_version_count,31);
 q.a_to_b.edges.push({source:a[0],target:'m',version:'overflow'});
 assert.throws(()=>compose(q));
 const over={a_to_b:stage([...a,256n],['m']),b_to_c:stage(['m'],['c'])};
 assert.throws(()=>compose(over));
 const overEdges={a_to_b:stage(a,['m']),b_to_c:stage(['m'],['c'])};
 overEdges.a_to_b.edges.push(...Array.from({length:1793},()=>({source:0n,target:'m',version:'other'})));
 assert.throws(()=>compose(overEdges));
});
test('independent composed path and reduction controls',()=>{
 for(let n=1;n<=100;n++){
  const a=Array.from({length:n},(_,i)=>BigInt(i)),b=Array.from({length:Math.ceil(n/3)},(_,i)=>'m'+i),
   c=Array.from({length:Math.ceil(b.length/2)},(_,i)=>'c'+i);
  const r=compose({a_to_b:stage(a,b),b_to_c:stage(b,c)});
  for(let i=0;i<n;i++){
   assert.equal(r.witnesses[i].source.value,String(i));
   assert.equal(r.witnesses[i].middle.value,b[i%b.length]);
   assert.equal(r.witnesses[i].target.value,c[(i%b.length)%c.length]);
  }
  assert.equal(r.category_reductions.a_to_c,n-c.length);
  assert.equal(r.inverse!==null,n===c.length);
 }
});
test('strict lexical integers, real normalization, malformed keys',()=>{
 assert.equal(parseRequest('1'),1n);assert.equal(parseRequest('1.0'),1);
 assert.equal(parseRequest('9007199254740993'),9007199254740993n);
 for(const b of ['{"x":1,"x":2}','{"x":1,"\\u0078":2}','{"x":1e999}',String(1n<<2048n),'[ '.repeat(100)])
  assert.throws(()=>parseRequest(b));
});
test('fixed Node CLI exact fixture and refusal',()=>{
 const cli=b=>spawnSync(process.execPath,[here+'cli.mjs'],{input:b,encoding:'utf8'});
 const p=cli(rawFixture());assert.equal(p.status,0);assert.equal(p.stdout,readFileSync(here+'example.expected.json','utf8'));
 for(const x of ['{}','{"x":1,"x":2}',Buffer.from([0xff]),' '.repeat(1048577)]){
  const t=cli(x);assert.equal(t.status,2);assert.equal(t.stdout,'');assert.equal(JSON.parse(t.stderr).error.code,'INVALID_INPUT');
 }
});
