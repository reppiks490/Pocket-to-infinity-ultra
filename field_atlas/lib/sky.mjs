/* Angles in degrees except explicitly named radians. Dates are UTC milliseconds.
 * Numerical elements and source conventions are documented in data/SOURCES.md.
 * Intended for educational planning at sea level, airless, not telescope control.
 */
import {D,DAY,mod,wrap,clamp,round,fold,demand,iso} from './core.mjs';
import {vector,fromVector,angleRad,add,scale,length3} from './geometry.mjs';
import {local} from './time.mjs';

const sin=x=>Math.sin(D*x),cos=x=>Math.cos(D*x),atan=(y,x)=>Math.atan2(y,x)/D;
const AU=149597870.7;
const J2000=Date.UTC(2000,0,1,12);
export const jd = ms => ms/DAY + 2440587.5;
const century = ms => ((ms-J2000)/DAY + 69.184/86400)/36525;
export const planets=['Mercury','Venus','Mars','Jupiter','Saturn','Uranus','Neptune'];
export const compass = deg => deg===null?null:
  ['N','NNE','NE','ENE','E','ESE','SE','SSE','S','SSW','SW','WSW','W','WNW','NW','NNW'][Math.round(mod(deg)/22.5)%16];

export function sidereal(ms) {
  const days=(ms-J2000)/DAY,t=days/36525;
  return mod(280.46061837+360.98564736629*days+.000387933*t*t-t**3/38710000);
}
const obliquity=t=>23.4392911111-.013004167*t-.000000164*t*t+.000000504*t**3;
function equatorial(lon,lat,eps) {
  const c=cos(lat),s=sin(lat),x=c*cos(lon),y=c*sin(lon);
  return [x,y*cos(eps)-s*sin(eps),y*sin(eps)+s*cos(eps)];
}
function equator(v,km=null) {
  const p=fromVector(v);
  return {ra:mod(p.lon),dec:p.lat,km};
}
export function precess(ra,dec,t) {
  const zeta=(2306.2181*t+.30188*t*t+.017998*t**3)/3600;
  const z=(2306.2181*t+1.09468*t*t+.018203*t**3)/3600;
  const theta=(2004.3109*t-.42665*t*t-.041833*t**3)/3600;
  const a=cos(dec)*sin(ra+zeta),b=cos(theta)*cos(dec)*cos(ra+zeta)-sin(theta)*sin(dec);
  return {ra:mod(atan(a,b)+z),dec:Math.asin(clamp(sin(theta)*cos(dec)*cos(ra+zeta)+cos(theta)*sin(dec)))/D,km:null};
}
export function sun(ms) {
  const t=century(ms),L=mod(280.46646+36000.76983*t+.0003032*t*t);
  const M=mod(357.52911+35999.05029*t-.0001537*t*t),e=.016708634-.000042037*t-.0000001267*t*t;
  const c=(1.914602-.004817*t-.000014*t*t)*sin(M)+(.019993-.000101*t)*sin(2*M)+.000289*sin(3*M);
  const lon=mod(L+c-.00569-.00478*sin(125.04-1934.136*t));
  const km=AU*1.000001018*(1-e*e)/(1+e*cos(M+c));
  return {...equator(equatorial(lon,0,obliquity(t)),km),lon};
}
export function subsolar(ms) {
  const s=sun(ms);
  return {lat:s.dec,lon:wrap(s.ra-sidereal(ms))};
}

