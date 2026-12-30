/* Solar geometry. Sun angle and position are estimates, never a weather forecast. */
import {D,DAY,HOUR,MIN,demand,iso,round,wrap,mod,clamp} from './core.mjs';
import {dayRange,shiftDay,local,offsetAt,atTime} from './time.mjs';
import {sun,horizontal,sidereal} from './sky.mjs';
import {profile} from './events.mjs';
import {inverse} from './geometry.mjs';

const cos=d=>Math.cos(D*d),sin=d=>Math.sin(D*d);
function root(fn,a,b) {
  demand(fn(a)<=0 && fn(b)>=0,'SOLVER','The event is outside this search interval.');
  for(let i=0;i<40 && b-a>.01;i++) {
    const mid=(a+b)/2;
    if(fn(mid)>0) b=mid; else a=mid;
  }
  return Math.round((a+b)/2000)*1000;
}

// Meeus, Astronomical Algorithms, ch. 27. These polynomial and periodic
// coefficients approximate times of events in dynamical time for modern years.
const epochTerms=[
  [2451623.80984,365242.37404,.05169,-.00411,-.00057],
  [2451716.56767,365241.62603,.00325,.00888,-.00030],
  [2451810.21715,365242.01767,-.11575,.00337,.00078],
  [2451900.05952,365242.74049,-.06223,-.00823,.00032]
];
const perturbations=[
  [485,324.96,1934.136],[203,337.23,32964.467],[199,342.08,20.186],
  [182,27.85,445267.112],[156,73.14,45036.886],[136,171.52,22518.443],
  [77,222.54,65928.934],[74,296.72,3034.906],[70,243.58,9037.513],
  [58,119.81,33718.147],[52,297.17,150.678],[50,21.02,2281.226],
  [45,247.54,29929.562],[44,325.15,31555.956],[29,60.93,4443.417],
  [18,155.12,67555.328],[17,288.79,4562.452],[16,198.04,62894.029],
  [14,199.76,31436.921],[12,95.39,14577.848],[12,287.11,31931.756],
  [12,320.81,34777.259],[9,227.73,1222.114],[8,15.45,16859.074]
];
export function seasons(p,year) {
  const names=['March equinox','June solstice','September equinox','December solstice'];
  const events=names.map((event,i)=>{
    const lon=90*i,y=(year-2000)/1000;
    const jde=epochTerms[i].reduceRight((sum,x)=>sum*y+x,0);
    const T=(jde-2451545)/36525,w=35999.373*T-2.47;
    const correction=perturbations.reduce((s,[a,b,c])=>s+a*cos(b+c*T),0);
    const t=(jde+.00001*correction/(1+.0334*cos(w)+.0007*cos(2*w))-2440587.5)*DAY-69184;
    return {event,...atTime(t,p.zone),eclipticLongitudeDeg:lon,declinationDeg:round(sun(t).dec,5)};
  });
  return {year,zone:p.zone,events,assumedTTMinusUTCSeconds:69.184};
}

function solarClock(ms,p) {
  const s=sun(ms),ha=wrap(sidereal(ms)+p.lon-s.ra);
  const apparent=mod(720+4*ha,1440);
  const mean=mod(ms/MIN+4*p.lon,1440);
  const equation=mod(apparent-mean+720,1440)-720;
  const zone=offsetAt(ms,p.zone);
  const text=new Date(Math.round(apparent*60)*1000).toISOString().slice(11,19);
  return {solarTime:text,hourAngleDeg:round(ha,5),equationMinutes:round(equation,3),
    longitudeMinutes:round(4*p.lon-zone,3),clockCorrectionMinutes:round(mod(4*p.lon-zone+equation+720,1440)-720,3)};
}
export function solarTime(p,ms) {
  const base=local(ms,p.zone).slice(0,10);
  const day=dayRange(base,p.zone,true);
  const meridian=[];
  const angle=t=>wrap(sidereal(t)+p.lon-sun(t).ra);
  for(let a=day.start;a<day.end;a+=3*HOUR) {
    const b=Math.min(a+3*HOUR,day.end);
    if(angle(a)<=0 && angle(b)>0) {
      const t=root(angle,a,b);
      meridian.push({...atTime(t,p.zone),altitudeDeg:round(horizontal(t,p,sun(t)).alt,4)});
    }
  }
  return {place:p,...atTime(ms,p.zone),...solarClock(ms,p),meridian};
}

