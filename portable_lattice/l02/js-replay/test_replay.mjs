import test from 'node:test';
import assert from 'node:assert/strict';
import {compare,replay,decode} from './replay.mjs';
const before=[{id:true,v:null},{id:1,v:1},{id:'1'},{id:1,v:1}];
const after=[{id:true},{id:1,v:2},{id:'1',v:null}];
test('typed multiset, duplicate residual, missing and null',async()=>{
 const report=compare(before,after,['id']); const out=await replay({before,key_fields:['id'],report});
 assert.deepEqual(out.counts,{original:4,target:3,inverse:4});assert.equal(out.inverse_verified,true);
 assert.equal(report.duplicate_key_groups,1);assert.equal(report.unique_changed_groups,2);
});
test('tampered group and impossible removals refused',async()=>{
 const report=compare(before,after,['id']);report.rows_after++;
 await assert.rejects(replay({before,key_fields:['id'],report}));
});
test('strict byte lexical transport',()=>{
 const enc=s=>new TextEncoder().encode(s);
 for(const v of ['{"a":1,"a":2}','{"a":1.0}','{"a":1e0}','{"a":9007199254740992}','{"a":NaN}'])assert.throws(()=>decode(enc(v)));
});
test('wrong key, nested scalar, missing/null key refused',()=>{
 for(const r of [[{id:null}],[{}],[{id:1,v:{}}]])assert.throws(()=>compare(r,[],['id']));
});
test('unicode ordering and empty snapshots',async()=>{
 const b=[{id:'𐀀'},{id:'\uE000'}];let report=compare(b,[],['id']);
 assert.equal(report.groups[0].key[0],'\uE000');
 let out=await replay({before:b,key_fields:['id'],report});assert.deepEqual(out.target,[]);
});
