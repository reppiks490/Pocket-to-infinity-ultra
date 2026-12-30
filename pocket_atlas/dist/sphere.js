'use strict';
// Orthographic inverse projection, using the same rotation as the vector overlays.
// All maps are equidistant cylindrical, north up. The light on Earth is artistic.
const Sphere=(()=>{
  const rad=Math.PI/180, tau=2*Math.PI;
  const sat=x=>Math.min(1,Math.max(0,x));
  function project(lat,lon,center){
    const a=lat*rad,b=(lon-center.lon)*rad,c=center.lat*rad;
    const m=Math.cos(a)*Math.cos(b), n=Math.sin(a);
    return [Math.cos(a)*Math.sin(b),n*Math.cos(c)-m*Math.sin(c),n*Math.sin(c)+m*Math.cos(c)];
  }
  // 'phase' is the geocentric Moon minus Sun longitude in radians.
  function draw(data,size,maps,center,phase) {
    const lunar=phase!=null;
    const texture=lunar?maps.moon:maps.day;
    const {width:w,height:h,data:surface}=texture;
    const night=maps.night?.data,cloud=maps.cloud?.data,ocean=maps.ocean?.data;
    const ca=Math.cos(center.lat*rad), sa=Math.sin(center.lat*rad), offset=.5+center.lon/360;
    const lx=lunar?Math.sin(phase):.693, ly=lunar?0:.464, lz=lunar?-Math.cos(phase):.553;
    const k=2/size,edge=size*.5;
    const hs=1/Math.sqrt(2+2*lz);
    for(let row=0;row<size;row++){
      const y=1-(row+.5)*k, ys=y*sa, yc=y*ca, sq=1-y*y;
      const start=Math.max(0,Math.floor((1-Math.sqrt(sq))*edge));
      for(let col=start;col<size-start;col++){
        const x=(col+.5)*k-1,zz=sq-x*x;
        if(zz<=0)continue;
        const z=Math.sqrt(zz);
        const u=offset+Math.atan2(x,z*ca-ys)/tau;
        const px=Math.floor((u-Math.floor(u))*w);
        const py=Math.min(h-1,Math.floor((.5-Math.asin(yc+z*sa)/Math.PI)*h));
        const source=(py*w+px)*4, out=(row*size+col)*4;
        const light=lx*x+ly*y+lz*z;
        const alpha=Math.min(1,zz*edge*.5)*255;
        const r=surface[source],g=surface[source+1],b=surface[source+2];
        if(lunar){
          const sun=Math.pow(Math.max(0,light),.42)*1.45, dark=.094+.075*(1-z);
          const value=Math.max(0,(r*.48+g*.36+b*.16-55)*1.20+41);
          data[out]=value*(sun+dark*.58)+1;
          data[out+1]=value*(sun*.978+dark*.79)+3;
          data[out+2]=value*(sun*.947+dark*1.39)+8;
          data[out+3]=alpha;
          continue;
        }
        const first=sat((light+.27)*2.18);
        const sunny=first*first*(3-2*first);
        const f=Math.sqrt(Math.max(0,light))*.974+sunny*.17+.055;
        const sea=ocean[source]/255;
        const ci=((py>>1)*maps.cloud.width+(px>>1))*4;
        const mist=cloud[ci+3]/255;
        const clouds=Math.min(.994,(mist*1.14+Math.sqrt(mist)*.235));
        const pearl=Math.max(0,(light+z)*hs);
        const glint=(Math.pow(pearl,56)*.14+Math.pow(pearl,560)*.16)*sea;
        const off=1-sunny*.955;
        const town=Math.max(0,(night[source]-.53*night[source+2]-1)*2.3);
        const lights=Math.min(1.23,town/173)*Math.pow(off,.68)*(1-clouds*.6);
        let a=(r*(1-sea*.49)*1.08+glint*235);
        let d=(g*(1.15-sea*.11)+glint*218);
        let e=(b*(1.03+sea*.13)+15*sea+glint*165);
        const water=1-clouds, glow=clouds*(215+mist*30);
        a=(a*water+glow)*f+lights*323;
        d=(d*water+glow*1.01)*f+lights*192;
        e=(e*water+glow*1.04)*f+lights*71;
        // Airlight, a soft penumbra, thin blue limb, and warm scattered city lights.
        const limb=1-z, haze=limb*limb, rim=haze*haze, strand=rim*rim;
        const air=(.14+.86*sunny);
        const twilight=(1-Math.abs(sunny*2-1));
        const blue=(haze*.92+rim*.32)*air;
        const veil=1-.42*haze*sunny;
        data[out]=a*veil+2+strand*167*air+blue*22+twilight*3;
        data[out+1]=d*veil+5+blue*103+strand*112*air+twilight*6;
        data[out+2]=e*veil+12+blue*223+strand*88*air+twilight*14+off*4;
        data[out+3]=alpha;
      }
    }
    return data;
  }
  return {draw,project,earth:{lat:18,lon:138},moon:{lat:0,lon:0}};
})();
