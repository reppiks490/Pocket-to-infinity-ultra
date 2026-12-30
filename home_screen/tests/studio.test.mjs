import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readContent,collectionSize,jobsFor} from '../web/studio.mjs';

const b=s=>new TextEncoder().encode(s);
test('imports reject misleading, empty, executable and oversized inputs',()=>{
  for(const [n,buf]of [['a.xls',b('a')],['.png',b('wrong')],['press.js',b('1')],['a.xlsx',b('a table')],['a.md',b(' ')],['a.md',b('a\0')],['a.gpx',Uint8Array.of(255)],['words.md',new Uint8Array(61441)]])
    assert.throws(()=>readContent(n,buf));
});
test('UTF-8 content, ledger hints, task hints and binary transport are local',()=>{
  assert.deepEqual(readContent('abc.MARKDOWN',b('Café 星')),{text:'Café 星',format:'md'});
  assert.equal(readContent('myfile.csv',b('Amount,"DATE"\n10,2026-01-01')).format,'cashbook');
  assert.equal(readContent('plan.CSV',b('ID,Duration\np,4')).format,'project');
  assert.equal(readContent('raw.csv',b('Name,Value\nC,22')).format,'csv');
  assert.equal(readContent('hidden/name.ods',Uint8Array.of(80,75,3,4)).text,'UEsDBA==');
});
test('each named file remains local and extra UI properties are dropped',()=>{
  const basic={format:'csv',text:'x,y\n1,2',output:'excel'};
  const rows=[{name:'secret-name.csv',sheet:'hidden',start:'2026-11-01',...basic}];
  assert.deepEqual(jobsFor(rows),[basic]);
  assert.deepEqual(jobsFor([{...rows[0],format:'project'}]),[{...basic,format:'project',start:'2026-11-01'}]);
  assert.ok(collectionSize(jobsFor(rows))<61440);
  assert.ok(collectionSize([{...basic,text:'星'.repeat(21000)}])>61440);
});
