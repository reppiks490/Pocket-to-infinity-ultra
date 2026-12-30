// Typed, closed bindings to the seven reviewed modules embedded in the page.
// Only points, scalars and dates from the caller cross into those functions.
const measurements=(()=>{
 const requireValue=(ok,reason='Check the bounds and shape of the example.')=>{if(!ok)throw Error(reason)};
 const modules={
   'mapping.local_grid':['mapbox/cheap-ruler'],'mapping.clip_path':['mapbox/lineclip'],
   'mapping.window_queries':['mourner/rbush','mourner/quickselect'],'mapping.label_point':['mapbox/polylabel','mourner/tinyqueue']
 };
 const sun=numerical['mourner/suncalc'];
 const tools={};
 function points(list,n=1){
   requireValue(list.length>=n&&list.every(p=>p.length===2))
 }
 function rect(b){
   requireValue(b.length===4&&b[2]>b[0]&&b[3]>b[1]);
   return {minX:b[0],minY:b[1],maxX:b[2],maxY:b[3]}
 }
 function observer({latitude,longitude}){
   requireValue(Math.abs(latitude)<=90&&Math.abs(longitude)<=180,'Use latitude and east longitude in degrees.')
 }
 tools['mapping.local_grid']=({origin,points:rows})=>{
   points([...rows,origin],2);
   const [lon,lat]=origin;
   observer({latitude:lat,longitude:lon});
   requireValue(Math.abs(lat)<=85);
   const ruler=new numerical['mapbox/cheap-ruler'](lat,'meters');
   const xy=rows.map(([x,y])=>{
     observer({latitude:y,longitude:x});
     let dx=((x-lon+540)%360)-180,dy=y-lat;
     requireValue(Math.abs(dx)<=1&&Math.abs(dy)<=1);
     return [dx*ruler.kx,dy*ruler.ky]
   });
   return {xy,origin,metres_per_degree:[ruler.kx,ruler.ky]}
 };
 tools['mapping.window_queries']=({boxes,windows})=>{
   requireValue(boxes.length*windows.length>0&&boxes.length*windows.length<=18000);
   const tree=new numerical['mourner/rbush']().load(boxes.map((b,i)=>({...rect(b),i})));
   const matches=windows.map(b=>tree.search(rect(b)).map(v=>v.i).sort((a,b)=>a-b));
   return {matches,counts:matches.map(x=>x.length)}
 };
 tools['mapping.clip_path']=({points:rows,box})=>{
   points(rows,2);rect(box);
   const paths=[];
   let length=0;
   for(let i=1;i<rows.length;i++){
     const input=rows.slice(i-1,i+1);
     const pair=numerical['mapbox/lineclip'](input,box)[0];
     if(!pair||pair.length<2)continue;
     const [a,b]=pair,d=Math.hypot(a[0]-b[0],a[1]-b[1]);
     if(!d)continue;
     length+=d;
     const last=paths.at(-1)?.at(-1);
     if(a===input[0]&&last?.[0]===a[0]&&last[1]===a[1])paths.at(-1).push(b);
     else paths.push([a,b])
   }
   return {paths,runs:paths.length,length}
 };
 tools['mapping.label_point']=({ring,precision})=>{
   points(ring,3);
   requireValue(ring.length<=160);
   if(ring[0][0]===ring.at(-1)[0]&&ring[0][1]===ring.at(-1)[1])ring=ring.slice(0,-1);
   const n=ring.length;
   requireValue(n>=3&&new Set(ring.map(p=>p.join(','))).size===n);
   const cross=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
   for(let i=0;i<n;i++)for(let j=i+2;j<n;j++){
     if(i===0&&j===n-1)continue;
     const a=ring[i],b=ring[(i+1)%n],c=ring[j],d=ring[(j+1)%n];
     const overlaps=[0,1].every(k=>Math.max(a[k],b[k])>=Math.min(c[k],d[k])&&Math.max(c[k],d[k])>=Math.min(a[k],b[k]));
     requireValue(!(overlaps&&cross(a,b,c)*cross(a,b,d)<=0&&cross(c,d,a)*cross(c,d,b)<=0),'Use a simple polygon.')
   }
   const xs=ring.map(p=>p[0]),ys=ring.map(p=>p[1]),x=Math.min(...xs),y=Math.min(...ys);
   const scale=Math.max(Math.max(...xs)-x,Math.max(...ys)-y),thickness=Math.min(Math.max(...xs)-x,Math.max(...ys)-y);
   requireValue(precision>0&&precision>=scale/1e6&&precision<thickness&&thickness>=scale/1024,'Check precision and polygon proportions.');
   const p=numerical['mapbox/polylabel']([ring.map(([u,v])=>[(u-x)/scale,(v-y)/scale])],precision/scale);
   requireValue(p.distance>0);
   return {point:[p[0]*scale+x,p[1]*scale+y],clearance:p.distance*scale,error_bound:precision,precision_met:true,probes:p.probes}
 };
 function stamp(value){
   requireValue(/^\d{4}-\d\d-\d\d[T ]\d\d:\d\d(?::\d\d(?:\.\d+)?)?(?:Z|[+-]\d\d:\d\d)$/.test(value),'Enter date and time with a UTC offset.');
   const d=new Date(value);
   const day=value.slice(0,10);
   requireValue(Number.isFinite(+d)&&Number(day.slice(0,4))>=1950&&Number(day.slice(0,4))<=2050&&new Date(day+'T00:00Z').toISOString().startsWith(day));
   return d
 }
 function civil(a){
   observer(a);
   const zone=a.offset_minutes??0;
   requireValue(zone>=-720&&zone<=840);
   const start=stamp(a.day+'T00:00:00Z').valueOf()-zone*60000;
   const date=m=>new Date(start+m*60000);
   const pad=v=>String(v).padStart(2,'0');
   const offset=(zone<0?'-':'+')+pad(Math.floor(Math.abs(zone)/60))+':'+pad(Math.abs(zone)%60);
   const local=m=>date(m+zone).toISOString().slice(0,19)+offset;
   const position=m=>sun.getPosition(date(m),a.latitude,a.longitude);
   return {date,local,position,zone}
 }
 function solar(a,d){return sun.getPosition(d,a.latitude,a.longitude)}
 tools['sky.sun_position']=a=>{
   observer(a);
   const {altitude,azimuth}=solar(a,stamp(a.timestamp));
   return {altitude_deg:altitude,azimuth_deg:azimuth,above_horizon:altitude>0,model:'Geometric, no atmospheric refraction'}
 };
 tools['sky.moon_position']=a=>{
   observer(a);
   const d=stamp(a.timestamp),p=sun.getMoonPosition(d,a.latitude,a.longitude),illum=sun.getMoonIllumination(d);
   return {altitude_deg:p.altitude,azimuth_deg:p.azimuth,range_km:p.distance,illuminated:illum.fraction,
     phase_turns:illum.phase,waxing:illum.waxing,above_horizon:p.altitude>0}
 };
 tools['sky.lunar_phases']=({timestamp,count=4})=>{
   requireValue(count>=1&&count<=24);
   let t=+stamp(timestamp),events=[];
   const phase=v=>sun.getMoonIllumination(new Date(v)).phase;
   for(let i=0;i<12*count+14&&events.length<count;i++,t+=86400000){
     const first=Math.floor(phase(t)*4),next=Math.floor(phase(t+86400000)*4);
     if(first===next)continue;
     let l=t,r=t+86400000;
     for(let j=0;j<22;j++){
       let m=(l+r)/2;
       if(Math.floor(phase(m)*4)===first)l=m;else r=m
     }
     const utc=new Date((l+r)/2);requireValue(utc.getUTCFullYear()<=2050);
     events.push({phase:['new','first quarter','full','last quarter'][next],utc:utc.toISOString().slice(0,19)+'+00:00'})
   }
   requireValue(events.length===count);
   return {events,accuracy:'Approximate phase times. Use a professional ephemeris for precise timing.'}
 };
 function crossings(a,threshold,moon=false){
   const {date,local,position}=civil(a);
   const above=m=>(moon?sun.getMoonPosition(date(m),a.latitude,a.longitude):position(m)).altitude>=threshold;
   let active=above(0),begin=0,minutes=0;
   const crossings=[],intervals=[];
   for(let i=5;i<=1440;i+=5){
     if(above(i)===active)continue;
     let l=i-5,r=i;
     for(let j=0;j<16;j++){const m=(l+r)/2;if(above(m)===active)l=m;else r=m}
     const cut=(l+r)/2;
     crossings.push({direction:active?'fall':'rise',time:local(cut)});
     if(active){intervals.push([local(begin),local(cut)]);minutes+=cut-begin}else begin=cut;
     active=!active
   }
   if(active){intervals.push([local(begin),local(1440)]);minutes+=1440-begin}
   return {crossings,intervals,minutes_above:minutes,state:crossings.length?'crossings':active?'always_above':'always_below'}
 }
 tools['sky.daylight']=a=>({sun:crossings(a,-.833),civil:crossings(a,-6),nautical:crossings(a,-12),
   astronomical:crossings(a,-18),method:'Fixed offset, level horizon, 5-minute brackets. Brief grazing events can be missed.'});
 tools['sky.moon_windows']=a=>crossings(a,-.83,true);
 tools['sky.photo_schedule']=a=>{
   const {local,position,zone}=civil(a),windows=[],minimum=a.minimum_deg??0;
   requireValue(minimum>=0&&minimum<=85);
   for(let i=0;i<=1440;i++){
     const p=position(i),h=p.altitude,label=h<-6?'night':h<-4?'blue':h<=6?'golden':'daylight';
     if(windows.at(-1)?.light!==label||i===1440){
       if(windows.length)windows.at(-1).end=local(i);
       if(i===1440)break;
       windows.push({light:label,start:local(i),bearing_deg:p.azimuth,unobstructed_minutes:0})
     }
     if(h>=minimum)windows.at(-1).unobstructed_minutes++
   }
   return {windows,sample_minutes:1,offset_minutes:zone}
 };
 const rad=Math.PI/180;
 tools['sky.shadows']=a=>{
   observer(a);requireValue(a.height_m>0&&a.timestamps.length);
   const shadows=a.timestamps.map(s=>{
     const p=solar(a,stamp(s));
     if(p.altitude<=0)return null;
     const h=a.height_m/Math.tan(p.altitude*rad),b=p.azimuth*rad;
     return {length_m:h,bearing_deg:(180+p.azimuth)%360,east_m:-h*Math.sin(b),north_m:-h*Math.cos(b)}
   });
   return {shadows,lit_count:shadows.filter(Boolean).length,assumption:'Level ground with no obstruction'}
 };
 tools['sky.array_exposure']=a=>{
   const {position}=civil(a);
   requireValue(a.tilts.length>0&&Math.min(...a.tilts)>=0&&Math.max(...a.tilts)<=90&&a.azimuth>=0&&a.azimuth<=360);
   const samples=Array.from({length:288},(_,i)=>position(5*(i+.5))).filter(x=>x.altitude>0);
   const hours=a.tilts.map(t=>samples.reduce((v,p)=>v+Math.max(0,Math.sin(p.altitude*rad)*Math.cos(t*rad)+
     Math.cos(p.altitude*rad)*Math.cos((p.azimuth-a.azimuth)*rad)*Math.sin(t*rad)),0)/12);
   return {hours,best_tilt:samples.length?a.tilts[hours.indexOf(Math.max(...hours))]:null,model:'Idealized projection only. Weather, shading and equipment efficiency excluded.'}
 };
 for(const k in tools)if(k.startsWith('sky.'))modules[k]=['mourner/suncalc'];
 return {tools,modules}
})();

