'use strict';
// A self-contained, high-resolution map for the current six entries or tour.
function mapGraphic(records,active,assets,caption='Star Atlas'){
  if(!records.length)throw Error('Choose an entry first.');
  const width=1600,height=1000;
  const item=records[active]||records[0];
  // Keep the reader's chosen capability in the foreground, whatever its index.
  records=[item,...records.filter(entry=>entry!==item)].slice(0,6);
  active=0;
  const clean=s=>String(s).replace(/[\u0000-\u001f]/g,' ').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
  function trim(s,n){return s.length<=n?s:[...s].slice(0,n-1).join('').trim()+'…'}
  function fit(s,max,size){
    const points=[...s];
    let width=0,v='';
    for(const c of points){
      const step=size*(/[il|.:, '\-]/.test(c)?.3:/[MW%@•]/.test(c)?.96:/[A-Z]/.test(c)?.71:/[ -~]/.test(c)?.57:1.02);
      if(width+step>max-size)return {s:v.trimEnd()+'…',width:max};
      width+=step;v+=c;
    }
    return {s:v,width};
  }
  const label=(content,x,y,size,color='#fff',weight=500,extra='')=>
    '<text x="'+x+'" y="'+y+'" font-size="'+size+'" font-weight="'+weight+'" fill="'+color+'" '+extra+'>'+clean(content)+'</text>';
  const image=(s,x,y,w,h)=>'<image x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" xlink:href="'+s+'" preserveAspectRatio="xMidYMid slice"/>';
  const pos=[[459,391,307],[1187,242,143],[794,175,93],[163,218,73],[946,553,111],[1373,527,97]];
  if(records.length===1)pos[0]=[513,374,352];
  if(records.length===2)pos[1]=[1190,317,158];
  if(records.length===3)pos[2]=[998,551,120];
  let seed=23457;
  const rnd=()=>((seed=Math.imul(seed,1103515245)+12345>>>0)/4294967296);
  let svg='<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="'+width+'" height="'+height+'" viewBox="0 0 1600 1000" font-family="Inter, DejaVu Sans, Arial, sans-serif">';
  svg+='<title>'+clean(caption+' — '+item.name)+'</title>'+
    '<defs><linearGradient id="shade" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#060815" stop-opacity=".6"/><stop offset=".33" stop-color="#030714" stop-opacity="0"/><stop offset=".53" stop-color="#040712" stop-opacity=".02"/><stop offset=".8" stop-color="#040715" stop-opacity=".89"/><stop offset="1" stop-color="#060917"/></linearGradient>'+
    '<linearGradient id="logo"><stop stop-color="#59e6ff"/><stop offset=".54" stop-color="#8c97ff"/><stop offset="1" stop-color="#f69aff"/></linearGradient>'+
    '<radialGradient id="planetGlow"><stop offset=".25" stop-color="'+item.tone+'" stop-opacity=".48"/><stop offset="1" stop-color="'+item.tone+'" stop-opacity="0"/></radialGradient>'+
    '<radialGradient id="labelGlow"><stop offset=".22" stop-color="#030613" stop-opacity=".94"/><stop offset="1" stop-color="#030613" stop-opacity="0"/></radialGradient></defs>';
  svg+='<rect width="1600" height="1000" fill="#060713"/>'+image(assets['assets/andromeda.webp'],-78,-115,1756,1152);
  for(let i=0;i<1740;i++){
    const x=Math.floor(rnd()*width),y=Math.floor(rnd()*height),u=rnd();
    svg+='<circle cx="'+x+'" cy="'+y+'" r="'+(.35+Math.pow(u,7)*1.08).toFixed(1)+'" fill="'+(i%2?'#e5ebff':'#b7d6ff')+'" opacity="'+(.28+.66*u).toFixed(2)+'"/>';
  }
  svg+='<rect width="1600" height="1000" fill="url(#shade)"/>';
  const order=(records.length===2?[0,1]:[0,3,2,1,5,4,0]).filter(i=>i<records.length);
  for(let j=1;j<order.length;j++){
    const [x,y]=pos[order[j-1]],[u,v]=pos[order[j]];
    svg+='<path d="M'+x+' '+y+' Q '+((x+u)/2)+' '+((y+v)/2+(j%2?66:-66))+' '+u+' '+v+'" stroke="#cee1ff" stroke-opacity=".6" fill="none" stroke-width="1.7" stroke-dasharray="3 8"/>';
  }
  records.forEach((entry,i)=>{
    const [x,y,s]=pos[i],selected=i===active;
    const ring=[1,7,11,14].includes(entry.body);
    const dia=s*(ring?.84:1);
    const earth=entry.body===0&&assets['assets/sky/earth.webp'];
    const radius=dia*.58;
    const dim=dia*(earth?1:ring?2.28:1.28);
    const title=fit(entry.name,[525,365,340,286,369,342][i],selected?24:21);
    const name=title.s;
    const tw=Math.max(110,title.width+52);
    const labelY=y+dia*.5+(selected?dia*.147+43:ring?47:40);
    if(selected)svg+='<circle cx="'+x+'" cy="'+y+'" r="'+(radius*1.67)+'" fill="url(#planetGlow)"/>'+
       '<circle cx="'+x+'" cy="'+y+'" r="'+radius+'" stroke="#b4e0ff" stroke-width="1.6" fill="none"/>'+
       '<circle cx="'+x+'" cy="'+y+'" r="'+(radius+11)+'" stroke="#c2e4ff" stroke-width="1.1" opacity=".7" fill="none" stroke-dasharray="4 8"/>'+
       '<circle cx="'+(x+radius*Math.cos(.9))+'" cy="'+(y-radius*Math.sin(.9))+'" r="5" fill="#fff"/>';
    svg+=image(earth||assets['assets/planets/'+entry.body+'.webp'],x-dim/2,y-dim/2,dim,dim);
    if(earth)svg+='<circle cx="'+x+'" cy="'+y+'" r="'+(dim*.5-1)+'" stroke="#b4e0ff" opacity=".62" stroke-width="2" fill="none"/>';
    svg+='<ellipse cx="'+x+'" cy="'+(labelY-6)+'" rx="'+tw*.77+'" ry="43" fill="url(#labelGlow)"/>';
    if(selected)svg+='<rect x="'+(x-tw*.5)+'" y="'+(labelY-31)+'" width="'+tw+'" height="46" rx="23" fill="#101932" stroke="#a2d3ff" stroke-opacity=".72"/>';
    svg+=label(name,x,labelY,selected?24:21,'#f4f8ff',600,'text-anchor="middle"');
  });
  svg+='<path d="M99 69C92 59 87 53 80 53C62 53 62 85 80 85C92 85 106 53 118 53C136 53 136 85 118 85C111 85 106 79 99 69Z" fill="none" stroke="url(#logo)" stroke-width="7"/>';
  svg+=label('Pocket to Infinity',149,79,29,'#f7f8ff',650,'letter-spacing="-.9"');
  svg+=label(caption.toUpperCase(),1526,77,19,'#dedffb',600,'letter-spacing="3" text-anchor="end"');
  svg+=label(item.topic.toUpperCase()+'   ·   '+item.type.toUpperCase(),76,765,19,item.tone,600,'letter-spacing="2.1"');
  const size=Math.min(88,Math.max(50,Math.round(2100/Math.max(1,item.name.length))));
  const name=fit(item.name,1420,size).s;
  svg+=label(name,72,857,size,'#f8faff',600,'letter-spacing="-2.2"');
  const words=stripMarkup(item.description).split(' ');
  const lines=[''];
  for(const word of words){
    if((lines.at(-1)+' '+word).length>83&&lines.at(-1))lines.push('');
    lines[lines.length-1]+= (lines.at(-1)?' ':'')+word;
  }
  lines.slice(0,2).forEach((s,i)=>{svg+=label(trim(s+(i===1&&lines.length>2?'…':''),87),76,910+i*35,24,'#d3dbed',400)});
  svg+=label(item.id,1524,944,20,'#aab6cf',500,'letter-spacing="2.8" text-anchor="end"');
  return svg+'</svg>';
}
async function downloadMap(btn){
  if(!view.current)return;
  const start=Math.floor(view.pos/6)*6;
  const slice=view.results.slice(start,start+6),index=view.pos-start;
  const paths=[...new Set(['assets/andromeda.webp',...slice.map(i=>i.body===0?'assets/sky/earth.webp':'assets/planets/'+i.body+'.webp')])];
  const blobs=new Map();
  btn.disabled=true;
  try{
    await Promise.all(paths.map(async key=>{
      const url=asset(key);
      if(url.startsWith('data:')){blobs.set(key,url);return}
      const response=await fetch(url);if(!response.ok)throw Error('Unknown image.');
      const reader=new FileReader();
      const data=await new Promise((resolve,reject)=>{
        reader.onload=()=>resolve(reader.result);reader.onerror=reject;
        response.blob().then(b=>reader.readAsDataURL(b),reject);
      });
      blobs.set(key,data);
    }));
    const caption=view.tour?.title||(view.page==='saved'?'Saved planets':'Star Atlas');
    const artwork=mapGraphic(slice,index,Object.fromEntries(blobs),caption);
    const url=URL.createObjectURL(new Blob([artwork],{type:'image/svg+xml;charset=utf-8'}));
    let outputURL;
    try{
      const img=new Image();img.src=url;await img.decode();
      const surface=document.createElement('canvas');surface.width=2400;surface.height=1500;
      surface.getContext('2d').drawImage(img,0,0,surface.width,surface.height);
      const file=await new Promise(resolve=>surface.toBlob(resolve,'image/png'));
      if(file)outputURL=URL.createObjectURL(file);
    }catch{}
    const a=text('a');a.download='Pocket-'+slice[index].id+(outputURL?'.png':'.svg');a.href=outputURL||url;
    document.body.append(a);a.click();a.remove();
    setTimeout(()=>{URL.revokeObjectURL(url);if(outputURL)URL.revokeObjectURL(outputURL)},30000);
  }catch{notify('The map could not be exported. Please try again.')}
  finally{btn.disabled=false}
}

