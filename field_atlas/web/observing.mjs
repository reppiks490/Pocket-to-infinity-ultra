import {esc,mod,D,round} from '../lib/core.mjs';
import {safeError} from '../lib/engine.mjs';
import {$,entry,showDialog,download,notify} from './widgets.mjs';

export function observatory(api,state,current,select,valid) {
  let ticket=0,url='',file=null,scope='tonight',point=null;
  const filters=[['tonight','Above 20°'],['messier','Messier'],['galaxy','Galaxies'],['nebula','Nebulae'],
    ['cluster','Clusters'],['star','Stars'],['any','All types']];
  const redraw=()=>{
    const query=$('object-query').value.trim(),list=$('object-list');
    $('object-filters').innerHTML=(point?[['near','At this point'],...filters]:filters).map(([id,name])=>
      '<button type="button" data-type="'+id+'" aria-pressed="'+(scope===id)+'" class="'+(scope===id?'on':'')+'">'+name+'</button>').join('');
    try {
      let rows,summary;
      if(scope==='near'){
        const r=api.sky.identify(state.ms,state.p,{...point,radiusDeg:5,limit:10,maxMagnitude:7});
        rows=r.candidates.filter(x=>x.kind!=='sun');
        summary=round(point.altitudeDeg,1)+'° high · '+round(point.azimuthDeg,1)+'° true · Candidates within 5°';
      } else if(scope==='tonight'){
        const r=api.sky.visible(state.ms,state.p,{limit:20,maxMagnitude:9});
        rows=r.objects;
        summary='Deep sky above 20° at '+state.time+' · '+(r.dark?'Dark sky':'Daylight or twilight')+' · V ≤ 9';
      } else {
        const r=api.sky.catalogSearch({query,limit:32,category:scope==='messier'?'any':scope,messierOnly:scope==='messier'});
        rows=r.objects;
        summary=r.matches.toLocaleString()+' matches · Brightest first'+(r.matches>rows.length?' · Showing '+rows.length:'');
      }
      $('object-status').textContent=summary;
      list.innerHTML=rows.map(x=>entry(x.name+(x.label!==x.name?' · '+x.label:''),
        [x.category,x.constellation,x.magnitudeV==null?'':'V '+x.magnitudeV,
         x.altitudeDeg!=null?round(x.altitudeDeg,1)+'° high':'',
         x.distanceDeg!=null?round(x.distanceDeg,2)+'° away':''].filter(Boolean).join(' · '),
        'data-target="'+esc(x.name)+'"')).join('')||'<p>No matches. Try another time, category or catalog ID.</p>';
    } catch(e) {list.replaceChildren();$('object-status').textContent=safeError(e).message;}
  };
  $('object-filters').onclick=e=>{
    const b=e.target.closest('[data-type]');
    if(!b) return;
    scope=b.dataset.type;
    if(scope==='near'||scope==='tonight') $('object-query').value='';
    redraw();
  };
  $('object-query').oninput=()=>{
    if(scope==='near'||scope==='tonight') scope='any';
    redraw();
  };
  $('object-list').onclick=e=>{
    const button=e.target.closest('[data-target]');
    if(!button||!valid()) return;
    $('objects').close();select(button.dataset.target);
  };
  function browse(coords=null) {
    if(!valid()) return;
    point=coords;
    scope=coords?'near':'tonight';
    $('object-query').value='';redraw();
    showDialog('objects');
    $('objects').querySelector('.dialog-body').scrollTop=0;
    $('object-filters').querySelector('button').focus({preventScroll:true});
  }
  $('sky-view').onclick=e=>{
    const svg=$('sky-view').querySelector('svg');
    if(!svg||!valid()||state.view!=='sky') return;
    const c=new DOMPoint(e.clientX,e.clientY).matrixTransform(svg.getScreenCTM().inverse());
    const x=360-c.x,y=360-c.y,r=Math.hypot(x,y);
    if(r>310) {notify('Select a point inside the horizon circle.');return;}
    browse({altitudeDeg:90*(1-r/310),azimuthDeg:mod(Math.atan2(x,y)/D)});
  };
  $('sky-view').onkeydown=e=>{
    if(e.key==='Enter'||e.key===' ') {e.preventDefault();browse();}
  };
  function clear(){
    ticket++;file=null;
    if(url) URL.revokeObjectURL(url);
    url='';$('save-finder').disabled=true;$('chart-preview').hidden=true;$('chart-preview').removeAttribute('src');
  }
  async function update(){
    clear();
    const request=ticket,diameterDeg=Number($('chart-width').value);
    $('chart-status').textContent='Drawing '+diameterDeg+'° around '+state.target+'…';
    try {
      const {result}=await api.call('field.finder_chart',{...current(),target:state.target,diameterDeg});
      if(request!==ticket || !$('finder').open) return;
      file=result.file;
      url=URL.createObjectURL(new Blob([file.content],{type:file.mediaType}));
      $('chart-preview').src=url;$('chart-preview').hidden=false;
      $('save-finder').disabled=false;
      $('chart-status').textContent=result.target+' · '+diameterDeg+'° · '+result.starCount+' stars · '+result.deepCount+' deep-sky objects';
    } catch(e) {if(request===ticket) $('chart-status').textContent=safeError(e).message;}
  }
  $('finder').onclose=clear;
  $('chart-width').onchange=update;
  $('save-finder').onclick=()=>{if(file) download(file);};
  return {browse,finder(){if(!valid()) return;showDialog('finder');update();}};
}
