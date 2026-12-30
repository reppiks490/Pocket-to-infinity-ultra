import {DAY,HOUR,MIN,D,clamp,round,mod,demand,iso} from './core.mjs';
import {dayRange,shiftDay,pickLocal,windowInfo,atTime,local,overlap,totalMinutes} from './time.mjs';
import {sun,moon,phase,compass,horizontal,separation,formatPosition} from './sky.mjs';

// Find local extrema as well as brackets. Near polar day the two crossings can
// be closer than one grid step, so insert the refined extremum into the grid.
function extreme(f,left,right,sign=1) {
  for(let i=0;i<30 && right-left>150;i++) {
    const a=left+(right-left)/3,b=right-(right-left)/3;
    if(sign*f(a)<sign*f(b)) left=a; else right=b;
  }
  const t=(left+right)/2;
  return [t,f(t)];
}
export function profile(f,start,end,step=12*MIN) {
  demand(Number.isFinite(start) && Number.isFinite(end) && end>start && end-start<=4*DAY &&
    Number.isFinite(step) && step>=MIN,'WINDOW','Use a positive interval no longer than four days.');
  const n=Math.ceil((end-start)/step);
  const knots=Array.from({length:n+1},(_,i)=>{
    const t=start+(end-start)*i/n;
    return [t,f(t)];
  });
  const points=[...knots];
  for(let i=0;i<=n;i++) {
    const prev=knots[i-1]||[start-step,f(start-step)],next=knots[i+1]||[end+step,f(end+step)];
    const y=knots[i][1];
    const dir=(y>=prev[1] && y>next[1])?1:(y<=prev[1] && y<next[1])?-1:0;
    if(dir) {
      const hit=extreme(f,prev[0],next[0],dir);
      if(hit[0]>start && hit[0]<end) points.push(hit);
    }
  }
  points.sort((a,b)=>a[0]-b[0]);
  const high=points.reduce((a,b)=>a[1]>b[1]?a:b),low=points.reduce((a,b)=>a[1]<b[1]?a:b);
  function above(level) {
    let prev=points[0],open=prev[1]>=level?start:null;
    const spans=[],events=[];
    for(let i=1;i<points.length;i++) {
      const item=points[i];
      if ((prev[1]>=level)!==(item[1]>=level)) {
        let a=prev[0],b=item[0];
        const rising=item[1]>=level;
        for(let k=0;k<30 && b-a>125;k++) {
          const mid=(a+b)/2;
          if((f(mid)>=level)===rising) b=mid; else a=mid;
        }
        const t=(a+b)/2;
        events.push({t,rising});
        if (rising) open=t;
        else {if(t>open) spans.push([open,t]);open=null;}
      }
      prev=item;
    }
    if(open!==null && open<end) spans.push([open,end]);
    return {events,spans};
  }
  function below(level) { return complement(above(level).spans,start,end); }
  function band(lo,hi) { return overlap(above(lo).spans,below(hi)); }
  return {start,end,high,low,above,below,band};
}

export function complement(spans,start,end) {
  const gaps=[];
  let from=start;
  for(const [a,b] of spans) {
    if(a>from) gaps.push([from,a]);
    from=b;
  }
  if(from<end) gaps.push([from,end]);
  return gaps;
}
const altitude=(p,fn)=>ms=>horizontal(ms,p,fn(ms)).alt;
const info=(spans,p)=>spans.map(x=>windowInfo(x,p.zone));

function eventList(result,p,fn) {
  return result.events.map(({t,rising})=>{
    const h=horizontal(t,p,fn(t));
    return {...atTime(t,p.zone),type:rising?'rise':'set',azimuthDeg:h.az===null?null:round(h.az,2)};
  });
}
function intervalState(r) {
  return r.events.length?'crosses':r.spans.length?'always_above':'always_below';
}
function crossings(grid,level,p,fn) {
  const result=grid.above(level);
  return {thresholdDeg:level,state:intervalState(result),events:eventList(result,p,fn),
    aboveMinutes:round(totalMinutes(result.spans),2)};
}
const peak=(grid,p)=>({...atTime(grid.high[0],p.zone),altitudeDeg:round(grid.high[1],3)});
export function solarDay(p,date) {
  const day=dayRange(date,p.zone);
  const grid=profile(altitude(p,sun),day.start,day.end);
  const standard=crossings(grid,-.833,p,sun);
  return {place:p,date,dayHours:day.hours,standard,peak:peak(grid,p),
    civil:crossings(grid,-6,p,sun),nautical:crossings(grid,-12,p,sun),astronomical:crossings(grid,-18,p,sun),
    standardDaylightMinutes:standard.aboveMinutes};
}
export function lightWindows(p,date,{low=-4,high=6}={}) {
  demand(low<high,'LIGHT_BAND','Low elevation must be below high elevation.');
  const day=dayRange(date,p.zone);
  const grid=profile(altitude(p,sun),day.start,day.end);
  return {place:p,date,customDegrees:[low,high],custom:info(grid.band(low,high),p),
    golden:info(grid.band(-4,6),p),blue:info(grid.band(-6,-4),p),
    astronomicalDark:info(grid.below(-18),p)};
}
export function lunarDay(p,date) {
  const day=dayRange(date,p.zone),mid=(day.start+day.end)/2;
  const grid=profile(altitude(p,moon),day.start,day.end);
  // Topocentric center threshold. Parallax is already applied by horizontal().
  return {place:p,date,dayHours:day.hours,standard:crossings(grid,-.83,p,moon),peak:peak(grid,p),
    phaseAtMidday:{...atTime(mid,p.zone),...phase(mid)}};
}
export function shadow(p,ms,heightM) {
  const at=horizontal(ms,p,sun(ms));
  const valid=at.alt>0 && at.az!==null;
  const len=valid?heightM/Math.tan(at.alt*D):null;
  return {place:p,...atTime(ms,p.zone),sunAltitudeDeg:round(at.alt,4),sunAzimuthDeg:at.az===null?null:round(at.az,4),
    heightM,lengthM:valid?round(len,4):null,bearingDeg:valid?round(mod(at.az+180),3):null,
    direction:valid?compass(at.az+180):null,reason:valid?'level ground, vertical object':
      (at.alt<=0?'Sun at or below the geometric horizon':'undefined azimuth')};
}
export function series(p,date,days) {
  const rows=[];
  for(let i=0;i<days;i++) {
    const on=shiftDay(date,i);
    const day=dayRange(on,p.zone);
    const grid=profile(altitude(p,sun),day.start,day.end);
    const std=crossings(grid,-.833,p,sun);
    rows.push({date:on,daylightMinutes:std.aboveMinutes,
      rise:std.events.find(e=>e.type==='rise')?.local??null,set:std.events.find(e=>e.type==='set')?.local??null,
      maxElevationDeg:round(grid.high[1],2),middayMoonLitPercent:phase((day.start+day.end)/2).litPercent});
  }
  return {place:p,rows};
}

