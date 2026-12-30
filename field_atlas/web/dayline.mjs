import {round,clamp} from '../lib/core.mjs';
import {horizontal,sun} from '../lib/sky.mjs';
import {local,dayRange} from '../lib/time.mjs';
import {solarDay,lunarDay,night,lightWindows} from '../lib/events.mjs';
import {$,duration,when} from './widgets.mjs';

export function dayline(state) {
  let cache=null;
  function read() {
    const {p,date}=state;
    const key=[p.lat,p.lon,p.zone,date].join('|');
    if(cache?.key===key) return cache;
    const day=dayRange(date,p.zone);
    const samples=Array.from({length:145},(_,i)=>{
      const t=day.start+(day.end-day.start)*i/144;
      const h=horizontal(t,p,sun(t));
      return [round(i/144*400,2),h.alt];
    });
    const high=Math.max(...samples.map(q=>q[1]),8),low=Math.min(...samples.map(q=>q[1]),-8);
    const y=h=>round(92-82*(h-low)/(high-low),2);
    const solar=solarDay(p,date),moon=lunarDay(p,date),light=lightWindows(p,date);
    let darkness=null;
    try {darkness=night(p,date);} catch {}
    const stroke='M'+samples.map(([x,v])=>x+' '+y(v)).join('L');
    let defs='',dots='',gradient='';
    for(let i=0;i<=48;i++) {
      const a=samples[i*3][1];
      const c=a>6?'#ffc781':a>-4?'#ff967b':a>-10?'#a493fa':a>-18?'#7187d7':'#556699';
      gradient+='<stop offset="'+round(i/48,4)+'" stop-color="'+c+'"/>';
    }
    defs='<defs><linearGradient id="sunStroke">'+gradient+'</linearGradient><linearGradient id="sunFill" x2="0" y2="1">'+
      '<stop stop-color="#ffb775" stop-opacity=".28"/><stop offset="1" stop-color="#e77d48" stop-opacity=".01"/></linearGradient>'+
      '<clipPath id="above"><rect width="400" height="'+y(0)+'"/></clipPath></defs>';
    for(const e of solar.standard.events) {
      const x=round((Date.parse(e.utc)-day.start)/(day.end-day.start)*400,2);
      dots+='<circle cx="'+x+'" cy="'+y(-.833)+'" r="3.3" fill="#111426" stroke="#ffcf91" stroke-width="1.4"/>';
    }
    const base=defs+'<path d="'+stroke+'L400 103L0 103Z" fill="url(#sunFill)" clip-path="url(#above)"/>'+
      '<path d="M0 '+y(0)+'H400" stroke="#8895bd" stroke-dasharray="3 6" opacity=".56"/>'+
      '<path d="'+stroke+'" stroke="url(#sunStroke)" stroke-width="2.5" stroke-linecap="round" fill="none"/>'+dots;
    cache={key,day,solar,moon,light,darkness,base,y};
    return cache;
  }
  function draw() {
    const c=read();
    const at=horizontal(state.ms,state.p,sun(state.ms)),x=round((state.ms-c.day.start)/(c.day.end-c.day.start)*400,2),y=c.y(at.alt);
    const color=at.alt>-.833?'#ffdb94':'#c3c5ff';
    $('sunline').innerHTML=c.base+'<path d="M'+x+' 4V100" stroke="'+color+'" opacity=".55"/>'+
      '<circle cx="'+x+'" cy="'+y+'" r="12" fill="'+color+'" opacity=".14"/>'+
      '<circle cx="'+x+'" cy="'+y+'" r="5" fill="'+color+'" stroke="#faf8ef" stroke-width="1.5"/>';
    $('light-title').textContent=at.alt>=-.833?'Sun path':at.alt>=-18?'Twilight':'Night';
    $('light-total').textContent=duration(c.solar.standardDaylightMinutes)+' daylight';
    $('scrub').max=(c.day.end-c.day.start)/60000-1;
    $('scrub').value=Math.round((state.ms-c.day.start)/60000);
    $('scrub').setAttribute('aria-valuetext',when(local(state.ms,state.p.zone))+' · '+round(at.alt,1)+' degrees');
    const labels=document.querySelectorAll('.ruler span');
    for(let i=0;i<5;i++) {
      const t=local(c.day.start+(c.day.end-c.day.start)*i/4,state.p.zone);
      labels[i].textContent=c.day.hours===24 && t.slice(14,16)==='00'?(i===4?'24':t.slice(11,13)):when(t);
    }
    return c;
  }
  return {read,draw};
}
