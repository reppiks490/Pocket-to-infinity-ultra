import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {timeline,parseRequest,toSeconds,formatSeconds} from './timeline.mjs';
const here=fileURLToPath(new URL('.',import.meta.url));
const ROOT=fileURLToPath(new URL('../../../',import.meta.url));
const sample=()=>JSON.parse(readFileSync(here+'example.json','utf8'));
const t=n=>'2026-01-01T00:00:'+String(n).padStart(2,'0')+'Z';
const row=(entity_id,revision_id,effective_at,recorded_at,payload={v:1})=>({entity_id,revision_id,effective_at,recorded_at,payload});
function python(cases){
 const p=spawnSync('python3',['-B',here+'parity.py'],{cwd:ROOT,input:JSON.stringify(cases),encoding:'utf8',maxBuffer:32*1024*1024});
 assert.equal(p.status,0,p.stderr);return JSON.parse(p.stdout);
}
test('140 independent generated and 8 boundary paired Python cases',()=>{
 let state=9182;const rand=n=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state%n};
 const cases=[];
 for(let n=0;n<140;n++){
  const coords=new Set(),revisions=[],entities=['a','雪','𐀀','\uE000'];
  for(let i=0;i<25;i++){
   const entity=entities[rand(4)],eff=t(rand(15)),known=t(rand(15)),key=JSON.stringify([entity,eff,known]);
   if(coords.has(key))continue;coords.add(key);revisions.push(row(entity,'r'+i,eff,known,{x:rand(5)}));
  }
  const start=rand(5),end=start+rand(11);
  cases.push({revisions,effective_at:t(rand(15)),known_start:t(start),known_end:t(end)});
 }
 const range=(a,b,rows)=>({effective_at:'9999-12-31T23:59:59Z',known_start:a,known_end:b,revisions:rows});
 cases.push(sample(),
  range('0001-01-01T00:00:00Z','0001-01-01T00:00:03Z',[row('a','first','0001-01-01T00:00:00Z','0001-01-01T00:00:00Z')]),
  range('9999-12-31T23:59:55Z','9999-12-31T23:59:59Z',[row('a','last','9999-12-31T23:59:58Z','9999-12-31T23:59:58Z')]),
  range('2000-02-28T23:59:59Z','2000-02-29T00:00:02Z',[row('a','leap','2000-02-29T00:00:00Z','2000-02-29T00:00:00Z')]),
  range('1900-02-28T23:59:59Z','1900-03-01T00:00:02Z',[row('a','nonleap','1900-03-01T00:00:00Z','1900-03-01T00:00:00Z')]),
  range('0004-02-28T23:59:59Z','0004-02-29T00:00:02Z',[row('a','early','0004-02-29T00:00:00Z','0004-02-29T00:00:00Z')]),
  range('2026-12-31T23:59:59Z','2027-01-01T00:00:01Z',[row('a','year','2027-01-01T00:00:00Z','2027-01-01T00:00:00Z')]),
  range('2026-01-01T00:00:00Z','2026-01-01T00:00:00Z',[row('a','hidden','2026-01-01T00:00:00Z','2026-01-01T00:00:00Z')]));
 const expected=python(cases);cases.forEach((c,i)=>assert.deepEqual(timeline(c),expected[i],`case ${i}`));
});
test('independent per-second brute controls',()=>{
 for(let j=0;j<100;j++){
  const revisions=[row('a','A',t(j%3),t(1)),row('a','B',t(j%4),t(2)),row('b','C',t(0),t(3))];
  const q={revisions,effective_at:t(j%5),known_start:t(0),known_end:t(6)};
  const r=timeline(q);
  for(let k=0;k<6;k++){
   const candidates=revisions.filter(x=>x.effective_at<=q.effective_at&&x.recorded_at<=t(k));
   const ids=[];
   for(const entity of ['a','b']){
    const matches=candidates.filter(x=>x.entity_id===entity).sort((a,b)=>(a.effective_at+a.recorded_at).localeCompare(b.effective_at+b.recorded_at));
    if(matches.length)ids.push(matches.at(-1).revision_id);
   }
   const hit=r.intervals.find(x=>x.known_start<=t(k)&&t(k)<x.known_end);
   assert.deepEqual(hit.selected.map(x=>x.revision_id),ids);
  }
 }
});
test('calendar strictness and round trips',()=>{
 for(const s of ['0001-01-01T00:00:00Z','0004-02-29T00:00:00Z','1900-03-01T00:00:00Z','2000-02-29T23:59:59Z','9999-12-31T23:59:59Z'])
  assert.equal(formatSeconds(toSeconds(s)),s);
 for(const s of ['0000-01-01T00:00:00Z','1900-02-29T00:00:00Z','2026-01-01T24:00:00Z','2026-01-01T00:00:60Z','2026-01-01T00:00:00+00:00'])
  assert.throws(()=>toSeconds(s));
});
test('entire excluded batch validation and no future-known identity',()=>{
 const q=sample();const r=timeline(q);assert(!JSON.stringify(r).includes('end-excluded'));
 for(const edit of [x=>x.revisions.push(x.revisions[0]),x=>x.revisions.at(-1).payload={x:[]},
                    x=>x.revisions.push({...x.revisions[0],revision_id:'conflict'}),x=>x.revisions.at(-1).entity_id=' ',x=>x.revisions.at(-1).payload={x:'\ud800'}]){
  const p=sample();edit(p);assert.throws(()=>timeline(p));
 }
});
test('atomic same-second arrivals and exact bounds',()=>{
 const q={revisions:[row('a','older',t(1),t(3)),row('a','newer',t(2),t(3)),row('a','late-older',t(0),t(4))],
          effective_at:t(5),known_start:t(0),known_end:t(6)};
 const r=timeline(q);
 assert.deepEqual(r.intervals.map(i=>i.selected.map(x=>x.revision_id)),[[],['newer']]);
 assert.equal(r.events[0].arrivals[0].classification,'eligible_not_selected');
 assert.equal(r.events[0].arrivals[1].classification,'selected');
 assert.equal(r.events[1].selection_changed,false);
 const base=toSeconds('2026-01-01T00:00:00Z');
 const big={revisions:Array.from({length:513},(_,i)=>row('a'+i,'r'+i,t(0),t(0))),
            effective_at:t(0),known_start:t(0),known_end:t(1)};
 assert.throws(()=>timeline(big));
 const many={revisions:Array.from({length:129},(_,i)=>row('a','r'+i,t(0),formatSeconds(base+i))),
             effective_at:t(0),known_start:t(0),known_end:formatSeconds(base+130)};
 assert.throws(()=>timeline(many));
});
test('strict parser numeric and duplicate keys',()=>{
 for(const s of ['{"x":1,"x":2}','{"x":1,"\\u0078":2}','{"x":9007199254740992}','{"x":1e999}','{"x":NaN}','[ '.repeat(100)])
  assert.throws(()=>parseRequest(s));
 assert.equal(parseRequest('{"x":9007199254740992.0}').x,9007199254740992);
});
test('fixed Node CLI exact bytes and invalid inputs',()=>{
 const cli=b=>spawnSync(process.execPath,[here+'cli.mjs'],{input:b,encoding:'utf8'});
 const p=cli(readFileSync(here+'example.json'));assert.equal(p.status,0);assert.equal(p.stdout,readFileSync(here+'example.expected.json','utf8'));
 for(const x of ['{}','{"x":1,"x":2}',Buffer.from([0xff]),' '.repeat(1048577)]){
  const p=cli(x);assert.equal(p.status,2);assert.equal(p.stdout,'');assert.equal(JSON.parse(p.stderr).error.code,'INVALID_INPUT');
 }
});
