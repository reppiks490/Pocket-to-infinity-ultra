import {test} from 'node:test';
import assert from 'node:assert/strict';
import {loadAtlas} from '../runtime.mjs';
import {tangent} from '../lib/finder.mjs';
import {movingStar} from '../lib/observatory.mjs';
import {separation,precess} from '../lib/sky.mjs';
const atlas=loadAtlas(),s=atlas.sky;
const call=async(id,x)=>(await atlas.call('field.'+id,x)).result;
const where={place:'New York',at:'2026-01-10T04:30:00Z'};
const near=(a,b,e=1e-5)=>assert.ok(Math.abs(a-b)<e,a+' vs '+b);
const refused=(promise,code)=>assert.rejects(promise,e=>e.code===code);

test('21,084 catalog rows, unique primary identifiers and aliases, no implicit M102',async()=>{
  const items=s.records();
  assert.equal(items.length,21084);
  assert.equal(items.filter(r=>r.category==='star').length,8920);
  assert.equal(new Set(items.map(r=>r.name)).size,items.length);
  for(const row of items) assert.equal(s.target(row.name),row,row.name);
  for(const label of ['Andromeda Galaxy','M 31','Messier 031','ngc 0224']) assert.equal(s.target(label).name,'M31');
  for(const label of ['HIP 32349','HR 2491','hyg32263']) assert.equal(s.target(label).name,'HYG 32263');
  assert.equal(s.target('Pleiades').name,'M45');
  assert.equal(s.target('Sirius').name,'Sirius');
  assert.equal(s.catalogSearch({messierOnly:true}).matches,109);
  assert.equal(s.catalogSearch({query:'Antennae Galaxies'}).matches,2);
  assert.throws(()=>s.target('Antennae Galaxies'),e=>e.code==='TARGET_AMBIGUOUS' && e.details.candidates.length===2);
  await refused(call('object_search',{query:'Messier 102'}),'DISPUTED');
  await refused(call('position',{...where,target:'M102'}),'DISPUTED');
  await refused(call('observe',{place:where.place,date:'2026-02-15',target:'NGC 90909'}),'TARGET');
});

test('V magnitudes never fall back to B or zero, angles, epochs, completeness and credit',async()=>{
  const result=await call('object_search',{query:'Andromeda Galaxy'});
  assert.match(result.credit.license,/by-sa\/4.0/);
  const m=result.objects[0];
  near(m.raJ2000Deg,10.684792);near(m.decJ2000Deg,41.269056);
  assert.equal(m.magnitudeV,3.44);
  assert.equal(s.catalogSearch({query:'IC434'}).objects[0].magnitudeV,null);
  assert.equal(s.catalogSearch({query:'IC434',maxMagnitude:24}).matches,0);
  const above=await call('visible_objects',{...where,category:'deep',maxMagnitude:7,minAltitude:15,limit:50});
  assert.ok(above.objects.some(x=>x.name==='M42'));
  assert.ok(above.dark);
  assert.ok(above.objects.every((x,i,all)=>x.altitudeDeg>=15 && x.magnitudeV<=7 && (!i||all[i-1].magnitudeV<=x.magnitudeV)));
  assert.ok(above.matches>=above.objects.length);
  await refused(call('visible_objects',{...where,limit:500}),'INPUT');
  const pos=await call('position',{...where,target:'M31'});
  assert.match(pos.credit.attribution,/Mattia Verga/);
  assert.equal(pos.distanceKm,null);
});

test('proper motion in the local tangent frame recovers the per-century arc at high latitudes',()=>{
  for(const dec of [-90,-89.999,0,78,90]){
    const star=movingStar(87,dec,3000,4000,.25);
    near(separation(star,precess(87,dec,.25))*3600,125,.001);
    assert.ok(Number.isFinite(star.ra+star.dec));
  }
});

test('true azimuth inverse including topocentric parallax at four locations and times',async()=>{
  for(const [place,target,at] of [
    ['New York','Moon','2026-01-10T04:30Z'],['Sydney, AU','HIP 32349','2048-01-06T20:00Z'],
    ['Reykjavik','M31','2020-04-03T00:01Z'],['Tokyo','Mars','2003-08-28T12:00Z']]){
    const body=await call('position',{place,target,at});
    const nearPoint=await call('identify',{place,at,altitudeDeg:body.altitudeDeg,azimuthDeg:body.azimuthDeg,radiusDeg:.01});
    assert.equal(nearPoint.candidates[0].target,body.target);
    near(nearPoint.candidates[0].distanceDeg,0,.00012);
    near(nearPoint.declinationDeg,body.declinationDeg,.00012);
  }
  await refused(call('identify',{place:{lat:90,lon:1},at:where.at,altitudeDeg:50,azimuthDeg:0}),'POLE');
});

test('gnomonic finder preserves handedness, wraps RA, clips the back and includes attribution',async()=>{
  const project=tangent({ra:359,dec:0});
  near(project({ra:1,dec:0}).x,-Math.tan(2*Math.PI/180));
  near(project({ra:359,dec:30}).y,-Math.tan(Math.PI/6));
  assert.equal(project({ra:180,dec:0}),null);
  const r=await call('finder_chart',{...where,target:'M42',diameterDeg:15});
  assert.ok(r.starCount>25 && r.deepCount>=1);
  assert.match(r.file.content,/Orion Nebula/);
  assert.match(r.file.content,/CC BY-SA 4.0/);
  assert.doesNotMatch(r.file.content,/undefined|NaN|Infinity|<script|<image/);
  assert.equal(r.file.mediaType,'image/svg+xml');
  await refused(call('finder_chart',{...where,target:'Sun'}),'SUN');
});

test('lens geometry and catalog ellipse rotation change the fit, missing axes stay conservative',async()=>{
  const a={sensorWidthMm:23.5,sensorHeightMm:15.6,focalMm:400,pixelMicrons:3.76,target:'M31'};
  const horizontal=await call('camera_frame',{...a,rotationDeg:125});
  const vertical=await call('camera_frame',{...a,rotationDeg:35});
  assert.equal(horizontal.frame.fits,true);assert.equal(vertical.frame.fits,false);
  assert.equal(horizontal.frame.fitsRotated90,vertical.frame.fits);
  near(horizontal.centerArcsecPerPixel,206.264806*3.76/400,.00002);
  near(horizontal.widthDeg,Math.atan(23.5/800)*360/Math.PI,.00001);
  assert.equal((await call('camera_frame',{...a,target:'M42'})).frame.conservativeCircle,true);
  await refused(call('camera_frame',{...a,target:'Jupiter'}),'NO_SIZE');
});

test('ordinary requests resolve catalog names across observing, filtering and export',async()=>{
  const a=await atlas.ask('When can I see the Andromeda Galaxy in Seattle on 2026-08-17?');
  assert.equal(a.plan.arguments.target,'M31');assert.ok(a.result.qualifiedMinutes>0);
  const b=await atlas.ask('Plot a finder chart for M42 in Cairo on 2026-01-20 at 20:40');
  assert.equal(b.name,'field.finder_chart');
  assert.equal(b.result.center.utc,'2026-01-20T18:40:00Z');
  assert.equal(atlas.plan('Visible galaxies from Oslo on 2026-09-11 at 22:00').arguments.category,'galaxy');
  assert.notEqual(atlas.plan('Find M31 and M42 in London on 2026-02-01').status,'ready');
});
