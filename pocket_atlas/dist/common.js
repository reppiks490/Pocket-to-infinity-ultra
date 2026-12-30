'use strict';
const $ = id => document.getElementById(id);
const text = (tag, content, cls) => {
  const el = document.createElement(tag);
  if (content != null) el.textContent = content;
  if (cls) el.className = cls;
  return el;
};
const int = n => n.toLocaleString('en-US');
const clamp = (n, lo, hi) => Math.min(hi, Math.max(lo,n));
const HUB = 'https://pocket-to-infinity.orange-cake-1541.chatgpt.site';
const ATLAS = 'https://pocket-to-infinity-atlas.icarus-5-dot-3598.chatgpt.site';
const paths = {
  mix:'M8 6h3a4 4 0 0 1 4 4v4a4 4 0 0 0 4 4h2M8 18h3a4 4 0 0 0 4-4v-4a4 4 0 0 1 4-4h2M3 3.5h5v5H3zM3 15.5h5v5H3zM18 3l3 3-3 3M18 15l3 3-3 3',
  blocks:'M3 3h7v7H3zM14 14h7v7h-7zM3 14h7v7H3zM14 6.5h7m-3.5-3.5v7',
  export:'M5 10v9a1.5 1.5 0 0 0 1.5 1.5h11A1.5 1.5 0 0 0 19 19v-9M12 15V3m-4 4 4-4 4 4',
  arrow:'M4 12h16m-6-6 6 6-6 6',out:'M6 18 18 6M7 6h11v11',
  edit:'M15 5l4 4m-15 7 12-12a2 2 0 0 1 3 0l1 1a2 2 0 0 1 0 3L8 20H4Z',
  trash:'M4 6h16M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7',
  undo:'M8 5 3 10l5 5M3 10h12a5 5 0 0 1 0 10h-4',redo:'M16 5l5 5-5 5m5-5H9a5 5 0 0 0 0 10h4',
  up:'m6 14 6-6 6 6',
  pin:'M5 3h14v18l-7-4-7 4z',
  boltRing:'M13 2 4 14h6l-1 8 11-13h-8Z',
  orbit:'M18.9 9.5A7.3 7.3 0 1 1 16 5.9 M17 5C20 4 21.7 4.3 22 5.1C23 7.8 17.7 12.9 12.1 16.3S1.8 20.8 1.7 18C1.6 16.8 2.6 15.2 4.8 13 M20.1 3.4A1.7 1.7 0 1 1 19.9 6.8A1.7 1.7 0 1 1 20.1 3.4Z',
  route:'M6 8a2.5 2.5 0 1 1 0-5 2.5 2.5 0 0 1 0 5ZM8.5 5.5H17a3.25 3.25 0 0 1 0 6.5H7a3.25 3.25 0 0 0 0 6.5h8.5M21 18.5a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0Z',
  bookmark:'M6.1 3.2h11.8c.9 0 1.6.7 1.6 1.6v16.1L12 16.4l-7.5 4.5V4.8c0-.9.7-1.6 1.6-1.6Z',
  download:'M12 3v12m-4.5-4.5L12 15l4.5-4.5M4 15v3.5a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V15',
  code:'M7.5 6.5 2 12l5.5 5.5M16.5 6.5 22 12l-5.5 5.5M14 3l-4 18',
  pause:'M8 4.8v14.4m8-14.4v14.4',
  play:'M6.5 4.5v15L19.5 12Z',
  expand:'M4 9V5a1 1 0 0 1 1-1h4m6 0h4a1 1 0 0 1 1 1v4M4 15v4a1 1 0 0 0 1 1h4m6 0h4a1 1 0 0 0 1-1v-4',
  contract:'M9 4v5H4M15 4v5h5M9 20v-5H4m11 5v-5h5',
  sliders:'M3 6h3m5 0h10M3 12h10m5 0h3M3 18h4m5 0h9M11 6a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0ZM18 12a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0ZM12 18a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0Z',
  search:'M17.7 10.4a7.3 7.3 0 1 1-14.6 0 7.3 7.3 0 0 1 14.6 0ZM15.7 15.7l5.2 5.2',
  down:'M6.5 9.5 12 15l5.5-5.5',
  previous:'M14.5 5.5 8 12l6.5 6.5', next:'M9.5 5.5 16 12l-6.5 6.5',
  compass:'M21.25 12a9.25 9.25 0 1 1-18.5 0 9.25 9.25 0 1 1 18.5 0ZM16.5 7.5l-2.9 6.1-6.1 2.9 2.9-6.1Z',
  plus:'M5.5 12h13M12 5.5v13', minus:'M5.5 12h13',
  target:'M20 12a8 8 0 1 1-16 0 8 8 0 1 1 16 0ZM12 1v5m0 12v5M1 12h5m12 0h5M13.3 12a1.3 1.3 0 1 1-2.6 0 1.3 1.3 0 1 1 2.6 0Z',
  library:'M3 5h18v14H3zM9 5v14',
  drag:'M8 12V5.5a1.5 1.5 0 0 1 3 0v5.2M11 6V3.7a1.5 1.5 0 0 1 3 0V10m0-4.6a1.5 1.5 0 0 1 3 0v5.7m0-3.4a1.5 1.5 0 0 1 3 0V14q0 7-7 7c-3 0-5-1.5-6.5-4L3 11.4q-1-1.8 1.4-1.9c1 0 2 1 3.6 2.5Z',
  shuffle:'M3 6h2.5c5.6 0 7 12 13 12H21m-3-3 3 3-3 3M3 18h2.5c2.3 0 3.7-1.9 5.2-4M14 9c1.7-2.4 2.7-3 4.5-3H21m-3-3 3 3-3 3',
  link:'M10 13.9a4.6 4.6 0 0 0 6.5.1l3.6-3.6a4.6 4.6 0 0 0-6.5-6.5l-2 2M14 10.1a4.6 4.6 0 0 0-6.5-.1l-3.6 3.6a4.6 4.6 0 0 0 6.5 6.5l2-2',
  keyboard:'M4 5h16q2 0 2 2v10q0 2-2 2H4q-2 0-2-2V7q0-2 2-2ZM6 9h.1m3.9 0h.1m3.9 0h.1m3.9 0h.1M6 12h.1m3.9 0h.1m3.9 0h.1m3.9 0h.1M9 15h6',
  more:'M5 12h.01M12 12h.01M19 12h.01',
  x:'M6 6l12 12M6 18 18 6', check:'M4 12l5 5L20 6',
  copy:'M8 8h12v13H8zM4 16V3h12',
  reset:'M4.2 8.5A8.5 8.5 0 1 1 4 15M4 3v5.5h5.5',
  file:'M5 3h9l5 5v13H5zM14 3v6h5M9 13h6m-6 4h6',
  globe:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM3 12h18M12 3c5.5 5.2 5.5 12.8 0 18-5.5-5.2-5.5-12.8 0-18Z',
  layers:'M2 8l10-5 10 5-10 5L2 8ZM3 12l9 4.5 9-4.5M3 16l9 4.5 9-4.5',
  bolt:'M14 2 4 14h7l-1 8 10-12h-7Z',
  info:'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0ZM12 11v5M12 8h.01',
  science:'M9.2 3h5.6M10 3v6L4.5 18a2 2 0 0 0 1.8 3h11.4a2 2 0 0 0 1.8-3L14 9V3M8 13h8',
  sound:'M4 10v4m4-8v12m4-16v20m4-15v10m4-8v6',
  cube:'m12 2 9 5v10l-9 5-9-5V7zM3 7l9 5 9-5m-9 5v10',
  film:'M3 5h18v14H3ZM7 5v14m10-14v14M3 10h4m-4 4h4m10-4h4m-4 4h4',
  graph:'M3 4v16h18M6 15l4-5 4 2 6-7'
};
function icon(name) {
  const e = document.createElementNS('http://www.w3.org/2000/svg','svg');
  e.setAttribute('viewBox','0 0 24 24');
  e.setAttribute('aria-hidden','true');
  e.setAttribute('class','icon icon-'+name);
  const path = document.createElementNS(e.namespaceURI,'path');
  path.setAttribute('d',paths[name] || paths.orbit);
  e.append(path);
  return e;
}
document.querySelectorAll('[data-icon]').forEach(el => el.prepend(icon(el.dataset.icon)));
function button(label, click, name, cls='secondary'){
  const e = text('button',null,cls);
  e.type='button';
  if (name) e.append(icon(name));
  if (label) e.append(text('span',label));
  e.onclick = click;
  return e;
}
function link(label,url,name,cls='secondary'){
  const e = text('a',null,cls);
  if(name) e.append(icon(name));
  e.append(text('span',label));
  if (/^https:\/\//i.test(url)) { e.target='_blank';e.rel='noopener noreferrer'; }
  e.href=url;
  return e;
}
let toastTimer;
function notify(message) {
  const area = $('dialog').open ? $('dialog') : document.body;
  area.append($('toast'));
  $('toast').textContent=message;
  $('toast').hidden=false;
  clearTimeout(toastTimer);
  toastTimer=setTimeout(()=>$('toast').hidden=true,2400);
}
async function copy(value, message='Copied') {
  try {
    await navigator.clipboard.writeText(value);
    notify(message);
  } catch {
    const field = text('textarea');
    field.className='copy-field';
    field.value=value;
    const old = document.activeElement;
    ($('dialog').open? $('dialog') : document.body).append(field);
    field.select();
    let ok=false;
    try {ok=document.execCommand('copy');} catch {}
    field.remove();old?.focus({preventScroll:true});
    if (ok) notify(message);
    else window.prompt('Copy this text',value);
  }
}
const asset = path => window.atlasAssets?.[path] || path;
const ringed = k => [1,7,11,14].includes(k);
function planetImage(k) {
  const img = new Image();
  img.alt='';img.draggable=false;
  img.src=asset('assets/planets/'+k+'.webp');
  img.className=ringed(k)?'planet ringed':'planet';
  return img;
}
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const small = matchMedia('(max-width: 760px)');
function getLocal(key, fallback) {
  try {return JSON.parse(localStorage.getItem('pocket-atlas-'+key)) ?? fallback;}
  catch {return fallback;}
}
function setLocal(key,value) {
  try {localStorage.setItem('pocket-atlas-'+key,JSON.stringify(value));return true;}
  catch {return false;}
}
