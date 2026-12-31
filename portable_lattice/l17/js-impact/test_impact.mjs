import test from 'node:test';
import assert from 'node:assert/strict';
import {impact,decode,canonical,InvalidGraph} from './lineage.mjs';
const D='a'.repeat(64),N='b'.repeat(64);
const d=(dataset_id,kind='external')=>({dataset_id,kind,sha256:D});
const s=(step_id,inputs,outputs)=>({step_id,inputs,outputs});
const c=dataset_id=>({dataset_id,before_sha256:D,after_sha256:N});
const req=()=>({datasets:[d('a'),d('b'),d('c','generated'),d('d','generated'),d('x')],steps:[s('a',['a','b'],['c']),s('z',['c'],['d'])],changes:[c('a'),c('c')]});
test('typed ID overlap, seed distinct, multi ancestors, weak disconnected',async()=>{
 const r=await impact(req());
 assert.deepEqual(r.seed_dataset_ids,['a','c']);assert.deepEqual(r.affected_dataset_ids,['c','d']);assert.deepEqual(r.affected_nonseed_dataset_ids,['d']);
 assert.deepEqual(r.weakly_related_not_reached_dataset_ids,['b']);assert.deepEqual(r.disconnected_dataset_ids,['x']);
 assert.deepEqual(r.combined_affected.find(x=>x.dataset_id==='d').changed_ancestor_dataset_ids,['a','c']);
 assert.deepEqual(r.per_change[0].downstream[0].witness_nodes,[{type:'dataset',id:'a'},{type:'step',id:'a'},{type:'dataset',id:'c'}]);
 assert.equal(r.execution_performed,false);assert.equal(r.actual_invalidation_verified,false);
});
test('shortest deterministic lexicographic alternating witness',async()=>{
 const v={datasets:[d('root'),d('𐀀','generated'),d('\uE000','generated'),d('out','generated')],
  steps:[s('𐀀',['root'],['𐀀']),s('\uE000',['root'],['\uE000']),s('finish',['𐀀','\uE000'],['out'])],changes:[c('root')]};
 const r=await impact(v);const w=r.per_change[0].downstream.find(x=>x.dataset_id==='out');
 assert.deepEqual(w.witness_nodes.map(x=>x.id),['root','\uE000','\uE000','finish','out']);assert.equal(w.distance_edges,4);
 assert.deepEqual(w.edge_roles,['input','output','input','output']);
 const perm={datasets:[...v.datasets].reverse(),steps:[...v.steps].reverse().map(x=>({...x,inputs:[...x.inputs].reverse()})),changes:v.changes};
 assert.equal(canonical(await impact(perm),true),canonical(r,true));
});
test('missing, multiple, external producer, generated no producer, cycle refused',async()=>{
 for(const graph of [
  {datasets:[d('a')],steps:[s('x',['z'],[])]},
  {datasets:[d('g','generated')],steps:[s('x',[],['g']),s('y',[],['g'])]},
  {datasets:[d('a')],steps:[s('x',[],['a'])]},
  {datasets:[d('g','generated')],steps:[]},
  {datasets:[d('g','generated')],steps:[s('x',['g'],['g'])]}
 ])await assert.rejects(impact({...graph,changes:[c(graph.datasets[0].dataset_id)]}),InvalidGraph);
});
test('invalid structures and changes rejected',async()=>{
 for(const modify of [x=>x.datasets.push(x.datasets[0]),x=>x.steps.push(x.steps[0]),x=>x.steps[0].inputs.push('a'),x=>x.changes.push(x.changes[0]),x=>x.changes[0].before_sha256=N,x=>x.changes[0].after_sha256=D,x=>x.changes=[],x=>x.changes[0].dataset_id='unknown',x=>x.datasets[0].sha256='A'.repeat(64)]){const x=req();modify(x);await assert.rejects(impact(x));}
});
test('empty isolated seed and no reachability',async()=>{
 const r=await impact({datasets:[d('a'),d('b')],steps:[],changes:[c('a')]});
 assert.deepEqual(r.affected_dataset_ids,[]);assert.deepEqual(r.disconnected_dataset_ids,['b']);assert.equal(r.witness_nodes_total,0);
});
test('Unicode IDs and strict allowed text',async()=>{
 const r=await impact({datasets:[d('𐀀'),d('\uE000'),d('\ufeff')],steps:[],changes:[c('𐀀'),c('\uE000')]});
 assert.deepEqual(r.seed_dataset_ids,['\uE000','𐀀']);
 await assert.rejects(impact({datasets:[d('\u001c\u0085')],steps:[],changes:[c('\u001c\u0085')]}));
 await assert.rejects(impact({datasets:[d('\ud800')],steps:[],changes:[c('\ud800')]}));
});
test('strict transport and byte bound',()=>{
 const enc=s=>new TextEncoder().encode(s);
 for(const raw of ['{"a":1}','{"a":true,"a":false}','{"a":true,"\\u0061":false}','{"a":NaN}','{"a":true,}','[] trailing'])assert.throws(()=>decode(enc(raw)));
 assert.throws(()=>decode(Uint8Array.from([0xff])));assert.throws(()=>decode(new Uint8Array(2*1024*1024+1)));
});
test('reference and change bounds',async()=>{
 const x=req();x.steps[0].inputs=Array.from({length:257},(_,i)=>String(i));await assert.rejects(impact(x));
 const y={datasets:Array.from({length:33},(_,i)=>d(String(i))),steps:[],changes:Array.from({length:33},(_,i)=>c(String(i)))};await assert.rejects(impact(y));
});
test('digest must match entire exact lowercase 64 hex characters',async()=>{
 const x=req();x.datasets[0].sha256=D+'\n';x.changes[0].before_sha256=D+'\n';
 await assert.rejects(impact(x));
 const y=req();y.changes[0].after_sha256=N+'\r';await assert.rejects(impact(y));
});
