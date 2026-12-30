'use strict';
const UI=(()=>{
  function el(tag,cls,...kids){const e=text(tag,null,cls);e.append(...kids.filter(x=>x!=null));return e}
  const div=(cls,...kids)=>el('div',cls,...kids);
  function ib(label,name,fn,cls='plain'){
    const b=button('',fn,name,cls);b.title=label;b.setAttribute('aria-label',label);return b;
  }
  function sel(label,options,value,change){
    const e=text('select');e.setAttribute('aria-label',label);
    for(const [id,option] of options)e.add(new Option(option,id));
    e.value=value;e.onchange=()=>change(e.value);return e;
  }
  function download(name,data,type='text/plain'){
    const a=document.createElement('a');
    const url=URL.createObjectURL(new Blob([data],{type:type+';charset=utf-8'}));
    a.href=url;a.download=name.replace(/[\\/:*?"<>|]/g,'-');a.click();setTimeout(()=>URL.revokeObjectURL(url),60000);
  }
  function orb(t){const e=text('span',null,'orb');e.append(planetImage(t.body));return e}
  const fs=v=>typeof v==='number'?fmtValue(v,4):v==null?'—':typeof v==='object'?JSON.stringify(v):String(v);
  const safeUrl=v=>typeof v==='string'&&/^https:\/\/[^\/\s]+[\/]?/i.test(v);
  const smallText=(s,n=140)=>s.length>n?s.slice(0,n)+'…':s;
  return {el,div,ib,sel,download,orb,fs,safeUrl,smallText};
})();
const Results=(()=>{
  const {el,div,sel,fs,ib,download,safeUrl,smallText}=UI;
  function tableOf(out){
    if(Flow.records(out))return out;
    if(!out||typeof out!=='object')return null;
    const all=Object.entries(out);
    const rows=all.find(([,v])=>Flow.records(v));
    if(rows)return rows[1];
    const cols=all.filter(([,v])=>Array.isArray(v)&&v.length&&v.every(x=>typeof x!=='object'||x===null));
    if(cols.length){
      const max=Math.max(...cols.map(([,v])=>v.length));
      return Array.from({length:max},(_,i)=>Object.fromEntries(cols.map(([k,v])=>[k,v[i]])));
    }
    return null;
  }
  function csv(rows){
    const cols=[...new Set(rows.flatMap(Object.keys))];
    function quote(x){
      let s=x==null?'':typeof x==='object'?JSON.stringify(x):String(x);
      if(typeof x==='string'&&/^[\s\u0000-\u001f]*[=+\-@]/.test(x))s="'"+s;
      return '"'+s.replaceAll('"','""')+'"';
    }
    return [cols.map(quote).join(','),...rows.map(r=>cols.map(k=>quote(Object.hasOwn(r,k)?r[k]:null)).join(','))].join('\r\n');
  }
  function table(rows){
    const cols=[...new Set(rows.slice(0,300).flatMap(Object.keys))].slice(0,30);
    let start=0,direction=-1,sorted='',list=rows;
    const head=el('tr'),body=el('tbody'),tab=el('table','',el('thead','',head),body);
    const prev=ib('Previous rows','previous',()=>{start-=15;paint()}),next=ib('Next rows','next',()=>{start+=15;paint()});
    const count=text('small'),footer=div('data-footer',count,prev,next);
    function paint(){
      const end=Math.min(list.length,start+15);
      count.textContent=int(start+1)+'–'+int(end)+' of '+int(rows.length)+' rows';
      prev.disabled=!start;next.disabled=end>=list.length;
      head.replaceChildren(...cols.map(k=>{
        const sort=button(k.replaceAll('_',' ')+(sorted===k?direction>0?' ↑':' ↓':''),()=>{
          direction=sorted===k?-direction:1;sorted=k;start=0;
          list=[...rows].sort((a,b)=>direction*(typeof a[k]==='number'&&typeof b[k]==='number'?a[k]-b[k]:String(a[k]).localeCompare(String(b[k]),undefined,{numeric:true})));
          paint();
        },null,'sort-cell');
        return el('th','',sort);
      }));
      body.replaceChildren(...list.slice(start,end).map(row=>el('tr','',...cols.map(k=>{
        const x=Object.hasOwn(row,k)?row[k]:null,raw=fs(x);
        const cell=el('td',typeof x==='number'?'number-cell':'',safeUrl(x)?link('Open',x,'out','text-button'):smallText(raw,130));
        cell.title=smallText(typeof x==='number'?String(x):raw,700);
        return cell;
      }))));
    }
    paint();return div('table-wrap',div('data-table',tab),footer);
  }
  function description(t,a,out){
    if(!out||typeof out!=='object')return '';
    const f=x=>fmtValue(x,3);
    switch(t.raw){
      case 'forecast.errors':return 'The predictions missed by '+f(out.mae)+' units on average. '+(Math.abs(out.bias)<1e-10?'There was no net bias.':'They ran '+f(Math.abs(out.bias))+' units '+(out.bias<0?'low':'high')+' on average.');
      case 'forecast.holt':return 'The next estimate is '+f(out.forecast[0])+'. The model extends the latest fitted trend by '+f(out.trend)+' per step.';
      case 'mix.clip':return int(out.training.length)+' values are available for training. The last '+int(out.horizon)+' are kept for evaluation.';
      case 'math.summary':return int(out.count)+' values span '+f(out.min)+' to '+f(out.max)+'. The midpoint of the sorted values is '+f(out.median)+'.';
      case 'math.linear_fit':return 'Best fit  y = '+f(out.slope)+'x '+(out.intercept<0?'−':'+')+' '+f(Math.abs(out.intercept))+(out.r_squared==null?'':'. The fitted line explains '+f(out.r_squared*100)+'% of the observed variation in y.') ;
      case 'math.correlation':case 'mix.compare':return 'Pearson r = '+f(out.correlation)+'. '+(t.raw==='mix.compare'?'Each line is scaled independently from 0 to 1. ':'')+'Correlation alone does not establish cause.';
      case 'signal.peaks':return int(out.indices.length)+' peaks reached the threshold of '+f(a.threshold)+'.';
      case 'mix.peaks':return out.count?'The strongest peak is at '+f(out.rows[0].hz)+' Hz.':'No peaks passed the threshold.';
      case 'stats.outliers':return int(out.indices.length)+' of '+int(a.values.length)+' observations fall outside the bounds of '+f(out.lower)+' to '+f(out.upper)+'.';
      case 'mix.data':return smallText(String(out.source),300);
      case 'mix.clean':return out.converted.length?'Converted to numbers · '+out.converted.join(', '):'No columns contained only numeric values.';
      case 'data.csv_parse':return int(out.rows.length)+' rows across '+int(out.columns.length)+' columns. Numeric columns are available to the next step.';
      case 'mix.pair':case 'mix.merge':return 'Paired in row order. Check that both series use the same observation order.';
      case 'geo.great_circle':return 'The shortest surface route is '+f(out.distance_km)+' km.'+(out.initial_bearing_degrees==null?'':' The initial heading is '+f(out.initial_bearing_degrees)+'°.');
      default:return '';
    }
  }
  function graph(t,a,out,rows){
    if(t.isLocal&&t.kind!=='mix'&&(/^(?:geometry\.|graph\.)/.test(t.raw)||['signal.spectrum','math.histogram','signal.peaks','stats.outliers','math.linear_fit','forecast.holt','forecast.seasonal_naive','math.rolling_minmax','math.moving_average','math.ema','math.correlation','stats.spearman','physics.rc_step'].includes(t.raw))){
      try{const p=plot(t.raw,a,out);if(p)return p}catch{}
    }
    if(t.raw==='forecast.errors')return line(a.actual,'Actual',a.predicted,'Predicted');
    if(t.raw==='mix.compare')return line(out.left,'First series',out.right,'Second series');
    if(t.raw==='mix.clip')return line(a.values,'All values',null,null,null,out.training.length);
    if(t.raw==='mix.pair')return line(out.values,'Result',a.x,'First series');
    if(rows?.length>=2){
      const cols=Object.keys(rows[0]).filter(k=>rows.every(r=>Number.isFinite(r[k])));
      if(cols.length){
        const labels=['year','date','month','time','day','name','group','label'].find(k=>Object.hasOwn(rows[0],k));
        const use=cols.find(k=>!['id','year','index','indices','frequency_hz','time','count','latitude','longitude'].includes(k))||cols.at(-1);
        const wrap=div('series-switch');
        function show(key){
          const chart=line(rows.map(r=>r[key]),key.replaceAll('_',' '),null,null,labels&&labels!==key?rows.map(r=>r[labels]):null);
          wrap.replaceChildren(chart);
          if(cols.length>1)chart.firstChild.firstChild.replaceWith(sel('Chart column',cols.map(c=>[c,c.replaceAll('_',' ')]),key,show));
        }
        show(use);return wrap;
      }
    }
    if(Flow.numbers(a.values)&&a.values.length>1)return line(a.values,'Input');
    return null;
  }
  // Plain SVG keeps charts sharp on high density displays and in exported reports.
  let chartId=0;
  function line(data,name,other,otherName,labels,split){
    const id='shade'+(++chartId),W=490,H=198,pad=66,end=472,base=168;
    const list=other?[...data,...other]:data;
    let low=Math.min(...list),high=Math.max(...list);
    if(low===high){low-=1;high+=1}
    const x=i=>pad+(end-pad)*i/Math.max(1,data.length-1);
    const y=v=>base-148*(v-low)/(high-low);
    const svg=(tag,values,content)=>{
      const e=document.createElementNS('http://www.w3.org/2000/svg',tag);
      for(const [k,v] of Object.entries(values))e.setAttribute(k,v);
      if(content!=null)e.textContent=content;return e;
    };
    const surface=svg('svg',{viewBox:'0 0 '+W+' '+H,role:'img','aria-label':name+' line chart',tabindex:0});
    const grad=svg('linearGradient',{id,x2:'0',y2:'100%'});
    for(const [offset,opacity] of [[0,.32],[1,.018]])grad.append(svg('stop',{offset,'stop-color':'#64d4ff','stop-opacity':opacity}));
    const defs=svg('defs',{});defs.append(grad);surface.append(defs);
    const label=i=>labels?.[i]!=null?smallText(String(labels[i]),20):String(i+1);
    const short=v=>new Intl.NumberFormat('en-US',{maximumSignificantDigits:4,notation:Math.abs(v)>=10000?'compact':'standard'}).format(v);
    for(let i=0;i<=3;i++){
      const v=low+(high-low)*i/3;
      surface.append(svg('line',{x1:pad,x2:end,y1:y(v),y2:y(v),stroke:'#c4ceff26'}),svg('text',{x:pad-10,y:y(v)+4,'text-anchor':'end'},short(v)));
    }
    for(const i of [0,data.length-1])surface.append(svg('text',{x:x(i),y:190,'text-anchor':i?'end':'start'},label(i)));
    if(split)surface.append(svg('rect',{x:x(split-.5),y:15,width:end-x(split-.5),height:base-15,fill:'#a791ff27'}));
    for(const [series,col] of [[data,'#86e4ff'],[other,'#c1a5ff']]){
      if(!series)continue;
      const pts=series.map((v,i)=>x(i).toFixed(2)+','+y(v).toFixed(2)).join(' ');
      if(series===data)surface.append(svg('polygon',{points:pad+','+base+' '+pts+' '+end+','+base,fill:'url(#'+id+')'}));
      surface.append(svg('polyline',{points:pts,fill:'none',stroke:col,'stroke-width':2.7,'stroke-linecap':'round','stroke-linejoin':'round'}));
      if(series.length<=30)series.forEach((v,i)=>surface.append(svg('circle',{cx:x(i),cy:y(v),r:3.25,fill:col})));
    }
    const cursor=svg('g',{}),reading=text('output',null,'reading');
    const h=el('figcaption','',text('span',name,'series'));
    if(other)h.append(text('span',otherName,'series alt'));
    if(split)h.append(text('span','Held back','series alt'));
    const graphic=el('figure','chart interactive',h,surface,reading);
    surface.append(cursor);
    let at=data.length-1;
    function inspect(n){
      at=clamp(n,0,data.length-1);
      cursor.replaceChildren(svg('line',{x1:x(at),x2:x(at),y1:12,y2:base,stroke:'#d6edff75','stroke-dasharray':'4 3'}));
      const msg=[(labels?'':'#')+label(at),fs(data[at])];
      for(const [s,c] of [[data,'#86e4ff'],[other,'#c1a5ff']])if(s)cursor.append(svg('circle',{cx:x(at),cy:y(s[at]),r:4.7,fill:c,stroke:'#080b14','stroke-width':1.5}));
      if(other)msg.push(fs(other[at]));
      if(split)msg.push(at>=split?'Held back':'Training');
      reading.textContent=msg.join('   ·   ');
      surface.setAttribute('aria-label',name+' · '+reading.textContent+'. Use left or right to inspect values.');
    }
    surface.onpointermove=surface.onpointerdown=e=>{
      const b=surface.getBoundingClientRect();
      inspect(Math.round(((e.clientX-b.left)/b.width*W-pad)/(end-pad)*(data.length-1)));
    };
    surface.onkeydown=e=>{if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();e.stopPropagation();inspect(at+(e.key==='ArrowLeft'?-1:1))}};
    inspect(at);return graphic;
  }
  function display(t,a,out,{allowPhotos=false}={}){
    const data=div('result-content'),rows=tableOf(out);
    const intro=description(t,a,out);
    if(intro)data.append(text('p',intro,'explain'));
    let figure;
    try{figure=graph(t,a,out,rows)}catch{}
    if(figure)data.append(figure);
    if(t.raw==='nasa.image_search'&&rows?.length){
      const album=div('nasa-album');
      for(const row of rows.slice(0,12)){
        if(!/^https:\/\/images-assets\.nasa\.gov\//.test(row.thumbnail||''))continue;
        if(typeof row.id!=='string'||!row.id||row.id.length>160)continue;
        const label=String(row.title||'NASA photograph'),target='https://images.nasa.gov/details/'+encodeURIComponent(row.id);
        if(allowPhotos){album.append(link(smallText(label,42),target,'out','image-entry'));continue;}
        if(!/^[\w-]+$/.test(row.id))continue;
        const thumb=new Image();thumb.alt=label;thumb.loading='lazy';thumb.referrerPolicy='no-referrer';
        thumb.src=asset('assets/nasa/'+row.id+'.jpg');
        const entry=link(smallText(thumb.alt,42),target,null,'image-entry');
        entry.prepend(thumb);album.append(entry);
      }
      if(album.childElementCount)data.append(album);
    }
    const all=Object.entries(out||{});
    const metrics=all.filter(([k,v])=>!['source','url','thumbnail','text'].includes(k)&&(typeof v==='number'||typeof v==='boolean'||typeof v==='string'&&v.length<64&&!safeUrl(v)));
    if(metrics.length){
      const dl=el('dl','metrics');
      for(const [k,v] of metrics.slice(0,12))dl.append(div('',text('dt',titleCase(k)),text('dd',fs(v))));
      data.append(dl);
    }
    if(typeof out?.text==='string')data.append(text('pre',smallText(out.text,5000),'plain-output'));
    for(const [k,v] of all.filter(([,v])=>safeUrl(v)).slice(0,4))data.append(link(titleCase(k),v,'out','text-button outward'));
    if(rows){
      const box=el('details','result-rows',text('summary',int(rows.length)+' rows'),table(rows));
      box.open=!figure||rows.length<9;data.append(box);
    }
    const raw=JSON.stringify(out,null,2);
    const more=el('details','meta-details raw',text('summary','Full result as JSON'),text('pre',raw));
    if(!data.childElementCount)more.open=true;
    const actions=div('output-actions',button('Copy',()=>copy(raw,'Result copied'),'copy','text-button'),
      button('JSON',()=>download(t.name+'.json',raw,'application/json'),'download','text-button'));
    if(rows)actions.append(button('CSV',()=>download(t.name+'.csv',csv(rows),'text/csv'),'download','text-button'));
    if(t.raw==='data.csv_render')actions.append(button('CSV',()=>download(t.name+'.csv',csv(a.rows.map(r=>Object.fromEntries(a.columns.map(k=>[k,r[k]])))),'text/csv'),'download','text-button'));
    data.append(more,actions);return data;
  }
  return {display,table,tableOf,csv,description,line,graph};
})();
