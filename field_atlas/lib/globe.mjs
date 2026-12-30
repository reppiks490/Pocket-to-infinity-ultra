/* Offline orthographic globe. Scan-convert actual Natural Earth coastline rings
 * once. All later projections, city lights and solar shading use these local arrays.
 */
import {D,clamp,wrap,round} from './core.mjs';
import {vector,fromVector,dot,cross,add,scale} from './geometry.mjs';

function rasterize(rings,w,h,surface,value) {
  const buckets=Array.from({length:h},()=>[]);
  for(const ring of rings) {
    let x=(ring.at(-1)[0]+180)/360*w,y=(90-ring.at(-1)[1])/180*h;
    for(const [lon,lat] of ring) {
      const x2=(lon+180)/360*w,y2=(90-lat)/180*h;
      const bottom=Math.min(h,Math.ceil(Math.max(y,y2)-.5));
      for(let row=Math.max(0,Math.ceil(Math.min(y,y2)-.5));row<bottom;row++) {
        buckets[row].push(x+(x2-x)*(row+.5-y)/(y2-y));
      }
      x=x2;y=y2;
    }
  }
  for(let row=0;row<h;row++) {
    const line=buckets[row].sort((a,b)=>a-b);
    for(let i=0;i+1<line.length;i+=2) {
      const start=Math.max(0,Math.ceil(line[i]-.5)),end=Math.min(w,Math.ceil(line[i+1]-.5));
      surface.fill(value,row*w+start,row*w+end);
    }
  }
}
export function surfaceData(earth,cities,width=2048) {
  const w=width,h=width/2;
  const surface=new Uint8Array(w*h),lights=new Uint8Array(w*h);
  rasterize(earth.land,w,h,surface,1);
  rasterize(earth.lakes,w,h,surface,0);
  // Only a stylized concentration of indexed populated places, not satellite radiance.
  for(const r of cities) {
    if(r[7]<70000) break;
    const x=Math.floor((180+r[5]/1e5)/360*w),y=Math.floor((90-r[4]/1e5)/180*h);
    const strength=Math.min(1,Math.log10(r[7]/50000)*.43+.22);
    const spread=r[7]>1100000?3:1;
    for(let j=-spread;j<=spread;j++) for(let i=-spread;i<=spread;i++) {
      const k=(y+j)*w+(x+i+w)%w;
      lights[k]=Math.min(255,lights[k]+225*strength/(1+2.2*(i*i+j*j)));
    }
  }
  const edge=new Uint8Array(w*h);
  for(let i=w;i<w*(h-1);i++) {
    if(surface[i]!==surface[i+1] || surface[i]!==surface[i-1] || surface[i]!==surface[i+w] || surface[i]!==surface[i-w])
      edge[i]=1;
  }
  return {w,h,surface,lights,edge};
}

export function basis(p) {
  const z=vector(p),x=[-Math.sin(p.lon*D),Math.cos(p.lon*D),0],y=cross(z,x);
  return {x,y,z};
}
export function project(p,view) {
  const v=vector(p);
  return {x:dot(v,view.x),y:-dot(v,view.y),z:dot(v,view.z)};
}
export function pick(x,y,view) {
  const d=1-x*x-y*y;
  if(d<0) return null;
  return fromVector(add(scale(view.z,Math.sqrt(d)),add(scale(view.y,-y),scale(view.x,x))));
}

export function paintGlobe(surface,view,subsolar,size,rgba) {
  const {w,h,lights,edge}=surface,mask=surface.surface;
  const {x:ex,y:ey,z:ez}=view,star=vector(subsolar);
  const sx=dot(star,ex),sy=dot(star,ey),sz=dot(star,ez);
  const inv=2/size,div=w/(2*Math.PI),step=Math.PI/12;
  rgba.fill(0);
  for(let row=0;row<size;row++) {
    const y=1-(row+.5)*inv,y2=1-y*y,extent=Math.sqrt(Math.max(0,y2));
    const left=Math.max(0,Math.ceil((1-extent)/inv-.5));
    const right=Math.min(size-1,Math.floor((1+extent)/inv-.5));
    for(let col=left;col<=right;col++) {
      const x=(col+.5)*inv-1,z=Math.sqrt(Math.max(0,y2-x*x));
      const lat=Math.asin(clamp(x*ex[2]+y*ey[2]+z*ez[2]));
      const lon=Math.atan2(x*ex[1]+y*ey[1]+z*ez[1],x*ex[0]+y*ey[0]+z*ez[0]);
      const i=Math.min(h-1,Math.max(0,Math.floor(h/2-lat*div)))*w+Math.min(w-1,Math.max(0,Math.floor(w/2+lon*div)));
      const dotSun=sx*x+sy*y+sz*z;
      const f=clamp((dotSun+.15)*3.2,0,1);
      const day=f*f*(3-2*f),sky=day*(.52+.48*Math.max(0,dotSun)),rim=(1-z)**3;
      const twilight=Math.max(0,1-Math.abs(dotSun+.024)*6)**2;
      const land=mask[i],coast=edge[i]*(.33+.67*day),city=(1-day)*lights[i]/255;
      const grid=(Math.abs(lat-Math.round(lat/step)*step)<.0019 || Math.abs(lon-Math.round(lon/step)*step)<.0019)?1:0;
      const ice=land*clamp((Math.abs(lat)-1.1)*3,0,1);
      const brightness=.88+.12*z+.08*y;
      const k=(row*size+col)*4;
      rgba[k]=(7+12*land+sky*(14+34*land)+ice*sky*96+city*251+coast*28+grid*10)*brightness+rim*54+twilight*90;
      rgba[k+1]=(15+25*land+sky*(57+80*land)+ice*sky*54+city*175+coast*47+grid*17)*brightness+rim*113+twilight*36;
      rgba[k+2]=(42+32*land+sky*(91+5*land)+ice*sky*63+city*73+coast*35+grid*18)*brightness+rim*145+twilight*18;
      rgba[k+3]=Math.round(255*clamp((extent-Math.abs(x))/inv+.5,0,1));
    }
  }
  return rgba;
}
