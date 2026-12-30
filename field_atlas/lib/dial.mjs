/* A scale-independent horizontal dial. The style is parallel to Earth's axis.
 * Bearings are clockwise from true north, while the printout faces the pole.
 */
import {D,demand,esc,pad,round,mod} from './core.mjs';

export function sundial(p) {
  const latitude=Math.abs(p.lat),north=p.lat>0;
  demand(latitude>=12 && latitude<=78,'DIAL_LATITUDE','This paper model is designed for absolute latitudes from 12° to 78°.');
  const lines=[];
  const first=latitude<26?6:4;
  for(let hour=first;hour<=24-first;hour+=.5) {
    const h=(hour-12)*15*D;
    const a=Math.atan2(Math.sin(h)*Math.sin(latitude*D),Math.cos(h))/D*(north?1:-1);
    lines.push({solarTime:pad(Math.floor(hour))+(Number.isInteger(hour)?':00':':30'),
      angleOnPageDeg:round(a,5),bearingDeg:round(mod(a+(north?0:180)),5)});
  }
  return {place:p,pole:north?'north':'south',styleAngleDeg:round(latitude,5),
    baseMm:round(53*Math.cos(latitude*D),3),heightMm:round(53*Math.sin(latitude*D),3),lines};
}

export function dialSvg(value) {
  const {place:p,pole,styleAngleDeg,baseMm,heightMm,lines}=value;
  const polar=pole==='north'?'N':'S';
  const label=Array.from(p.name).slice(0,36).join('');
  const text=(x,y,s,size=3.25,fill='#193348',extra='')=>'<text x="'+x+'" y="'+y+'" font-size="'+size+'" fill="'+fill+'" '+extra+'>'+esc(s)+'</text>';
  const center='text-anchor="middle"';
  const pt=(a,r)=>[round(105+r*Math.sin(a*D),3),round(103-r*Math.cos(a*D),3)];
  const path=(a,b,attr)=>'<path d="M'+a.join(' ')+'L'+b.join(' ')+'" '+attr+'/>';
  let rays='',labels='';
  for(const line of lines) {
    const onHour=line.solarTime.endsWith('00'),a=line.angleOnPageDeg;
    const noon=a===0;
    const ink=noon?'#c2531f':onHour?'#164451':'#588a91';
    rays+=path(pt(a,onHour?2:54),pt(a,onHour?68:66),'stroke="'+ink+'" stroke-width="'+(noon?.64:onHour?.27:.22)+'"');
    if(onHour) {
      const [x,y]=pt(a,73);
      labels+=text(x,round(y+1.15,3),line.solarTime.slice(0,2),styleAngleDeg<17?2.8:3.65,ink,center+' font-weight="700"');
    }
  }
  const x=17,y=253,foot=x+baseMm,top=y-heightMm;
  return '<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297" font-family="system-ui, sans-serif">'+
    '<title>Paper sundial · '+esc(label)+'</title><desc>Horizontal apparent solar time dial and matching triangular style for '+esc(label)+'.</desc>'+
    '<rect width="210" height="297" fill="white"/>'+
    text(14,13,'POCKET TO INFINITY    /    FIELD ATLAS',3.05,'#327470','letter-spacing=".52" font-weight="600"')+
    text(196,13,styleAngleDeg+'° '+polar,3.6,'#24615f','text-anchor="end"')+
    text(14,22,'Solar time · '+label,5.25,'#142f40','font-weight="650"')+
    '<circle cx="105" cy="103" r="78" stroke="#215065" stroke-width=".5" fill="#fcfbf8"/>'+
    '<circle cx="105" cy="103" r="67" stroke="#8aa5ac" stroke-width=".23" fill="none"/>'+rays+labels+
    '<circle cx="105" cy="103" r="1.4" stroke="#c2531f" stroke-width=".4" fill="white"/>'+
    '<path d="M105 37V'+round(103-baseMm,3)+'" fill="none" stroke="#c2531f" stroke-width=".5"/>'+
    '<path d="M105 21l-1.7 2.8h3.4Z" fill="#c2531f"/>'+
    text(105,125,'TRUE '+pole.toUpperCase()+' ↑',3.4,'#c2531f',center+' letter-spacing=".45"')+
    text(105,137,'APPARENT SOLAR TIME',3.9,'#164451',center+' font-weight="650"')+
    text(105,144,'Attach the triangle at the orange dot.',3.1,'#193348',center)+
    text(105,149,'Its base goes along the noon line.',3.1,'#193348',center)+
    text(105,160,'Level surface  ·  Clear sunlight',2.8,'#327470',center)+
    '<path d="M14 188H196" stroke="#7296a6" stroke-width=".2"/>'+
    text(15,196,'CUT OUT',3.1,'#327470','letter-spacing=".5" font-weight="600"')+
    '<path d="M'+x+' '+y+'L'+foot+' '+y+'V'+top+'Z" fill="#dfefed" stroke="#164451" stroke-width=".32"/>'+
    '<path d="M'+x+' '+y+'H'+foot+'" stroke="#c2531f" stroke-width=".7"/>'+
    '<circle cx="'+x+'" cy="'+y+'" r="1.2" fill="#c2531f"/>'+
    text(15,259,'Base '+round(baseMm,1)+' mm  ·  Height '+round(heightMm,1)+' mm',3)+
    text(80,197,'Build your dial',4.8,'#193348','font-weight="650"')+
    [ '1. Print at 100% scale on cardstock. Keep the dial level.',
      '2. Cut the triangle. Stand it vertically on its orange base.',
      '3. Match the dots. The vertical edge points toward 12.',
      '4. Tape both sides of the base. Align 12 to true '+pole+'.',
      '5. Read the shadow of the sloping edge as solar time.',
      'Half-hour marks run along the outer ring.',
      'For clock time, subtract the correction in field.solar_time.',
      'The correction varies with your longitude, date and zone.',
      'Never look directly at the Sun.'
    ].map((s,i)=>text(80,205+i*6.2,s,3.15,i===8?'#9a3410':'#193348')).join('')+
    '<path d="M16 268v4m0-2h50m0-2v4" fill="none" stroke="#193348" stroke-width=".27"/>'+
    text(41,276,'50 mm scale check',2.8,'#193348',center)+
    text(196,276,'For education · True north differs from magnetic north.',2.9,'#193348','text-anchor="end"')+
    text(15,286,'Locations © GeoNames contributors, CC BY 4.0 · geonames.org · Adapted place index',2.8,'#327470')+'</svg>';
}
