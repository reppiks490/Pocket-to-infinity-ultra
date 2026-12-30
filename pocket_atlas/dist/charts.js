'use strict';
const fmtValue=(v,d=5)=>typeof v==='number'?(Math.abs(v)<1e-5&&v!==0||Math.abs(v)>1e7?v.toPrecision(4):Number(v.toFixed(d)).toLocaleString('en-US',{maximumFractionDigits:d})):String(v??'—');
function plot(route,a,out){
  const range=(n,fn)=>Array.from({length:n},(_,i)=>fn(i));
  let title='',left='',right='',body='',xLabel='',xEnd='',note='';
  const w=412,h=178;
  const series=(values,xs)=>values.map((y,i)=>[xs?.[i]??i,y]);
  let data=[],extra=[],points=[],bars=[],ticks=[],graph=false,polygon=false,scatter=false;
  if(out.forecast){
    title='Forecast';data=series(a.values);extra=[data.at(-1),...out.forecast.map((t,i)=>[i+a.values.length,t])];
    left='Observed';right='Projected';
  }else if(route==='math.linear_fit'){
    title='Fitted trend';data=series(a.y,a.x);scatter=true;
    const x=[Math.min(...a.x),Math.max(...a.x)];extra=series(x.map(u=>out.intercept+out.slope*u),x);left='Observed';right='Best fit';
  }else if(route==='forecast.errors'){
    title='Forecast accuracy';data=series(a.actual);extra=series(a.predicted);left='Actual';right='Predicted';
  }else if(route==='math.histogram'){
    title='Value distribution';bars=out.counts;ticks=out.edges.slice(0,-1).map((x,i)=>fmtValue(x)+'–'+fmtValue(out.edges[i+1]));
  }else if(route==='signal.spectrum'){
    title='Amplitude by frequency';bars=out.amplitude;ticks=out.frequency_hz.map(v=>fmtValue(v,2)+' Hz');
  }else if(route==='signal.peaks'){
    title='Signal peaks';data=series(a.values);points=out.indices.map(i=>data[i]);left='Signal';right='Peaks';
  }else if(route==='physics.rc_step'){
    title='Capacitor voltage';data=series(out.voltage_v,a.seconds);xLabel='Time (s)';
  }else if(route==='graph.shortest_path'||route==='graph.spanning_tree'){
    if(a.nodes>22||a.edges.length>45)return null;
    title=out.path?'Lowest-cost path':'Minimum spanning tree';graph=true;
    const coords=range(a.nodes,i=>{
      const angle=i*Math.PI*2/a.nodes+Math.PI;
      return [206+Math.cos(angle)*164,86+Math.sin(angle)*65];
    });
    const active=out.path?out.path.slice(1).map((b,i)=>[out.path[i],b]):out.edges;
    const has=(u,v)=>active.some(([i,j])=>i===u&&j===v);
    for(const [u,v,cost] of a.edges){
      const [x,y]=coords[u],[p,q]=coords[v],on=has(u,v);
      const d=Math.hypot(x-p,y-q)||1,endX=p+(x-p)/d*14,endY=q+(y-q)/d*14;
      body+='<path d="M'+x+' '+y+' L'+endX+' '+endY+'" stroke="'+(on?'#7be4f7':'#494e70')+'" stroke-width="'+(on?2.7:1.5)+'" '+(out.path?'marker-end="url(#dir)"':'')+'/>';
      body+='<text x="'+((x+p)/2)+'" y="'+((y+q)/2-5)+'" text-anchor="middle" paint-order="stroke" stroke="#0b1122" stroke-width="5">'+fmtValue(cost,2)+'</text>';
    }
    coords.forEach(([x,y],i)=>{
      const on=active.some(e=>e.slice(0,2).includes(i));
      body+='<circle cx="'+x+'" cy="'+y+'" r="12" fill="'+(on?'#124257':'#222844')+'" stroke="'+(on?'#77d8fe':'#888eb8')+'"/><text x="'+x+'" y="'+(y+4)+'" text-anchor="middle">'+i+'</text>';
    });
    note=out.reachable===false?'No connecting path':(out.path?'Cost ':'Total cost ')+fmtValue(out.cost);
  }else if(route.startsWith('geometry.')){
    title=out.hull?'Convex hull':out.centroid?'Planar polygon':'Nearest point';
    if(a.points.length>180)return null;
    const shape=out.hull||a.points;polygon=true;
    data=out.projection?[...shape]:[...shape,shape[0]];
    points=out.projection?[out.projection,a.point]:out.centroid?[out.centroid]:a.points;
    if(out.projection)extra=points;
  }else if(out.averages||out.ema||out.trend||out.min&&Array.isArray(out.min)){
    title='Smoothed series';data=series(a.values);left='Input';
    const nums=out.averages||out.ema||out.max;
    extra=nums.map((y,i)=>[a.values.length-nums.length+i,y]);right=out.max?'Rolling high':'Average';
  }else if(out.normalized||out.output||out.gradient||out.autocorrelation||out.sums||out.z_scores||out.drawdown){
    title='Result';data=series(out.normalized||out.output||out.gradient||out.autocorrelation||out.sums||out.z_scores||out.drawdown);
  }else if(a.values?.length>=2&&typeof a.values[0]==='number'){
    title='Input series';data=series(a.values);points=out.indices?.map(i=>data[i])||[];
    if(points.length){left='Input';right='Outlier'}
  }else if(a.x?.length&&a.y?.length){
    title='Paired observations';data=series(a.y,a.x);scatter=true;
  }else return null;
  if(!graph){
    const all=bars.length?series(bars):[...data,...extra,...points];
    if(!all.length||all.length>2500)return null;
    let minX=Math.min(...all.map(p=>p[0])),maxX=Math.max(...all.map(p=>p[0]));
    let minY=Math.min(...all.map(p=>p[1])),maxY=Math.max(...all.map(p=>p[1]));
    if(bars.length)minY=0;
    if(minY===maxY){maxY+=1;if(!bars.length)minY-=1;}
    const leftPad=polygon?20:55,rightPad=15,topPad=15,bottomPad=29;
    const available=w-leftPad-rightPad;
    const area=h-topPad-bottomPad;
    const xScale=available/(maxX-minX||1),yScale=area/(maxY-minY||1);
    const X=x=>leftPad+available/2+(x-minX-(maxX-minX)/2)*(polygon?Math.min(xScale,yScale):xScale);
    const Y=y=>topPad+area/2-(y-minY-(maxY-minY)/2)*(polygon?Math.min(xScale,yScale):yScale);
    if(!polygon){
      for(let k=0;k<=3;k++){
        const y=topPad+area*k/3;
        body+='<line x1="'+leftPad+'" y1="'+y+'" x2="397" y2="'+y+'" stroke="#bac4ef26"/>';
        body+='<text text-anchor="end" x="'+(leftPad-9)+'" y="'+(y+4)+'">'+fmtValue(maxY-(maxY-minY)*k/3,2)+'</text>';
      }
    }
    const path=arr=>arr.map(([x,y],i)=>(i?'L':'M')+X(x).toFixed(2)+' '+Y(y).toFixed(2)).join(' ');
    const dots=(arr,fill,r)=>arr.map(([x,y])=>'<circle cx="'+X(x)+'" cy="'+Y(y)+'" r="'+r+'" fill="'+fill+'"><title>'+fmtValue(x)+', '+fmtValue(y)+'</title></circle>').join('');
    if(bars.length){
      const bw=available/bars.length;
      bars.forEach((v,i)=>{
        const x=leftPad+bw*i;
        body+='<rect x="'+(x+bw*.13)+'" y="'+Y(v)+'" rx="2" width="'+bw*.74+'" height="'+(h-bottomPad-Y(v))+'" fill="url(#bars)"><title>'+ticks[i]+' · '+fmtValue(v)+'</title></rect>';
        if(i%Math.max(1,Math.ceil(bars.length/5))===0)body+='<text text-anchor="middle" y="170" x="'+(x+bw*.5)+'">'+ticks[i]+'</text>';
      });
    }else{
      if(!scatter&&data.length>1){
        if(!polygon&&data.length)body+='<path fill="url(#fill)" d="'+path(data)+' L'+X(data.at(-1)[0])+' 149 L'+X(data[0][0])+' 149 Z"/>';
        body+='<path fill="'+(polygon&&!extra.length?'#75dbfa2e':'none')+'" stroke="#77d9fc" stroke-width="2.4" stroke-linejoin="round" d="'+path(data)+'"/>';
      }
      if(scatter||data.length<36)body+=dots(data,'#90e4ff',data.length>60?1.9:3.6);
      if(extra.length){
        body+='<path fill="none" stroke="#be9bff" stroke-width="2.4" stroke-linejoin="round" stroke-dasharray="'+(out.forecast?'6 5':'none')+'" d="'+path(extra)+'"/>';
        if(extra.length<36&&route!=='math.linear_fit')body+=dots(extra,'#c5a7ff',3.6);
      }
      if(points.length)body+=dots(points,'#ceaeff',4.8);
      if(!polygon){
        body+='<text x="55" y="169">'+fmtValue(minX)+'</text><text text-anchor="end" x="397" y="169">'+fmtValue(maxX)+'</text>';
        if(xLabel)body+='<text x="225" text-anchor="middle" y="169">'+xLabel+'</text>';
      }
    }
  }
  const wrap=text('figure',null,'chart');
  const legend=text('figcaption',title);
  if(left)legend.append(text('span',left,'series'),text('span',right,'series alt'));
  if(note)legend.append(text('span',note,'note'));
  const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
  svg.setAttribute('viewBox','0 0 '+w+' '+h);svg.setAttribute('role','img');svg.setAttribute('aria-label',title);
  // All variable SVG coordinates and labels come from validated numerical series.
  svg.innerHTML='<defs><linearGradient id="fill" x2="0" y2="100%"><stop stop-color="#71c8ff" stop-opacity=".27"/><stop offset="1" stop-color="#71c8ff" stop-opacity=".02"/></linearGradient><linearGradient id="bars" x2="0" y2="100%"><stop stop-color="#82e8ff"/><stop offset="1" stop-color="#9374e9"/></linearGradient><marker id="dir" markerWidth="5" markerHeight="5" refX="4" refY="2.5" orient="auto"><path d="M0 0L5 2.5 0 5Z" fill="#a8bee8"/></marker></defs>'+body;
  wrap.append(legend,svg);return wrap;
}
