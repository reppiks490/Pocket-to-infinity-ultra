import test from 'node:test';import assert from 'node:assert/strict';import {consume,parseRequest} from './custody_replay.mjs';
import {readFileSync} from 'node:fs';
const fixture=()=>JSON.parse(readFileSync(new URL('./example.json',import.meta.url),'utf8'));
test('accepted only reconstructs actual target and inverse',async()=>{const q=fixture(),r=await consume(JSON.stringify(q));assert.equal(r.scope,'accepted_rows_only_partial');assert.equal(r.target_matches_actual_accepted_after,true);assert.equal(r.inverse_verified,true);assert.equal(r.raw_values_emitted,false);assert.equal(r.replay.actual_accepted_after_multiset_sha256,r.replay.reconstructed_target_multiset_sha256);assert.equal(r.replay.original_accepted_before_multiset_sha256,r.replay.inverse_multiset_sha256);assert.equal(r.hashes_assure_privacy,false)});
test('strict policy gate and safe summary',async()=>{const q=fixture();q.policy='strict';await assert.rejects(()=>consume(JSON.stringify(q)),e=>e.code==='QUARANTINE_REJECTED'&&e.summary.before.counts.rejected>0&&!('delta'in e.summary))});
test('tampered custody refused',async()=>{const q=fixture();q.before_inventory.lines[0].sha256='0'.repeat(64);await assert.rejects(()=>consume(JSON.stringify(q)))});
test('strict lexical input',()=>{for(const s of ['{"a":1,"a":2}','{"a":1.0}','{"a":1e0}','{"a":-0}','{"a":9007199254740992}'])assert.throws(()=>parseRequest(s))});
