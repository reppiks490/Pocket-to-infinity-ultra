import test from 'node:test';
import assert from 'node:assert/strict';
import {audit,decode,canonical,compareCodePoints} from './stability.mjs';
const config={salt:"salt\u0000雪",partitions:[{partition:"\uE000",weight:1},{partition:"𐀀",weight:999999}]};
const row=(record_id,group_id)=>({record_id,group_id});
const spec=(before=[],after=[])=>({...config,before,after});
test('strict code point order and Python ascii serialization',()=>{
 assert.deepEqual(['𐀀','\uE000','é','e\u0301'].sort(compareCodePoints),['e\u0301','é','\uE000','𐀀']);
 assert.equal(canonical({x:"\u007f𐀀\n雪"},true),'{"x":"\\u007f\\ud800\\udc00\\n\\u96ea"}');
 assert.equal(canonical({x:"\u007f𐀀\n雪"},false),'{"x":"\u007f𐀀\\n雪"}');
});
test('decode refuses duplicate decoded keys and integer lexical alternatives',()=>{
 for(const x of ['{"x":1,"x":2}','{"x":1,"\\u0078":2}','{"x":1.0}','{"x":1e0}','{"x":100000000}','{"x":01}','{"x":NaN}','{"x":1,}', '{"x":1} trailing']) assert.throws(()=>decode(new TextEncoder().encode(x)));
});
test('empty both snapshots',async()=>{
 const r=await audit(spec());assert.equal(r.records.counts.shared,0);assert.equal(r.groups.counts.shared,0);
 assert.equal(r.before.manifest.counts.records,0);assert.equal(r.shared_group_assignment_stable,true);
});
test('shared group hash stable under reordered input and changed membership',async()=>{
 const r=await audit(spec([row('r1','g'),row('r2','g')],[row('r3','g'),row('r1','g')]));
 assert.equal(r.groups.shared[0].stable_assignment,true);assert.equal(r.records.counts.stable_membership,1);
 assert.deepEqual(r.records.added,['r3']);assert.deepEqual(r.records.removed,['r2']);
 assert.equal(r.before.manifest.groups[0].group_sha256,r.after.manifest.groups[0].group_sha256);
});
test('explicit moves to same and changed partitions',async()=>{
 const s={salt:'move',partitions:[{partition:'a',weight:1},{partition:'b',weight:1}],before:[],after:[]};
 for(let i=0;i<64;i++)s.before.push(row('r'+i,'g'+i));
 const x=await audit(s);const gs=x.before.manifest.groups;const first=gs[0];const same=gs.find(g=>g.partition===first.partition&&g.group_id!==first.group_id);const other=gs.find(g=>g.partition!==first.partition);
 assert.ok(same&&other);
 s.before=[row('same',first.group_id),row('diff',first.group_id)];s.after=[row('same',same.group_id),row('diff',other.group_id)];
 const r=await audit(s);assert.equal(r.records.counts.moved_group_same_partition,1);assert.equal(r.records.counts.moved_group_changed_partition,1);
});
test('duplicate rows and partitions refusal',async()=>{
 await assert.rejects(audit(spec([row('r','g'),row('r','h')],[])));
 await assert.rejects(audit({...spec(),partitions:[{partition:'x',weight:1},{partition:'x',weight:1}]}));
});
test('Python whitespace distinction and codepoint bound',async()=>{
 await assert.rejects(audit({...spec(),salt:'\u0085\u001c'}));await assert.rejects(audit(spec([row('r','\ud800')],[])));
 await assert.rejects(audit(spec([row('r','😀'.repeat(257))],[])));
 const r=await audit({...spec([row('r','😀'.repeat(256))],[]),salt:'\ufeff'});assert.equal(r.records.counts.before,1);
});
test('weight range and direct object strictness',async()=>{
 for(const weight of [0,-1,1000001,true,1.5,Infinity])await assert.rejects(audit({...spec(),partitions:[{partition:'a',weight}]}));
 await assert.rejects(audit({...spec(),extra:true}));await assert.rejects(audit(spec([row('r','g'),{}],[])));
});
test('strict UTF8 byte bound',()=>{
 assert.throws(()=>decode(Uint8Array.from([0xff])));
 assert.throws(()=>decode(new Uint8Array(4*1024*1024+1)));
});
