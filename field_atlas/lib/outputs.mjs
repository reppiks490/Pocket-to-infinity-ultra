import {demand,esc,round,iso} from './core.mjs';
import {local} from './time.mjs';
import {skySvg} from './visual.mjs';
import {phase,formatPosition} from './sky.mjs';
import {solarDay,night,observing,lightWindows,lunarDay} from './events.mjs';

const utf8=new TextEncoder();
export function canonical(v) {
  if (Array.isArray(v)) return '['+v.map(canonical).join(',')+']';
  if (typeof v==='object' && v!==null) return '{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}';
  return JSON.stringify(v);
}
export async function sha(data) {
  demand(globalThis.crypto?.subtle,'HASH_UNAVAILABLE','Open with a current browser or Node 22+ to verify SHA-256.');
  const bytes=typeof data==='string'?utf8.encode(data):data;
  const output=await globalThis.crypto.subtle.digest('SHA-256',bytes);
  return Array.from(new Uint8Array(output),x=>x.toString(16).padStart(2,'0')).join('');
}
export async function artifact(filename,mediaType,content) {
  const bytes=utf8.encode(content);
  demand(bytes.length>0 && bytes.length<=1800000,'OUTPUT_BOUNDS','Choose fewer stops or a shorter period.');
  return {filename,mediaType,bytes:bytes.length,sha256:await sha(bytes),content};
}

const icsEscape=s=>s.replace(/\\/g,'\\\\').replace(/\r\n|\r|\n/g,'\\n').replace(/[,;]/g,c=>'\\'+c);
function foldLine(s) {
  const lines=[];
  let size=0,chunk='';
  for(const ch of s) {
    const n=utf8.encode(ch).length;
    if(size+n>75) { lines.push(chunk);chunk=' ';size=1; }
    chunk+=ch;size+=n;
  }
  lines.push(chunk);
  return lines.join('\r\n');
}
const utcStamp=s=>s.replace(/[-:]/g,'');
export async function calendar(events,created) {
  demand(events.length && events.length<=128,'NO_WINDOWS','No qualifying windows. Change date, target or altitude.');
  const rows=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Pocket to Infinity//Field Atlas 1.0//EN','CALSCALE:GREGORIAN'];
  for(const [title,from,until,location] of events) {
    demand(Date.parse(until)>Date.parse(from),'INTERVAL','Calendar events must have positive duration.');
    const digest=await sha(canonical([title,from,until,location]));
    rows.push('BEGIN:VEVENT','UID:'+digest.slice(0,32)+'@field.pocket.invalid','DTSTAMP:'+utcStamp(created),
      'DTSTART:'+utcStamp(from),'DTEND:'+utcStamp(until),'SUMMARY:'+icsEscape(title),'LOCATION:'+icsEscape(location),
      'DESCRIPTION:Estimated geometry only. Check local conditions.','TRANSP:TRANSPARENT','END:VEVENT');
  }
  rows.push('END:VCALENDAR');
  return rows.map(foldLine).join('\r\n')+'\r\n';
}

