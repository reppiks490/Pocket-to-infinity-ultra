import {D,wrap,round,demand} from './core.mjs';

function component(text, latitude) {
  const match=/^([+-]?\d{1,3}(?:\.\d{1,10})?)\s*(?:°|d)?\s*(?:(\d{1,2}(?:\.\d+)?)\s*['′m]?\s*(?:(\d{1,2}(?:\.\d+)?)\s*["″]?)?)?\s*([NSEW])?$/i.exec(text);
  demand(match,'COORDINATE','Use decimal degrees or degrees, minutes and seconds, with latitude first.');
  const [,d,m,s,h]=match;
  demand(!(m && d.includes('.')) && !(s && m?.includes('.')) && !(h && /^[+-]/.test(d)),
    'COORDINATE','Sign or hemisphere may appear once. Only the last component can contain a fraction.');
  const deg=Math.abs(Number(d)),min=Number(m || 0),sec=Number(s || 0);
  demand((!h || (latitude?/^[ns]$/i:/^[ew]$/i).test(h)) && min<60 && sec<60,
    'COORDINATE','Invalid hemisphere, minutes or seconds.');
  const value=deg+min/60+sec/3600;
  demand(value<=(latitude?90:180),'COORDINATE','Coordinate outside the latitude or longitude range.');
  return (d.startsWith('-') || h && /[sw]/i.test(h))?-value:value;
}

export function parseCoord(text) {
  let parts=text.trim().replace(/−/g,'-').split(/[,;]/).map(t=>t.trim());
  if (parts.length===1) {
    const t=parts[0];
    const both=/^(.+?[NS])\s+(.+?[EW])$/i.exec(t);
    if(both) parts=both.slice(1);
    else if(/^[+-]?[\d.]+\s+[+-]?[\d.]+$/.test(t)) parts=t.split(/\s+/);
  }
  demand(parts.length===2,'COORDINATE','Provide both latitude and longitude separated by a comma.');
  return {lat:round(component(parts[0],true),9),lon:round(component(parts[1],false),9)};
}

function dms(value,latitude) {
  const t=Math.round(Math.abs(value)*3600000);
  return Math.floor(t/3600000)+'° '+Math.floor(t%3600000/60000)+'′ '+
    (t%60000/1000).toFixed(3)+'″ '+(latitude?(value<0?'S':'N'):(value<0?'W':'E'));
}
export function describeCoord(p) {
  return {lat:p.lat,lon:p.lon,dms:dms(p.lat,true)+', '+dms(p.lon,false),geoURI:'geo:'+p.lat+','+p.lon,
    geojson:{type:'Point',coordinates:[p.lon,p.lat]}};
}

// Standard truncated transverse Mercator series on WGS84. Metre scale for ordinary UTM zones.
const a=6378137,f=1/298.257223563,e2=f*(2-f),ep=e2/(1-e2),k0=.9996;
const M0=1-e2/4-3*e2**2/64-5*e2**3/256;
function zoneFor(lat,lon) {
  let zone=Math.min(60,Math.floor((lon+180)/6)+1);
  if (lat>=56 && lat<64 && lon>=3 && lon<12) zone=32;
  if (lat>=72 && lat<84 && lon>=0 && lon<42) zone=lon<9?31:lon<21?33:lon<33?35:37;
  return zone;
}
function northDistance(p) {
  return a*(M0*p-(3*e2/8+3*e2**2/32+45*e2**3/1024)*Math.sin(2*p)
    +(15*e2**2/256+45*e2**3/1024)*Math.sin(4*p)-(35*e2**3/3072)*Math.sin(6*p));
}
export function utm({lat,lon}) {
  demand(lat>=-80 && lat<=84,'UTM_RANGE','UTM applies from 80° S to 84° N.');
  const zone=zoneFor(lat,lon),hemisphere=lat<0?'S':'N',p=lat*D;
  const N=a/Math.sqrt(1-e2*Math.sin(p)**2),T=Math.tan(p)**2,C=ep*Math.cos(p)**2,A=Math.cos(p)*(lon-(6*zone-183))*D;
  const easting=500000+k0*N*(A+(1-T+C)*A**3/6+(5-18*T+T*T+72*C-58*ep)*A**5/120);
  const northing=(lat<0?10000000:0)+k0*(northDistance(p)+N*Math.tan(p)*(A**2/2+
    (5-T+9*C+4*C**2)*A**4/24+(61-58*T+T*T+600*C-330*ep)*A**6/720));
  return {zone,hemisphere,easting:round(easting,3),northing:round(northing,3),epsg:(lat<0?32700:32600)+zone};
}
export function unproject({zone,hemisphere,easting,northing}) {
  const mu=(northing-(hemisphere==='S'?10000000:0))/(k0*a*M0);
  const q=Math.sqrt(1-e2),h=(1-q)/(1+q);
  const p=mu+(3*h/2-27*h**3/32)*Math.sin(2*mu)+(21*h**2/16-55*h**4/32)*Math.sin(4*mu)
    +151*h**3/96*Math.sin(6*mu)+1097*h**4/512*Math.sin(8*mu);
  const B=1-e2*Math.sin(p)**2,N=a/Math.sqrt(B),M=a*(1-e2)/B**1.5,t=Math.tan(p),T=t*t,C=ep*Math.cos(p)**2;
  const x=(easting-500000)/(N*k0);
  const lat=(p-N*t/M*(x*x/2-(5+3*T+10*C-4*C*C-9*ep)*x**4/24+
    (61+90*T+298*C+45*T*T-252*ep-3*C*C)*x**6/720))/D;
  const dl=(x-(1+2*T+C)*x**3/6+(5-2*C+28*T-3*C*C+8*ep+24*T*T)*x**5/120)/Math.cos(p)/D;
  demand(lat>=-80.000001 && lat<=84.000001 && Math.abs(dl)<=6.0001 &&
    (hemisphere==='S'?lat<=0:lat>=0),'UTM_RANGE','Check UTM zone, hemisphere and metre values.');
  return {lat:round(lat,7),lon:round(wrap(6*zone-183+dl),7)};
}
