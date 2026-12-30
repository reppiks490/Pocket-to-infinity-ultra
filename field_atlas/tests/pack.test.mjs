import {test} from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,readFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {savePack} from '../bundle.mjs';
import {loadAtlas} from '../runtime.mjs';
import {crc32,zip32,fieldPack} from '../lib/pack.mjs';
import {sha} from '../lib/outputs.mjs';

const api=loadAtlas();
const sample=JSON.parse(readFileSync(new URL('../examples/field-pack.json',import.meta.url)));

test('CRC32 reference and file-name restrictions for cross-device ZIP32',()=>{
  assert.equal(crc32(Buffer.from('123456789')),0xcbf43926);
  for(const filename of ['a/b.csv','../foo.txt','LPT1.txt','con.pdf','.env','abc','x\0.csv'])
    assert.throws(()=>zip32([{filename,content:'test'}]),{code:'PACK_NAME'});
  assert.throws(()=>zip32([{filename:'a.csv',content:'hi'},{filename:'A.csv',content:'bye'}]),{code:'PACK_NAME'});
  assert.throws(()=>zip32([]),{code:'PACK'});
});
test('deterministic whole trip ZIP, strict readback and no clobber',async ()=>{
  const first=await fieldPack(api,sample);
  const second=await fieldPack(api,{...sample,place:sample.places[0]});
  assert.equal(first.files.length,11);
  assert.deepEqual(first.omitted,[]);
  assert.equal(await sha(first.content),second.sha256);
  assert.deepEqual(first.content,second.content);
  const folder=mkdtempSync(join(tmpdir(),'pack-test-'));
  try {
    const record=savePack(folder,first);
    assert.equal(record.saved.sha256,second.sha256);
    assert.throws(()=>savePack(folder,second),{code:'DESTINATION'});
    assert.equal(await sha(readFileSync(join(folder,first.filename))),first.sha256);
  } finally {rmSync(folder,{recursive:true,force:true});}
});
test('the catalog target adds a verified chart and a deterministic ZIP',async()=>{
  const spec={...sample,target:'M42'};
  const pack=await fieldPack(api,spec);
  assert.ok(pack.files.includes('field-finder.svg'));
  assert.equal(pack.sha256,(await fieldPack(api,{...spec,target:'M42'})).sha256);
});
test('incorrect upstream result aborts the whole pack, impossible calendars are explained',async()=>{
  await assert.rejects(fieldPack({...api,call:async(...args)=>{
    const rec=await api.call(...args);rec.result.at='2000-01-01T00:00Z';return rec;
  }},sample),{code:'PACK_INTEGRITY'});
  await assert.rejects(fieldPack(api,{...sample,place:'Paris, FR'}),{code:'PACK_ORIGIN'});
  await assert.rejects(fieldPack(api,{...sample,writeTo:'anywhere'}),{code:'INPUT'});
  const polar=await fieldPack(api,{...sample,places:['Tromsø','Seattle'],date:'2026-06-21'});
  assert.ok(polar.omitted.some(t=>t.arguments.mode==='dark' && t.reason==='NO_WINDOWS'));
  assert.ok(!polar.files.some(name=>name.includes('dark')));
});
test('the final supported local night extends into 2050 without accepting 2050 as a start day',async()=>{
  const {result}=await api.call('field.dark_sky',{place:'Tokyo',date:'2049-12-31'});
  assert.equal(result.end.local.slice(0,16),'2050-01-01T12:00');
  await assert.rejects(api.call('field.dark_sky',{place:'Tokyo',date:'2050-01-01'}),{code:'DATE'});
  const pack=await fieldPack(api,{...sample,date:'2049-12-31'});
  assert.ok(pack.files.includes('field-almanac.csv'));
});
