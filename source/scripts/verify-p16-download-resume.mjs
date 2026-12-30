import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import worker from '../dist/server/index.js';
const origin='https://pocket.test',path='/pocket.zip',full=readFileSync('build-galaxy/pocket.zip'),etag='"sha256-'+createHash('sha256').update(full).digest('hex')+'"';
const get=(method='GET',headers={})=>worker.fetch(new Request(origin+path,{method,headers}),{},{});
const body=async r=>Buffer.from(await r.arrayBuffer());
let r=await get();assert.equal(r.status,200);assert.equal(r.headers.get('etag'),etag);assert.equal(r.headers.get('content-length'),String(full.length));assert.equal(r.headers.get('accept-ranges'),'bytes');assert.match(r.headers.get('content-disposition'),/attachment; filename="Pocket-to-Infinity-Galaxy-Plugin.zip"/);assert.deepEqual(await body(r),full);
r=await get('HEAD',{Range:'bytes=0-5'});assert.equal(r.status,200);assert.equal(r.headers.get('etag'),etag);assert.equal(r.headers.get('content-length'),String(full.length));assert.equal((await body(r)).length,0);
for(const spec of ['bytes=0-19','bytes=100-','bytes=-20','bytes=0-999999999999999999999999999','bytes=-999999999999999999999999999','bytes=00001-00007']){
 r=await get('GET',{Range:spec,'If-Range':etag});assert.equal(r.status,206,spec);const m=/^bytes (\d+)-(\d+)\/(\d+)$/.exec(r.headers.get('content-range'));assert.ok(m);const [,lo,hi,total]=m.map(Number);assert.equal(total,full.length);assert.equal(r.headers.get('content-length'),String(hi-lo+1));assert.deepEqual(await body(r),full.subarray(lo,hi+1));
}
for(const spec of ['bytes=-0','bytes=8-7','bytes='+full.length+'-','bytes=999999999999999999999999999-']){
 r=await get('GET',{Range:spec});assert.equal(r.status,416,spec);assert.equal(r.headers.get('content-range'),'bytes */'+full.length);assert.equal((await body(r)).length,0);
}
for(const headers of [{Range:'bytes=0-99','If-Range':'"old"'},{Range:'bytes=0-99','If-Range':'W/'+etag},{Range:'bytes=0-99','If-Range':'Mon, 28 Dec 2026 00:00:00 GMT'},{Range:'bytes=0-1,5-7'},{Range:'items=0-1'},{Range:'bytes=-'},{Range:'bytes='+'9'.repeat(129)+'-'}]){
 r=await get('GET',headers);assert.equal(r.status,200);assert.equal(r.headers.get('content-range'),null);assert.deepEqual(await body(r),full);
}
for(const inm of [etag,'W/'+etag,'*','"other", W/'+etag]){r=await get('GET',{'If-None-Match':inm,Range:'bytes=0-1'});assert.equal(r.status,304);assert.equal(r.headers.get('etag'),etag);assert.equal((await body(r)).length,0)}
r=await get('POST');assert.equal(r.status,405);assert.equal(r.headers.get('allow'),'GET, HEAD');assert.equal(r.headers.get('cache-control'),'no-store');
// Reassemble exact archive across simulated interruption boundaries.
const cut=Math.floor(full.length/3);const first=await body(await get('GET',{Range:'bytes=0-'+(cut-1)}));const second=await body(await get('GET',{Range:'bytes='+cut+'-'+(2*cut-1),'If-Range':etag}));const last=await body(await get('GET',{Range:'bytes='+(2*cut)+'-','If-Range':etag}));assert.deepEqual(Buffer.concat([first,second,last]),full);
r=await get('GET',{Range:'bytes=0-19',Authorization:'Bearer inert-fixture','oai-authenticated-user-id':'inert','oai-authenticated-user-email':'nobody@example.test'});assert.equal(r.headers.get('set-cookie'),null);assert.equal(r.headers.get('etag'),etag);assert.deepEqual(await body(r),full.subarray(0,20));
console.log('Actual Worker immutable archive bytes, strong ETag, HEAD, partial/suffix/unsatisfiable ranges, stale validator full fallback, 304, private-header invariance, exact three-part resume PASS');
