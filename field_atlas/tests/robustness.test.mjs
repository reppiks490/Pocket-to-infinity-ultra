import {test} from 'node:test';
import assert from 'node:assert/strict';
import {chain} from '../lib/engine.mjs';
import {loadAtlas} from '../runtime.mjs';
import {prerequisites} from '../requirements.mjs';
import {canonical,sha} from '../lib/outputs.mjs';
const atlas=loadAtlas();

test('host discovery distinguishes hard requirements from optional file output',()=>{
  const design=['pocket_native_workbook_chart','pocket_native_schedule','pocket_native_docx','pocket_native_chart'];
  const groups={design:design.map(name=>({name})),image:[{name:'image.png_crop'}],math:[{name:'ultra.calculus.root'}]};
  const result=prerequisites(groups,{node:true,openpyxl:'3.1.5',lxml:'6.1.1'});
  assert.deepEqual([...result.missing],[
    ['pocket_native_docx',['python-docx']],['pocket_native_chart',['inkscape']],['image.png_crop',['Pillow']]
  ]);
  assert.equal(result.conditional[0].option,'render_png');
  assert.equal(result.conditional[0].name,'pocket_native_schedule');
});
test('a changed result, substituted operation or mismatched input stops the chain immediately',async()=>{
  const first={id:'leg',name:'field.distance',arguments:{from:'Seattle',to:'Tokyo'}};
  const second={id:'next',name:'field.destination',arguments:{from:'Seattle',bearing:270,km:{$ref:'leg.km'}}};
  for(const tamper of [r=>r.result.km+=50,r=>r.name='field.coordinates',r=>r.receipt.inputSha256='0'.repeat(64),
    r=>r.receipt.externalActions=1]) {
    let invoked=0;
    await assert.rejects(chain({steps:[first,second]},async(name,args)=>{
      invoked++;const data=await atlas.call(name,args);tamper(data);return data;
    }),e=>e.code==='STEP_FAILED' && e.details.cause.code==='RECEIPT' && !e.details.completed.length);
    assert.equal(invoked,1);
  }
  const real=await atlas.flow({steps:[first,second]});
  assert.equal(real.receipts.length,2);
});
test('bounded workflow expansion even when a long earlier string is referenced repeatedly',async()=>{
  const a={id:'large',name:'test',arguments:{}};
  const b={id:'next',name:'test',arguments:{items:Array.from({length:10000},()=>({$ref:'large.report'}))}};
  let invoked=0;
  await assert.rejects(chain({steps:[a,b]},async(name,input)=>{
    invoked++;
    const result={report:'a'.repeat(400000)};
    return {name,ok:true,result,receipt:{externalActions:0,inputSha256:await sha(canonical({name,input})),
      outputSha256:await sha(canonical(result))}};
  }),e=>e.code==='STEP_FAILED' && e.details.cause.code==='BOUNDS' && e.details.step==='next');
  assert.equal(invoked,1);
});
