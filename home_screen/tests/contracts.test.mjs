import test from 'node:test';
import assert from 'node:assert/strict';
import {gzipSync} from 'node:zlib';
import {binary,checked,clean,parse,hash,registry,inflate,canonical,decode} from '../web/contracts.mjs';

test('route IDs are unique, exact and provider-only entries stay separated',()=>{
  const items=[['math.summary','Compute descriptive statistics','local','math'],
    ['math.remote','Compute external weather','provider','math'],['field.finder_chart','Draw chart','field','Sky']];
  const r=registry(items);
  assert.equal(r.search('average')[0].name,'math.summary');
  assert.equal(r.search('M31')[0].name,'field.finder_chart');
  assert.equal(r.search('math.remote')[0].available,false);
  assert.deepEqual(r.search('weather',4,'ready'),[]);
  assert.throws(()=>registry([...items,items[0]]),{code:'CATALOG'});
  assert.equal(r.get('toString'),undefined);
  assert.throws(()=>r.search('a',-1),{code:'QUERY'});
});
test('strict input resists duplicate, oversized and non-finite values',()=>{
  assert.deepEqual(parse('{"a":[{"v":"{\\\"}:"}]}'),{a:[{v:'{"}:'}]});
  assert.throws(()=>parse('{"a":1,"\\u0061":2}'),{code:'DUPLICATE'});
  assert.throws(()=>parse('{"x":[{"ok":true,"ok":false}]}'),{code:'DUPLICATE'});
  assert.throws(()=>parse('{"a":1e999}'),{code:'TYPE'});
  assert.throws(()=>parse('{"__proto__":0}'),{code:'KEY'});
  assert.throws(()=>parse('[1,]'),{code:'JSON'});
  assert.throws(()=>parse('"🚀"',5),{code:'LIMIT'});
  assert.throws(()=>clean({get k(){throw Error('must not run');}}),{code:'KEY'});
  assert.equal(canonical({c:[1,true],a:0}),'{"a":0,"c":[1,true]}');
});
test('fixed-size, integrity-checked decompression rejects corrupt payloads',async()=>{
  const text='κosmos'.repeat(30000),b=Buffer.from(text),z=gzipSync(b),pin=await hash(b);
  const spec={bytes:b.length,sha256:pin};
  assert.equal(decode(await inflate(binary(z.toString('base64')),'gzip',spec)),text);
  await assert.rejects(checked(b,{...spec,sha256:'0'.repeat(64)}),{code:'INTEGRITY'});
  await assert.rejects(inflate(z,'gzip',{...spec,bytes:1}),{code:'INTEGRITY'});
  await assert.rejects(inflate(z.subarray(0,-10),'gzip',spec),{code:'INTEGRITY'});
});
