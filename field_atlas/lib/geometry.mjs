import {D,R,clamp,wrap,mod,round,demand} from './core.mjs';
import {haversine} from './places.mjs';

export function vector({lat,lon}) {
  const c = Math.cos(lat*D);
  return [c*Math.cos(lon*D),c*Math.sin(lon*D),Math.sin(lat*D)];
}
export const dot = (a,b) => a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
export const cross = (a,b) => [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
export const length3 = a => Math.hypot(a[0],a[1],a[2]);
export const scale = (a,k) => [a[0]*k,a[1]*k,a[2]*k];
export const add = (a,b) => [a[0]+b[0],a[1]+b[1],a[2]+b[2]];
export const angleRad = (a,b) => Math.atan2(length3(cross(a,b)),dot(a,b));
export function fromVector(a) {
  return {lat:Math.atan2(a[2],Math.hypot(a[0],a[1]))/D,lon:wrap(Math.atan2(a[1],a[0])/D)};
}
export const simple = p => ({lat:round(p.lat,7),lon:round(p.lon,7)});

function course(a,b) {
  const x=a.lat*D,y=b.lat*D,z=wrap(b.lon-a.lon)*D;
  const e=Math.sin(z)*Math.cos(y), n=Math.cos(x)*Math.sin(y)-Math.sin(x)*Math.cos(y)*Math.cos(z);
  if (Math.abs(a.lat)===90 || Math.hypot(e,n)<1e-12) return null;
  return mod(round(mod(Math.atan2(e,n)/D),4));
}

export function destination(a,bearing,km) {
  const phi=a.lat*D,theta=bearing*D,d=km/R;
  demand(Math.abs(a.lat)<90,'POLE','Set a starting latitude away from the poles for a unique initial bearing.');
  const b=Math.asin(clamp(Math.sin(phi)*Math.cos(d)+Math.cos(phi)*Math.sin(d)*Math.cos(theta)));
  const dl=Math.atan2(Math.sin(theta)*Math.sin(d)*Math.cos(phi),Math.cos(d)-Math.sin(phi)*Math.sin(b));
  return {lat:b/D,lon:wrap(a.lon+dl/D)};
}

export function arc(a,b) {
  const u=vector(a),v=vector(b),w=cross(u,v),h=length3(w),d=Math.atan2(h,dot(u,v));
  demand(Math.PI-d>1e-8,'ANTIPODES','The shortest arc is ambiguous. Insert an intermediate point.');
  const normal=h>1e-14?scale(w,1/h):null;
  const tangent=normal?cross(normal,u):null;
  function at(f) {
    if (!normal || f===0) return {lat:a.lat,lon:a.lon};
    if (f===1) return {lat:b.lat,lon:b.lon};
    return fromVector(add(scale(u,Math.cos(f*d)),scale(tangent,Math.sin(f*d))));
  }
  function closest(p) {
    // Orthogonally project onto the great circle, then clamp to the finite arc.
    const x=dot(p,u);
    const t=normal?Math.atan2(dot(p,tangent),x):0;
    if (t>0 && t<d) return {km:R*Math.abs(Math.asin(clamp(dot(normal,p)))),fraction:t/d};
    const useEnd=x<dot(p,v);
    return {km:R*angleRad(p,useEnd?v:u),fraction:useEnd?1:0};
  }
  return {km:d*R,at,closest};
}

export function inverse(a,b) {
  const km=angleRad(vector(a),vector(b))*R;
  const end=course(b,a);
  return {from:a,to:b,km:round(km,6),mi:round(km/1.609344,6),nauticalMiles:round(km/1.852,6),
    initialDeg:course(a,b),finalDeg:end===null?null:round(mod(end+180),4),
    midpoint:Math.PI-km/R<1e-8?null:simple(arc(a,b).at(.5)),model:'mean sphere, radius 6371.0088 km'};
}

export function pathModel(places) {
  let km=0;
  const legs=places.slice(1).map((p,i)=>{
    const a=arc(places[i],p),start=km;
    km+=a.km;
    return {...a,start,end:km};
  });
  function at(distance) {
    const leg=legs.find(l=>l.end>=distance) || legs.at(-1);
    return leg.at(leg.km?clamp((distance-leg.start)/leg.km,0,1):0);
  }
  function closest(point) {
    const v=vector(point);
    let best=null;
    for (let i=0;i<legs.length;i++) {
      const leg=legs[i],c=leg.closest(v);
      if (!best || c.km<best.km) best={leg:i,km:c.km,alongKm:leg.start+c.fraction*leg.km,fraction:c.fraction};
    }
    return {...best,position:legs[best.leg].at(best.fraction)};
  }
  return {km,legs,at,closest};
}

export function route(places, speedKph) {
  const model=pathModel(places);
  const legs=model.legs.map((l,i)=>({from:i,to:i+1,km:round(l.km,4),cumulativeKm:round(l.end,4),
    bearingDeg:course(places[i],places[i+1]),...(speedKph?{minutes:round(60*l.km/speedKph,2)}:{})}));
  return {places,legs,totalKm:round(model.km,4),...(speedKph?{minutes:round(60*model.km/speedKph,2)}:{}),
    exchangePoints:places.map(p=>[p.name,p.lon,p.lat]),model:'great-circle legs, no roads or terrain'};
}

export function nearestLeg(places,point) {
  const hit=pathModel(places).closest(point);
  return {leg:hit.leg,fraction:round(hit.fraction,6),position:simple(hit.position),
    crossTrackKm:round(hit.km,5),alongKm:round(hit.alongKm,5)};
}

export function corridor(world, places, {radiusKm,limit=12,minPopulation=0}) {
  const m=pathModel(places), found=[];
  const startIds = new Set(places.map(p=>p.id));
  for (const r of world.cities) {
    if (startIds.has(r[0]) || r[7]<minPopulation) continue;
    const hit=m.closest(world.point(r));
    if (hit.km <= radiusKm) found.push({r,hit});
  }
  found.sort((a,b)=>a.hit.km-b.hit.km || a.r[0]-b.r[0]);
  const chosen=found.slice(0,limit).sort((a,b)=>a.hit.alongKm-b.hit.alongKm);
  return {within:found.length,lengthKm:round(m.km,3),places:chosen.map(({r,hit})=>({...world.describe(r),
    leg:hit.leg,alongKm:round(hit.alongKm,2),detourOneWayKm:round(hit.km,2)}))};
}

export function resample(places,count) {
  const m=pathModel(places);
  return {km:round(m.km,4),spacingKm:round(m.km/(count-1),5),
    points:Array.from({length:count},(_,i)=>simple(m.at(m.km*i/(count-1))))};
}

export function simplify(places,toleranceM) {
  const keep=new Set([0,places.length-1]),work=[[0,places.length-1]];
  const uv=places.map(vector);
  while (work.length) {
    const [start,end]=work.pop();
    if (end-start<2) continue;
    if (Math.PI-angleRad(uv[start],uv[end])<1e-8) {
      const i=Math.floor((start+end)/2);
      keep.add(i); work.push([start,i],[i,end]); continue;
    }
    const leg=arc(places[start],places[end]);
    let far=-1,d=toleranceM/1000;
    for (let i=start+1;i<end;i++) {
      const c=leg.closest(uv[i]);
      if (c.km>d) { far=i; d=c.km; }
    }
    if (far>0) { keep.add(far); work.push([start,far],[far,end]); }
  }
  const indices=[...keep].sort((a,b)=>a-b);
  return {original:places.length,retained:indices.length,indices,points:indices.map(i=>simple(places[i]))};
}

export function bestOrder(places,loop=false) {
  // Held-Karp exact open path or round trip. Origin fixed, optional return to origin.
  const n=places.length,max=1<<(n-1);
  const cost=places.map(a=>places.map(b=>haversine(a,b)));
  const best=new Float64Array(n*max).fill(Infinity);
  const prev=new Int16Array(n*max).fill(-1);
  best[0]=0;
  for (let set=0;set<max;set++) for (let i=0;i<n;i++) {
    const soFar=best[set*n+i];
    if (!Number.isFinite(soFar)) continue;
    for (let j=1;j<n;j++) {
      const bit=1<<(j-1);
      if (set&bit) continue;
      const index=(set|bit)*n+j;
      if (soFar+cost[i][j]<best[index]) {
        best[index]=soFar+cost[i][j];
        prev[index]=i;
      }
    }
  }
  let set=max-1,end=-1,total=Infinity;
  for(let j=1;j<n;j++) {
    const c=best[set*n+j]+(loop?cost[j][0]:0);
    if(c<total) {end=j;total=c;}
  }
  const order=loop?[0]:[];
  while (end>0) {
    order.unshift(end);
    const earlier=prev[set*n+end];
    set^=1<<(end-1);
    end=earlier;
  }
  order.unshift(0);
  const given=places.slice(1).reduce((s,_,i)=>s+cost[i][i+1],0)+(loop?cost[n-1][0]:0);
  return {order,ordered:order.map(i=>places[i]),originalKm:round(given,4),optimizedKm:round(total,4),
    savedKm:round(Math.max(0,given-total),4),roundTrip:loop,basis:'exact minimum sum of spherical distances'};
}

// Split the antimeridian per RFC 7946, retaining the actual great-circle crossing latitude.
export function splitPath(places,stepKm=150) {
  const lines=[[]];
  const push=(x,y)=>{
    const l=lines.at(-1),pt=[round(x,6),round(y,6)],last=l.at(-1);
    if (!last || last[0]!==pt[0] || last[1]!==pt[1]) l.push(pt);
  };
  push(places[0].lon,places[0].lat);
  let prev=places[0];
  for (const leg of pathModel(places).legs) {
    const n=Math.max(1,Math.ceil(leg.km/stepKm));
    for (let j=1;j<=n;j++) {
      const p=leg.at(j/n);
      if (Math.abs(p.lon-prev.lon)>180) {
        const seam=prev.lon>=0?180:-180;
        let low=(j-1)/n,high=j/n;
        for(let k=0;k<32;k++) {
          const t=(low+high)/2;
          if (leg.at(t).lon*seam>=0) low=t; else high=t;
        }
        const y=leg.at((low+high)/2).lat;
        push(seam,y);
        lines.push([]);
        push(-seam,y);
      }
      push(p.lon,p.lat);prev=p;
    }
  }
  return lines.filter(line=>line.length>=2);
}

export function rendezvous(world,sites,limit=6,minPopulation=0) {
  const items=[];
  for(const r of world.cities) {
    if (r[7]<minPopulation) continue;
    const p=world.point(r),km=sites.map(a=>haversine(a,p));
    items.push({r,km,max:Math.max(...km),sum:km.reduce((a,b)=>a+b,0)});
  }
  items.sort((a,b)=>a.max-b.max || a.sum-b.sum || a.r[0]-b.r[0]);
  return {evaluated:items.length,basis:'minimize the longest direct distance, then total distance',
    candidates:items.slice(0,limit).map(it=>({place:world.describe(it.r),worstKm:round(it.max,2),
      totalKm:round(it.sum,2),fromEachKm:it.km.map(x=>round(x,2))}))};
}