export function moon(ms) {
  // Short lunar series. Principal evection, variation, annual and latitude terms.
  const t=century(ms),t2=t*t;
  const l=mod(218.3164477+481267.88123421*t-.0015786*t2);
  const m=mod(134.9633964+477198.8675055*t+.0087414*t2);
  const s=mod(357.5291092+35999.0502909*t-.0001536*t2);
  const f=mod(93.272095+483202.0175233*t-.0036539*t2);
  const d=mod(297.8501921+445267.1114034*t-.0018819*t2);
  const e=1-.002516*t-.0000074*t2;
  const lon=mod(l+6.288774*sin(m)+1.274027*sin(2*d-m)+.658314*sin(2*d)+.213618*sin(2*m)
    -.185116*e*sin(s)-.114332*sin(2*f)+.058793*sin(2*d-2*m)+.057066*e*sin(2*d-s-m)
    +.053322*sin(2*d+m)+.045758*e*sin(2*d-s)-.040923*e*sin(s-m)-.03472*sin(d)
    -.030383*e*sin(s+m)+.015327*sin(2*d-2*f)-.012528*sin(m+2*f)+.01098*sin(m-2*f)
    +.010675*sin(4*d-m)+.010034*sin(3*m)+.008548*sin(4*d-2*m)-.007888*e*sin(2*d+s-m)
    -.006766*e*sin(2*d+s)-.005163*sin(d-m)+.004987*e*sin(d+s)+.004036*e*sin(2*d-s+m)
    +.003994*sin(2*d+2*m)+.003861*sin(4*d)+.003958*sin(119.75+131.849*t)+.001962*sin(l-f));
  const lat=5.128122*sin(f)+.280602*sin(m+f)+.277693*sin(m-f)+.173237*sin(2*d-f)
    +.055413*sin(2*d-m+f)+.046271*sin(2*d-m-f)+.032573*sin(2*d+f)+.017198*sin(2*m+f)
    +.009266*sin(2*d+m-f)+.008822*sin(2*m-f)+.008216*e*sin(2*d-s-f)+.004324*sin(2*d-2*m-f)
    +.0042*sin(2*d+m+f)-.003359*e*sin(2*d+s-f)+.002463*e*sin(2*d-s-m+f)
    +.002211*e*sin(2*d-s+f)+.002065*e*sin(2*d-s-m-f)-.002235*sin(l);
  const km=385000.56-20905.355*cos(m)-3699.111*cos(2*d-m)-2955.968*cos(2*d)
    -569.925*cos(2*m)+48.888*e*cos(s)-3.149*cos(2*f)+246.158*cos(2*d-2*m)
    -152.138*e*cos(2*d-s-m)-170.733*cos(2*d+m)-204.586*e*cos(2*d-s)
    -129.62*e*cos(s-m)+108.743*cos(d)+104.755*e*cos(s+m)+79.661*cos(m-2*f);
  return {...equator(equatorial(lon,lat,obliquity(t)),km),lon,lat};
}

export function phase(ms) {
  const m=moon(ms),s=sun(ms);
  const delta=mod(m.lon-s.lon),sep=Math.acos(clamp(cos(delta)*cos(m.lat)));
  const phaseAngle=Math.atan2(s.km*Math.sin(sep),m.km-s.km*Math.cos(sep));
  const names=['New Moon','Waxing crescent','First quarter','Waxing gibbous','Full Moon',
    'Waning gibbous','Last quarter','Waning crescent'];
  return {name:names[Math.round(delta/45)%8],longitudeDifferenceDeg:round(delta,4),
    litPercent:round((1+Math.cos(phaseAngle))*50,3),waxing:delta<180,distanceKm:Math.round(m.km)};
}
export function nextPhases(start) {
  const names=['New Moon','First quarter','Full Moon','Last quarter'];
  const result=[];
  const diff=t=>mod(moon(t).lon-sun(t).lon);
  let startAngle=diff(start),remaining=90-mod(startAngle,90);
  let index=Math.floor(startAngle/90)+1;
  let previous=start;
  for(let day=1;day<=34 && result.length<4;day++) {
    const t=start+day*DAY,theta=diff(t);
    remaining-=mod(theta-startAngle);
    if (remaining<=0) {
      let a=previous,b=t;
      for(let i=0;i<22;i++) {
        const mid=(a+b)/2;
        if(wrap(diff(mid)-90*index)<0) a=mid; else b=mid;
      }
      result.push({phase:names[index%4],utc:iso((a+b)/2)});
      remaining+=90;index++;
    }
    startAngle=theta;previous=t;
  }
  demand(result.length===4,'EPHEMERIS','Could not find the next four lunar phases.');
  return result;
}

function orbit(elements,t) {
  const [base,rate]=elements;
  const [a,e,i,l,w,node]=base.map((x,k)=>x+t*rate[k]);
  const M=wrap(l-w)*D;
  let E=M;
  for(let k=0;k<10;k++) {
    const dx=(E-e*Math.sin(E)-M)/(1-e*Math.cos(E));
    E-=dx;
    if(Math.abs(dx)<1e-13) break;
  }
  const x=a*(Math.cos(E)-e),y=a*Math.sqrt(1-e*e)*Math.sin(E),arg=w-node;
  const u=x*cos(arg)-y*sin(arg),v=x*sin(arg)+y*cos(arg);
  return [u*cos(node)-v*cos(i)*sin(node),u*sin(node)+v*cos(i)*cos(node),v*sin(i)];
}
function planet(ms,name,orbits) {
  const t=century(ms),earth=orbit(orbits['EM Bary'],t);
  let body=add(orbit(orbits[name],t),scale(earth,-1));
  const adjusted=t-length3(body)*.0057755183/36525;
  body=add(orbit(orbits[name],adjusted),scale(earth,-1));
  const [x,y,z]=body,eps=obliquity(0);
  const eq=equator([x,y*cos(eps)-z*sin(eps),y*sin(eps)+z*cos(eps)]);
  return {...precess(eq.ra,eq.dec,t),km:length3(body)*AU};
}

