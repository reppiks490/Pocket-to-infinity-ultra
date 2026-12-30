import {test} from 'node:test';
import assert from 'node:assert/strict';
import {parseInstant,localChoices,pickLocal,local,dayRange,overlap,segments,commonHours,zoneChanges} from '../lib/time.mjs';
import {makePlaces} from '../lib/places.mjs';
import {readFileSync} from 'node:fs';
const world=makePlaces(JSON.parse(readFileSync(new URL('../data/bundle/places.json',import.meta.url))));
const p=world.resolve,ny='America/New_York';
const err=(code,f)=>assert.throws(f,e=>e.code===code);
test('strict instants, leap days and offsets including Nepal',()=>{
  assert.equal(parseInstant('2024-02-29T08:15+05:45'),Date.UTC(2024,1,29,2,30));
  assert.equal(local(Date.UTC(2024,1,29,2,30),'Asia/Kathmandu'),'2024-02-29T08:15:00+05:45');
  for(const s of ['2026-03-01','2026-03-01T05:00','2026-03-01T05:00+14:01','2026-03-01T05:00-00:00']) err('INSTANT',()=>parseInstant(s));
  for(const s of ['2025-02-29','2000-01-32','2050-01-01']) err('DATE',()=>parseInstant(s+'T00:01Z'));
  err('TIME',()=>parseInstant('2020-03-04T24:00Z'));
  err('TIME_ZONE',()=>local(Date.now(),'PST'));
});
test('a spring gap, an autumn fold, and no silent conversion',()=>{
  const gap=localChoices('2026-03-08','02:30',ny);
  assert.equal(gap.kind,'gap');
  err('CLOCK_GAP',()=>pickLocal('2026-03-08','02:30',ny));
  const fold=localChoices('2026-11-01','01:30',ny);
  assert.equal(fold.kind,'fold');
  assert.deepEqual(fold.choices.map(c=>c.utc),['2026-11-01T05:30:00Z','2026-11-01T06:30:00Z']);
  err('CLOCK_FOLD',()=>pickLocal('2026-11-01','01:30',ny));
  assert.equal(pickLocal('2026-11-01','01:30',ny,'later'),Date.UTC(2026,10,1,6,30));
  assert.equal(dayRange('2026-03-08',ny).hours,23);
  assert.equal(dayRange('2026-11-01',ny).hours,25);
});
test('non-hour DST, midnight gap and skipped civil date',()=>{
  assert.equal(dayRange('2026-04-05','Australia/Lord_Howe').hours,24.5);
  assert.equal(dayRange('2026-10-04','Australia/Lord_Howe').hours,23.5);
  const br=dayRange('2018-11-04','America/Sao_Paulo');
  assert.equal(local(br.start,br.zone),'2018-11-04T01:00:00-02:00');
  err('MISSING_DAY',()=>dayRange('2011-12-30','Pacific/Apia'));
  assert.equal(dayRange('2011-12-29','Pacific/Apia').hours,24);
});
test('year of transitions from the host rules',()=>{
  const {changes}=zoneChanges('2026-01-01',ny,365);
  assert.deepEqual(changes.map(v=>v.changeMinutes),[60,-60]);
  assert.equal(changes[0].utc,'2026-03-08T07:00:00Z');
  assert.equal(zoneChanges('2026-01-01','Asia/Kolkata',365).changes.length,0);
});
test('cross-zone overlap respects local weekdays, duration and DST misalignment',()=>{
  const group=[p('New York'),p('London, GB')];
  const exact=commonHours(group,'2026-03-10',{weekdays:true});
  assert.deepEqual(exact.windows.map(w=>[w.utcStart,w.utcEnd,w.minutes]),[['2026-03-10T13:00:00Z','2026-03-10T17:00:00Z',240]]);
  assert.equal(commonHours(group,'2026-03-14',{weekdays:true}).windows.length,0);
  assert.equal(commonHours(group,'2026-04-01',{minutes:181}).windows.length,0);
  assert.equal(commonHours([p('Tokyo'),p('Seattle')],'2026-04-01').windows.length,0);
});
test('half-open window arithmetic does not double-count touching ranges',()=>{
  assert.deepEqual(segments([[3,8],[0,3],[12,13],[5,7],[11,11]]),[[0,8],[12,13]]);
  assert.deepEqual(overlap([[0,8],[12,13]],[[2,4],[8,12],[12,17]]),[[2,4],[12,13]]);
});
