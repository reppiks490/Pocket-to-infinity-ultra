import test from 'node:test';
import assert from 'node:assert/strict';
import {audit,parseRequest} from './variable.mjs';
test('gaps unknown not zero, same boundary',async()=>{
 let r=await audit({window:[0,6],intervals:[{id:'a',start:0,end:3,weight:2},{id:'b',start:3,end:6,weight:5}],schedule:[{start:0,end:2,capacity:0},{start:3,end:6,capacity:5}]});
 assert.deepEqual(r.segments.map(s=>s.status),['over','unknown','at']);assert.equal(r.unit_time.unknown_demand,'2');assert.equal(r.durations.unknown,1);
});
test('exact huge products',async()=>{
 let r=await audit({window:[-2147483648,2147483647],intervals:[{id:'a',start:-2147483648,end:2147483647,weight:2147483647}],schedule:[]});
 assert.equal(r.unit_time.unknown_demand,String(4294967295n*2147483647n));
});
test('zero length and empty window',async()=>{
 let r=await audit({window:[1,1],intervals:[{id:'z',start:0,end:2,weight:0}],schedule:[]});assert.equal(r.segments.length,0);assert.equal(r.durations.window,0);
});
test('overlap and out-of-window rejected',async()=>{
 for(const schedule of [[{start:0,end:2,capacity:1},{start:1,end:3,capacity:1}],[{start:-1,end:1,capacity:2}]])await assert.rejects(audit({window:[0,3],intervals:[],schedule}));
});
test('strict transport and typed bounds',()=>{
 for(const x of ['{"x":1.0}','{"x":1e0}','{"x":1,"x":2}','{"x":2147483648}'])assert.throws(()=>parseRequest(x));
});
