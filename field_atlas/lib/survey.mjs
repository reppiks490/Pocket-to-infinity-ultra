import {D,R,HOUR,round,demand} from './core.mjs';
import {parseInstant,atTime} from './time.mjs';
import {angleRad,vector,dot,add,cross,scale,length3,pathModel,splitPath} from './geometry.mjs';
import {haversine} from './places.mjs';
import {horizontal,sun} from './sky.mjs';

export function survey(vertices,probes=[]) {
  // Great-circle edges become straight segments in a gnomonic chart. Accept
  // one simple ring fitting comfortably inside a hemisphere, without holes.
  const pts=vertices.map(vector);
  if (angleRad(pts[0],pts.at(-1))<1e-12) pts.pop();
  demand(pts.length>=3,'POLYGON','Supply three distinct corners.');
  const sum=pts.reduce(add,[0,0,0]),norm=length3(sum);
  demand(norm>1e-8,'POLYGON','Use a local polygon smaller than a hemisphere.');
  const normal=scale(sum,1/norm);
  const side=cross(normal,Math.abs(normal[2])<.9?[0,0,1]:[1,0,0]);
  const u=scale(side,1/length3(side)),v=cross(normal,u);
  const project=q=>[dot(q,u)/dot(q,normal),dot(q,v)/dot(q,normal)];
  demand(pts.every(q=>dot(normal,q)>.15),'POLYGON','Keep all vertices within 81° of the center.');
  const flat=pts.map(project);
  const n=pts.length;
  function orient(a,b,c) { return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]); }
  const on=(a,b,p)=>Math.abs(orient(a,b,p))<1e-15 && p.every((q,i)=>q>=Math.min(a[i],b[i])-1e-12 && q<=Math.max(a[i],b[i])+1e-12);
  function intersects(a,b,c,d) {
    return on(a,b,c) || on(a,b,d) || on(c,d,a) || on(c,d,b) ||
      (orient(a,b,c)*orient(a,b,d)<0 && orient(c,d,a)*orient(c,d,b)<0);
  }
  let perimeterKm=0,steradians=0;
  for(let i=0;i<n;i++) {
    const j=(i+1)%n;
    const segment=angleRad(pts[i],pts[j])*R;
    demand(segment>.0001,'POLYGON','Remove consecutive duplicate or sub-decimeter vertices.');
    const prev=(i+n-1)%n;
    demand(!on(flat[prev],flat[i],flat[j]) && !on(flat[i],flat[j],flat[prev]),'POLYGON','Edges double back.');
    for(let k=i+2;k<n;k++) {
      if((k+1)%n===i) continue;
      demand(!intersects(flat[i],flat[j],flat[k],flat[(k+1)%n]),'POLYGON','Edges intersect. Supply one simple boundary.');
    }
    perimeterKm+=segment;
    steradians+=2*Math.atan2(dot(normal,cross(pts[i],pts[j])),
      1+dot(normal,pts[i])+dot(normal,pts[j])+dot(pts[i],pts[j]));
  }
  const areaKm2=Math.abs(steradians)*R*R;
  demand(areaKm2>1e-7,'POLYGON','Use a non-degenerate area larger than 0.1 square metres.');
  const boundary=pathModel([...vertices.slice(0,n),vertices[0]]);
  const tests=probes.map(point=>{
    const vectorP=vector(point),distanceKm=boundary.closest(point).km;
    let inside=false;
    if (dot(vectorP,normal)>0) {
      const p=project(vectorP);
      for (let i=0;i<n;i++) {
        const a=flat[i],b=flat[(i+1)%n];
        if ((a[1]>p[1]) !== (b[1]>p[1]) && p[0]<(b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0]) inside=!inside;
      }
    }
    return {point,relation:distanceKm<.000001?'boundary':inside?'inside':'outside',edgeKm:round(distanceKm,6)};
  });
  return {vertices:n,perimeterKm:round(perimeterKm,6),areaKm2:round(areaKm2,8),hectares:round(areaKm2*100,5),
    winding:steradians>0?'counterclockwise':'clockwise',tests,model:'spherical minor arcs'};
}

