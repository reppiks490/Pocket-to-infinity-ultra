import {esc,round,demand} from '../lib/core.mjs';

export const $=id=>document.getElementById(id);
const paths={
  earth:'M21.5 12a9.5 9.5 0 1 1-19 0a9.5 9.5 0 1 1 19 0M2.5 12h19M12 2.5c5.1 4 5.1 15 0 19-5.1-4-5.1-15 0-19z',
  star:'M10 3c.8 6 2 7.2 8 8-6 .9-7.2 2.1-8 8-.8-5.9-2-7.1-8-8 6-.8 7.2-2 8-8ZM19 2v5M16.5 4.5h5M19 16v5m-2.5-2.5h5',
  route:'M4 8a2.5 2.5 0 1 0 0-5 2.5 2.5 0 1 0 0 5M20 21a2.5 2.5 0 1 0 0-5 2.5 2.5 0 1 0 0 5M6.5 5.5h10a3.25 3.25 0 0 1 0 6.5h-9a3.25 3.25 0 0 0 0 6.5h10',
  grid:'M4 3h5v6H3V4q0-1 1-1Zm11 0h5q1 0 1 1v5h-6ZM3 15h6v6H4q-1 0-1-1Zm12 0h6v5q0 1-1 1h-5Z',
  search:'M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0ZM16 16l5 5',
  download:'M12 3v12m-5-5 5 5 5-5M4 15v4q0 2 2 2h12q2 0 2-2v-4',
  clock:'M21.5 12a9.5 9.5 0 1 1-19 0 9.5 9.5 0 1 1 19 0ZM12 6v6l4 2',
  close:'m5 5 14 14M5 19 19 5',
  plus:'M12 4v16M4 12h16',
  back:'M21 12H3l7-7m-7 7 7 7',
  arrow:'M3 12h18l-7-7m7 7-7 7',
  run:'m7 4 13 8-13 8Z',
  expand:'M3 9V4q0-1 1-1h5m6 0h5q1 0 1 1v5m0 6v5q0 1-1 1h-5m-6 0H4q-1 0-1-1v-5',
  locate:'M20 12a8 8 0 1 1-16 0 8 8 0 1 1 16 0ZM12 1v5m0 12v5M1 12h5m12 0h5M14 12a2 2 0 1 1-4 0 2 2 0 1 1 4 0Z',
  info:'M21.5 12a9.5 9.5 0 1 1-19 0 9.5 9.5 0 1 1 19 0ZM12 11v5M12 7.3v.3',
  up:'m6 11 6-6 6 6M12 5v15',
  rise:'M2 18h20M7 18a5 5 0 0 1 10 0M4 14l-2-1m18 1 2-1M12 10V2m-3 3 3-3 3 3M5 22h14M5 10l-1-1m15 1 1-1',
  set:'M2 18h20M7 18a5 5 0 0 1 10 0M4 14l-2-1m18 1 2-1M12 2v8m-3-3 3 3 3-3M5 22h14M5 10l-1-1m15 1 1-1',
  sun:'M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0ZM12 1v3m0 16v3M1 12h3m16 0h3M4 4l2 2m12 12 2 2M4 20l2-2M18 6l2-2',
  moon:'M21 15A9.5 9.5 0 0 1 9 3a9.5 9.5 0 1 0 12 12Z',
  guide:'M5 3h10l4 4v14H5ZM14 3v5h5M8 12h8m-8 4h6',
  map:'M3 5l6-2 6 3 6-2v15l-6 2-6-3-6 2ZM9 3v15m6-12v15',
  check:'M4 12l5 5L20 6',
  calendar:'M4 5h16v16H4ZM4 10h16M8 3v4m8-4v4M8 14h1m5 0h1m-7 3h1',
  compass:'M21.5 12a9.5 9.5 0 1 1-19 0 9.5 9.5 0 1 1 19 0ZM8 16l2-6 6-2-2 6Z'
};

export function icon(key) {
  return '<i class="icon" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="'+paths[key]+'"/></svg></i>';
}
export function initIcons() {
  document.querySelectorAll('[data-icon]').forEach(el=>{
    el.innerHTML=icon(el.dataset.icon).replace(/^<i[^>]*>|<\/i>$/g,'');
    el.setAttribute('aria-hidden','true');
  });
  document.querySelectorAll('[data-close]').forEach(el=>el.onclick=()=>el.closest('dialog').close());
}
export const duration=mins=>{
  const m=Math.round(mins);
  return m>=60?Math.floor(m/60)+'h'+(m%60?' '+m%60+'m':''):m+'m';
};
export const when=v=>!v?'—':v.slice(11,16);
export const km=value=>value.toLocaleString('en-US',{maximumFractionDigits:1})+' km';
export const bearing=v=>v===null?'—':Math.round(v)%360+'°';
export const neat=id=>id.replace(/^field\./,'').replace(/_/g,' ').replace(/^./,a=>a.toUpperCase())
  .replace(/\b(Utm|utm)\b/g,'UTM').replace(/Geojson|geojson/g,'GeoJSON');
export const region=p=>[p.region && p.region!==p.name?p.region:null,p.countryName].filter(Boolean).join(', ');
export function entry(title,description,attrs,right=icon('arrow')) {
  return '<button type="button" class="entry" '+attrs+'><span class="words"><b>'+esc(title)+'</b><small>'+esc(description)+'</small></span>'+right+'</button>';
}
export function metric(symbol,title,subtitle,value,detail='') {
  return '<div class="row"><span class="symbol">'+symbol+'</span><span class="words"><b>'+esc(title)+'</b><small>'+esc(subtitle)+'</small></span>'+
    '<strong>'+esc(value)+(detail?'<small>'+esc(detail)+'</small>':'')+'</strong></div>';
}
export const degree=(lat,lon)=>Math.abs(lat).toFixed(2)+'° '+(lat<0?'S':'N')+'  '+Math.abs(lon).toFixed(2)+'° '+(lon<0?'W':'E');
export const windowText=w=>w?when(w.start.local)+' – '+when(w.end.local)+(w.start.local.slice(0,10)!==w.end.local.slice(0,10)?' +1':''):'—';
export function message(id,text) {
  $(id).textContent=text||'';$(id).hidden=!text;
}
let noticeTimer;
export function notify(text) {
  clearTimeout(noticeTimer);message('notice',text);
  noticeTimer=setTimeout(()=>message('notice',''),4400);
}
export function download(file) {
  const raw=new Blob([file.content],{type:file.mediaType+(typeof file.content==='string'?';charset=utf-8':'')});
  const a=document.createElement('a'),url=URL.createObjectURL(raw);
  a.href=url;a.download=file.filename;a.rel='noopener';
  document.body.appendChild(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),60000);
}
export function renderError(error,node) {
  const root=$(node);root.hidden=false;
  root.textContent=error.message||'Check your inputs and try again.';
  root.scrollIntoView({block:'nearest'});
}
export function showDialog(id) {
  const d=$(id);
  if(!d.open) d.showModal();
  d.querySelector('.dialog-body').scrollTop=0;
}