export function planWindows(sky,p,date,mode,target,options={}) {
  let windows,title;
  if (mode==='target') {
    demand(target,'MISSING_TARGET','Name a star, Moon or planet for a target schedule.');
    const body=sky.target(target);
    windows=observing(p,date,body,options).windows;
    title=body.name+' observing window';
  } else {
    demand(!target,'UNUSED_TARGET','Use target mode for a named target.');
    if(mode==='dark') {
      windows=night(p,date,options).windows;
      title='Dark sky with Moon below limit';
    } else {
      const light=lightWindows(p,date);
      windows=mode==='golden'?light.golden:light.blue;
      title=mode==='golden'?'Golden light':'Blue light';
    }
  }
  return {title,windows,events:windows.filter(w=>w.start.utc<w.end.utc).map(w=>[title,w.start.utc,w.end.utc,p.name])};
}
export async function calendarPlan(sky,p,spec) {
  const {mode,date,target}=spec;
  const options={...(spec.minAltitude===undefined?{}:{minAltitude:spec.minAltitude}),...(spec.sunBelow===undefined?{}:{sunBelow:spec.sunBelow})};
  demand(mode==='target' || spec.minAltitude===undefined,'UNUSED_OPTION','Minimum altitude only applies to target events.');
  demand(mode==='target' || mode==='dark' || spec.sunBelow===undefined,'UNUSED_OPTION','A Sun limit applies only to dark or target events.');
  const {events}=planWindows(sky,p,date,mode,target,options);
  // Deterministic build stamp, no alarms and no attendee invitations.
  const content=await calendar(events,date+'T00:00:00Z');
  return {events,file:await artifact('field-'+mode+'-'+date+'.ics','text/calendar',content)};
}
const when=stamp=>stamp.slice(11,16);
function table(head,rows) {
  return '<table><thead><tr>'+head.map(c=>'<th scope="col">'+esc(c)+'</th>').join('')+'</tr></thead><tbody>'+
    rows.map(r=>'<tr>'+r.map(c=>'<td>'+esc(c)+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
}
export function reportHtml(sky,p,date,ms,focus) {
  const light=solarDay(p,date),dark=night(p,date),lunar=lunarDay(p,date);
  const selected=focus?sky.target(focus):null;
  const obs=selected && selected.kind!=='sun'?observing(p,date,selected):null;
  const daylight=[['Daylight',light.standard],['Civil twilight limit',light.civil],['Nautical limit',light.nautical],
    ['Astronomical limit',light.astronomical],['Moon',lunar.standard]].map(([key,val])=>[
      key,val.events.find(v=>v.type==='rise')?.local.slice(11,16)??'—',
      val.events.find(v=>v.type==='set')?.local.slice(11,16)??'—',round(val.aboveMinutes/60,2)+' h']);
  const list=spans=>spans.length?table(['Local start','Local end','Minutes'],spans.map(w=>[
    w.start.local.slice(5,16).replace('T',' '),w.end.local.slice(5,16).replace('T',' '),Math.round(w.minutes)])):
    '<p>No matching interval in this local night.</p>';
  const m=phase(ms);
  const label=esc(p.name)+' · '+esc(date);
  const pos=selected?formatPosition(ms,p,selected):null;
  const skyTitle=pos?esc(pos.target)+' at '+when(pos.local)+' · '+round(pos.altitudeDeg,1)+'° altitude':'Sky overhead';
  const css='*{box-sizing:border-box}html{background:#0a1227;color:#e6edf7;font:16px/1.6 system-ui,sans-serif}'+
    'main{max-width:860px;margin:2rem auto;padding:0 4vw}h1,h2,p,td{overflow-wrap:anywhere}h1{font-size:2rem;line-height:1.2}'+
    'h2{color:#7ee9da;font-size:1.16rem;margin-top:2rem}p{color:#bfcee4}strong,header{color:#ffda99}'+
    'header{letter-spacing:2px;font-size:.75rem}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}'+
    'td,th{text-align:left;padding:.55rem .25rem;border-bottom:1px solid #51627d}th{font-size:.82rem}svg{width:100%;height:auto;display:block;max-width:640px;margin:auto}'+
    'footer{margin-top:2rem;font-size:.85rem;color:#a6b6cd}section,table,svg{break-inside:avoid}'+
    '@media print{html,body{color:#162040;background:white;font-size:11pt}header,strong,h2,p,footer{color:#192c41}svg{max-width:5.7in}}';
  return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'+
    '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">'+
    '<title>'+label+' · Pocket Field Atlas</title><style>'+css+'</style></head><body><main>'+
    '<header>POCKET TO INFINITY / FIELD ATLAS</header><h1>'+label+'</h1>'+
    '<p>'+round(p.lat,5)+'°, '+round(p.lon,5)+'° · '+esc(p.zone)+' · '+light.dayHours+' h calendar day</p>'+
    '<strong>'+round(light.standardDaylightMinutes/60,2)+' h daylight · '+esc(m.name)+' · '+round(m.litPercent,1)+'% illuminated</strong>'+
    '<section><h2>Local light and lunar crossings</h2>'+table(['Threshold','Rise','Set','Above'],daylight)+
    '<p>Highest Sun at '+when(light.peak.local)+' local, '+round(light.peak.altitudeDeg,1)+'° high. A dash means no crossing during this civil day.</p></section>'+
    '<section><h2>Dark sky with Moon below horizon</h2>'+list(dark.windows)+
    '<p>From local noon until the following noon, Sun below −18° and Moon below 0°.</p></section>'+
    (obs?'<section><h2>'+esc(obs.target)+' · observing windows</h2>'+list(obs.windows)+'<p>Target at least 20° high and Sun below −12°.</p></section>':'')+
    '<section><h2>'+skyTitle+'</h2><p>'+esc(local(ms,p.zone))+' · '+esc(iso(ms))+'</p>'+
    skySvg(sky,p,ms,{focus:focus||''})+'</section>'+
    '<footer>Estimates for education. No weather, terrain or light pollution correction. Never look directly at the Sun. '+
    'Locations © GeoNames contributors, geonames.org (CC BY 4.0, creativecommons.org/licenses/by/4.0/). '+
    'IAU WGSN Catalog of Star Names, 2022-04-04. Planetary elements from NASA/JPL SSD.</footer></main></body></html>';
}

export function dailyCSV(series) {
  const fields=['date','daylightMinutes','rise','set','maxElevationDeg','middayMoonLitPercent'];
  // Only generated ISO stamps and numeric values, never a user-provided cell.
  return fields.join(',')+'\r\n'+series.rows.map(row=>fields.map(k=>row[k]??'').join(',')).join('\r\n')+'\r\n';
}