export function dialReading(p,date,reading) {
  demand(/^(?:[01]\d|2[0-3]):[0-5]\d$/.test(reading),'TIME','Enter the solar dial reading as HH:MM.');
  const hours=Number(reading.slice(0,2))+Number(reading.slice(3))/60;
  const day=dayRange(date,p.zone);
  const delta=ms=>wrap(sidereal(ms)+p.lon-sun(ms).ra-(hours-12)*15);
  const matches=[];
  for(let a=day.start;a<day.end;a+=3*HOUR) {
    const b=Math.min(a+3*HOUR,day.end);
    if(delta(a)>0 || delta(b)<=0) continue;
    const t=root(delta,a,b);
    const altitude=horizontal(t,p,sun(t)).alt;
    matches.push({...atTime(t,p.zone),altitudeDeg:round(altitude,3),sunAboveHorizon:altitude>0,
      correctionMinutes:solarClock(t,p).clockCorrectionMinutes});
  }
  return {place:p,date,reading,matches};
}
export function alignSun(p,toward,{bearing,date,days=90,altitude=-.833,event='both',tolerance=1,limit=10}) {
  demand(Number(bearing!==undefined)+Number(!!toward)===1,'DIRECTION','Supply one true bearing or a second location.');
  demand(Math.abs(p.lat)<90,'POLE','True north is undefined at a geographic pole.');
  const aim=toward?inverse(p,toward).initialDeg:mod(bearing);
  demand(aim!==null,'DIRECTION','Choose another location with a unique initial bearing.');
  const matches=[];
  let closest=null,sampled=0;
  for(let i=0;i<days;i++) {
    const day=dayRange(shiftDay(date,i),p.zone);
    const grid=profile(t=>horizontal(t,p,sun(t)).alt,day.start,day.end,30*MIN);
    for(const {t,rising} of grid.above(altitude).events) {
      const direction=rising?'rising':'setting';
      if(event!=='both' && direction!==event) continue;
      const az=horizontal(t,p,sun(t)).az;
      if(az===null) continue;
      const delta=wrap(az-aim),err=Math.abs(delta);
      const row={...atTime(t,p.zone),direction,azimuthDeg:round(az,4),
        signedDifferenceDeg:round(delta,4),errorDeg:round(err,4)};
      sampled++;
      if(!closest || row.errorDeg<closest.errorDeg) closest=row;
      if(err<=tolerance) matches.push(row);
    }
  }
  matches.sort((a,b)=>a.errorDeg-b.errorDeg || a.utc.localeCompare(b.utc));
  return {place:p,toward:toward??null,bearingDeg:aim,date,days,event,altitudeDeg:altitude,toleranceDeg:tolerance,
    evaluatedCrossings:sampled,matched:matches.length,closest,events:matches.slice(0,limit),
    caution:'Geometric alignment only. Local relief, elevation and refraction change the view. Never look directly at the Sun.'};
}

// Integrate top-of-atmosphere beam irradiance on a tilted plane. A two-minute
// maximum step with midpoint quadrature, split at real elapsed-hour boundaries.
export function solarPlane(p,date,{tilt,azimuth,areaM2=1}) {
  const day=dayRange(date,p.zone);
  demand(Math.abs(p.lat)!==90 || tilt===0,'POLE','Use a horizontal surface at a pole.');
  const periods=[];
  let sum=0,flat=0,lit=0,peak=0;
  for(let h=day.start;h<day.end;h+=HOUR) {
    const end=Math.min(day.end,h+HOUR),n=Math.ceil((end-h)/(2*MIN)),dt=(end-h)/n;
    let horizontalEnergy=0,plane=0,litMinutes=0;
    for(let i=0;i<n;i++) {
      const t=h+dt*(i+.5),s=sun(t),a=horizontal(t,p,s);
      if(a.alt<=0) continue;
      const direct=1361*(149597870.7/s.km)**2;
      const incidence=clamp(sin(a.alt)*cos(tilt)+cos(a.alt)*sin(tilt)*cos((a.az??0)-azimuth),0,1);
      const w=direct*incidence;
      horizontalEnergy+=direct*sin(a.alt)*dt/HOUR;
      plane+=w*dt/HOUR;
      if(w>0) litMinutes+=dt/MIN;
      peak=Math.max(peak,w);
    }
    sum+=plane;flat+=horizontalEnergy;lit+=litMinutes;
    periods.push({start:local(h,p.zone),end:local(end,p.zone),planeWhM2:round(plane,2),
      horizontalWhM2:round(horizontalEnergy,2),litMinutes:round(litMinutes,2)});
  }
  return {place:p,date,tiltDeg:tilt,azimuthDeg:mod(azimuth),areaM2,dayHours:day.hours,
    planeKWhM2:round(sum/1000,5),horizontalKWhM2:round(flat/1000,5),incidentKWh:round(sum*areaM2/1000,4),
    peakWattM2:round(peak,3),litMinutes:round(lit,2),periods,
    model:'Extraterrestrial direct beam above a flat geometric horizon, 1361 W/m² at 1 au. No air, clouds, diffuse light, shading or electrical conversion.'};
}