export function nightRange(p,date) {
  const a=pickLocal(date,'12:00',p.zone);
  const next=shiftDay(date,1);
  const b=pickLocal(next,'12:00',p.zone);
  return [a,b];
}
export function night(p,date,{sunBelow=-18,moonBelow=0,minMinutes=0}={}) {
  const [a,b]=nightRange(p,date);
  const dark=profile(altitude(p,sun),a,b).below(sunBelow);
  const clear=profile(altitude(p,moon),a,b).below(moonBelow);
  const both=overlap(dark,clear).filter(([lo,hi])=>hi-lo>=minMinutes*MIN);
  return {place:p,date,sunBelow,moonBelow,start:atTime(a,p.zone),end:atTime(b,p.zone),
    darkMinutes:round(totalMinutes(dark),2),qualifiedMinutes:round(totalMinutes(both),2),
    dark:info(dark,p),windows:info(both,p),moonAtMidpoint:phase((a+b)/2)};
}
export function observing(p,date,body,{minAltitude=20,sunBelow=-12,moonBelow,minMoonAngle=0,minMinutes=0}={}) {
  demand(body.kind!=='sun','TARGET','Use field.light_windows for daylight. Avoid looking at the Sun.');
  demand(body.kind!=='moon' || (moonBelow===undefined && !minMoonAngle),'TARGET','Remove lunar constraints when observing the Moon.');
  const [a,b]=nightRange(p,date);
  const f=altitude(p,body.equ),grid=profile(f,a,b);
  const high=grid.above(minAltitude);
  const dark=profile(altitude(p,sun),a,b).below(sunBelow);
  let spans=overlap(high.spans,dark);
  let reason=!high.spans.length?'target_too_low':!dark.length?'no_darkness':!spans.length?'no_overlap':null;
  if(moonBelow!==undefined) spans=overlap(spans,profile(altitude(p,moon),a,b).below(moonBelow));
  if(minMoonAngle>0) {
    const gap=ms=>separation(horizontal(ms,p,moon(ms)),horizontal(ms,p,body.equ(ms)));
    spans=overlap(spans,profile(gap,a,b).above(minMoonAngle).spans);
  }
  if(!spans.length && !reason) reason='lunar_constraint';
  const qualified=spans.filter(([lo,hi])=>hi-lo>=minMinutes*MIN);
  if(!qualified.length && !reason) reason='too_short';
  const windows=qualified.map(([lo,hi])=>{
    const best=profile(f,lo,hi).high;
    const t=Math.max(lo,Math.min(best[0],hi-1000));
    const pos=horizontal(t,p,body.equ(t));
    return {...windowInfo([lo,hi],p.zone),best:{...atTime(t,p.zone),altitudeDeg:round(pos.alt,3),
      azimuthDeg:pos.az===null?null:round(pos.az,3),direction:compass(pos.az)}};
  });
  return {place:p,target:body.name,date,from:atTime(a,p.zone),until:atTime(b,p.zone),windows,
    qualifiedMinutes:round(totalMinutes(qualified),2),reason};
}
export function targetTrack(p,body,start,hours,minutes) {
  const n=Math.ceil(hours*60/minutes);
  demand(n<=576,'SAMPLE_LIMIT','Choose a coarser time step.');
  const samples=Array.from({length:n+1},(_,i)=>formatPosition(start+Math.min(i*minutes*MIN,hours*HOUR),p,body));
  return {place:p,target:body.name,samples};
}
export function compareNights(p,date,days,body,params) {
  const dates=[];
  for(let i=0;i<days;i++) {
    const on=shiftDay(date,i);
    const value=body?observing(p,on,body,params):night(p,on,params);
    const longest=[...value.windows].sort((a,b)=>b.minutes-a.minutes)[0] || null;
    dates.push({date:on,minutes:value.qualifiedMinutes,longest});
  }
  dates.sort((a,b)=>(b.longest?.minutes || 0)-(a.longest?.minutes || 0) || b.minutes-a.minutes || a.date.localeCompare(b.date));
  return {place:p,target:body?.name || 'Moon below horizon',bestDate:dates[0].longest?dates[0].date:null,dates};
}
