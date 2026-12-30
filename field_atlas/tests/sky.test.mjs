import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {makeSky,phase,nextPhases,horizontal,separation,sidereal,subsolar,moon,sun} from '../lib/sky.mjs';
import {profile,solarDay,lunarDay,lightWindows,night,shadow,series,observing,targetTrack,compareNights} from '../lib/events.mjs';
const read=path=>JSON.parse(readFileSync(new URL(path,import.meta.url)));
const sky=makeSky(read('../data/bundle/sky.json'));
const ny={lat:40.7128,lon:-74.006,zone:'America/New_York'};
const arctic={lat:69.649,lon:18.955,zone:'Europe/Oslo'};
const near=(a,b,t)=>assert.ok(Math.abs(a-b)<t,a+' vs '+b);
const time=(actual,expected,seconds)=>near(Date.parse(actual),Date.parse(expected),seconds*1000);
const june='2026-06-21';

test('171 airless positions agree with independent JPL Horizons sample',t=>{
  const p={lat:51.4779,lon:0},observed=read('horizons.json');
  let n=0;
  for(const [name,rows] of Object.entries(observed)) {
    let max=0;
    for(const [stamp,az,alt] of rows) {
      const ms=Date.parse(stamp),at=horizontal(ms,p,sky.target(name).equ(ms));
      const delta=separation({ra:az,dec:alt},{ra:at.az,dec:at.alt});
      assert.ok(delta<(['Jupiter','Saturn'].includes(name)?.1:.035),name+' '+stamp+' '+delta);
      max=Math.max(max,delta);n++;
    }
    t.diagnostic(name+' maximum spherical residual '+max.toFixed(6)+'°');
  }
  assert.equal(n,171);
});
test('ten topocentric altitude crossings vs independent 5-minute Horizons series',()=>{
  // All UTC on 2026 June 21 in New York (-74.006, 40.7128, 0 km).
  // Bracket -0.833, -6, -12, -18 for the Sun and -0.83 for the Moon.
  const s=solarDay(ny,june);
  const m=lunarDay(ny,june);
  for (const [kind,rise,set] of [['standard','09:25:02','00:30:44'],['civil','08:51:35','01:04:10'],
    ['nautical','08:08:55','01:46:50'],['astronomical','07:18:30','02:37:15']]) {
    const events=s[kind].events;
    assert.deepEqual(events.map(r=>r.type),['rise','set']);
    time(events[0].utc,'2026-06-21T'+rise+'Z',12);
    time(events[1].utc,'2026-06-22T'+set+'Z',12);
  }
  assert.deepEqual(m.standard.events.map(r=>r.type),['set','rise']);
  time(m.standard.events[0].utc,'2026-06-21T04:29:25Z',20);
  time(m.standard.events[1].utc,'2026-06-21T16:49:29Z',20);
});
test('named sky identity, precession and local altitude',()=>{
  assert.equal(sky.items.length,460);
  for(const body of sky.items) {
    assert.equal(sky.target(body.name),body);
    const t=Date.UTC(2034,0,2),obs=horizontal(t,ny,body.equ(t));
    assert.ok(Math.abs(obs.alt)<=90 && obs.az>=0 && obs.az<=360);
  }
  assert.equal(sky.search({query:'Sirius'}).stars[0].constellation,'CMa');
  assert.equal(sky.search({constellation:'Ori'}).stars[0].ascii,'Rigel');
  const t=Date.UTC(2026,0,1);
  near(horizontal(t,ny,sky.target('Polaris').equ(t)).alt,ny.lat,1);
  near(sidereal(Date.UTC(2000,0,1,12)),280.46061837,.000001);
  assert.ok(sky.above(t,ny).every(o=>o.altitudeDeg>=0));
  assert.throws(()=>sky.target('Earth'),e=>e.code==='TARGET');
  const p=subsolar(t);
  near(horizontal(t,p,sun(t)).alt,90,.001);
});
test('lunation matches known April 2024 conjunction and opposition',()=>{
  const t=Date.parse('2024-04-08T18:21Z'),values=nextPhases(t-7*86400000);
  time(values.find(v=>v.phase==='New Moon').utc,'2024-04-08T18:21Z',300);
  time(values.find(v=>v.phase==='Full Moon').utc,'2024-04-23T23:49Z',300);
  assert.ok(phase(t).litPercent<.02);
  assert.ok(separation(sun(t),moon(t))<.5);
  assert.ok(phase(Date.parse('2024-04-23T23:49Z')).litPercent>99.5);
});
test('polar day and night are valid results, no made up events',()=>{
  const summer=solarDay(arctic,june),winter=solarDay(arctic,'2026-12-21');
  assert.equal(summer.standard.state,'always_above');
  assert.equal(winter.standard.state,'always_below');
  assert.equal(summer.standard.aboveMinutes,1440);
  assert.equal(winter.standard.aboveMinutes,0);
  assert.equal(winter.standard.events.length,0);
  assert.equal(night(arctic,june).darkMinutes,0);
  assert.equal(observing(arctic,june,sky.target('Vega')).reason,'no_darkness');
  assert.equal(shadow(arctic,Date.parse(june+'T12:00Z'),1).lengthM>0,true);
  assert.equal(shadow(arctic,Date.parse('2026-12-21T12:00Z'),1).lengthM,null);
});
test('tangent search catches sub-grid crossings and clips a civil day',()=>{
  const peak=3645000;
  const arcs=profile(t=>1-((t-peak)/10000)**2,0,86400000).above(0);
  assert.equal(arcs.events.length,2);
  near(arcs.events[0].t,peak-1e4,150);
  near(arcs.events[1].t,peak+1e4,150);
  const light=lightWindows(ny,june);
  assert.equal(light.golden.length,2);
  assert.equal(light.blue.length,2);
  assert.equal(light.astronomicalDark.length,2);
  const example=night(ny,'2026-10-31');
  assert.equal(Date.parse(example.end.utc)-Date.parse(example.start.utc),25*3600000);
});
test('observation choices satisfy constraints, even across midnight',()=>{
  const body=sky.target('Sirius'),on='2026-01-09';
  const obs=observing(ny,on,body,{minAltitude:15,sunBelow:-18,minMoonAngle:30});
  assert.ok(obs.qualifiedMinutes>180);
  for(const w of obs.windows) {
    const t=Date.parse(w.best.utc);
    assert.ok(t>=Date.parse(w.start.utc) && t<=Date.parse(w.end.utc));
    assert.ok(horizontal(t,ny,sun(t)).alt<=-17.99);
    assert.ok(horizontal(t,ny,body.equ(t)).alt>=14.99);
  }
  const compare=compareNights(ny,on,8,body,{});
  assert.equal(compare.dates.length,8);
  assert.ok(compare.bestDate);
  assert.equal(targetTrack(ny,body,Date.parse(on+'T22:00Z'),3,20).samples.length,10);
  assert.equal(series(ny,'2026-03-07',3).rows.length,3);
  assert.throws(()=>observing(ny,on,sky.target('Moon'),{moonBelow:0}),e=>e.code==='TARGET');
});
