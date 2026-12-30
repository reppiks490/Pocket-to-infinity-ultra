import {test} from 'node:test';
import assert from 'node:assert/strict';
import {loadAtlas} from '../runtime.mjs';
import {solarTime,dialReading,seasons,alignSun,solarPlane} from '../lib/solar.mjs';
import {horizontal,sun} from '../lib/sky.mjs';
import {sundial,dialSvg} from '../lib/dial.mjs';
import {D,wrap} from '../lib/core.mjs';
import reference from './seasons.json' with {type:'json'};

const api=loadAtlas();
const place=api.world.resolve,ny=place('New York');

test('independent JPL apparent geocentric longitude crossings in 2000, 2026 and 2049',()=>{
  const errors=[];
  for(const [at,lo,hi,angle] of reference) {
    const year=Number(at.slice(0,4));
    const item=seasons(ny,year).events[(angle%360)/90];
    assert.equal(Date.parse(item.utc),Date.parse(item.local));
    const expected=Date.parse(at)+10800000*(angle-lo)/(hi-lo);
    errors.push(Math.abs(expected-Date.parse(item.utc))/1000);
  }
  assert.equal(errors.length,12);
  assert.ok(Math.max(...errors)<60);
});
test('apparent solar time inverts a dial reading for both hemispheres and a fractional time zone',()=>{
  for(const name of ['New York','Kathmandu','Sydney, AU','Auckland, NZ','Reykjavík']) {
    const p=place(name);
    for(const date of ['2026-03-08','2026-06-21','2026-11-01']) {
      for(const reading of ['07:20','12:00','16:30']) {
        const values=dialReading(p,date,reading).matches;
        assert.equal(values.length,1);
        const at=Date.parse(values[0].utc);
        const back=solarTime(p,at);
        assert.equal(back.solarTime,reading+':00');
        assert.equal(back.local.slice(0,10),date);
        if(reading==='12:00') assert.ok(Math.abs(Date.parse(back.meridian[0].utc)-at)<=1000);
      }
    }
  }
  const clock=solarTime({lat:51,lon:0,zone:'UTC'},Date.parse('2026-02-11T12:00Z'));
  assert.ok(clock.equationMinutes<-14 && clock.equationMinutes>-14.5);
  assert.throws(()=>dialReading(ny,'2026-01-01','99:60'),{code:'TIME'});
});
test('physical sundial ray agrees with projection of a polar style and solar shadow',()=>{
  for(const name of ['Lima, PE','Sydney, AU','Tokyo','Reykjavík']) {
    const p=place(name),d=sundial(p);
    assert.ok(Math.abs(Math.atan2(d.heightMm,d.baseMm)/D-Math.abs(p.lat))<.002);
    const svg=dialSvg(d);
    assert.ok(svg.includes('210mm') && svg.includes('297mm'));
    for(const r of d.lines.filter(l=>l.solarTime>='09:00' && l.solarTime<='15:00')) {
      const ms=Date.parse(dialReading(p,'2026-03-20',r.solarTime).matches[0].utc);
      const {az,alt}=horizontal(ms,p,sun(ms));
      const len=d.heightMm/Math.tan(D*alt);
      const north=Math.sign(p.lat)*d.baseMm-len*Math.cos(az*D);
      const east=-len*Math.sin(az*D);
      assert.ok(Math.abs(wrap(Math.atan2(east,north)/D-r.bearingDeg))<.025);
    }
  }
  assert.throws(()=>sundial(place('Quito')),{code:'DIAL_LATITUDE'});
});
test('alignment resolves two seasonal opportunities and skips a missing polar sunrise',()=>{
  const x=alignSun(ny,null,{date:'2026-05-01',days:100,event:'setting',bearing:299,tolerance:.5});
  assert.ok(x.matched>=5 && x.closest.errorDeg<.12);
  assert.ok(x.events.some(e=>e.local.startsWith('2026-05')) && x.events.some(e=>e.local.startsWith('2026-07')));
  for(const e of x.events) {
    const ms=Date.parse(e.utc);
    assert.ok(Math.abs(horizontal(ms,ny,sun(ms)).alt+.833)<.003);
    assert.ok(Math.abs(wrap(horizontal(ms,ny,sun(ms)).az-299))<=.505);
  }
  const y=alignSun(place('Tromsø'),place('Oslo'),{date:'2026-06-01',event:'rising',days:30});
  assert.equal(y.closest,null);assert.equal(y.evaluatedCrossings,0);
  assert.throws(()=>alignSun(ny,null,{date:'2026-01-01'}),{code:'DIRECTION'});
  assert.throws(()=>alignSun(ny,ny,{date:'2026-01-01'}),{code:'DIRECTION'});
});
test('extraterrestrial irradiance respects horizon, surface orientation, polar night and real civil-day lengths',()=>{
  const plane=(p,date,tilt,azimuth)=>solarPlane(p,date,{tilt,azimuth,areaM2:2});
  const eq=plane({lat:0,lon:0,zone:'UTC'},'2026-03-20',0,180);
  assert.equal(eq.planeKWhM2,eq.horizontalKWhM2);
  assert.ok(Math.abs(eq.planeKWhM2-1.361*24/Math.PI)<.15);
  assert.ok(Math.abs(eq.incidentKWh-eq.planeKWhM2*2)<.0001);
  assert.equal(plane(ny,'2026-03-08',0,0).periods.length,23);
  assert.equal(plane(ny,'2026-11-01',0,0).periods.length,25);
  assert.equal(plane(place('Tromsø'),'2026-12-21',45,180).planeKWhM2,0);
  const south=plane(ny,'2026-12-21',60,180),north=plane(ny,'2026-12-21',60,0);
  assert.ok(south.planeKWhM2>5 && north.planeKWhM2<.01);
});
