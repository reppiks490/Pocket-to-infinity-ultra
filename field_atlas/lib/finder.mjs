/* Tangent projection with north up and east left. No raster assets or
 * remote services. A 1:1 viewBox preserves angular geometry when printed. */
import {D,esc,mod,clamp,round,demand,iso} from './core.mjs';
import {vector,dot} from './geometry.mjs';
import {horizontal,formatPosition} from './sky.mjs';

export function tangent(center) {
  const a=center.ra*D,d=center.dec*D;
  const z=vector({lat:center.dec,lon:center.ra}),west=[Math.sin(a),-Math.cos(a),0];
  const south=[Math.cos(a)*Math.sin(d),Math.sin(a)*Math.sin(d),-Math.cos(d)];
  return equ=>{
    const v=vector({lat:equ.dec,lon:equ.ra}),distance=dot(v,z);
    return distance>0?{x:dot(v,west)/distance,y:dot(v,south)/distance}:null;
  };
}
const n=x=>round(x,2);
const angle=x=>Math.atan(x)/D;
const offset=x=>Math.tan(x*D);
function lens(x) {
  const h=x.sensorWidthMm/(2*x.focalMm),v=x.sensorHeightMm/(2*x.focalMm);
  const fields={widthDeg:round(2*angle(h),6),heightDeg:round(2*angle(v),6),diagonalDeg:round(2*angle(Math.hypot(h,v)),6)};
  if(x.pixelMicrons!==undefined) fields.centerArcsecPerPixel=round(7200*angle(x.pixelMicrons/(2000*x.focalMm)),5);
  return {h,v,fields};
}
export function camera(sky,x) {
  const {h,v,fields}=lens(x);
  const out={...fields,projection:'Rectilinear lens, centered optical axis. Optical distortion and seeing are excluded.'};
  demand(x.target || x.rotationDeg===undefined,'MISSING_TARGET','Choose a catalog target when specifying frame rotation.');
  if(!x.target) return out;
  const obj=sky.target(x.target);
  demand(obj.kind==='deep' && obj.major>0,'NO_SIZE','Choose a deep-sky target with a measured major axis, such as M31.');
  // Bounds of the projected ellipse. Position angles measure east of north.
  // Unknown angles and minor diameters fall back to a conservative circle.
  const rotation=x.rotationDeg??0;
  const conservative=obj.pa===null || !(obj.minor>0);
  const diff=((obj.pa??0)-rotation)*D;
  const a=offset(obj.major/120),b=conservative?a:offset(obj.minor/120);
  const rx=Math.hypot(a*Math.sin(diff),b*Math.cos(diff)),ry=Math.hypot(a*Math.cos(diff),b*Math.sin(diff));
  out.target=obj.name;out.credit=sky.credit;
  out.frame={rotationDeg:rotation,conservativeCircle:conservative,majorArcmin:obj.major,minorArcmin:obj.minor,
    positionAngleDeg:obj.pa,filledWidthPercent:round(100*rx/h,2),filledHeightPercent:round(100*ry/v,2),
    fits:rx<=h && ry<=v,fitsRotated90:rx<=v && ry<=h,
    maxFocalLengthMm:round(Math.min(x.sensorWidthMm/(2*rx),x.sensorHeightMm/(2*ry)),2)};
  return out;
}

function palette(ci) {
  return ci===null?'#dce7ff':ci<0?'#a9d1ff':ci<.4?'#d4e7ff':ci<.8?'#fff9e3':ci<1.3?'#ffd9a1':'#ffac7c';
}
const text=(x,y,label,size,fill='#deebfb',params='')=>'<text x="'+n(x)+'" y="'+n(y)+'" fill="'+fill+
  '" font-size="'+size+'" '+params+'>'+esc(String(label))+'</text>';