export function horizontal(ms,p,equ) {
  const lst=mod(sidereal(ms)+p.lon);
  const h=wrap(lst-equ.ra);
  // Subtract the ellipsoidal observer vector before rotation. Lunar parallax matters.
  const u=atan(.99664719*sin(p.lat),cos(p.lat));
  const q=equ.km?6378.137/equ.km:0;
  const x=cos(equ.dec)*cos(h)-q*cos(u),y=-cos(equ.dec)*sin(h),z=sin(equ.dec)-q*.99664719*sin(u);
  const n=z*cos(p.lat)-x*sin(p.lat),up=x*cos(p.lat)+z*sin(p.lat);
  const az=Math.hypot(n,y)<1e-12 || Math.abs(p.lat)===90?null:mod(atan(y,n));
  const alt=atan(up,Math.hypot(n,y));
  return {alt,az,ra:mod(lst+atan(y,x)),dec:atan(z,Math.hypot(x,y))};
}
export function separation(a,b) {
  return angleRad(vector({lat:a.dec,lon:a.ra}),vector({lat:b.dec,lon:b.ra}))/D;
}
export function formatPosition(ms,p,body) {
  const eq=body.equ(ms),at=horizontal(ms,p,eq);
  return {target:body.name,kind:body.kind,utc:iso(ms),local:local(ms,p.zone),altitudeDeg:round(at.alt,4),
    azimuthDeg:at.az===null?null:mod(round(at.az,4)),direction:compass(at.az),aboveGeometricHorizon:at.alt>=0,
    rightAscensionDeg:round(at.ra,5),declinationDeg:round(at.dec,5),distanceKm:eq.km?Math.round(eq.km):null};
}
export function makeSky({stars,orbits}) {
  const items=[{name:'Sun',kind:'sun',equ:sun},{name:'Moon',kind:'moon',equ:moon},
    ...planets.map(name=>({name,kind:'planet',equ:ms=>planet(ms,name,orbits)}))];
  const index=new Map(items.map(i=>[fold(i.name),i]));
  for(const [ascii,name,constellation,ra,dec,mag,band,designation] of stars) {
    const star={name,ascii,kind:'star',constellation,ra,dec,mag,band,designation,
      equ:ms=>precess(ra,dec,century(ms))};
    items.push(star);
    for (const label of [name,ascii]) index.set(fold(label),star);
  }
  function target(name) {
    const v=index.get(fold(name));
    demand(v,'TARGET','Use Sun, Moon, a planet other than Earth, or an exact star name from field.star_search.');
    return v;
  }
  function search({query='',constellation='',limit=10,maxMagnitude=20}) {
    const key=fold(query),con=fold(constellation);
    const found=items.filter(s=>s.kind==='star' && (!con || fold(s.constellation)===con) &&
      (s.mag===null?maxMagnitude===20:s.mag<=maxMagnitude) &&
      (!key || [s.ascii,s.name,s.designation].some(v=>fold(v).includes(key))));
    found.sort((a,b)=>Number(fold(b.ascii)===key)-Number(fold(a.ascii)===key) || (a.mag??99)-(b.mag??99));
    return {matches:found.length,stars:found.slice(0,limit).map(s=>({name:s.name,ascii:s.ascii,constellation:s.constellation,
      raJ2000Deg:s.ra,decJ2000Deg:s.dec,magnitude:s.mag,band:s.band,designation:s.designation}))};
  }
  function above(ms,p,{minAltitude=0,maxMagnitude=3.5}={}) {
    const visible=[];
    for(const b of items) {
      if (b.kind==='star' && (b.mag===null || b.mag>maxMagnitude)) continue;
      const coord=horizontal(ms,p,b.equ(ms));
      if(coord.alt<minAltitude) continue;
      visible.push({name:b.name,kind:b.kind,altitudeDeg:round(coord.alt,4),azimuthDeg:coord.az===null?null:round(coord.az,4),
        ...(b.kind==='star'?{magnitude:b.mag,band:b.band,constellation:b.constellation}:{})});
    }
    visible.sort((a,b)=>b.altitudeDeg-a.altitudeDeg);
    return visible;
  }
  return {items,target,search,above};
}
