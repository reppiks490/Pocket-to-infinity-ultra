import {test} from 'node:test';
import assert from 'node:assert/strict';
import {survey,trackStats,routeGeoJSON,journey,localFrame} from '../lib/survey.mjs';
const p=(lat,lon)=>({lat,lon,zone:'UTC',name:'point'});
const near=(a,b,tol)=>assert.ok(Math.abs(a-b)<tol,a+' vs '+b);
test('a spherical octant and an antimeridian survey',()=>{
  const tri=[p(0,0),p(0,90),p(90,0)];
  near(survey(tri).areaKm2,Math.PI*6371.0088**2/2,1e-5);
  const four=[p(1,179),p(1,-179),p(-1,-179),p(-1,179)];
  const a=survey(four,[p(0,180),p(0,2),p(1,179),p(-1.1,-179.5)]);
  const b=survey([...four].reverse());
  assert.equal(a.areaKm2,b.areaKm2);
  assert.notEqual(a.winding,b.winding);
  assert.deepEqual(a.tests.map(r=>r.relation),['inside','outside','boundary','outside']);
  assert.throws(()=>survey([four[0],four[2],four[1],four[3]]),e=>e.code==='POLYGON');
  assert.throws(()=>survey([p(1,1),p(1,1),p(2,3)]),e=>e.code==='POLYGON');
});
test('gaps excluded from observed distance, height and speed calculations',()=>{
  const points=[0,5,60,65].map((m,i)=>({lat:0,lon:[0,.01,50,50.02][i],
    at:new Date(Date.UTC(2025,1,3,1,m)).toISOString(),elevationM:[50,70,2000,1985][i]}));
  const s=trackStats(points);
  near(s.km,3.33585,.0001);
  assert.deepEqual([s.ascentM,s.descentM,s.observedSeconds,s.gapCount,s.skippedSeconds],[20,15,600,1,3300]);
  near(s.maxLegKph,26.69,.01);
  assert.throws(()=>trackStats([points[0],points[0]]),e=>e.code==='TRACK_TIME');
});
test('a GeoJSON line breaks at the seam, arrival uses local time, travel duration excludes stops',()=>{
  const a={...p(0,170),zone:'Pacific/Tarawa'},b={...p(0,-170),zone:'Pacific/Pago_Pago'};
  const c={...p(0,-140),zone:'Pacific/Honolulu'};
  assert.equal(routeGeoJSON([a,b]).features[0].geometry.type,'MultiLineString');
  const j=journey([a,b,c],Date.UTC(2026,0,1,12),900,15);
  assert.equal(j.stops[1].arrive.local.slice(-6),'-11:00');
  near(j.travelDaylightMinutes+j.travelNightMinutes,j.elapsedMinutes-15,.02);
  assert.throws(()=>journey([a,b],Date.UTC(2026,0,1),.1),e=>e.code==='JOURNEY_LIMIT');
});
test('ellipsoidal frame preserves vertical separation and local east scale',()=>{
  const q=localFrame(p(0,0),[{...p(0,0),heightM:123},p(0,.001)]);
  assert.equal(q.offsets[0].upM,123);
  near(q.offsets[1].eastM,111.31949,.001);
  assert.ok(q.offsets[1].upM<0);
});
