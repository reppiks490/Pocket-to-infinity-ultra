import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {recover,parseRequest,canonical,sha256} from './recovery.mjs';
const here=fileURLToPath(new URL('.',import.meta.url));
const ROOT=fileURLToPath(new URL('../../../',import.meta.url));
const fixture=()=>JSON.parse(readFileSync(here+'example.json','utf8')).bundle;
function raw(v){
 if(typeof v==='bigint')return String(v);
 if(typeof v==='number'){if(Object.is(v,-0))return '-0.0';const s=String(v);return /[.eE]/.test(s)?s:s+'.0'}
 if(Array.isArray(v))return '['+v.map(raw).join(',')+']';
 if(v&&typeof v==='object')return '{'+Object.keys(v).map(k=>JSON.stringify(k)+':'+raw(v[k])).join(',')+'}';
 return JSON.stringify(v);
}
function py(cases){
 const p=spawnSync('python3',['-B',here+'parity.py'],{cwd:ROOT,input:JSON.stringify(cases),encoding:'utf8',maxBuffer:32*1024*1024});
 assert.equal(p.status,0,p.stderr);return JSON.parse(p.stdout);
}
function spec(table,n){return '{"table":'+raw(table)+',"max_chunk_rows":'+n+'}'}
test('140 independent generated and 6 typed boundary Node/Python recoveries',async()=>{
 let state=381;const rand=n=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state%n};
 const values=[null,false,true,'','雪','𐀀','\uE000','0001','=formula','@literal','a\n,b',-0.0,0.0,1.0,1.125,-0.015625,9007199254740993n,1n];
 const cases=[];
 for(let i=0;i<140;i++){
  const rows=Array.from({length:rand(25)},()=>[values[rand(values.length)],values[rand(values.length)],values[rand(values.length)]]);
  cases.push(spec({headers:['=x','雪',''],rows},1+rand(8)));
 }
 const big=(1n<<1024n)-1n;
 cases.push(spec({headers:['x'],rows:[[big],[-big],[9007199254740993n],[1n],[1.0],[-0.0],[0.0]]},2),
  spec({headers:[''],rows:[]},1),spec({headers:['x'],rows:[[1000000000.0],[-1000000000.0],[0.015625],[-0.015625]]},1),
  spec({headers:['x'],rows:Array.from({length:4000},(_,i)=>[BigInt(i)])},1000),
  spec({headers:['雪'],rows:Array.from({length:128},()=>['𐀀'])},1),
  spec({headers:['=formula','\u0000'],rows:[['a\n,b','\u007f'],['雪','𐀀'],['a\n,b','\u007f']]},2));
 for(const [i,x] of py(cases).entries())assert.deepEqual(await recover(x.bundle),x.expected,`case ${i}`);
});
test('missing/extra/duplicate/reordered and count/digest refusal',async()=>{
 for(const edit of [x=>x.chunks.pop(),x=>x.chunks.push(x.chunks[0]),x=>x.chunks.reverse(),x=>x.chunks[1]=x.chunks[0],
  x=>x.manifest.total_rows++,x=>x.chunks[0].count++,x=>x.manifest.table_sha256='0'.repeat(64),x=>x.chunks[0].transport+='\n']){
  const b=fixture();edit(b);await assert.rejects(()=>recover(b));
 }
});
test('self-consistent altered chunk fails retained full hash or common header',async()=>{
 const p=py([spec({headers:['x'],rows:[[1n],[2n]]},1),spec({headers:['y'],rows:[[1n],[2n]]},1),
             spec({headers:['x'],rows:[[3n],[2n]]},1)]);
 for(const candidate of [p[1],p[2]]){
  const b=structuredClone(p[0].bundle);b.chunks[0]=candidate.bundle.chunks[0];await assert.rejects(()=>recover(b));
 }
});
test('unsupported or noncanonical real tokens refuse even with recomputed hashes',async()=>{
 const p=py([spec({headers:['x'],rows:[[0.1]]},1)])[0];await assert.rejects(()=>recover(p.bundle));
 const b=py([spec({headers:['x'],rows:[[1.0]]},1)])[0].bundle;
 const c=b.chunks[0];const token='L14_'+Buffer.from('1.00').toString('base64url');
 c.transport=c.transport.split('\n')[0]+'\n'+token+'\n';
 c.manifest.transport_sha256=await sha256(c.transport);
 c.manifest.table_sha256=await sha256('{"headers":["x"],"rows":[[1.00]]}');
 b.manifest.table_sha256=c.manifest.table_sha256;
 c.chunk_sha256=await sha256(canonical(Object.fromEntries(Object.entries(c).filter(([k])=>k!=='chunk_sha256'))));
 await assert.rejects(()=>recover(b));
});
test('exact signed-zero and integer lexical tags, noncanonical integer',async()=>{
 const p=py([spec({headers:['x'],rows:[[-0.0],[0.0],[9007199254740993n],[1n],[1.0]]},2)])[0];
 const r=await recover(p.bundle);
 assert.deepEqual(r.rows.map(x=>x[0]),[{type:'real',value:'-0.0'},{type:'real',value:'0.0'},
  {type:'integer',value:'9007199254740993'},{type:'integer',value:'1'},{type:'real',value:'1.0'}]);
 for(const bad of ['01','-0','1e0']){
  const b=py([spec({headers:['x'],rows:[[1n]]},1)])[0].bundle,c=b.chunks[0];
  c.transport=c.transport.split('\n')[0]+'\n'+'L14_'+Buffer.from(bad).toString('base64url')+'\n';
  c.manifest.transport_sha256=await sha256(c.transport);
  c.manifest.table_sha256=await sha256('{"headers":["x"],"rows":[['+bad+']]}');
  b.manifest.table_sha256=c.manifest.table_sha256;
  c.chunk_sha256=await sha256(canonical(Object.fromEntries(Object.entries(c).filter(([k])=>k!=='chunk_sha256'))));
  await assert.rejects(()=>recover(b));
 }
});
test('strict duplicate keys and numeric metadata lexemes',()=>{
 for(const s of ['{"x":1,"x":2}','{"x":1,"\\u0078":2}','{"x":1.0}','{"x":1e0}','{"x":NaN}'])
  assert.throws(()=>parseRequest(s));
});
test('actual fixed Node CLI exact bytes and refusal',()=>{
 const cli=b=>spawnSync(process.execPath,[here+'cli.mjs'],{input:b,encoding:'utf8'});
 const p=cli(readFileSync(here+'example.json'));assert.equal(p.status,0);assert.equal(p.stdout,readFileSync(here+'example.expected.json','utf8'));
 for(const s of ['{}','{"x":1,"x":2}',Buffer.from([0xff])]){
  const p=cli(s);assert.equal(p.status,2);assert.equal(p.stdout,'');assert.equal(JSON.parse(p.stderr).error.code,'INVALID_INPUT');
 }
});