const line=(x,y,x2,y2,color,extra='')=>'<path d="M'+n(x)+' '+n(y)+' L'+n(x2)+' '+n(y2)+'" stroke="'+color+'" '+extra+'/>';
const ring=(r,options)=>'<circle cx="480" cy="504" r="'+n(r)+'" fill="none" '+options+'/>';
const short=(s,q)=>s.length>q?s.slice(0,q-1)+'…':s;
export function finder(sky,p,ms,{target,diameterDeg=12,maxMagnitude=6.5,deepLimit=10,showGrid=true}) {
  const object=sky.target(target);
  demand(object.kind!=='sun','SUN','Do not point optics at the Sun. Use the solar tools for daylight planning.');
  const center=horizontal(ms,p,object.equ(ms)),project=tangent(center),pos=formatPosition(ms,p,object);
  const extent=offset(diameterDeg/2),size=384,scale=size/extent;
  const stars=[],deep=[];
  for(const row of sky.records()) {
    if(row.mag===null || row.mag>(row.kind==='deep'?deepLimit:maxMagnitude)) continue;
    const xy=project(row.equ(ms));
    if(!xy || Math.hypot(xy.x,xy.y)>extent) continue;
    (row.kind==='deep'?deep:stars).push({row,x:xy.x*scale+480,y:xy.y*scale+504});
  }
  const labels=[],occupied=[];
  const addLabel=(label,x,y,w)=>{
    if(labels.length>=24) return;
    for(const [dx,dy] of [[9,-8],[9,20],[-w-9,-8],[-w-9,20]]) {
      const left=x+dx,right=left+w,top=y+dy-14,bottom=y+dy+3;
      if(Math.hypot(Math.max(Math.abs(left-480),Math.abs(right-480)),Math.max(Math.abs(top-504),Math.abs(bottom-504)))>380) continue;
      if(occupied.some(([a,b,c,d])=>left<c && right>a && top<d && bottom>b)) continue;
      labels.push(text(left,y+dy,label,14,'#daefff','paint-order="stroke" stroke="#071127" stroke-width="3"'));
      occupied.push([left-2,top-2,right+2,bottom+2]);return;
    }
  };
  let svg='<svg xmlns="http://www.w3.org/2000/svg" width="960" height="1100" viewBox="0 0 960 1100" '+
    'role="img" font-family="system-ui,sans-serif"><title>'+esc(pos.target)+' • finder chart</title>'+
    '<desc>'+esc(sky.credit.attribution+' '+sky.credit.license+' '+sky.credit.sources.join(' '))+
    ' Tangent plane, centered on apparent topocentric target position. Stars use proper motion and precession.</desc>'+
    '<defs><clipPath id="window"><circle cx="480" cy="504" r="384"/></clipPath>'+
    '<radialGradient id="dark"><stop stop-color="#102950"/><stop offset="1" stop-color="#060c1d"/></radialGradient></defs>'+
    '<rect width="960" height="1100" rx="26" fill="#081226"/>'+
    text(48,49,'FIELD ATLAS   /   FINDER',16,'#77e5d9','letter-spacing="3"')+
    text(48,89,short((object.label && object.label!==object.name?object.label+' · ':'')+object.name,36),27,'#fcf9ef','font-weight="650"')+
    text(910,48,iso(ms),17,'#e7e8ff','text-anchor="end"')+
    text(910,86,short(p.name,30),17,'#abc5de','text-anchor="end"')+
    '<circle cx="480" cy="504" r="384" fill="url(#dark)" stroke="#7492bd"/><g clip-path="url(#window)">';
  if(showGrid) {
    for(let i=1;i<=3;i++) svg+=ring(offset(diameterDeg*i/8)*scale,'stroke="#2c426c" stroke-dasharray="2 6"');
    for(let i=0;i<6;i++) svg+=line(96,504,864,504,'#253b5d','transform="rotate('+i*30+' 480 504)" opacity=".56"');
  }
  for(const {row,x,y} of deep.sort((a,b)=>a.row.mag-b.row.mag).slice(0,220)) {
    const a=clamp(offset((row.major??0)/120)*scale,4,1700),b=clamp(offset((row.minor??row.major??0)/120)*scale,3,1700);
    svg+='<ellipse cx="'+n(x)+'" cy="'+n(y)+'" rx="'+n(b)+'" ry="'+n(a)+'" transform="rotate('+
      n(-(row.pa??0))+' '+n(x)+' '+n(y)+')" stroke="#65ebc1" stroke-width="1.4" fill="#46c8be" fill-opacity=".12"><title>'+
      esc(row.name+' · '+row.label)+'</title></ellipse>';
    if(row!==object) addLabel(row.name,x,y,row.name.length*8.6);
  }
  for(const {row,x,y} of stars.sort((a,b)=>a.row.mag-b.row.mag)) {
    const r=n(clamp(4.7-.61*row.mag,.7,6.8));
    svg+='<circle cx="'+n(x)+'" cy="'+n(y)+'" r="'+r+'" fill="'+palette(row.color)+'"><title>'+
      esc(row.label+' · '+row.name+' · V '+row.mag)+'</title></circle>';
    if(row.mag<3.6 && row!==object && Math.hypot(x-480,y-504)>9) addLabel(row.label,x,y,row.label.length*8.5);
  }
  svg+=ring(13,'stroke="#ffcd8a" stroke-width="2" stroke-dasharray="9 3"')+labels.join('')+'</g>';
  for(let i=0;i<72;i++) svg+=line(480,120,480,i%3?115:110,'#9db5dc','transform="rotate('+5*i+' 480 504)"');
  for(const [x,y,letter] of [[480,101,'N'],[69,509,'E'],[891,509,'W'],[480,920,'S']])
    svg+=text(x,y,letter,17,'#a3c8f8','text-anchor="middle" font-weight="600"');
  const bearing=pos.azimuthDeg===null?'Azimuth undefined':round(pos.azimuthDeg,2)+'° '+pos.direction;
  svg+=text(48,948,'Altitude '+round(pos.altitudeDeg,2)+'°    ·    '+bearing+'    ·    '+
    (pos.aboveGeometricHorizon?'Above horizon':'Below horizon'),19,'#86eedc')+
    text(48,981,diameterDeg+'° field  /  North up, east left  /  '+stars.length+' stars  /  '+Math.min(220,deep.length)+' deep-sky objects',17)+
    text(48,1012,'Angular sizes approximate. Small sources enlarged. No refraction. Avoid direct solar viewing.',15,'#a1b4ce')+
    text(48,1045,sky.credit.attribution,14,'#a1b4ce')+
    text(48,1070,sky.credit.license,13,'#a1b4ce')+'</svg>';
  return {target:pos.target,center:pos,diameterDeg,starCount:stars.length,deepCount:Math.min(deep.length,220),
    omittedDeep:Math.max(0,deep.length-220),credit:sky.credit,svg};
}
