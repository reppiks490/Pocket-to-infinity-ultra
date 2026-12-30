import {DAY,HOUR,MIN,pad,iso,round,demand} from './core.mjs';

const cache=new Map();
function formatter(zone) {
  if (cache.has(zone)) return cache.get(zone);
  demand(typeof zone==='string' && zone.length<=80 && /^(?:UTC|GMT|[A-Za-z][\w+-]*(?:\/[\w+-]+)+)$/.test(zone),
    'TIME_ZONE','Use an IANA zone such as Europe/Paris or UTC.');
  let fmt;
  try {
    fmt=new Intl.DateTimeFormat('en-GB-u-ca-iso8601-nu-latn',{timeZone:zone,year:'numeric',
      month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'});
  } catch {
    demand(false,'TIME_ZONE','This host lacks the requested time zone. Use an updated time-zone database or supply UTC.');
  }
  if (cache.size>=96) cache.delete(cache.keys().next().value);
  cache.set(zone,fmt);
  return fmt;
}
export function checkZone(zone) { formatter(zone); return zone; }

function fields(ms,zone) {
  const v={};
  for (const item of formatter(zone).formatToParts(ms)) if (item.type!=='literal') v[item.type]=Number(item.value);
  return v;
}
function asWall(v) {
  return Date.UTC(v.year,v.month-1,v.day,v.hour%24,v.minute,v.second);
}
export function offsetAt(ms,zone) {
  return (asWall(fields(ms,zone))-Math.floor(ms/1000)*1000)/MIN;
}
export function signedOffset(mins) {
  const n=Math.abs(mins);
  return (mins<0?'-':'+')+pad(Math.floor(n/60))+':'+pad(n%60);
}
export function local(ms,zone) {
  const t=Math.round(ms/1000)*1000;
  const wall=asWall(fields(t,zone));
  return iso(wall).slice(0,-1)+signedOffset((wall-t)/MIN);
}
export function atTime(ms,zone) { return {utc:iso(ms),local:local(ms,zone)}; }

export function dayNumber(day,internal=false) {
  demand(typeof day==='string' && /^\d{4}-\d{2}-\d{2}$/.test(day),'DATE','Use YYYY-MM-DD.');
  const [y,m,d]=day.split('-').map(Number),n=Date.UTC(y,m-1,d);
  demand(y>=(internal?1999:2000) && y<=(internal?2050:2049) && iso(n).slice(0,10)===day,
    'DATE','Use a real calendar date from 2000 through 2049.');
  return n;
}
export function shiftDay(day,count) { return iso(dayNumber(day,true)+count*DAY).slice(0,10); }

function clockValue(t) {
  const m=/^(\d\d):(\d\d)(?::(\d\d)(?:\.(\d{1,3}))?)?$/.exec(t);
  demand(m && +m[1]<24 && +m[2]<60 && +(m[3]||0)<60,'TIME','Use a local 24-hour clock time HH:MM or HH:MM:SS.');
  return m[1]*HOUR + m[2]*MIN + (+m[3]||0)*1000 + Number((m[4] || '').padEnd(3,'0'));
}
export function parseInstant(value) {
  const m=typeof value==='string' && /^(\d{4}-\d\d-\d\d)T(.+?)(Z|[+-]\d\d:\d\d)$/.exec(value);
  demand(m,'INSTANT','Use an ISO date and time with Z or an explicit UTC offset.');
  const n=dayNumber(m[1])+clockValue(m[2]);
  if (m[3]==='Z') return n;
  const hh=+m[3].slice(1,3),mm=+m[3].slice(4);
  demand(mm<60 && hh*60+mm<=840 && m[3]!=='-00:00','INSTANT','The UTC offset is invalid or unknown.');
  return n-(m[3][0]==='+'?1:-1)*(hh*60+mm)*MIN;
}

// Find actual offset changes on the UTC axis. Modern IANA rules in the supported
// interval are minute-aligned, with consecutive transitions more than six hours apart.
function periods(start,end,zone) {
  const out=[];
  let from=start,offset=offsetAt(start,zone);
  for (let left=start;left<end;left+=6*HOUR) {
    const right=Math.min(end,left+6*HOUR);
    if (offsetAt(right,zone)===offset) continue;
    let a=left/MIN,b=right/MIN;
    while(b-a>1) {
      const mid=Math.floor((a+b)/2);
      if(offsetAt(mid*MIN,zone)===offset) a=mid; else b=mid;
    }
    const transition=b*MIN;
    out.push({from,to:transition,offset});
    offset=offsetAt(transition,zone);from=transition;
  }
  if(from<end) out.push({from,to:end,offset});
  return out;
}

export function localChoices(date,time,zone,internal=false) {
  const n=dayNumber(date,internal),target=n+clockValue(time),choices=[];
  for(const {from,to,offset} of periods(n-DAY,n+2*DAY,zone)) {
    const t=target-offset*MIN;
    if (t>=from && t<to) choices.push({...atTime(t,zone),offsetMinutes:offset});
  }
  return {zone,date,time,kind:choices.length===0?'gap':choices.length>1?'fold':'unique',choices};
}
export function pickLocal(date,time,zone,fold,internal=false) {
  const result=localChoices(date,time,zone,internal);
  demand(result.kind!=='gap','CLOCK_GAP','That local time does not exist. Choose a different time.');
  demand(result.kind!=='fold' || fold==='earlier' || fold==='later','CLOCK_FOLD',
    'The clock shows that time twice. Select earlier or later.',{choices:result.choices});
  return Date.parse((fold==='later'?result.choices.at(-1):result.choices[0]).utc);
}

export function dayRange(date,zone,internal=false) {
  const n=dayNumber(date,internal),valid=[];
  for(const {from,to,offset} of periods(n-DAY,n+2*DAY,zone)) {
    const lo=Math.max(from,n-offset*MIN),hi=Math.min(to,n+DAY-offset*MIN);
    if (lo<hi) valid.push({lo,hi});
  }
  demand(valid.length,'MISSING_DAY','This date was skipped by the local time-zone rules. Choose another day.');
  demand(valid.every((r,i)=>!i || valid[i-1].hi===r.lo),'SPLIT_DAY','This historical calendar day is discontinuous. Choose another day.');
  const start=valid[0].lo,end=valid.at(-1).hi;
  return {start,end,hours:(end-start)/HOUR,zone,date};
}
export function zoneChanges(date,zone,days) {
  const n=dayNumber(date),end=n+days*DAY;
  demand(end<=Date.UTC(2050,0,1),'DATE','Reduce the interval so it ends by 2050.');
  const ps=periods(n-DAY,end+DAY,zone),changes=[];
  for(let i=1;i<ps.length;i++) {
    const t=ps[i].from,oldOffset=ps[i-1].offset,newOffset=ps[i].offset;
    const before=t+oldOffset*MIN,after=t+newOffset*MIN;
    if (Math.min(before,after)>=end || Math.max(before,after)<=n) continue;
    changes.push({kind:newOffset>oldOffset?'gap':'fold',utc:iso(t),
      before:local(t-1000,zone),after:local(t,zone),changeMinutes:newOffset-oldOffset});
  }
  return {zone,from:date,days,changes};
}

export function segments(ranges) {
  const output=[];
  for(const [a,b] of ranges.filter(([a,b])=>b>a).sort((p,q)=>p[0]-q[0])) {
    const last=output.at(-1);
    if(last && a<=last[1]) last[1]=Math.max(last[1],b);
    else output.push([a,b]);
  }
  return output;
}
export function overlap(a,b) {
  let i=0,j=0;
  const out=[];
  while(i<a.length && j<b.length) {
    const lo=Math.max(a[i][0],b[j][0]),hi=Math.min(a[i][1],b[j][1]);
    if(hi>lo) out.push([lo,hi]);
    if(a[i][1]<b[j][1]) i++; else j++;
  }
  return out;
}
export const totalMinutes = ranges => ranges.reduce((s,[a,b])=>s+(b-a)/MIN,0);
export const windowInfo = ([a,b],zone) => ({start:atTime(a,zone),end:atTime(b,zone),minutes:round((b-a)/MIN,2)});

export function commonHours(sites,date,{days=1,startHour=9,endHour=17,minutes=30,weekdays=false}={}) {
  demand(startHour<endHour,'CLOCK','Start hour must be before end hour.');
  const first=dayRange(date,sites[0].zone);
  const lastDay=shiftDay(date,days-1);
  const last=dayRange(lastDay,sites[0].zone);
  const lo=first.start,hi=last.end;
  let shared=[[lo,hi]];
  for(const p of sites) {
    const available=[];
    for(const {from,to,offset} of periods(lo,hi,p.zone)) {
      const left=from+offset*MIN,right=to+offset*MIN;
      for(let d=Math.floor(left/DAY)*DAY;d<right;d+=DAY) {
        if (weekdays && [0,6].includes(new Date(d).getUTCDay())) continue;
        const a=Math.max(left,d+startHour*HOUR),b=Math.min(right,d+endHour*HOUR);
        if(b>a) available.push([a-offset*MIN,b-offset*MIN]);
      }
    }
    shared=overlap(shared,segments(available));
  }
  const windows=shared.filter(([a,b])=>b-a>=minutes*MIN).map(([a,b])=>({
    utcStart:iso(a),utcEnd:iso(b),minutes:(b-a)/MIN,
    local:sites.map(p=>({name:p.name,zone:p.zone,start:local(a,p.zone),end:local(b,p.zone)}))}));
  return {anchorZone:first.zone,from:date,through:lastDay,windows};
}
