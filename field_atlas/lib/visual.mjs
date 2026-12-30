import {D,round,mod,wrap,clamp,esc,iso} from './core.mjs';
import {splitPath,pathModel} from './geometry.mjs';
import {local} from './time.mjs';
import {subsolar,phase,horizontal,sun} from './sky.mjs';

const sans='system-ui, -apple-system, sans-serif';
const mono='ui-monospace, monospace';
const n=v=>round(v,2);
const line=(x,y,x2,y2,attr='')=>'<path d="M'+n(x)+' '+n(y)+'L'+n(x2)+' '+n(y2)+'" '+attr+'/>';
const dot=(x,y,r,attr='')=>'<circle cx="'+n(x)+'" cy="'+n(y)+'" r="'+n(r)+'" '+attr+'/>';
const txt=(x,y,s,px,fill,attrs='')=>'<text x="'+n(x)+'" y="'+n(y)+'" font-size="'+px+'" fill="'+fill+'" '+attrs+'>'+esc(s)+'</text>';
const short=(s,size)=>Array.from(s).length<=size?s:Array.from(s).slice(0,size-1).join('')+'…';
const svg=(w,h,title,desc,body)=>'<svg xmlns="http://www.w3.org/2000/svg" width="'+w+'" height="'+h+
  '" viewBox="0 0 '+w+' '+h+'" role="img" font-family="'+sans+'"><title>'+esc(title)+'</title><desc>'+esc(desc)+'</desc>'+body+'</svg>';
function random(seed) {
  return ()=>{seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296;};
}

export function starfield(w,h,count,seed=105) {
  const rng=random(seed);
  let content='';
  for(let i=0;i<count;i++) {
    const x=w*rng(),y=h*rng(),r=.12+rng()**6*1.3;
    content+=dot(x,y,r,'opacity="'+n(.18+.62*rng())+'"');
  }
  return '<g fill="#b5d7ff">'+content+'</g>';
}

export function worldSvg(earth,places,ms) {
  const w=1200,h=806,latY=y=>n((90-y)*3+118),lonX=x=>n((180+x)*3+60);
  const curve=ring=>'M'+ring.map(([x,y])=>lonX(x)+' '+latY(y)).join('L');
  const shape=rings=>rings.map(r=>curve(r)+'Z').join('');
  const sunPt=subsolar(ms),route=pathModel(places);
  const title=short(places[0].name,20)+' → '+short(places.at(-1).name,20);
  const night=[];
  // Trace the solar terminator as a latitude for each longitude. The pole
  // opposite the solar declination lies inside the dark polygon.
  const south=sunPt.lat>=0;
  const phi=(Math.abs(sunPt.lat)<.00001?.00001:Math.abs(sunPt.lat))*D;
  for(let x=-180;x<=180;x+=.5) {
    const lat=Math.atan(-Math.cos((x-sunPt.lon)*D)/Math.tan(phi))/D;
    night.push([x,south?lat:-lat]);
  }
  const tail=south?-90:90;
  const dark=curve([[-180,tail],...night,[180,tail]])+'Z';
  let grid='';
  for(let lon=-150;lon<=150;lon+=30) grid+=line(lonX(lon),118,lonX(lon),658);
  for(let lat=-60;lat<=60;lat+=30) grid+=line(60,latY(lat),1140,latY(lat));
  const tracks=splitPath(places,80).map(curve).join('');
  const points=places.map((p,i)=>{
    const x=lonX(p.lon),y=latY(p.lat);
    return '<g><title>'+esc(p.name)+'</title>'+dot(x,y,10,'fill="#0d162c" stroke="#ffe6a9" stroke-width="2"')+
      txt(x,y+4,i+1,11,'#ffe9bf','text-anchor="middle" font-weight="700"')+'</g>';
  }).join('');
  const label=places.length<=5?places:places.slice(0,4).concat([places.at(-1)]);
  const labels=label.map((p,i)=>{const x=62+i*215;
    return txt(x,707, (i===4 && places.length>5?'… '+places.length:i+1)+' · '+short(p.name,16),16,'#e6efff','font-weight="600"')+
      txt(x,732,local(ms,p.zone).slice(11,16)+'   UTC'+local(ms,p.zone).slice(-6),12,'#a3b7cd','font-family="'+mono+'"');
  }).join('');
  const body='<defs><linearGradient id="sea" x2="0" y2="1"><stop stop-color="#224d71"/><stop offset="1" stop-color="#132f55"/></linearGradient>'+
    '<clipPath id="earthFrame"><rect x="60" y="118" width="1080" height="540" rx="12"/></clipPath></defs>'+
    '<rect width="1200" height="806" rx="24" fill="#081124"/>'+starfield(w,h,190)+
    txt(60,41,'POCKET TO INFINITY    /    FIELD ATLAS',13,'#77e3d7','letter-spacing="2.3" font-family="'+mono+'"')+
    txt(60,87,title,32,'#f1f6ff','font-weight="650"')+
    txt(1140,50,round(route.km,1)+' km  ·  '+places.length+' stops',20,'#ffdda4','text-anchor="end" font-weight="600"')+
    txt(1140,82,iso(ms).replace('T',' '),15,'#acbddb','text-anchor="end" font-family="'+mono+'"')+
    '<g clip-path="url(#earthFrame)"><rect x="60" y="118" width="1080" height="540" fill="url(#sea)"/>'+
    '<path fill="#47968e" stroke="#67b1a9" fill-rule="evenodd" stroke-width=".6" d="'+shape(earth.land)+'"/>'+
    '<path fill="#1a3c60" fill-rule="evenodd" d="'+shape(earth.lakes)+'"/>'+
    '<path fill="#040823" fill-opacity=".67" d="'+dark+'"/>'+
    '<g stroke="#b7dbeb" opacity=".21" stroke-width=".8" stroke-dasharray="3 4">'+grid+'</g>'+
    '<path d="'+curve(night)+'" stroke="#fddfa1" stroke-opacity=".5" fill="none" stroke-width="1.2"/>'+
    dot(lonX(sunPt.lon),latY(sunPt.lat),19,'fill="#ffd894" opacity=".16"')+
    dot(lonX(sunPt.lon),latY(sunPt.lat),5,'fill="#ffd894"')+
    '<path d="'+tracks+'" stroke="#322534" stroke-width="6" fill="none" opacity=".68"/>'+
    '<path d="'+tracks+'" stroke="#ffdfa5" stroke-width="2.8" fill="none" stroke-linecap="round"/></g>'+
    points+labels+txt(60,779,'Great-circle legs · Dark shading shows night · Illustration only',13,'#99aec9')+
    txt(1140,779,'Natural Earth  /  © GeoNames contributors · CC BY 4.0',13,'#99aec9','text-anchor="end"');
  return svg(w,h,title,'Great-circle route over land, lakes and solar shading. '+places.map(v=>v.name).join(' to '),body);
}

