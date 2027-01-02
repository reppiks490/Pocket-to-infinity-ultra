import test from 'node:test';import assert from 'node:assert/strict';import {decode,audit} from './fk.mjs';
const run=s=>audit(decode(new TextEncoder().encode(s)));
test('lexical integer real boolean string and signed zero distinct',()=>{
 const r=run('{"parents":[{"k":1},{"k":1.0},{"k":true},{"k":"1"},{"k":-0.0},{"k":0.0},{"k":-0}],"children":[{"x":1e0},{"x":-0.0},{"x":0},{"x":true},{"x":"1"}],"parent_keys":["k"],"child_keys":["x"]}');
 assert.deepEqual(r.children.map(x=>x.parent_index),[1,4,6,2,3]);
});
test('duplicate groups first parent occurrence and missing before null',()=>{
 const r=run('{"parents":[{"a":2,"b":2},{"a":1,"b":1},{"a":1,"b":1},{"a":2,"b":2}],"children":[{"x":1,"y":1},{"y":null},{"x":null,"y":1},{"x":3,"y":1}],"parent_keys":["a","b"],"child_keys":["x","y"]}');
 assert.deepEqual(r.duplicate_parent_groups,[{group_id:0,parent_indices:[0,3]},{group_id:1,parent_indices:[1,2]}]);
 assert.deepEqual(r.children.map(x=>x.status),['ambiguous','absent','null','orphan']);assert.deepEqual(r.children[1].absent_positions,[0]);assert.deepEqual(r.children[1].null_positions,[1]);
});
test('underflow and adjacent real semantics',()=>{
 const r=run('{"parents":[{"k":-1e-400},{"k":1.0000000000000002},{"k":1.0}],"children":[{"k":-0.0},{"k":1.0000000000000002},{"k":1e0},{"k":0.0}],"parent_keys":["k"],"child_keys":["k"]}');
 assert.deepEqual(r.children.map(x=>x.parent_index),[0,1,2,undefined]);
});
test('invalid payload and unsafe integer refused',()=>{
 for(const v of ['9007199254740992','1e999','{}','"\\ud800"'])assert.throws(()=>run('{"parents":[{"k":1,"ignored":'+v+'}],"children":[],"parent_keys":["k"],"child_keys":["k"]}'));
});
test('raw duplicate and malformed refusal',()=>{for(const v of ['{"x":1,"x":2}','{"x":1,"\\u0078":2}','{"x":NaN}','{"x":01}'])assert.throws(()=>decode(new TextEncoder().encode(v)));});
