import {test} from 'node:test';
import assert from 'node:assert/strict';
import {Readable,Writable} from 'node:stream';
import {loadAtlas,loadData} from '../runtime.mjs';
import {parseJSON} from '../lib/engine.mjs';
import {session,serve} from '../protocol.mjs';
import {canonical,sha} from '../lib/outputs.mjs';
import {basis,pick,project,surfaceData,paintGlobe} from '../lib/globe.mjs';
import {subsolar} from '../lib/sky.mjs';

const atlas=loadAtlas();
const req=(id,method,params={})=>({jsonrpc:'2.0',id,method,params});
const call=(id,name,args)=>req(id,'tools/call',{name,arguments:args});
const fails=(operation,code)=>assert.rejects(operation,e=>e.code===code);

test('every field example validates, executes through MCP and produces the same result as direct execution',async()=>{
  const rpc=session(atlas);
  const init=await rpc(req(0,'initialize',{protocolVersion:'2025-06-18'}));
  assert.equal(init.result.protocolVersion,'2025-06-18');
  const inventory=(await rpc(req(1,'tools/list'))).result.tools;
  assert.equal(inventory.length,48);
  assert.equal(new Set(inventory.map(x=>x.name)).size,inventory.length);
  for (const [i,t] of inventory.entries()) {
    const spec=atlas.get(t.name);
    const direct=await atlas.call(t.name,spec.example);
    const invoked=await rpc(call(i+2,t.name,spec.example));
    assert.equal(invoked.result.isError,false,t.name);
    assert.equal(direct.receipt.outputSha256,await sha(canonical(invoked.result.structuredContent)));
    assert.deepEqual(JSON.parse(invoked.result.content[0].text),direct.result,t.name);
    assert.equal(direct.receipt.externalActions,0);
    assert.equal(t.annotations.readOnlyHint,true);
    if(direct.result.file) {
      const f=direct.result.file;
      assert.equal(f.bytes,Buffer.byteLength(f.content));
      assert.equal(f.sha256,await sha(f.content));
    }
    await fails(atlas.call(t.name,{...spec.example,unrecognizedFlag:true}),'INPUT');
  }
});
test('plain requests resolve exact places, preserve explicit dates and select executable tools',async()=>{
  for(const [question,name] of [
    ['How far is Tokyo from Seattle?', 'distance'],
    ['Golden hour in Paris, FR on 2026-06-15', 'light_windows'],
    ['Make a map from Tokyo to Seattle on 2026-06-15','route_map'],
    ['Find the nearest towns to Seattle within 20 km','nearby'],
    ['When can I see Sirius in New York on 2026-01-09?', 'observe'],
    ['Where is Mars over Tokyo on 2026-03-21 at 21:00?', 'position'],
    ['Make a calendar for golden hour in Seattle on 2026-06-15','calendar'],
    ['Show me sunrise in Reykjavík on 2026-06-21','daylight'],
    ['What is the capital of Japan?', 'country_profile'],
    ['Find star Vega','star_search'],
    ['UTC clock time in New York on 2026-11-01 at 01:30','local_clock'],
    ['Meeting between London, GB and New York on 2026-03-10','meeting_hours'],
    ['Closest places to Seattle','nearby'],
    ['Print a field guide for Tokyo on 2026-06-21','field_guide'],
    ['Next full moon on 2026-03-21','lunar_phases']
  ]) {
    const outcome=await atlas.ask(question);
    assert.equal(outcome.name,'field.'+name,question);
    assert.equal(outcome.ok,true,question);
  }
  const result=await atlas.ask('Sunset',{place:'Tokyo',date:'2026-06-21'});
  assert.equal(result.result.date,'2026-06-21');
});
test('ambiguity, unavailable requests, missing inputs, failed work and valid follow-up',async()=>{
  await fails(atlas.ask('Sunrise in London on 2026-06-21'),'AMBIGUOUS_PLACE');
  assert.equal((await atlas.ask('Send a map to someone')).plan.status,'unavailable');
  assert.equal((await atlas.ask('Weather in Tokyo')).plan.status,'unavailable');
  assert.equal((await atlas.ask('Sunset in Seattle')).plan.status,'needs_input');
  assert.equal((await atlas.ask('Build a holographic aquarium')).plan.status,'needs_input');
  await fails(atlas.call('field.missing',{}),'TOOL_MISSING');
  await fails(atlas.call('field.position',{place:'Seattle',at:'2026-01-04T16:00Z',target:'Earth'}),'TARGET');
  await fails(atlas.call('field.calendar',{place:'Tromsø',date:'2026-06-21',mode:'dark'}),'NO_WINDOWS');
  assert.ok((await atlas.ask('Sunrise in London, GB on 2026-06-21')).result.standard.events.length);
});
test('typed chains validate every intermediate value and prevent future or missing references',async()=>{
  const steps=[
    {id:'parse',name:'field.coordinates',arguments:{text:'47° 36′ N, 122° 20′ W'}},
    {id:'city',name:'field.nearby',arguments:{place:{lat:{$ref:'parse.lat'},lon:{$ref:'parse.lon'}},limit:1}},
    {id:'guide',name:'field.field_guide',arguments:{place:{$ref:'city.places.0.id'},date:'2026-04-12'}}
  ];
  const result=await atlas.flow({steps,returns:['guide','city']});
  assert.equal(result.results.city.places[0].name,'Seattle');
  assert.ok(result.results.guide.file.content.includes('America/Los_Angeles'));
  assert.equal(result.receipts.length,3);
  await fails(atlas.flow({steps:[steps[2]]}),'STEP_FAILED');
  await fails(atlas.flow({steps:[steps[0],steps[0]]}),'STEP_ID');
  await fails(atlas.flow({steps:Array(9).fill(steps[0])}),'INPUT');
  await assert.rejects(atlas.flow({steps:[steps[0],{...steps[2],arguments:{place:{$ref:'parse.lat'},date:'2026-01-01'}}]}),
    e=>e.code==='STEP_FAILED' && e.details.step==='guide' && e.details.completed[0]==='parse');
});
test('malformed and duplicate JSON, proto fields and accidental overflows are refused',()=>{
  for(const raw of ['{"a":3,"a":4}','{"key":{"a":true,"\\u0061":2}}','{','{"x":NaN}','{"x":1e999}','{"constructor":true}'])
    assert.throws(()=>parseJSON(raw));
  assert.deepEqual(parseJSON('{"a":["b:c",3],"b":{"a":4}}'),{a:['b:c',3],b:{a:4}});
});
test('stream handles byte fragmentation, oversized lines, repeats, errors and recovery',async()=>{
  const invoke=call(8,'field.distance',{from:'Tokyo',to:'Seattle'});
  const malformed=Buffer.from([0xff,10]);
  const messages=[{jsonrpc:'2.0',method:'notifications/initialized'},invoke,invoke,
    call(9,'field.distance',{from:'Portland',to:'Tokyo'}),call(10,'unavailable',{}),req(11,'ping')];
  const bytes=Buffer.concat([malformed,Buffer.from(' '.repeat(516200)+'\n'),Buffer.from(messages.map(v=>JSON.stringify(v)).join('\n'))]);
  const parts=[];
  for(let i=0;i<bytes.length;i+=251) parts.push(bytes.subarray(i,i+251));
  let output='';
  const w=new Writable({write(b,enc,done){output+=b.toString();done();}});
  await serve(atlas,Readable.from(parts),w);
  const answers=output.trim().split('\n').map(v=>JSON.parse(v));
  assert.equal(answers.length,7);
  assert.equal(answers[0].error.code,-32700);
  assert.equal(answers[1].error.code,-32600);
  assert.deepEqual(answers[2],answers[3]);
  assert.equal(answers[4].result.isError,true);
  assert.equal(answers[5].error.code,-32602);
  assert.deepEqual(answers[6].result,{});
});
test('user strings are literal in exported SVG and HTML, calendar lines fold by byte count',async()=>{
  const name='<script>unsafe()</script> 東京 & Ω';
  const place={name,zone:'Asia/Tokyo',lat:35,lon:139};
  for(const [tool,args] of [['route_map',{places:[place,'Seattle'],at:'2026-06-15T03:00Z'}],
    ['field_guide',{place,date:'2026-06-15'}],['star_chart',{place,at:'2026-06-15T03:00Z'}]]) {
    const {content}=(await atlas.call('field.'+tool,args)).result.file;
    assert.ok(!content.includes('<script>'));
    assert.ok(content.includes('&lt;script&gt;'));
  }
  const file=(await atlas.call('field.calendar',{place:{...place,name:'🪐東京'.repeat(19)},mode:'golden',date:'2026-06-15'})).result.file;
  assert.ok(file.content.split('\r\n').every(s=>Buffer.byteLength(s)<=75));
  assert.ok(file.content.includes('\r\n '));
  assert.ok(!file.content.includes('ATTENDEE'));
});
test('globe projects and recovers a selected point, with land and ocean distinct',()=>{
  const data=loadData(),surface=surfaceData(data.earth,data.places.cities,720);
  const loc=(lat,lon)=>surface.surface[Math.floor((90-lat)*2)*720+Math.floor((180+lon)*2)];
  assert.equal(loc(30,10),1);
  assert.equal(loc(-15,-145),0);
  const b=basis({lat:15,lon:172}),p={lat:27,lon:-160},v=project(p,b),back=pick(v.x,v.y,b);
  assert.ok(Math.abs(back.lat-p.lat)<.0001 && Math.abs(back.lon-p.lon)<.0001);
  assert.equal(pick(2,1,b),null);
  const pixels=paintGlobe(surface,b,subsolar(Date.UTC(2026,1,10)),256,new Uint8ClampedArray(256*256*4));
  assert.equal(pixels[3],0);
  assert.equal(pixels[4*(128*256+128)+3],255);
  assert.ok(new Set(pixels).size>140);
});