const colors={planet:'#ffca91',star:'#d8f2ff',moon:'#e2dbff',sun:'#ffd78f',deep:'#65ebc1'};
function skyXY(az,alt) {
  const r=310*(90-alt)/90;
  return {x:360-r*Math.sin(az*D),y:360-r*Math.cos(az*D)};
}
export function phaseGlyph(x,y,r,lit,waxing) {
  const k=1-2*clamp(lit/100,0,1);
  const side=waxing?1:0;
  const limb=k>=0?1-side:side;
  return dot(x,y,r,'fill="#485474"')+'<path d="M'+x+' '+(y-r)+'a'+r+' '+r+' 0 0 '+side+' 0 '+(2*r)+
    'a'+n(Math.max(.001,Math.abs(r*k)))+' '+r+' 0 0 '+limb+' 0 '+(-2*r)+'Z" fill="#fff0d1"/>';
}
export function skySvg(sky,p,ms,{maxMagnitude=4,focus='',compact=false}={}) {
  const startY=compact?0:102;
  const title=short(p.name,30)+' · sky overhead';
  const obs=sky.above(ms,p,{maxMagnitude});
  const featured=focus?sky.target(focus):null;
  if(featured && !obs.some(o=>o.name===featured.name)) {
    const h=horizontal(ms,p,featured.equ(ms));
    if(h.alt>=0) obs.push({kind:featured.kind,name:featured.name,altitudeDeg:h.alt,azimuthDeg:h.az,magnitude:featured.mag});
  }
  const sunAlt=horizontal(ms,p,sun(ms)).alt;
  const light=sunAlt>-.833?'Daylight':sunAlt>-18?'Twilight':'Night';
  const m=phase(ms);
  let grid='',stars='',labels='';
  for(let a=0;a<360;a+=15) {
    const q=skyXY(a,0);
    grid+=line(360,360,q.x,q.y,'stroke="#7c93bf" stroke-opacity="'+(a%90===0?.4:.16)+'" stroke-dasharray="3 7"');
  }
  for(const alt of [0,15,30,45,60,75]) grid+=dot(360,360,310*(90-alt)/90,
    'fill="none" stroke="'+(alt?'#a1b7ee':'#85cfcf')+'" stroke-opacity="'+(alt?.19:.74)+'" stroke-width="'+(alt?1:1.5)+'"');
  for(const [i,card] of ['N','NW','W','SW','S','SE','E','NE'].entries()) {
    const x=360+340*Math.sin(i*Math.PI/4),y=360-340*Math.cos(i*Math.PI/4);
    grid+=txt(x,y+6,card,i%2?13:20,i%2?'#96a8c7':'#98f5e3','font-family="'+mono+'" text-anchor="middle"');
  }
  for(const a of [30,60]) {
    const pos=skyXY(5,a);
    grid+=txt(pos.x,pos.y,a+'°',12,'#8fa1c6','text-anchor="end"');
  }
  const rank=o=>o.name===featured?.name?-50:o.kind==='star'?o.magnitude??20:-20;
  const occupied=[];
  const ordered=obs.slice().sort((a,b)=>rank(a)-rank(b));
  for(const o of [...ordered].reverse()) {
    const {x,y}=skyXY(o.azimuthDeg??0,o.altitudeDeg);
    const color=colors[o.kind],active=featured?.name===o.name;
    const r=o.kind==='star'?clamp(3.35-(o.magnitude??4)*.58,.85,5):o.kind==='planet'?5:10;
    stars+='<g><title>'+esc(o.name)+' · '+round(o.altitudeDeg,1)+'°</title>';
    if(r>=2.5) stars+=dot(x,y,r*2.4,'fill="'+color+'" opacity=".09"');
    if(active) stars+=dot(x,y,16,'fill="none" stroke="#7ef9dd" stroke-width="1.8" stroke-dasharray="6 4"');
    stars+=o.kind==='deep'?dot(x,y,6,'fill="#081124" stroke="#65ebc1" stroke-width="2"'):
      o.kind==='moon'?phaseGlyph(n(x),n(y),10,m.litPercent,m.waxing):
      dot(x,y,r,'fill="'+(active?'#7ef9dd':color)+'"');
    stars+='</g>';
    if(r>=3 || active) occupied.push([x-r-3,y-r-3,x+r+3,y+r+3]);
  }
  for(const o of ordered) {
    if(rank(o)>1.8) break;
    const {x,y}=skyXY(o.azimuthDeg??0,o.altitudeDeg),feature=o.name===featured?.name;
    const scale=feature?20:compact?17:15;
    const w=Array.from(o.name).length*scale*.58+8;
    const left=x>360?-1:1;
    const side=feature?19:o.kind==='star'?9:14;
    for(const [dx,dy] of [[left,0],[-left,0],[left,-19],[-left,-19],[left,22]]) {
      const ax=x+(dx>0?side:-w-side),ay=y+dy-scale/2;
      if(ax<6 || ax+w>714 || ay<20 || ay>684) continue;
      if(occupied.some(([u,v,u2,v2])=>ax<u2 && ax+w>u && ay<v2 && ay+scale>v)) continue;
      labels+=txt(ax+3,ay+scale*.82,o.name,scale,feature?'#88ffe6':colors[o.kind],
        'paint-order="stroke" stroke="#0c1532" stroke-width="4" stroke-linejoin="round"');
      occupied.push([ax,ay,ax+w,ay+scale+2]);break;
    }
  }
  const disk='<defs><radialGradient id="skyDisk"><stop stop-color="#0a1029"/><stop offset=".73" stop-color="#142348"/>'+
    '<stop offset="1" stop-color="#293761"/></radialGradient></defs>'+dot(360,360,310,'fill="url(#skyDisk)"')+grid+stars+labels;
  const body=(compact?'':'<rect width="720" height="906" rx="20" fill="#081124"/>'+
    txt(34,35,'FIELD ATLAS    /    '+light.toUpperCase(),14,'#81e2d8','letter-spacing="2" font-family="'+mono+'"')+
    txt(34,76,short(p.name,20),28,'#eff5ff','font-weight="600"')+
    txt(686,38,local(ms,p.zone).slice(0,16).replace('T',' '),17,'#d7e9ff','text-anchor="end"')+
    txt(686,73,p.zone,14,'#9fb5cf','text-anchor="end"'))+
    '<g transform="translate(0 '+startY+')">'+disk+'</g>'+
    (compact?'':txt(360,847,'Look up · East is left · Circle center is directly overhead',15,'#c4d7ea','text-anchor="middle"')+
    txt(360,876,'IAU WGSN · JPL orbital elements · Geometry only, visibility varies',13,'#97abc8','text-anchor="middle"')+
    (featured?.catalogSource?txt(360,896,sky.credit.attribution+' '+sky.credit.license,9,'#97abc8','text-anchor="middle"'):''));
  return svg(720,compact?720:906,title,light+'. '+obs.length+' objects geometrically above the horizon. East is on the left.',body);
}
