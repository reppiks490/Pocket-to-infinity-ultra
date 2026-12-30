'use strict';
// Standalone kernels for the six field missions. All times are UTC milliseconds.
const Science=(()=>{
  const day=86400000,rad=Math.PI/180,tau=2*Math.PI;
  const mod=(x,m)=>((x%m)+m)%m;
  const wrap=x=>mod(x+180,360)-180;
  const sin=x=>Math.sin(x*rad);
  const names=['New Moon','Waxing crescent','First quarter','Waxing gibbous','Full Moon','Waning gibbous','Last quarter','Waning crescent'];
  // Abridged lunar periodic terms (Meeus, Astronomical Algorithms, ch. 47).
  // Columns are D, M, M′, F, longitude in millionths of a degree.
  const terms=[
    [0,0,1,0,6288774],[2,0,-1,0,1274027],[2,0,0,0,658314],[0,0,2,0,213618],[0,1,0,0,-185116],[0,0,0,2,-114332],
    [2,0,-2,0,58793],[2,-1,-1,0,57066],[2,0,1,0,53322],[2,-1,0,0,45758],[0,1,-1,0,-40923],[1,0,0,0,-34720],
    [0,1,1,0,-30383],[2,0,0,-2,15327],[0,0,1,2,-12528],[0,0,1,-2,10980],[4,0,-1,0,10675],[0,0,3,0,10034],
    [4,0,-2,0,8548],[2,1,-1,0,-7888],[2,1,0,0,-6766],[1,0,-1,0,-5163],[1,1,0,0,4987],[2,-1,1,0,4036],
    [2,0,2,0,3994],[4,0,0,0,3861],[2,0,-3,0,3665],[0,1,-2,0,-2689],[2,0,-1,2,-2602],[2,-1,-2,0,2390],
    [1,0,1,0,-2348],[2,-2,0,0,2236],[0,1,2,0,-2120],[0,2,0,0,-2069],[2,-2,-1,0,2048],[2,0,1,-2,-1773],
    [2,0,0,2,-1595],[4,-1,-1,0,1215],[0,0,2,2,-1110],[3,0,-1,0,-892],[2,1,1,0,-810],[4,-1,-2,0,759]
  ];
  function phase(t){
    const U=(t/day-10957.5+69.184/86400)/36525,V=U*U;
    const L=218.3164477+481267.88123421*U-.0015786*V+V*U/538841;
    const D=297.8501921+445267.1114034*U-.0018819*V+V*U/545868;
    const M=357.5291092+35999.0502909*U-.0001536*V;
    const P=134.9633964+477198.8675055*U+.0087414*V+V*U/69699;
    const F=93.272095+483202.0175233*U-.0036539*V-V*U/3526000;
    const E=1-.002516*U-.0000074*V;
    let s=3958*sin(119.75+131.849*U)+1962*sin(L-F)+318*sin(53.09+479264.29*U);
    for(const [d,m,p,f,c] of terms)s+=c*(E**Math.abs(m))*sin(d*D+m*M+p*P+f*F);
    const sol=280.46646+36000.76983*U+.0003032*V+(1.914602-.004817*U-.000014*V)*sin(M)
       +(.019993-.000101*U)*sin(2*M)+.000289*sin(3*M)-.00569;
    const deg=mod(L+s*1e-6-sol,360);
    const near=Math.round(deg/90)*90;
    const idx=Math.abs(deg-near)<6?(near/45)%8:Math.floor(deg/90)*2+1;
    const beta=5.128*sin(F)+.281*sin(P+F)+.278*sin(P-F)+.173*sin(2*D-F);
    const elongation=Math.acos(Math.max(-1,Math.min(1,Math.cos(beta*rad)*Math.cos(deg*rad))));
    const incidence=Math.atan2(Math.sin(elongation),.00257-Math.cos(elongation));
    return {deg,angle:deg*rad,lit:(1+Math.cos(incidence))*50,name:names[idx]};
  }
  // Refine geocentric lunar quarter times around the predicted synodic month.
  function quarter(t,target,direction=1){
    const diff=mod((target-phase(t).deg)*direction,360);
    let estimate=t+direction*(diff<.000001?360:diff)*day*29.530588853/360;
    for(let i=0;i<9;i++){
      const residual=wrap(phase(estimate).deg-target);
      if(Math.abs(residual)<.00001)break;
      estimate-=residual/12.19*day;
    }
    return Math.round(estimate);
  }
  const vec=([lat,lon])=>[Math.cos(lat*rad)*Math.cos(lon*rad),Math.cos(lat*rad)*Math.sin(lon*rad),Math.sin(lat*rad)];
  function leg(from,to){
    const [lat,lon]=from.map(v=>v*rad),[phi,lambda]=to.map(v=>v*rad);
    const dx=lambda-lon;
    const e=Math.cos(phi)*Math.sin(dx);
    const n=Math.cos(lat)*Math.sin(phi)-Math.sin(lat)*Math.cos(phi)*Math.cos(dx);
    const cos=Math.sin(lat)*Math.sin(phi)+Math.cos(lat)*Math.cos(phi)*Math.cos(dx);
    const arc=Math.atan2(Math.hypot(e,n),cos), km=arc*6371.0088;
    const bearing=mod(Math.atan2(e,n)/rad,360);
    const a=vec(from),b=vec(to);
    let dir=b.map((v,i)=>v-a[i]*cos);
    const len=Math.hypot(...dir);
    dir=len>1e-12?dir.map(v=>v/len):[-Math.sin(lon),Math.cos(lon),0];
    function at(f){
      if(f<=0)return [...from];
      if(f>=1)return [...to];
      const [x,y,z]=a.map((v,i)=>v*Math.cos(arc*f)+dir[i]*Math.sin(arc*f));
      return [Math.atan2(z,Math.hypot(x,y))/rad,Math.atan2(y,x)/rad];
    }
    return {km,at,bearing};
  }
  function route(points){
    const legs=points.slice(1).map((v,i)=>leg(points[i],v));
    const total=legs.reduce((s,l)=>s+l.km,0);
    function at(f){
      let km=total*f;
      for(const l of legs){if(km<=l.km)return l.at(l.km?km/l.km:0);km-=l.km}
      return points.at(-1);
    }
    return {legs,total,at,bearing:legs[0].bearing,direct:leg(points[0],points.at(-1)).km};
  }
  // RFC 7946 uses longitude first. Split paths at the antimeridian for flat maps.
  function geojson(path,codes){
    const lines=[];
    for(const l of path.legs){
      let points=[l.at(0).reverse()];
      for(let i=1;i<=180;i++){
        const [lat,lon]=l.at(i/180);
        const [x,y]=points.at(-1);
        if(Math.abs(x-lon)>180){
          const edge=x<0?-180:180;
          const k=(edge-x)/(lon+2*edge-x);
          const mid=y+(lat-y)*(Number.isFinite(k)?k:.5);
          points.push([edge,mid]);lines.push(points);points=[[-edge,mid]];
        }
        points.push([lon,lat]);
      }
      lines.push(points);
    }
    return {type:'Feature',properties:{airports:codes,distance_km:+path.total.toFixed(3)},geometry:{type:'MultiLineString',coordinates:lines}};
  }
  function trend(a,b){
    const n=a.length,ma=a.reduce((x,y)=>x+y,0)/n,mb=b.reduce((x,y)=>x+y,0)/n;
    let xx=0,xy=0,yy=0;
    for(let i=0;i<n;i++){const x=a[i]-ma,y=b[i]-mb;xx+=x*x;xy+=x*y;yy+=y*y}
    return {slope:xx?xy/xx:0,r:xx&&yy?xy/Math.sqrt(xx*yy):null};
  }
  // In-place radix-2 real-input FFT. The coherent gain of the Hann window
  // is accounted for before converting to a single-sided amplitude spectrum.
  function spectrum(input,rate){
    const n=input.length;
    if(n<4||(n&(n-1))||!Number.isFinite(rate)||rate<=0)throw Error('Use a power-of-two sample window.');
    const a=new Float64Array(n),b=new Float64Array(n);
    let power=0;
    for(let i=0,j=0;i<n;i++){
      const value=input[i];
      power+=value*value;
      a[j]=value*(.5-.5*Math.cos(tau*i/n));
      let bit=n>>1;
      while(j&bit){j^=bit;bit>>=1}
      j^=bit;
    }
    for(let size=2;size<=n;size*=2){
      for(let i=0;i<size/2;i++){
        const c=Math.cos(tau*i/size),s=-Math.sin(tau*i/size);
        for(let j=i;j<n;j+=size){
          const k=j+size/2,re=c*a[k]-s*b[k],im=s*a[k]+c*b[k];
          a[k]=a[j]-re;b[k]=b[j]-im;a[j]+=re;b[j]+=im;
        }
      }
    }
    const bins=Array.from({length:n/2+1},(_,i)=>Math.hypot(a[i],b[i])*(i===0||i===n/2?2:4)/n);
    const peaks=bins.map((v,i)=>i).filter(i=>i&&bins[i]>1e-7&&bins[i]>bins[i-1]&&bins[i]>=(bins[i+1]||0)).sort((x,y)=>bins[y]-bins[x]);
    return {bins,step:rate/n,peaks,rms:Math.sqrt(power/n)};
  }
  function parseEvents(feed){
    const time=feed?.metadata?.generated;
    if(!Number.isFinite(time)||time<946684800000||time>Date.now()+day||!Array.isArray(feed?.features))throw Error('Unexpected seismic feed.');
    const events=[];
    for(const q of feed.features){
      const p=q?.properties;
      if(p?.type!=='earthquake'||!Array.isArray(q?.geometry?.coordinates))continue;
      const [lon,lat,z]=q.geometry.coordinates;
      if(![lon,lat,z,p.time,p.mag].every(Number.isFinite)||Math.abs(lat)>90||Math.abs(lon)>180||p.mag<2.5||p.mag>12||
        !/^[a-zA-Z0-9_-]{1,64}$/.test(q.id)||p.time>time||p.time<time-7*day)continue;
      events.push([q.id,String(p.place||'Unnamed location').slice(0,150),p.time,lat,lon,z,p.mag]);
    }
    if(!events.length)throw Error('No earthquakes in feed.');
    return {events:events.sort((a,b)=>b[2]-a[2]),asof:time};
  }
  function parseKp(rows){
    const pairs=new Map();
    for(const row of rows){
      const tag=String(row?.time_tag||'');
      const t=Date.parse(tag+(/[zZ]|[+-]\d\d:\d\d$/.test(tag)?'':'Z'));
      const k=row?.Kp;
      if(t>946684800000&&t<Date.now()+day&&Number.isFinite(k)&&k>=0&&k<=9)pairs.set(t,k);
    }
    if(pairs.size<2)throw Error('Missing Kp measurements.');
    return [...pairs].sort((a,b)=>a[0]-b[0]);
  }
  return {day,wrap,phase,quarter,leg,route,geojson,trend,spectrum,parseEvents,parseKp,names};
})();
