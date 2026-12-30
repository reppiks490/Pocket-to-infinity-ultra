'use strict';
const Missions=(()=>{
  const S=Science,day=S.day;
  const list=[
    {id:'earth',title:'Earth Pulse',summary:'Turn the globe to follow a week of earthquakes. Select a point to see what happened below the surface.',badge:'USGS · Seismic activity',tone:'#7be6ff',icon:'globe'},
    {id:'solar',title:'Solar Watch',summary:'Compare the Sun in two wavelengths and track changes in Earth’s magnetic field every three hours.',badge:'NOAA + NASA · Space weather',tone:'#ffc276',icon:'bolt'},
    {id:'moon',title:'Lunar Cycle',summary:'Move through a lunar month, see the terminator shift and find the next full Moon.',badge:'Orbital geometry · Moon phases',tone:'#d3d8ff',icon:'orbit'},
    {id:'flight',title:'Flight Paths',summary:'Connect airports around the world. Trace the shortest route over a sphere and see what a stop adds.',badge:'OurAirports · Great circles',tone:'#ffc695',icon:'route'},
    {id:'climate',title:'Climate Lens',summary:'Compare global temperature anomalies with atmospheric carbon dioxide, year by year.',badge:'NASA GISS + NOAA · Climate',tone:'#7ce7dd',icon:'graph'},
    {id:'signal',title:'Signal Lab',summary:'Mix two frequencies and find their peaks. Bring your own audio to inspect a slice of its spectrum.',badge:'Local analysis · Sound',tone:'#d5acff',icon:'sound'}
  ];
  const airportByCode=new Map(OBS.airports.map(a=>[a[0],a]));
  const today=()=>Math.floor(Date.now()/day)*day+day/2;
  const initial={
    earth:{span:7,min:2.5,sort:'largest',search:'',selected:null,center:{...Sphere.earth},feed:OBS.quakes,check:0,status:'Snapshot'},
    solar:{span:7,band:171,index:-1,feed:OBS.kp,check:0,status:'Snapshot'},
    moon:{time:today(),base:today(),center:{...Sphere.moon}},
    flight:{from:'SFO',to:'HND',via:'',speed:880,fraction:.5,center:null},
    climate:{start:OBS.climate[0][0],end:OBS.climate.at(-1)[0],focus:null,smooth:false},
    signal:{a:120,b:360,mix:35,clip:null,name:'',rate:4096,time:0,focus:null}
  };
  const earthEvents=()=>{
    const s=initial.earth,q=s.search.trim().toLocaleLowerCase();
    const out=s.feed.events.filter(x=>x[2]>=s.feed.asof-s.span*day&&x[6]>=s.min&&(!q||x[1].toLocaleLowerCase().includes(q)));
    if(s.sort==='largest')out.sort((a,b)=>b[6]-a[6]);
    if(s.sort==='deepest')out.sort((a,b)=>b[5]-a[5]);
    return out;
  };
  const solarRecords=()=>{const s=initial.solar;return s.feed.filter(x=>x[0]>s.feed.at(-1)[0]-s.span*day)};
  const climateRecords=()=>OBS.climate.filter(x=>x[0]>=initial.climate.start&&x[0]<=initial.climate.end);
  const flightPath=()=>{
    const s=initial.flight,places=[s.from,s.via,s.to].filter(Boolean).map(code=>airportByCode.get(code));
    return {...S.route(places.map(row=>row.slice(3,5))),places};
  };
  function signalValues(){
    const {a,b,mix,clip,name,rate,time}=initial.signal;
    const n=1024;
    const samples=clip?clip.slice(Math.round(time*rate),Math.round(time*rate)+n):Float32Array.from({length:n},(_,i)=>{
      const angle=i*2*Math.PI/rate;
      return (1-mix/100)*Math.sin(angle*a)+mix/100*Math.sin(angle*b);
    });
    return {...S.spectrum(samples,rate),rate,samples,name:name||'Two sine waves'};
  }
  function data(id){
    const s=initial[id],utc=ms=>new Date(ms).toISOString();
    if(!s)return null;
    if(id==='earth'){
      const rows=earthEvents().sort((a,b)=>a[2]-b[2]).slice(-512).map(([id,place,t,lat,lon,depth,magnitude])=>({time:utc(t),magnitude,depth_km:depth,lat,lon,place}));
      return {name:'Earthquake magnitudes',rows,source:'USGS M2.5+ · '+utc(s.feed.asof),primary:'magnitude',secondary:'depth_km'};
    }
    if(id==='solar'){
      const rows=solarRecords().map(([t,kp])=>({time:utc(t),kp,hours:(t-s.feed[0][0])/3600000}));
      return {name:'Geomagnetic activity',rows,source:'NOAA SWPC · '+rows.at(-1).time,primary:'kp',secondary:'hours'};
    }
    if(id==='moon'){
      const rows=Array.from({length:31},(_,i)=>{
        const t=s.time+i*day,m=S.phase(t);
        return {date:utc(t).slice(0,10),day:i,illumination_pct:+m.lit.toFixed(3),phase_deg:+m.deg.toFixed(3)};
      });
      return {name:'Moon illumination',rows,source:'Lunar phase model · '+rows[0].date+' · 12 UTC',primary:'illumination_pct',secondary:'day'};
    }
    if(id==='flight'){
      const p=flightPath();
      const rows=Array.from({length:101},(_,i)=>{
        const [lat,lon]=p.at(i/100);
        return {km:+(p.total*i/100).toFixed(2),latitude:+lat.toFixed(5),longitude:+lon.toFixed(5),minutes:+(p.total*i*.6/s.speed).toFixed(2)};
      });
      return {name:p.places.map(x=>x[0]).join(' → '),rows,source:'OurAirports · great-circle model · '+s.speed+' km/h',primary:'latitude',secondary:'km'};
    }
    if(id==='climate'){
      const rows=climateRecords().map(([year,temp,co2])=>({year,temperature_C:temp,co2_ppm:co2}));
      return {name:'Temperature and CO₂',rows,source:'NASA GISTEMP v4 + NOAA GML / Scripps · '+s.start+'–'+s.end,primary:'temperature_C',secondary:'co2_ppm'};
    }
    const sig=signalValues();
    const rows=sig.bins.slice(1).map((amplitude,i)=>({frequency_Hz:+((i+1)*sig.step).toFixed(4),amplitude:+amplitude.toPrecision(7)}));
    return {name:'Frequency spectrum',rows,source:'FFT · '+(s.clip?'local audio at '+s.time.toFixed(2)+' s':'two sine waves')+' · '+s.rate+' Hz',primary:'amplitude',secondary:'frequency_Hz'};
  }
  const wrap=(cls,...children)=>{const d=text('div',null,'mx-'+cls);d.append(...children);return d};
  const txt=(value,cls='muted',tag='span')=>text(tag,value,'mx-'+cls);
  const press=(b,yes)=>b.setAttribute('aria-pressed',String(yes));
  function iconBtn(label,fn,name,cls='circle glass'){
    const b=button('',fn,name,cls);b.setAttribute('aria-label',label);b.title=label;return b;
  }
  const note=content=>txt(content,'note','p');
  const badge=(content,name)=>{const b=txt(content,'badge');b.prepend(icon(name));return b};
  const markDate=(ms,year=false)=>new Date(ms).toLocaleDateString('en-US',{timeZone:'UTC',month:'short',day:'numeric',...(year?{year:'numeric'}:{})});
  const stamp=ms=>markDate(ms,true)+' · '+new Date(ms).toISOString().slice(11,16)+' UTC';
  const heading=(value,tag='h2')=>txt(value,'heading',tag);
  const signed=(n,d=2)=>(n>0?'+':'')+n.toFixed(d);
  function postFile(value,type,name){
    const url=URL.createObjectURL(new Blob([value],{type}));
    const a=text('a');a.href=url;a.download=name;document.body.append(a);a.click();a.remove();
    setTimeout(()=>URL.revokeObjectURL(url),20000);
  }
  function exportCSV(rows,id){
    if(!rows.length)return notify('No rows to export');
    const keys=Object.keys(rows[0]);
    const quote=v=>typeof v==='number'?String(v):'"'+String(v).replace(/^[=\-+@\t\r]/,"'$&").replaceAll('"','""')+'"';
    const csv=[keys.join(','),...rows.map(r=>keys.map(k=>quote(r[k])).join(','))].join('\r\n');
    postFile(csv,'text/csv;charset=utf-8','Pocket-'+id+'.csv');
  }
  function metrics(parent,...items){
    parent.replaceChildren(...items.map(([value,label])=>wrap('metric',txt(value,'number','strong'),txt(label,'caption'))));
  }
  function segments(name,choices,current,change){
    const el=wrap('segments');el.setAttribute('role','group');el.setAttribute('aria-label',name);
    for(const [v,label] of choices){
      const b=button(label,()=>{for(const other of el.children)press(other,other===b);change(v)},null,'mx-segment');
      press(b,v===current);el.append(b);
    }
    return el;
  }
  function field(name,input){
    const label=text('label',null,'mx-field');
    label.append(txt(name,'caption'),input);return label;
  }
  function range(label,lo,hi,step,initialValue,change,fmt=String){
    const i=text('input'),v=txt(fmt(initialValue),'readout','output');
    i.type='range';i.min=lo;i.max=hi;i.step=step;i.value=initialValue;
    i.setAttribute('aria-label',label);
    const set=x=>{i.value=x;v.textContent=fmt(Number(i.value));i.setAttribute('aria-valuetext',v.textContent)};
    i.oninput=()=>{set(i.value);change(Number(i.value))};set(initialValue);
    return {el:wrap('slider',wrap('between',txt(label,'caption'),v),i),input:i,set};
  }
  function selectField(name,entries,value,change){
    const s=text('select');for(const [v,label] of entries)s.add(new Option(label,v));s.value=value;
    s.onchange=()=>change(s.value);return field(name,s);
  }
  function sources(meta,...refs){
    return wrap('sources',note(meta),wrap('links',...refs.map(([label,url])=>link(label,url,'link','mx-link'))));
  }
  const photo=key=>asset('assets/sky/'+key+'.webp');
  let current=null,paused=false;
  const clean=cb=>current.disposers.push(cb);
  function pause(suspended){
    paused=!!suspended;
    const c=current;
    if(c){c.root.classList.toggle('mx-paused',paused);c.animate?.()}
  }
  function close(){
    if(!current)return;
    const c=current;current=null;
    c.disposers.forEach(cb=>cb());
    c.root.replaceChildren();
  }
  function responsive(node,paint){
    let frame=0;
    const changed=()=>{if(!frame)frame=requestAnimationFrame(()=>{frame=0;if(node.isConnected)paint()})};
    const obs=new ResizeObserver(changed);obs.observe(node);changed();
    clean(()=>{obs.disconnect();cancelAnimationFrame(frame)});
    return changed;
  }
  const textures=new Map();
  function loadMap(key){
    if(!textures.has(key))textures.set(key,(async()=>{
      const img=new Image();img.src=photo(key);await img.decode();
      const c=text('canvas');c.width=img.naturalWidth;c.height=img.naturalHeight;
      const ctx=c.getContext('2d');ctx.drawImage(img,0,0);
      const pixels=ctx.getImageData(0,0,c.width,c.height);c.width=1;return pixels;
    })().catch(e=>{textures.delete(key);throw e}));
    return textures.get(key);
  }
  function fitCanvas(canvas,ratio=2){
    const w=canvas.clientWidth,h=canvas.clientHeight;
    const scale=Math.min(ratio,devicePixelRatio||1);
    if(!w||!h)return null;
    const W=Math.round(w*scale),H=Math.round(h*scale);
    if(canvas.width!==W||canvas.height!==H){canvas.width=W;canvas.height=H}
    const ctx=canvas.getContext('2d');ctx.setTransform(W/w,0,0,H/h,0,0);ctx.clearRect(0,0,w,h);
    return {ctx,w,h};
  }
  // The raster sphere and every annotation share the same observer rotation.
  function globe(c,{overlay,reset,phase,pick}){
    const {s,stage}=c,lunar=c.id==='moon';
    const disk=wrap('disk'),fallback=new Image(),terrain=text('canvas',null,'mx-terrain');
    const ink=text('canvas',null,'mx-ink'),pointer=wrap('pointer'),label=wrap('tag');
    fallback.alt='';fallback.draggable=false;
    if(!lunar)fallback.src=photo('earth');else fallback.hidden=true;
    disk.append(fallback,terrain,ink,pointer,label);
    disk.tabIndex=0;disk.setAttribute('role','group');
    disk.setAttribute('aria-label',(lunar?'Moon':'Earth')+'. Drag or use arrow keys to rotate. Home restores the view.');
    const hint=wrap('hint',icon('drag'),txt('Drag to rotate'));
    const resetBtn=iconBtn('Recenter globe',()=>{s.center=reset();refresh()},'target','mx-globe-button');
    const bar=wrap('globebar',hint,resetBtn);
    stage.append(disk,bar);stage.classList.add('mx-globe');
    let maps=null,down=null,dragging=false,key='',drawFrame=0,finish=0,failed=false,targets=[];
    const media=lunar?['moon']:['day','night','cloud','ocean'];
    function render(quick){
      drawFrame=0;
      if(c!==current||!disk.clientWidth)return;
      const angle=phase?.();
      const centered=!lunar&&s.center.lon===Sphere.earth.lon&&s.center.lat===Sphere.earth.lat;
      const dim=quick?214:Math.round(Math.min(lunar?860:920,disk.clientWidth*Math.max(1.4,Math.min(2,devicePixelRatio||1))));
      const newKey=[dim,s.center.lon,s.center.lat,angle].join('/');
      if(centered){terrain.hidden=true;fallback.hidden=false;key=''}
      else if(maps&&newKey!==key){
        if(terrain.width!==dim){terrain.width=dim;terrain.height=dim}
        const ctx=terrain.getContext('2d');
        const pixels=ctx.createImageData(dim,dim);
        Sphere.draw(pixels.data,dim,maps,s.center,angle);
        ctx.putImageData(pixels,0,0);terrain.hidden=false;fallback.hidden=true;key=newKey;
      }
      pointer.hidden=label.hidden=true;targets=[];
      if(!overlay||(!maps&&!centered))return;
      const box=fitCanvas(ink);if(!box)return;
      const {ctx,w}=box,r=w/2;
      const project=(lat,lon)=>{const [x,y,z]=Sphere.project(lat,lon,s.center);return [r*(1+x),r*(1-y),z]};
      const tag=(x,y,str)=>{
        pointer.hidden=false;label.hidden=false;
        pointer.style.left=x+'px';pointer.style.top=y+'px';
        label.textContent=str;
        const shift=x>r?1:-1;
        const left=clamp(x+shift*.13*w-label.offsetWidth*(shift===1?0:1),-.075*w,w*1.075-label.offsetWidth);
        const top=clamp(y+(y>.75*w?-1:1)*Math.max(33,w*.11)-label.offsetHeight/2,8,w-label.offsetHeight-8);
        label.style.left=left+'px';label.style.top=top+'px';
        ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(left+label.offsetWidth/2,top+label.offsetHeight/2);
        ctx.strokeStyle='#edfbffd4';ctx.lineWidth=1;ctx.stroke();
      };
      overlay({ctx,w,r,project,tag,targets,quick});
    }
    function refresh(quick=false){
      if(drawFrame)cancelAnimationFrame(drawFrame);clearTimeout(finish);
      drawFrame=requestAnimationFrame(()=>render(quick));
      if(quick)finish=setTimeout(()=>refresh(),155);
    }
    responsive(disk,()=>refresh());
    clean(()=>{clearTimeout(finish);cancelAnimationFrame(drawFrame)});
    Promise.all(media.map(loadMap)).then(images=>{
      if(c!==current)return;
      maps=Object.fromEntries(media.map((name,i)=>[name,images[i]]));refresh();
    }).catch(()=>{
      if(c!==current)return;
      failed=true;resetBtn.disabled=true;
      bar.replaceChildren(note('Texture unavailable. Reopen to retry.'));
    });
    disk.onpointerdown=e=>{
      if(failed||!e.isPrimary||e.button!==0)return;
      disk.setPointerCapture(e.pointerId);dragging=false;
      down={x:e.clientX,y:e.clientY,...s.center};
      disk.classList.add('mx-grabbing');
    };
    disk.onpointermove=e=>{
      if(!e.isPrimary)return;
      const rect=disk.getBoundingClientRect();
      if(!down){
        disk.style.cursor=pick&&targets.some(p=>Math.hypot(p.x-e.clientX+rect.left,p.y-e.clientY+rect.top)<10)?'pointer':'grab';return;
      }
      const dx=e.clientX-down.x,dy=e.clientY-down.y;
      if(Math.hypot(dx,dy)>4)dragging=true;
      if(!dragging)return;
      s.center={lon:S.wrap(down.lon-dx*150/rect.width),lat:clamp(down.lat+dy*136/rect.width,-88,88)};
      refresh(true);
    };
    disk.onpointercancel=disk.onlostpointercapture=()=>{if(down)refresh();down=null;disk.classList.remove('mx-grabbing')};
    disk.onpointerup=e=>{
      if(!down||!e.isPrimary)return;
      down=null;disk.classList.remove('mx-grabbing');
      if(dragging){refresh();return}
      if(!pick)return;
      const rect=disk.getBoundingClientRect();
      let best=null,dist=e.pointerType==='touch'?18:11;
      for(const p of targets){
        const d=Math.hypot(p.x-e.clientX+rect.left,p.y-e.clientY+rect.top);
        if(d<dist){best=p;dist=d}
      }
      if(best)pick(best.value);
    };
    disk.onkeydown=e=>{
      if(failed||!['ArrowUp','ArrowDown','ArrowLeft','ArrowRight','Home'].includes(e.key))return;
      e.preventDefault();e.stopPropagation();
      const d=e.shiftKey?25:8;
      if(e.key==='Home')s.center=reset();
      else s.center={lon:S.wrap(s.center.lon+(e.key==='ArrowRight'?d:e.key==='ArrowLeft'?-d:0)),lat:clamp(s.center.lat+(e.key==='ArrowUp'?d:e.key==='ArrowDown'?-d:0),-88,88)};
      refresh(true);
    };
    return refresh;
  }
  function pulseOverlay(events,selected,{ctx,r,project,targets,tag,quick}){
    let active=null;
    for(let i=events.length-1;i>=0;i--){
      const row=events[i],[x,y,z]=project(row[3],row[4]);
      if(z<.002)continue;
      targets.push({x,y,value:row});
      const size=Math.max(1.6,r/103)*(row[6]<3.5?.8:row[6]<4.5?1.24:row[6]<5?1.8:2.45);
      const color=row[6]<3.5?'#ffe8a8':row[6]<4.5?'#ffb45f':'#ff7947';
      ctx.globalAlpha=clamp(.54+z,.66,1);
      if(!quick&&row[6]>=4.5){
        const glow=ctx.createRadialGradient(x,y,0,x,y,size*4.8);
        glow.addColorStop(0,'#ff9b49d9');glow.addColorStop(.4,'#ff532880');glow.addColorStop(1,'#ff552400');
        ctx.fillStyle=glow;ctx.fillRect(x-size*5,y-size*5,size*10,size*10);
      }
      ctx.beginPath();ctx.arc(x,y,size,0,Math.PI*2);ctx.fillStyle=color;ctx.fill();
      ctx.strokeStyle='#ffedb7';ctx.lineWidth=.7;ctx.stroke();
      if(row[6]>=4.9){
        ctx.beginPath();ctx.arc(x,y,size*1.95,0,Math.PI*2);ctx.strokeStyle='#ffc78cba';ctx.stroke();
      }
      if(selected===row)active=[x,y];
    }
    ctx.globalAlpha=1;
    if(active&&!quick){
      const place=selected[1].split(', ').at(-1).replace(/^.*? of /,'');
      tag(...active,'M '+selected[6].toFixed(1)+'  ·  '+place);
    }
  }
  function pathOverlay(path,f,{ctx,r,project,targets,tag,quick}){
    function line(l,col,dashes,width){
      ctx.beginPath();let prev=false;
      for(let i=0;i<=128;i++){
        const [x,y,z]=project(...l.at(i/128));
        if(z<=0){prev=false;continue}
        if(prev)ctx.lineTo(x,y);else ctx.moveTo(x,y);prev=true;
        targets.push({x,y,value:i/128});
      }
      ctx.lineWidth=width;ctx.strokeStyle=col;ctx.setLineDash(dashes);ctx.stroke();ctx.setLineDash([]);
    }
    if(path.legs.length>1){
      const direct=S.leg(path.places[0].slice(3,5),path.places.at(-1).slice(3,5));
      line(direct,'#dfedffa8',[4,4],1.4);targets.length=0;
    }
    ctx.shadowBlur=quick?0:9;ctx.shadowColor='#ffb058';
    for(const l of path.legs){line(l,'#fd9938a8',[],5);line(l,'#ffe8b2',[],2.5)}
    targets.length=0;
    for(let i=0;i<=100;i++){
      const [x,y,z]=project(...path.at(i/100));
      if(z>0)targets.push({x,y,value:i/100});
    }
    ctx.shadowColor='transparent';ctx.shadowBlur=0;
    for(const row of path.places){
      const [x,y,z]=project(row[3],row[4]);if(z<=0)continue;
      ctx.beginPath();ctx.arc(x,y,5,0,2*Math.PI);ctx.fillStyle='#fff9ed';ctx.fill();
      ctx.lineWidth=2;ctx.strokeStyle='#ff9445';ctx.stroke();
      const dx=clamp(x,22,r*2-22),dy=clamp(y-23,14,r*2-14);
      ctx.fillStyle='#080d1eea';ctx.beginPath();
      ctx.roundRect(dx-21,dy-11,42,22,7);ctx.fill();ctx.fillStyle='#fff';
      ctx.font='600 12px Inter, sans-serif';ctx.textAlign='center';ctx.fillText(row[0],dx,dy+4);
    }
    const [x,y,z]=project(...path.at(f));
    if(z>0){
      const a=project(...path.at(Math.max(0,f-.002))),b=project(...path.at(Math.min(1,f+.002)));
      ctx.save();ctx.translate(x,y);ctx.rotate(Math.atan2(b[1]-a[1],b[0]-a[0]));
      ctx.beginPath();
      for(const [a,b] of [[14,0],[9,2.5],[3,2.5],[-3,13],[-6,13],[-3,2.5],[-9,2.5],[-12,5],[-13,4],[-11,0],[-13,-4],[-12,-5],[-9,-2.5],[-3,-2.5],[-6,-13],[-3,-13],[3,-2.5],[9,-2.5]])ctx.lineTo(a,b);
      ctx.closePath();ctx.strokeStyle='#151c36';ctx.lineWidth=1.4;ctx.stroke();ctx.fillStyle='white';ctx.fill();ctx.restore();
    }
  }
  // Shared keyboard + pointer chart. Each series has its own explicitly labeled scale.
  function chart(parent,descriptor){
    const canvas=text('canvas',null,'mx-plot'),tooltip=txt('','tip','output'),box=wrap('plotbox',canvas,tooltip);
    parent.append(box);
    canvas.tabIndex=0;canvas.setAttribute('role','slider');
    const {title}=descriptor();
    canvas.setAttribute('aria-label',title);
    let first=0,last=1,length=1,selected=0;
    function paint(){
      const rect=fitCanvas(canvas);
      if(!rect)return;
      const {ctx,w,h}=rect,d=descriptor(),{series,labels,index,tick,readout,highlight}=d;
      length=labels.length;selected=clamp(index<0?length-1:index,0,length-1);
      const value=readout(selected);
      canvas.setAttribute('aria-valuemin','1');canvas.setAttribute('aria-valuemax',length);
      canvas.setAttribute('aria-valuenow',selected+1);canvas.setAttribute('aria-valuetext',value);
      tooltip.textContent=value;
      const left=40,right=w-(series.length>1?39:13),top=51,bottom=h-28;
      first=left;last=right;
      const x=i=>left+(right-left)*(length<=1?.5:i/(length-1));
      ctx.font='500 11px Inter, sans-serif';
      ctx.lineWidth=1;
      for(let j=0;j<=4;j++){
        const row=top+(bottom-top)*j/4;
        ctx.beginPath();ctx.moveTo(left,row);ctx.lineTo(right,row);ctx.strokeStyle='#d8e2ff20';ctx.stroke();
      }
      let prev=-Infinity;
      for(let j=0;j<=4;j++){
        const i=Math.round(j*(length-1)/4);const p=x(i),str=tick(i),width=ctx.measureText(str).width;
        const at=clamp(p,width/2+1,w-width/2-1);
        if(at-width/2<prev+8)continue;
        ctx.fillStyle='#adb9d5';ctx.textAlign='center';ctx.fillText(str,at,h-5);prev=at+width/2;
      }
      for(let n=0;n<series.length;n++){
        const a=series[n],{values,color}=a;
        const low=a.min??Math.min(...values),hi=a.max??Math.max(...values);
        const y=v=>bottom-(v-low)/(hi-low||1)*(bottom-top);
        ctx.textAlign=n?'left':'right';ctx.fillStyle=color;
        for(let j=0;j<=4;j++){
          const val=low+(hi-low)*j/4;
          ctx.fillText(a.fmt(val),n?right+7:left-7,y(val)+4);
        }
        if(a.bars){
          const dim=clamp(.65*(right-left)/length,1,24);
          values.forEach((v,i)=>{
            ctx.fillStyle=a.tint?.(v)||color;ctx.globalAlpha=i===selected?1:.72;
            ctx.beginPath();ctx.roundRect(x(i)-dim/2,y(v),dim,Math.max(1,bottom-y(v)),Math.min(3,dim/2));ctx.fill();
          });
          ctx.globalAlpha=1;
        }else{
          ctx.beginPath();
          values.forEach((v,i)=>{if(i===0)ctx.moveTo(x(i),y(v));else ctx.lineTo(x(i),y(v))});
          ctx.lineWidth=2.1;ctx.strokeStyle=color;ctx.lineJoin='round';ctx.shadowColor=color;ctx.shadowBlur=8;ctx.stroke();ctx.shadowBlur=0;
          const area=ctx.createLinearGradient(0,top,0,bottom);
          area.addColorStop(0,color+'38');area.addColorStop(1,color+'01');
          ctx.lineTo(right,bottom);ctx.lineTo(left,bottom);ctx.closePath();ctx.fillStyle=area;ctx.fill();
        }
        if(highlight!=null&&highlight<=hi&&highlight>=low){
          ctx.beginPath();ctx.moveTo(left,y(highlight));ctx.lineTo(right,y(highlight));ctx.setLineDash([4,4]);
          ctx.lineWidth=1;ctx.strokeStyle='#ff9e80aa';ctx.stroke();ctx.setLineDash([]);
        }
        ctx.lineWidth=2;ctx.strokeStyle=color;ctx.fillStyle='#101329';ctx.beginPath();
        ctx.arc(x(selected),y(values[selected]),4.2,0,2*Math.PI);ctx.fill();ctx.stroke();
      }
      ctx.beginPath();ctx.moveTo(x(selected),top-8);ctx.lineTo(x(selected),bottom);
      ctx.strokeStyle='#edf2ff75';ctx.lineWidth=1;ctx.setLineDash([2,4]);ctx.stroke();ctx.setLineDash([]);
    }
    function choose(i){descriptor().change(clamp(i,0,length-1));paint()}
    function point(e){
      const v=e.clientX-canvas.getBoundingClientRect().left;
      choose(Math.round((v-first)/(last-first)*(length-1)));
    }
    canvas.onpointermove=e=>{if(e.pointerType==='mouse'||e.buttons)point(e)};
    canvas.onpointerdown=point;
    canvas.onkeydown=e=>{
      const d=['ArrowLeft','ArrowDown'].includes(e.key)?-1:['ArrowRight','ArrowUp'].includes(e.key)?1:e.key==='Home'?-length:e.key==='End'?length:0;
      if(d){e.preventDefault();e.stopPropagation();choose(selected+d)}
    };
    responsive(canvas,paint);
    return paint;
  }
  function feedControl(c){
    const {id,s}=c,isEarth=id==='earth';
    const status=txt('','freshness'),refresh=button('Refresh',()=>load(true),'reset','mx-link');
    const box=wrap('feed',status,refresh);
    let request=null;
    function updated(){
      const date=isEarth?s.feed.asof:s.feed.at(-1)[0];
      status.textContent=s.status+' · '+stamp(date);
      c.source.textContent=(isEarth?'USGS':'NOAA')+' · '+stamp(date);
    }
    async function load(explicit){
      if(request)return;
      request=new AbortController();
      const timer=setTimeout(()=>request?.abort(),10000);
      refresh.disabled=true;
      status.textContent='Checking '+(isEarth?'USGS':'NOAA')+'…';
      try{
        const res=await fetch(isEarth?OBS.sources.earthquakes:OBS.sources.solar,{cache:'no-store',credentials:'omit',referrerPolicy:'no-referrer',redirect:'error',signal:request.signal});
        if(!res.ok||Number(res.headers.get('content-length'))>8000000)throw Error();
        const reader=res.body?.getReader();if(!reader)throw Error("Missing feed body");
        const decoder=new TextDecoder("utf-8",{fatal:true});let text="",bytes=0;
        try{for(;;){const chunk=await reader.read();if(chunk.done)break;bytes+=chunk.value.byteLength;if(bytes>8000000)throw Error("Feed too large");text+=decoder.decode(chunk.value,{stream:true})}text+=decoder.decode()}finally{try{await reader.cancel()}catch{}}
        const body=JSON.parse(text);
        if(current!==c)return;
        const feed=isEarth?S.parseEvents(body):S.parseKp(body);
        const latest=isEarth?feed.asof:feed.at(-1)[0];
        if(latest<(isEarth?s.feed.asof:s.feed.at(-1)[0]))throw Error();
        s.feed=feed;s.check=Date.now();s.status='Updated';
        if(!isEarth)s.index=-1;
        updated();c.sync();
        if(explicit)notify('Updated from '+(isEarth?'USGS':'NOAA'));
      }catch{
        if(current!==c)return;
        updated();status.textContent='Offline copy · '+stamp(isEarth?s.feed.asof:s.feed.at(-1)[0]);
        if(explicit)notify('Couldn’t reach the source. Using the dated copy.');
      }finally{clearTimeout(timer);request=null;refresh.disabled=false}
    }
    clean(()=>request?.abort());updated();
    // Public feeds refresh only on explicit user action. The dated bundled copy remains visible.
    return box;
  }
  function earth(c){
    const {s,detail,controls,numbers,more,context}=c;
    let rows=earthEvents(),selected=null,limit=30;
    const noteBox=wrap('selected'),found=wrap('events'),count=heading('Earthquakes');
    const query=text('input');query.type='search';query.value=s.search;query.placeholder='Find a region or place';query.setAttribute('aria-label',query.placeholder);
    const moreBtn=button('Show more',()=>{limit+=40;fill()},'plus','mx-link');
    const feed=feedControl(c);
    function select(row,move,scroll){
      s.selected=row[0];selected=row;
      if(move)s.center={lat:clamp(row[3]+7,-85,85),lon:S.wrap(row[4]-10)};
      if(!detail){goMissions('earth',true);return}
      refresh();selection();
      const i=rows.indexOf(row);
      if(i>=limit){limit=i+1;fill()}
      for(const b of found.querySelectorAll('button[data-event]'))press(b,b.dataset.event===s.selected);
      if(scroll&&i>=0)found.scrollTop=Math.max(0,found.children[i].offsetTop-found.clientHeight/3);
    }
    const refresh=globe(c,{overlay:v=>pulseOverlay(rows,selected,v),reset:()=>({...Sphere.earth}),pick:r=>select(r,false,true)});
    function selection(){
      if(!selected){
        noteBox.replaceChildren(note('No events match. Try a wider time span or a lower magnitude.'));return;
      }
      const [id,place,t,lat,lon,z,m]=selected;
      noteBox.replaceChildren(wrap('between',txt('M '+m.toFixed(1),'mag','strong'),link('USGS record','https://earthquake.usgs.gov/earthquakes/eventpage/'+encodeURIComponent(id),'link','mx-link')),
        txt(place,'place','strong'),note(stamp(t)),note(z.toFixed(1)+' km depth · '+Math.abs(lat).toFixed(2)+'°'+(lat<0?'S':'N')+'  '+Math.abs(lon).toFixed(2)+'°'+(lon<0?'W':'E')));
    }
    function fill(){
      const nodes=rows.slice(0,limit).map(row=>{
        const rowBtn=button('',()=>select(row,true,false),null,'mx-event');
        rowBtn.dataset.event=row[0];press(rowBtn,row===selected);
        rowBtn.append(txt(row[6].toFixed(1),'magsmall'),wrap('eventinfo',txt(row[1],'where'),txt(markDate(row[2])+' · '+row[5].toFixed(1)+' km deep','muted')),icon('target'));return rowBtn;
      });
      found.replaceChildren(...nodes);if(!rows.length)found.append(note('No matches'));
      moreBtn.hidden=limit>=rows.length;if(!moreBtn.hidden)found.append(moreBtn);
    }
    c.sync=()=>{
      rows=earthEvents();
      selected=rows.find(q=>q[0]===s.selected)||rows.reduce((m,v)=>!m||v[6]>m[6]?v:m,null);
      if(selected)s.selected=selected[0];
      const peak=rows.reduce((m,v)=>Math.max(m,v[6]),0);
      metrics(numbers,[int(rows.length),'Earthquakes'],[peak?peak.toFixed(1):'—','Peak magnitude'],[s.span===1?'24 h':s.span+' days','Time span']);
      c.enabled(rows.length>0);
      if(detail){selection();count.textContent=int(rows.length)+' events';fill()}
      refresh();
    };
    if(detail){
      const change=()=>{s.selected=null;limit=30;found.scrollTop=0;c.sync()};
      query.oninput=()=>{s.search=query.value;change()};
      controls.append(wrap('fields',
        selectField('Time span',[[7,'7 days'],[3,'3 days'],[1,'24 hours']],s.span,v=>{s.span=+v;change()}),
        selectField('Minimum magnitude',[2.5,3,4,4.5,5,5.5,6].map(v=>[v,'M '+v.toFixed(1)+'+']),s.min,v=>{s.min=+v;change()})));
      context.append(noteBox);
      const table=wrap('panel',wrap('between',count,selectField('Sort', [['largest','Largest'],['recent','Latest'],['deepest','Deepest']],s.sort,v=>{s.sort=v;limit=30;found.scrollTop=0;c.sync()})),query,found);
      const guide=wrap('panel',heading('How to read the globe'),wrap('keyrow',txt('2.5–3.4','tiny'),txt('3.5–4.4','small'),txt('4.5+','big')),
        note('Larger, warmer points mark stronger earthquakes. Pick an event to center the globe on its epicenter. Depth is measured below the surface.'),
        note('Time spans end at the feed timestamp. The map includes USGS events classified as earthquakes. Locations and magnitudes may be revised. The lighting is illustrative.'),
        feed,sources('Studio receives up to 512 matching events in time order, most recent first if the feed exceeds the limit.', ['USGS GeoJSON',OBS.sources.earthquakes]));
      more.append(table,guide);
    }
    c.sync();
  }
  function solar(c){
    const {stage,s,numbers,detail,controls,context,more}=c;
    const image=new Image();image.className='mx-sun';image.draggable=false;
    stage.append(image);stage.classList.add('mx-heliosphere');
    const info=txt('','imageinfo'),band=segments('Extreme ultraviolet wavelength',[[171,'171 Å'],[304,'304 Å']],s.band,v=>{s.band=v;changeImage()});
    stage.append(wrap('sunband',band,info));
    function changeImage(){
      image.src=photo(s.band===171?'sun':'sun304');
      image.alt='Solar Dynamics Observatory · '+s.band+' Å · 28 December 2026';
      info.textContent='NASA SDO · Dec 28, 2026';
    }
    changeImage();
    let rows=solarRecords(),chartUpdate;
    const feed=feedControl(c);
    const title=heading('Planetary Kp index');
    const status=k=>k>=8.67?'Extreme':k>=7.67?'Severe':k>=6.67?'Strong':k>=5.67?'Moderate':k>=4.67?'Minor storm':k>=3.67?'Active':k>=2.67?'Unsettled':'Quiet';
    c.sync=()=>{
      rows=solarRecords();
      const peak=Math.max(...rows.map(x=>x[1]));
      const k=rows.at(-1)[1];
      metrics(numbers,[k.toFixed(2),'Latest Kp'],[peak.toFixed(2),'Peak Kp'],[status(k),'Latest activity']);
      chartUpdate?.();
    };
    if(detail){
      const graph=wrap('kpchart');
      chartUpdate=chart(graph,()=>({
        title:'Kp by three-hour interval',labels:rows,index:s.index,series:[{values:rows.map(x=>x[1]),min:0,max:Math.max(6,Math.ceil(Math.max(...rows.map(x=>x[1])))),bars:true,tint:v=>v>=5?'#ff905c':v>=4?'#ffce67':'#72d9de',color:'#c8e9ff',fmt:v=>String(+v.toFixed(1))}],
        highlight:5,tick:i=>s.span===1?new Date(rows[i][0]).toISOString().slice(11,16):markDate(rows[i][0]),
        readout:i=>markDate(rows[i][0])+' · '+new Date(rows[i][0]).toISOString().slice(11,16)+' UTC   ·   Kp '+rows[i][1].toFixed(2),
        change:i=>{s.index=i}
      }));
      controls.append(wrap('between',title,segments('Time span',[[7,'7 days'],[3,'3 days'],[1,'24 h']],s.span,v=>{s.span=v;s.index=-1;c.sync()})),graph);
      context.append(feed);
      more.append(wrap('panel',heading('Two layers of the Sun'),
        note('171 Å emphasizes plasma in magnetic loops in the low corona. In 304 Å, cooler material in the chromosphere and transition region stands out.'),
        sources('These colorized extreme-ultraviolet images are from December 28, 2026. Refresh updates the Kp observations only.', ['NASA SDO / AIA','https://sdo.gsfc.nasa.gov/data/'])),
        wrap('panel',heading('What Kp measures'),note('NOAA estimates disturbance of Earth’s magnetic field on a 0–9 scale using ground magnetometers. Kp 5 marks the onset of minor geomagnetic storm conditions.'),
        sources('Each bar is a three-hour observation. The index describes conditions on Earth rather than the brightness of the solar images.', ['NOAA SWPC',OBS.sources.solar],['NOAA scales','https://www.swpc.noaa.gov/noaa-scales-explanation'])));
    }
    c.sync();
  }
  function moon(c){
    const {s,detail,numbers,controls,more,context}=c;
    const date=text('input');date.type='date';date.min='1900-01-01';date.max='2100-12-31';date.setAttribute('aria-label','Lunar date, UTC');
    const label=txt('','phase','strong'),timeline=wrap('lunarsteps');
    const from=Date.parse(date.min+'T12:00Z'),to=Date.parse(date.max+'T12:00Z');
    let phase=S.phase(s.time);
    const refresh=globe(c,{phase:()=>phase.angle,reset:()=>({...Sphere.moon})});
    function choose(t,anchor,quick=false){
      if(!Number.isFinite(t))return;
      s.time=clamp(t,from,to);
      if(anchor)s.base=s.time;
      c.sync(quick);
    }
    const slide=range('Move through a lunation',-15,15,1,0,v=>choose(s.base+v*day,false,true),v=>v===0?'Selected date':(v>0?'+':'')+v+' d');
    const back=iconBtn('Previous day',()=>choose(s.time-day,true),'previous','mx-stepday'),next=iconBtn('Next day',()=>choose(s.time+day,true),'next','mx-stepday');
    date.onchange=()=>{if(date.value&&date.validity.valid)choose(Date.parse(date.value+'T12:00Z'),true);else date.value=new Date(s.time).toISOString().slice(0,10)};
    c.sync=(quick=false)=>{
      phase=S.phase(s.time);
      const age=(s.time-S.quarter(s.time,0,-1))/day;
      const full=S.quarter(s.time,180);
      metrics(numbers,[phase.lit.toFixed(1)+'%','Illuminated'],[age.toFixed(1)+' d','Lunar age'],[markDate(full),'Next full Moon']);
      c.source.textContent=markDate(s.time,true)+' · 12:00 UTC · '+phase.name;
      if(detail){
        date.value=new Date(s.time).toISOString().slice(0,10);
        back.disabled=s.time<=from;next.disabled=s.time>=to;
        slide.set((s.time-s.base)/day);label.textContent=phase.name;
        const nodes=[0,90,180,270].map(v=>[v,S.quarter(s.time,v)]).sort((a,b)=>a[1]-b[1]).map(([v,t])=>{
          const noon=Math.floor(t/day)*day+day/2;
          const b=button('',()=>choose(noon,true),null,'mx-lunarstep');b.disabled=noon>to;
          const mini=txt('','minimoon');mini.style.setProperty('--disc',['#13182a','linear-gradient(90deg,#13182a 50%,#e7eafa 50%)','#e7eafa','linear-gradient(90deg,#e7eafa 50%,#13182a 50%)'][v/90]);
          b.append(mini,wrap('eventinfo',txt(S.names[v/45],'where'),txt(stamp(t),'muted')),icon('next'));return b;
        });
        timeline.replaceChildren(...nodes);
      }
      refresh(quick);
    };
    if(detail){
      controls.append(wrap('between',label,button('Today',()=>choose(today(),true),'target','mx-link')),wrap('date',back,date,next),slide.el);
      context.append(note('Drag to explore the Moon’s surface. Recenter for the standard north-up view.'));
      more.append(wrap('panel',heading('Next four phases'),timeline),wrap('panel',heading('Light and shadow'),
        note('The terminator separates lunar day from night. In a north-up view, waxing phases light the right side and waning phases light the left. Rotate the surface to inspect terrain at the same phase.'),
        note('Estimates use periodic solar and lunar longitude terms from Jean Meeus’s Astronomical Algorithms. Dates show 12:00 UTC. Quarter times are approximate, and your local orientation depends on location.'),
        sources('Studio receives 31 daily illumination estimates starting on the selected date.', ['NASA lunar imagery','https://svs.gsfc.nasa.gov/4720/'])));
    }
    c.sync();
  }
  let lookup;
  function airportField(key,label,s,accept){
    const input=text('input');input.autocomplete='off';input.spellcheck=false;
    input.placeholder='Airport, city or IATA';input.setAttribute('role','combobox');input.setAttribute('aria-label',label);
    input.setAttribute('aria-expanded','false');input.setAttribute('aria-autocomplete','list');
    const listBox=wrap('choices');listBox.id='mx-choices-'+key;listBox.hidden=true;listBox.setAttribute('role','listbox');
    input.setAttribute('aria-controls',listBox.id);
    const fieldBox=wrap('airport',field(label,input),listBox);
    const asText=a=>a[0]+' · '+a[1]+', '+a[2];
    const normalized=v=>v.normalize('NFKD').replace(/[\u0300-\u036f]/g,'').toLowerCase().trim();
    if(!lookup)lookup=OBS.airports.map(row=>[row,normalized(row[0]+' '+row[1]+' '+row[2]+' '+row[5]),normalized(row[1])]);
    let options=[],active=0;
    const show=()=>{if(!listBox.hidden)return;input.value=s[key]?asText(airportByCode.get(s[key])):''};
    const closeList=()=>{listBox.hidden=true;input.removeAttribute('aria-activedescendant');input.setAttribute('aria-expanded','false');show()};
    function choose(a){
      if(!a)return;
      if([s.from,s.to,s.via].includes(a[0])&&a[0]!==s[key]){notify('Choose a different airport');return}
      s[key]=a[0];closeList();input.blur();accept();
    }
    function focus(i){
      if(!options.length)return;
      active=clamp(i,0,options.length-1);
      for(const [k,b] of [...listBox.children].entries())b.setAttribute('aria-selected',String(k===active));
      const b=listBox.children[active];input.setAttribute('aria-activedescendant',b.id);
      if(b.offsetTop<listBox.scrollTop)listBox.scrollTop=b.offsetTop;
      if(b.offsetTop+b.offsetHeight>listBox.scrollTop+listBox.clientHeight)listBox.scrollTop=b.offsetTop+b.offsetHeight-listBox.clientHeight;
    }
    function search(q){
      const key=normalized(q);
      const rank=([a,t,city])=>a[0].toLowerCase()===key?0:city===key?1:city.startsWith(key)?2:t.startsWith(key)?3:4;
      options=!key?['JFK','LHR','SIN','DXB','SFO','NRT','LAX','CDG'].map(a=>airportByCode.get(a)).filter(Boolean):
        lookup.filter(([,t])=>t.includes(key)).sort((a,b)=>rank(a)-rank(b)).slice(0,18).map(x=>x[0]);
      listBox.replaceChildren(...options.map((a,i)=>{
        const b=button(asText(a),()=>choose(a),null,'mx-option');b.tabIndex=-1;b.id=listBox.id+'-'+i;b.title=a[5];b.setAttribute('role','option');b.onmousedown=e=>e.preventDefault();return b;
      }));
      if(!options.length){listBox.append(note('No matches'));input.removeAttribute('aria-activedescendant')}
      listBox.hidden=false;input.setAttribute('aria-expanded','true');focus(0);
    }
    input.onfocus=()=>{input.select();search('')};
    input.oninput=()=>search(input.value);
    input.onkeydown=e=>{
      if(e.key==='Escape'){e.stopPropagation();input.blur();closeList();return}
      if(e.key==='Enter'||e.key==='ArrowUp'||e.key==='ArrowDown'){
        e.preventDefault();e.stopPropagation();
        if(e.key==='Enter')choose(options[active]);else focus(active+(e.key==='ArrowUp'?-1:1));
      }
    };
    let timeout;
    fieldBox.onfocusout=e=>{if(!fieldBox.contains(e.relatedTarget))timeout=setTimeout(closeList,100)};
    fieldBox.onfocusin=()=>clearTimeout(timeout);
    clean(()=>clearTimeout(timeout));show();
    return {el:fieldBox,input,show,closeList};
  }
  function flight(c){
    const {s,detail,controls,context,numbers,more}=c;
    let path=flightPath();
    const midpoint=()=>{const [lat,lon]=path.at(.5);return {lat,lon}};
    s.center??=midpoint();
    const track=wrap('track');
    function chooseFraction(value){
      s.fraction=value;
      progress.set(Math.round(value*100));
      const [lat,lon]=path.at(value);
      track.textContent=int(Math.round(path.total*value))+' km · '+Math.abs(lat).toFixed(2)+'°'+(lat<0?'S':'N')+'   '+Math.abs(lon).toFixed(2)+'°'+(lon<0?'W':'E');
      refresh();
    }
    const progress=range('Route position',0,100,1,s.fraction*100,v=>chooseFraction(v/100),v=>v+'%');
    const refresh=globe(c,{overlay:v=>pathOverlay(path,s.fraction,v),reset:midpoint,pick:chooseFraction});
    const routeName=heading('Journey'),legs=wrap('legs'),deviation=note('');
    const updateRoute=()=>{path=flightPath();s.fraction=.5;s.center=midpoint();c.sync()};
    const from=airportField('from','From',s,updateRoute),to=airportField('to','To',s,updateRoute),via=airportField('via','Stop',s,updateRoute);
    const stop=wrap('stop',via.el,iconBtn('Remove stop',()=>{s.via='';via.closeList();updateRoute()},'x','mx-stepday'));
    const stopBtn=button('Add a stop',()=>{stop.hidden=false;stopBtn.hidden=true;via.input.focus()},'plus','mx-link');
    const swap=iconBtn('Reverse route',()=>{[s.from,s.to]=[s.to,s.from];updateRoute()},'shuffle','mx-stepday');
    const speed=range('Cruise speed',300,1100,10,s.speed,v=>{s.speed=v;c.sync()},v=>v+' km/h');
    c.sync=()=>{
      const minutes=Math.round(path.total*60/s.speed);
      const label=path.places.map(v=>v[0]).join(' → ');
      metrics(numbers,[int(Math.round(path.total)),'Kilometers'],[Math.floor(minutes/60)+'h '+minutes%60+'m','Cruise time'],[Math.round(path.bearing)%360+'°','Initial bearing']);
      c.source.textContent=label+' · '+int(OBS.airports.length)+' airports';
      chooseFraction(s.fraction);
      if(detail){
        from.show();to.show();via.show();stop.hidden=!s.via;stopBtn.hidden=!!s.via;
        routeName.textContent=label;
        legs.replaceChildren(...path.legs.map((leg,i)=>wrap('between',txt(path.places[i][0]+' → '+path.places[i+1][0],'where'),txt(int(Math.round(leg.km))+' km','readout'))));
        deviation.textContent=s.via?'The stop adds '+int(Math.round(path.total-path.direct))+' km ('+((path.total/path.direct-1)*100).toFixed(1)+'%). The dashed line shows the direct route.':'Add a stop to compare against the direct great-circle path.';
      }
    };
    if(detail){
      controls.append(wrap('airfields',from.el,swap,to.el),stopBtn,stop,speed.el);
      context.append(progress.el,track);
      more.append(wrap('panel',routeName,legs,deviation,button('Download route',()=>{
        const json=S.geojson(path,path.places.map(a=>a[0]));postFile(JSON.stringify(json),'application/geo+json','Pocket-'+json.properties.airports.join('-')+'.geojson');
      },'download','mx-link')),
      wrap('panel',heading('Following the curve'),note('A great circle gives the shortest path on a sphere. Long routes can bend toward a pole on a flat map. Rotate the globe to see any stops on the far side.'),
      sources('Distances use Earth’s mean radius of 6,371 km. Times assume one steady cruise speed without taxiing, winds, routing or stopovers. Airport pairs may lack scheduled service.', ['OurAirports data',OBS.sources.airports])));
    }
    c.sync();
  }
  function climate(c){
    const {s,stage,detail,controls,context,more,numbers}=c;
    let rows=climateRecords(),temps=[],co2=[],years=[],rangeT=[],rangeC=[];
    const board=wrap('climateboard'),stripes=wrap('stripes');
    const loc=txt('','year','strong');
    const headingRow=wrap('between',txt('Annual observations','caption'),loc);
    const keys=wrap('keyrow',txt('Temperature · °C','temp'),txt('CO₂ · ppm','carbon'));
    stage.append(board);board.append(headingRow,keys);
    const plot=chart(board,()=>({
      title:'Temperature anomaly and CO₂ by year',labels:years,
      index:years.indexOf(s.focus),series:[
        {values:temps,color:'#ffab79',min:rangeT[0],max:rangeT[1],fmt:v=>v.toFixed(1)},
        {values:co2,color:'#6deaeb',min:rangeC[0],max:rangeC[1],fmt:v=>String(Math.round(v))}
      ],
      tick:i=>String(years[i]),readout:i=>years[i]+'   ·   '+signed(temps[i])+' °C   ·   '+co2[i].toFixed(1)+' ppm',
      change:i=>{s.focus=years[i]}
    }));
    board.append(stripes,note('Each stripe shows one year relative to 1951–1980.'));
    const start=range('First year',OBS.climate[0][0],OBS.climate.at(-1)[0]-4,1,s.start,v=>{s.start=v;s.end=Math.max(s.end,v+4);c.sync()});
    const end=range('Last year',OBS.climate[0][0]+4,OBS.climate.at(-1)[0],1,s.end,v=>{s.end=v;s.start=Math.min(s.start,v-4);c.sync()});
    const r=note('');
    c.sync=()=>{
      rows=climateRecords();
      years=rows.map(row=>row[0]);
      const rawT=rows.map(row=>row[1]),rawC=rows.map(row=>row[2]);
      const averages=v=>v.map((_,i)=>{const win=v.slice(Math.max(0,i-4),i+1);return win.reduce((x,y)=>x+y,0)/win.length});
      temps=s.smooth?averages(rawT):rawT;co2=s.smooth?averages(rawC):rawC;
      const lo=Math.min(...temps),hi=Math.max(...temps);
      rangeT=[Math.floor(lo*5-1)/5,Math.ceil(hi*5+1)/5];
      rangeC=[Math.floor((Math.min(...co2)-1)/4)*4,Math.ceil((Math.max(...co2)+1)/4)*4];
      const trend=S.trend(years,rawT),corr=S.trend(rawT,rawC).r;
      metrics(numbers,[signed(10*trend.slope)+'°','°C per decade'],[signed(rawC.at(-1)-rawC[0],1),'CO₂ rise · ppm'],[corr==null?'—':corr.toFixed(2),'Pearson r']);
      c.source.textContent=s.start+'–'+s.end+' · '+rows.length+' paired years';
      headingRow.firstChild.textContent=s.smooth?'5-year trailing mean':'Annual observations';
      loc.textContent=s.start+'–'+s.end;
      start.set(s.start);end.set(s.end);
      stripes.replaceChildren(...rawT.map((v,i)=>{
        const bar=text('span');bar.title=years[i]+' · '+signed(v)+' °C';
        bar.style.background='hsl('+(v<0?211:13)+' 86% '+(82-Math.min(1,Math.abs(v)/(v<0?.35:1.3))*35)+'%)';
        return bar;
      }));
      r.textContent='Pearson r measures linear association between the annual values. Shared trends can raise it. This comparison alone cannot establish cause.';
      plot();
    };
    if(detail){
      controls.append(start.el,end.el,wrap('between',segments('Chart smoothing',[[false,'Annual'],[true,'5-year mean']],s.smooth,v=>{s.smooth=v;c.sync()}),button('All years',()=>{s.start=OBS.climate[0][0];s.end=OBS.climate.at(-1)[0];c.sync()},'reset','mx-link')));
      context.append(note('Inspect the chart with a pointer or arrow keys. The left scale is temperature and the right scale is CO₂.'));
      more.append(wrap('panel',heading('Two records, one timeline'),r,note('Temperature trend is a least-squares fit against year. Metrics, stripes and Studio use raw annual pairs. Smoothing displays the current year and up to four preceding selected years.')),
        wrap('panel',heading('Sources and units'),sources('NASA GISTEMP v4 reports annual global land–ocean anomalies in °C. CO₂ is the mean of 12 monthly Mauna Loa observations in parts per million. Scripps supplied the early record and Maunakea observations cover the 2022–23 eruption interruption.', ['NASA GISTEMP',OBS.sources.temp],['NOAA GML',OBS.sources.co2])));
    }
    c.sync();
  }
  function signal(c){
    const {s,stage,detail,controls,numbers,context,more}=c;
    const board=wrap('signalboard'),wave=text('canvas',null,'mx-wave'),bars=text('canvas',null,'mx-bars'),tip=txt('','signalread','output');
    const image=wrap('wavebox',wave);
    bars.tabIndex=0;bars.setAttribute('role','slider');bars.setAttribute('aria-label','Frequency bin');bars.setAttribute('aria-valuemin','1');bars.setAttribute('aria-valuemax','512');
    wave.setAttribute('aria-label','Waveform of the selected signal');
    board.append(image,wrap('between',txt('Spectrum','caption'),tip),bars);stage.append(board);
    let fft=signalValues(),frame=0,time=0,prev=0;
    function paintWave(){
      const rect=fitCanvas(wave,1.6);if(!rect)return;
      const {ctx,w,h}=rect;
      const samples=fft.samples,n=samples.length;
      const gradient=ctx.createLinearGradient(0,0,w,0);
      gradient.addColorStop(0,'#6197ff');gradient.addColorStop(.4,'#cc79ff');gradient.addColorStop(.75,'#ff89ce');gradient.addColorStop(1,'#ffb892');
      ctx.strokeStyle=gradient;
      for(let layer=11;layer>=0;layer--){
        ctx.beginPath();
        for(let x=0;x<=w;x+=1.75){
          const t=x/w;
          const pos=Math.floor(t*(s.clip?n:Math.min(n,Math.max(14,s.rate*3.75/Math.max(s.a,s.b)) ))+time+layer*.47)%n;
          const amp=Math.sin(t*Math.PI)**.56;
          const y=h*(.49+(.39-layer*.009)*samples[pos]*amp+.012*layer*Math.sin(4*Math.PI*t+time*.025));
          if(x===0)ctx.moveTo(x,y);else ctx.lineTo(x,y);
        }
        ctx.lineWidth=layer?.9:2.5;ctx.globalAlpha=layer?.42-layer*.025:1;
        ctx.shadowColor='#da71ff';ctx.shadowBlur=layer?0:14;ctx.stroke();
      }
      ctx.globalAlpha=1;
    }
    function animate(now){
      frame=0;
      if(c!==current||paused||s.clip)return;
      if(now-prev>42){time=(time+.9)%1024;prev=now;paintWave()}
      frame=requestAnimationFrame(animate);
    }
    c.animate=()=>{cancelAnimationFrame(frame);if(!paused&&!s.clip)frame=requestAnimationFrame(animate)};
    clean(()=>cancelAnimationFrame(frame));
    const paintSpectrum=()=>{
      const rect=fitCanvas(bars);if(!rect)return;
      const {ctx,w,h}=rect,n=fft.bins.length-1;
      const left=6,right=w-6,base=h-28,top=9;
      const max=Math.max(1e-6,...fft.bins.slice(1));
      const x=i=>left+(right-left)*Math.sqrt((i-1)/(n-1));
      const col=ctx.createLinearGradient(0,top,0,base);
      col.addColorStop(0,'#ffd3de');col.addColorStop(.32,'#f594ff');col.addColorStop(1,'#8972db');
      ctx.strokeStyle='#c1ceff22';ctx.lineWidth=1;
      for(let j=0;j<=3;j++){const y=top+(base-top)*j/3;ctx.beginPath();ctx.moveTo(left,y);ctx.lineTo(right,y);ctx.stroke()}
      ctx.fillStyle=col;
      for(let i=1;i<=n;i++){
        const dim=clamp((x(i+1)-x(i))*.7,1.3,6);
        const ht=Math.max(1,(base-top)*fft.bins[i]/max);
        ctx.fillRect(x(i)-dim/2,base-ht,dim,ht);
      }
      const index=s.focus??fft.peaks[0]??1;
      ctx.beginPath();ctx.moveTo(x(index),1);ctx.lineTo(x(index),base);ctx.strokeStyle='#fcf2ffb0';ctx.stroke();
      ctx.beginPath();ctx.arc(x(index),base-(base-top)*fft.bins[index]/max,4,0,Math.PI*2);
      ctx.fillStyle='#ffecfd';ctx.fill();
      ctx.fillStyle='#c3c7df';ctx.font='11px Inter, sans-serif';
      for(const i of [1,32,128,288,512]){
        ctx.textAlign=i===1?'left':i===512?'right':'center';
        ctx.fillText(Math.round(i*fft.step)+' Hz',x(i),h-6);
      }
      tip.textContent=(index*fft.step).toFixed(1)+' Hz · '+fft.bins[index].toFixed(4);
      bars.setAttribute('aria-valuenow',index);bars.setAttribute('aria-valuetext',tip.textContent);
    };
    const set=i=>{s.focus=clamp(i,1,512);paintSpectrum()};
    bars.onpointermove=e=>{if(e.pointerType==='mouse'||e.buttons)bars.onpointerdown(e)};
    bars.onpointerdown=e=>{const rect=bars.getBoundingClientRect();set(1+Math.round(511*clamp((e.clientX-rect.left-6)/(rect.width-12),0,1)**2))};
    bars.onkeydown=e=>{
      if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();e.stopPropagation();set((s.focus??fft.peaks[0]??1)+(e.key==='ArrowLeft'?-1:1)*(e.shiftKey?10:1))}
    };
    responsive(wave,paintWave);responsive(bars,paintSpectrum);
    const peakList=wrap('peaks'),file=text('input'),load=button('Load audio',()=>file.click(),'file','mx-link');
    file.type='file';file.accept='audio/*';file.hidden=true;
    const clear=button('Use two waves',()=>{s.clip=null;s.name='';s.time=0;s.rate=4096;c.sync();c.animate()},'reset','mx-link');
    const fx=v=>v+' Hz';
    const blend=wrap('blend',range('Frequency A',16,1600,4,s.a,v=>{s.a=v;c.sync()},fx).el,
      range('Frequency B',16,1600,4,s.b,v=>{s.b=v;c.sync()},fx).el,
      range('Blend',0,100,1,s.mix,v=>{s.mix=v;c.sync()},v=>(100-v)+'% A · '+v+'% B').el);
    const source=wrap('clip');
    file.onchange=async()=>{
      const selected=file.files[0];if(!selected)return;
      file.value='';load.disabled=true;load.lastChild.textContent='Decoding…';
      let audio;
      try{
        const Backend=window.AudioContext||window.webkitAudioContext;
        if(!Backend)throw Error('Audio decoding is unavailable in this browser.');
        audio=new Backend();
        const buffer=await audio.decodeAudioData(await selected.arrayBuffer());
        if(c!==current)return;
        if(buffer.length<1024)throw Error('Choose a longer clip with at least 1,024 samples.');
        const clip=new Float32Array(buffer.length);
        for(let i=0;i<buffer.numberOfChannels;i++){
          const ch=buffer.getChannelData(i);
          for(let j=0;j<clip.length;j++)clip[j]+=ch[j]/buffer.numberOfChannels;
        }
        s.rate=buffer.sampleRate;s.clip=clip;s.time=0;s.name=selected.name.slice(0,90);c.sync();c.animate();
      }catch(e){if(c===current)notify(e.name==='Error'?e.message:'Couldn’t read this audio. Try WAV or MP3.')}
      finally{load.disabled=false;load.lastChild.textContent='Load audio';if(audio)audio.close().catch(()=>{})}
    };
    function draw(){
      s.focus=null;
      fft=signalValues();
      const first=fft.peaks[0];
      metrics(numbers,[first?(first*fft.step).toFixed(1)+' Hz':'—','Strongest peak'],[fft.rms.toFixed(3),'RMS level'],[+fft.step.toFixed(2)+' Hz','Bin spacing']);
      paintWave();paintSpectrum();
      if(detail){
        const candidates=fft.peaks.slice(0,5).filter(i=>fft.bins[i]>.00005*fft.bins[first]);
        peakList.replaceChildren(...candidates.map(i=>button((i*fft.step).toFixed(1)+' Hz · '+fft.bins[i].toFixed(4),()=>set(i),'target','mx-link')));
        if(!candidates.length)peakList.append(note('No clear peak in this window.'));
      }
    }
    c.sync=()=>{
      c.source.textContent=(s.clip?'Local clip':'Generated signal')+' · '+int(s.rate)+' samples/s';
      if(detail){
        blend.hidden=!!s.clip;clear.hidden=source.hidden=!s.clip;
        if(s.clip){
          const duration=Math.max(0,(s.clip.length-1024)/s.rate);
          const step=range('Window start',0,duration,Math.max(.001,duration/3000),s.time,v=>{s.time=v;draw()},v=>v.toFixed(3)+' s');
          source.replaceChildren(txt(s.name,'filename','strong'),step.el);
        }
      }
      draw();
    };
    if(detail){
      controls.append(blend,source,wrap('between',load,clear,file));
      context.append(note('Inspect the spectrum with a pointer or arrow keys. Lower frequencies have more space on the horizontal axis.'));
      more.append(wrap('panel',heading('Strongest peaks'),peakList,note('Each label shows frequency and linear amplitude. The display scales to the strongest nonzero-frequency bin.')),
        wrap('panel',heading('From wave to spectrum'),note('A 1,024-sample fast Fourier transform uses a Hann window to reduce leakage between bins. Studio receives 512 positive-frequency bins, excluding the DC component.'),
        note('Audio is decoded locally, resampled to the browser’s audio rate and averaged to mono. The waveform is visual only. Files stay on your device.')));
    }
    c.sync();c.animate();
  }
  const modules={earth,solar,moon,flight,climate,signal};
  function rail(c){
    const row=wrap('cards');
    const headingRow=wrap('between',heading('Explore missions'),button('Browse the galaxy',()=>goGalaxy(),'orbit','mx-link'));
    let selected;
    list.forEach(({title,id,tone},i)=>{
      const card=button('',()=>goMissions(id,c.detail||id===c.id),null,'mx-card');
      card.style.setProperty('--mx-col',i%3*50+'%');
      card.style.setProperty('--mx-row',i<3?'0%':'100%');card.style.setProperty('--mx-cardtone',tone);
      card.setAttribute('aria-label','Explore '+title);
      const cover=wrap('cover');
      card.append(cover,txt(title,'cardname','strong'),icon('next'));
      if(id===c.id){card.setAttribute('aria-current','true');selected=card}
      row.append(card);
    });
    const result=wrap('rail',headingRow,row);
    const frame=requestAnimationFrame(()=>{if(selected&&current===c&&row.scrollWidth>row.clientWidth)row.scrollLeft=selected.offsetLeft-(row.clientWidth-selected.offsetWidth)/2});
    clean(()=>cancelAnimationFrame(frame));
    return result;
  }
  function open(id='earth',detail=false){
    close();
    const entry=list.find(m=>m.id===id)||list[0];id=entry.id;
    const root=$('missions-root'),stage=wrap('stage'),source=txt('','source','p'),numbers=wrap('metrics');
    const controls=wrap('controls'),context=wrap('context'),more=wrap('more');
    const primary=button('Open mission',()=>goMissions(id,true),'play','primary mx-start');
    const studio=button(detail?'Open in Studio':'Use in Studio',()=>{
      const payload=data(id);if(payload?.rows.length)Studio.fromData(payload);
    },'layers',detail?'primary mx-start':'glass mx-studio');
    const save=button('CSV',()=>exportCSV(data(id).rows,id),'download','glass mx-csv');
    const share=iconBtn('Copy mission link',()=>copy((location.protocol==='file:'?ATLAS:location.href.split('#')[0])+'#mission/'+id,'Mission link copied'),'link','circle glass mx-share');
    const c=current={id,root,detail,s:initial[id],stage,controls,source,numbers,context,more,disposers:[],
      enabled:yes=>studio.disabled=save.disabled=!yes};
    const title=txt(entry.title,'title','h1');
    const top=badge(entry.badge,entry.icon);
    const summary=txt(entry.summary,'summary','p');
    const actions=detail?wrap('actions',studio,save,share):wrap('actions',primary,studio);
    const copyBlock=wrap('copy');
    if(detail){
      const back=button('All missions',()=>goMissions(id,false),'previous','mx-link');
      const index=list.indexOf(entry),next=list[(index+1)%list.length];
      const navigate=wrap('between',back,button(next.title,()=>goMissions(next.id,true),'next','mx-link mx-forward'));
      copyBlock.append(navigate);
    }
    copyBlock.append(top,title);
    if(!detail)copyBlock.append(summary);
    copyBlock.append(numbers,controls,actions,source);
    const visual=wrap('visual',stage,context);
    const hero=wrap('hero',copyBlock,visual);
    const area=wrap('area',hero);
    area.dataset.mission=id;area.style.setProperty('--mx-tone',entry.tone);area.classList.toggle('mx-detail',detail);
    if(detail)area.append(more);
    area.append(rail(c));
    root.replaceChildren(area);root.scrollTop=0;root.classList.toggle('mx-paused',paused);
    modules[id](c);
  }
  return {open,close,pause,data,list};
})();