export function trackStats(points,{gapMinutes=30,movingKph=1}={}) {
  const times=points.map(p=>parseInstant(p.at));
  const height=points.every(p=>p.elevationM!==undefined);
  demand(height || points.every(p=>p.elevationM===undefined),'TRACK','Provide elevation for every sample or omit it for all samples.');
  let km=0,up=0,down=0,movingMs=0,gapMs=0,top=0,movingKm=0,gaps=0;
  const sections=[];
  for(let i=1;i<points.length;i++) {
    const a=points[i-1],b=points[i],dt=times[i]-times[i-1];
    demand(dt>0,'TRACK_TIME','Timestamps must increase strictly.',{index:i});
    if(dt>gapMinutes*60000) {
      gapMs+=dt;gaps++;
      sections.push({to:i,gap:true,seconds:dt/1000});
      continue;
    }
    const dist=haversine(a,b),kph=dist*HOUR/dt;
    if(kph>=movingKph) {movingKm+=dist;movingMs+=dt;}
    top=Math.max(top,kph);
    km+=dist;
    if(height) {
      const change=b.elevationM-a.elevationM;
      if(change>0) up+=change; else down-=change;
    }
    sections.push({to:i,gap:false,km:round(dist,5),seconds:dt/1000,kph:round(kph,3)});
  }
  const elapsed=times.at(-1)-times[0];
  return {km:round(km,5),elapsedSeconds:elapsed/1000,observedSeconds:(elapsed-gapMs)/1000,
    gapCount:gaps,skippedSeconds:gapMs/1000,movingSeconds:movingMs/1000,
    meanMovingKph:movingMs?round(movingKm*HOUR/movingMs,3):null,maxLegKph:gaps===points.length-1?null:round(top,3),
    ascentM:height?round(up,2):null,descentM:height?round(down,2):null,sections};
}

export function routeGeoJSON(places) {
  const lines=splitPath(places,80);
  demand(lines.length,'TRACK','The route must include two different points.');
  const geometry=lines.length===1?{type:'LineString',coordinates:lines[0]}:{type:'MultiLineString',coordinates:lines};
  const features=[{type:'Feature',properties:{model:'great-circle',unit:'km',km:round(pathModel(places).km,4)},geometry},
    ...places.map((p,i)=>({type:'Feature',properties:{sequence:i+1,name:p.name,zone:p.zone,...(p.id?{geonamesId:p.id}:{})},
      geometry:{type:'Point',coordinates:[p.lon,p.lat]}}))];
  return {type:'FeatureCollection',features,attribution:'Locations © GeoNames contributors (CC BY 4.0), https://www.geonames.org/'};
}

export function journey(places,depart,speedKph,dwellMinutes=0) {
  const model=pathModel(places);
  const stops=[];
  let time=depart,minutesInLight=0,minutesInDark=0;
  for(let i=0;i<places.length;i++) {
    const p=places[i],at=horizontal(time,p,sun(time));
    const wait=i===0 || i===places.length-1?0:dwellMinutes;
    stops.push({name:p.name,zone:p.zone,arrive:atTime(time,p.zone),
      sunAltitudeDeg:round(at.alt,2),sunUp:at.alt>=-.833,leave:i===places.length-1?null:atTime(time+wait*60000,p.zone)});
    time+=wait*60000;
    if(!model.legs[i]) break;
    const leg=model.legs[i],dt=HOUR*leg.km/speedKph;
    demand(time+dt-depart<=HOUR*24*60,'JOURNEY_LIMIT','Split trips longer than 60 days.');
    const n=Math.max(1,Math.ceil(dt/300000));
    for(let j=0;j<n;j++) {
      const f=(j+.5)/n,ms=time+dt*f;
      if(horizontal(ms,leg.at(f),sun(ms)).alt>=-.833) minutesInLight+=dt/n/60000;
      else minutesInDark+=dt/n/60000;
    }
    time+=dt;
  }
  return {stops,totalKm:round(model.km,3),elapsedMinutes:round((time-depart)/60000,2),
    travelDaylightMinutes:round(minutesInLight,2),travelNightMinutes:round(minutesInDark,2),
    assumptions:'Constant spherical speed, no roads or weather. Light sampled every five minutes or less while moving.'};
}

// A local tangent reference plane maps WGS84 positions to east, north and up
// metres. Used for site layouts and relative sensor positions.
function ecef({lat,lon,heightM=0}) {
  const e=6.6943799901413165e-3,s=Math.sin(lat*D),c=Math.cos(lat*D);
  const n=6378137/Math.sqrt(1-e*s*s);
  return [(n+heightM)*c*Math.cos(lon*D),(n+heightM)*c*Math.sin(lon*D),(n*(1-e)+heightM)*s];
}
export function localFrame(origin,points) {
  const start=ecef(origin);
  const east=[-Math.sin(origin.lon*D),Math.cos(origin.lon*D),0],up=vector(origin),north=cross(up,east);
  return {origin,frame:'WGS84 local east, north, up in metres',
    offsets:points.map(p=>{
      const d=add(ecef(p),scale(start,-1));
      return {eastM:round(dot(d,east),4),northM:round(dot(d,north),4),upM:round(dot(d,up),4),slantM:round(length3(d),4)};
    })};
}
