import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {makePlaces,haversine} from '../lib/places.mjs';
import {describeCoord,parseCoord,utm,unproject} from '../lib/coordinates.mjs';
import {checkTree,S,validate} from '../lib/core.mjs';
import {inverse,destination,route,nearestLeg,corridor,resample,splitPath,simplify,bestOrder,rendezvous} from '../lib/geometry.mjs';
const world = makePlaces(JSON.parse(readFileSync(new URL('../data/bundle/places.json', import.meta.url))));
const p=world.resolve, near=(a,b,tol)=>assert.ok(Math.abs(a-b)<tol,a+' vs '+b);
const xy=(lat,lon)=>({lat,lon});
const zero=xy(0,0),east=xy(0,90);
const err=(code,f)=>assert.throws(f,e=>e.code===code);

test('disambiguate by ID, region and country, keep Unicode',()=>{
  assert.equal(world.cities.length,34299);
  for(const [q,id] of [['NYC',5128581],['sao paulo, BR',3448439],['北京',1816670],['東京',1850147],
    ['Zürich',2657896],['portland, or, us',5746545],['Paris, France',2988507],['Reykjavík',3413829]])
    assert.equal(p(q).id,id);
  assert.equal(p(4975802).regionCode,'ME');
  for(const q of ['Portland, US','London','Vancouver']) err('AMBIGUOUS_PLACE',()=>p(q));
  err('PLACE_NOT_FOUND',()=>p('PlaceDefinitelyMissing'));
  err('COUNTRY',()=>world.find('Seattle, US',{country:'Italy'}));
  assert.equal(world.find('Seatt').hits[0].name,'Seattle');
  assert.equal(p(xy(17,20)).zone,'UTC');
});
test('reference country and nearby population filters, date-line window',()=>{
  assert.equal(world.country('JP').capital,'Tokyo');
  const center=p('Seattle');
  assert.equal(world.nearby(center,{radiusKm:.01}).places[0].id,center.id);
  assert.equal(world.nearby(center,{radiusKm:1,minPopulation:99999999}).within,0);
  const fiji=world.bounds({north:-10,south:-25,west:175,east:-175});
  assert.ok(fiji.crossesDateLine && fiji.places.some(v=>v.country==='FJ'));
  assert.ok(fiji.places.every(v=>Math.abs(v.lon)>=175));
  err('BBOX',()=>world.bounds({north:0,south:2,west:0,east:1}));
});
test('coordinates, signed zero, DMS and GeoJSON order',()=>{
  assert.deepEqual(parseCoord('35° 30′ 0″ S, 149° 15′ 0″ E'),xy(-35.5,149.25));
  assert.deepEqual(parseCoord('0 30 0 S 120 0 0 E'),xy(-.5,120));
  assert.deepEqual(parseCoord('-0 30, -1.75'),xy(-.5,-1.75));
  assert.deepEqual(parseCoord('45.5 -122.75'),xy(45.5,-122.75));
  assert.deepEqual(describeCoord(xy(2,3)).geojson.coordinates,[3,2]);
  for(const place of [p('Quito'),p('Tokyo'),p('São Paulo, BR'),xy(-90,180)])
    assert.ok(haversine(parseCoord(describeCoord(place).dms),place)<.00003);
  for (const bad of ['3 S, 2 S','-12 N, 17 E','90 0 1N, 1','1,60 60 E','1,,2','no','-,4','1.2 3,4','1,181'])
    err('COORDINATE',()=>parseCoord(bad));
});
test('WGS84 projection, reference points and exceptional UTM zones',()=>{
  const tower=utm(xy(48.8583,2.2945));
  assert.deepEqual([tower.zone,tower.hemisphere,tower.epsg],[31,'N',32631]);
  near(tower.easting,448252,2);near(tower.northing,5411944,3);
  assert.equal(utm(xy(0,3)).easting,500000);
  assert.equal(utm(xy(58,5)).zone,32);
  assert.equal(utm(xy(78,20)).zone,33);
  assert.equal(utm(xy(-29,25)).epsg,32735);
  for(let lat=-80;lat<=84;lat+=4) for(let lon=-180;lon<=180;lon+=4) {
    const a=xy(lat,lon),b=unproject(utm(a));
    assert.ok(haversine(a,b)<.001,JSON.stringify({a,b}));
  }
  err('UTM_RANGE',()=>utm(xy(85,20)));
});
test('eastward and reverse geodesics, 80 degree parallel, poles, antipodes',()=>{
  const r=inverse(zero,east);
  near(r.km,10007.5572,.0002);near(r.initialDeg,90,1e-8);
  near(r.midpoint.lon,45,1e-8);
  const polar=inverse(xy(80,-30),xy(80,30));
  assert.ok(polar.midpoint.lat>81);
  assert.equal(inverse(zero,zero).initialDeg,null);
  assert.equal(inverse(zero,xy(0,180)).midpoint,null);
  assert.equal(inverse(xy(90,0),zero).initialDeg,null);
  err('ANTIPODES',()=>route([zero,xy(0,180)]));
  for (let i=0;i<80;i++) {
    const start=xy(-80+2*i,140-i),km=10+200*i,b=i*7%360;
    const end=destination(start,b,km),inv=inverse(start,end);
    near(inv.km,km,.000002);near(inv.initialDeg,b,.0002);
  }
});
test('spherical snap clamps endpoints, track order and simplification',()=>{
  const path=[zero,xy(0,30),east];
  const c=nearestLeg(path,xy(1,45));
  near(c.crossTrackKm,111.195,.001);
  near(c.alongKm,5003.779,.001);
  assert.equal(c.leg,1);
  assert.equal(nearestLeg(path,xy(0,-1)).alongKm,0);
  assert.deepEqual(simplify(path,1).indices,[0,2]);
  assert.deepEqual(simplify([zero,xy(1,45),east],100).indices,[0,1,2]);
  assert.deepEqual(resample(path,5).points.map(v=>v.lon),[0,22.5,45,67.5,90]);
  near(route(path,100).minutes,6004.53,.02);
});
test('no GeoJSON shortcut across the entire globe',()=>{
  for(const [a,b] of [[xy(10,170),xy(10,-160)],[p('Tokyo'),p('Seattle')],[xy(-5,-179),xy(-5,179)]]) {
    const pieces=splitPath([a,b]);
    assert.equal(pieces.length,2);
    assert.equal(pieces[0].at(-1)[0],-pieces[1][0][0]);
    assert.equal(pieces[0].at(-1)[1],pieces[1][0][1]);
    for(const line of pieces) for(let i=1;i<line.length;i++) assert.ok(Math.abs(line[i][0]-line[i-1][0])<=180);
  }
});
test('exact visit ordering and loop, minimax rendezvous, corridor',()=>{
  const places=[zero,east,xy(0,5),xy(0,30)];
  assert.deepEqual(bestOrder(places).order,[0,2,3,1]);
  near(bestOrder(places,true).optimizedKm,20015.1144,.001);
  const west=[p('Seattle'),p('San Francisco, CA, US')];
  const r=rendezvous(world,west,3,50000);
  assert.equal(r.candidates.length,3);
  assert.ok(r.candidates[0].worstKm<680);
  const c=corridor(world,west,{radiusKm:100,minPopulation:300000});
  assert.ok(c.places.find(v=>v.id===5746545));
});
test('contract layer refuses undeclared fields, invalid trees and unsupported values',()=>{
  const spec=S.obj({n:S.int(0,2)});
  for (const sample of [{n:3},{n:1.1},{x:2},{n:true},{n:NaN},{n:0,z:1}])
    err('INPUT',()=>validate(spec,sample));
  err('FIELD',()=>checkTree(JSON.parse('{"__proto__":true}')));
  err('NONFINITE',()=>checkTree([NaN]));
  err('TEXT',()=>checkTree({x:'\x00'}));
  err('BOUNDS',()=>checkTree(Array(200).fill(0),100));
});
