import {esc,demand,own,plain,iso} from '../lib/core.mjs';
import {parseJSON,safeError} from '../lib/engine.mjs';
import {$,icon,neat,entry,showDialog,download,message} from './widgets.mjs';

function kind(spec) {
  if(spec.enum || spec.type==='boolean') return 'select';
  if(spec.anyOf) return 'place';
  if(spec.type==='array' || spec.type==='object') return 'json';
  if(spec.type==='integer' || spec.type==='number') return 'number';
  return 'text';
}
const labels={at:'Instant with offset',minAltitude:'Minimum altitude (°)',speedKph:'Speed (km/h)',depart:'Departure with offset',
  minMinutes:'Minimum minutes',maxMagnitude:'Max. magnitude',radiusKm:'Radius (km)',minMoonAngle:'Moon separation (°)',sunBelow:'Sun below (°)',moonBelow:'Moon below (°)'};
const format=v=>typeof v==='object'?JSON.stringify(v,null,2):v===undefined?'':String(v);
function control(key,spec,v,required) {
  const type=kind(spec);
  let input;
  const attr=' data-param="'+key+'" data-kind="'+type+'"';
  const value=esc(format(v));
  if(type==='select') {
    const options=spec.enum??[true,false];
    input='<select'+attr+'><option value="">'+(required?'Choose':'Default')+'</option>'+options.map(o=>
      '<option'+(o===v?' selected':'')+' value="'+esc(o)+'">'+esc(o)+'</option>').join('')+'</select>';
  } else if(type==='json' || (type==='place' && plain(v))) {
    input='<textarea'+attr+' rows="'+(v===undefined?2:Math.min(7,format(v).split('\n').length))+'" spellcheck="false">'+value+'</textarea>';
  } else {
    const specific=key==='date'?'date':key==='time'?'time':type==='number'?'number':'text';
    const placeholder=type==='place'?'City, country or place ID':spec.description||'';
    input='<input'+attr+' type="'+specific+'" value="'+value+'" autocomplete="off" placeholder="'+esc(placeholder)+'"'+
      (specific==='number'?' min="'+spec.minimum+'" max="'+spec.maximum+'" step="'+(spec.type==='integer'?'1':'any')+'"':'')+
      (key==='target' || key==='first' || key==='second'?' list="targets"':'')+'>';
  }
  return '<label'+(type==='json'||plain(v)||key==='at'||key==='depart'?' class="wide"':'')+'>'+
    esc(labels[key]||neat(key.replace(/([A-Z])/g,' $1')))+(required?'':' · optional')+input+'</label>';
}
function values(tool) {
  const data={};
  for(const input of $('tool-inputs').querySelectorAll('[data-param]')) {
    const {param:k,kind:t}=input.dataset;
    const v=input.value.trim();
    if(!v) continue;
    if(t==='json' || (t==='place' && v.startsWith('{'))) data[k]=parseJSON(v);
    else if(t==='number' || (t==='place' && /^\d+$/.test(v))) data[k]=Number(v);
    else if(tool.inputSchema.properties[k].type==='boolean') data[k]=v==='true';
    else data[k]=v;
  }
  return data;
}

export function toolLibrary(api,state,loc) {
  const all=api.list().map(t=>api.get(t.name));
  $('tool-count').textContent=all.length;
  let current=null,group='All',ticket=0,objectURL='';
  const categories=['All',...new Set(all.map(t=>t.group))];
  const requests=['Sunrise in Reykjavík','How far is Tokyo from Seattle?','Find star Vega','Golden hour in Paris, FR'];
  function error(e) {
    const info=safeError(e);
    $('tool-error').innerHTML=esc(info.message)+(info.choices||[]).filter(p=>p.id).map(p=>
      entry(p.name,[p.region,p.country,p.id].filter(Boolean).join(' · '),'data-choice="'+p.id+'"')).join('');
    $('tool-error').hidden=false;$('tool-error').scrollIntoView({block:'nearest'});
  }
  function clearResult() {
    ticket++;
    $('run-tool').disabled=false;
    if(objectURL) {URL.revokeObjectURL(objectURL);objectURL='';}
    $('tool-output').replaceChildren();message('tool-error','');
  }
  function refresh() {
    const q=$('request').value.trim();
    const ranks=q?api.search(q,all.length):[];
    const matches=q?ranks.map(item=>api.get(item.name)):all;
    $('categories').innerHTML=categories.map(g=>'<button type="button" data-group="'+g+'" class="'+(g===group?'on':'')+'" aria-pressed="'+(g===group)+'">'+g+'</button>').join('');
    const shown=matches.filter(t=>group==='All'||t.group===group);
    $('tool-list').innerHTML=shown.map(t=>entry(neat(t.name),t.description,'data-name="'+t.name+'"')).join('')||
      '<p>No matching names. Try a city, sunrise, nearby, chart or route.</p>';
    $('assistant-note').textContent=q?'Press the arrow to try this request locally, or pick a tool below.':
      all.length+' tools run offline. Requests use the selected date and place when omitted.';
  }
  function browse() {
    current=null;clearResult();$('discover').hidden=false;$('runner').hidden=true;
    $('tool-title').textContent='Tool library';refresh();
    $('tool-dialog').querySelector('.dialog-body').scrollTop=0;
  }
  function controls(spec,args) {
    const shape=spec.inputSchema;
    $('tool-inputs').innerHTML=Object.entries(shape.properties).map(([k,t])=>control(k,t,args[k],shape.required.includes(k))).join('');
    $('raw').value=JSON.stringify(args,null,2);
  }
  function choose(name,args) {
    clearResult();
    current=api.get(name);
    $('tool-title').textContent=neat(name);
    $('discover').hidden=true;$('runner').hidden=false;
    $('tool-name').textContent=name;
    $('tool-description').textContent=current.description;
    let defaults=args;
    if(!defaults) {
      defaults={...current.example};
      const p=current.inputSchema.properties;
      if(p.place) defaults.place=loc(state.p);
      if(p.date) defaults.date=state.date;
      if(p.at) defaults.at=iso(state.ms);
      if(p.target && defaults.target && !(name==='field.camera_frame' && api.sky.target(state.target).kind!=='deep'))
        defaults.target=state.target;
    }
    $('raw-editor').open=false;
    controls(current,defaults);
    $('tool-dialog').querySelector('.dialog-body').scrollTop=0;
  }
  function show(record) {
    const {file,...rest}=record.result;
    const card=$('tool-output');
    const action=file?'<button data-download class="primary" type="button">'+icon('download')+' Save '+esc(file.filename.split('.').at(-1).toUpperCase())+'</button>':'';
    card.innerHTML='<div class="row"><span class="words"><b>Ran on this device</b><small>SHA-256 · '+record.receipt.outputSha256.slice(0,16)+'…</small></span>'+icon('check')+'</div>'+
      (file?.mediaType==='image/svg+xml'?'<img class="preview" alt="Generated map preview">':'')+
      (file?'<p>'+esc(file.filename)+' · '+file.bytes.toLocaleString()+' bytes</p>':'')+
      '<div class="actions">'+action+'<button type="button" data-json class="border-button">'+icon('download')+' Save result JSON</button></div>'+
      (Object.keys(rest).length?'<pre>'+esc(JSON.stringify(rest,null,2))+'</pre>':'');
    if(file?.mediaType==='image/svg+xml') {
      objectURL=URL.createObjectURL(new Blob([file.content],{type:file.mediaType}));
      card.querySelector('img').src=objectURL;
    }
    if(file) card.querySelector('[data-download]').onclick=()=>download(file);
    card.querySelector('[data-json]').onclick=()=>download({filename:record.name+'.json',mediaType:'application/json',content:JSON.stringify(record,null,2)});
    card.scrollIntoView({block:'nearest'});
  }
  async function run(args) {
    clearResult();
    const request=ticket;
    $('run-tool').disabled=true;
    try {
      const input=args??($('raw-editor').open?parseJSON($('raw').value):values(current));
      const record=await api.call(current.name,input);
      if(request===ticket) show(record);
    } catch(e) { if(request===ticket) error(e); }
    finally {if(request===ticket) $('run-tool').disabled=false;}
  }
  function ask() {
    message('tool-error','');
    try {
      const q=$('request').value.trim();
      if(!q) {refresh();return;}
      const plan=api.plan(q,{place:loc(state.p),date:state.date});
      if(plan.status!=='ready') {
        $('assistant-note').textContent=plan.message;
        if(plan.status==='unavailable') $('tool-list').innerHTML='';
        return;
      }
      choose(plan.name,plan.arguments);run(plan.arguments);
    } catch(e) {error(e);}
  }
  $('tools').onclick=$('footer-tools').onclick=()=>{
    $('request').value='';group='All';browse();showDialog('tool-dialog');
    if(window.innerWidth>760) $('request').focus();
  };
  $('quick-ask').innerHTML=requests.map(t=>'<button data-sample type="button">'+esc(t)+'</button>').join('');
  $('quick-ask').onclick=e=>{const el=e.target.closest('[data-sample]');if(el) {$('request').value=el.textContent;refresh();ask();}};
  $('categories').onclick=e=>{const el=e.target.closest('[data-group]');if(el) {group=el.dataset.group;refresh();}};
  $('tool-list').onclick=e=>{const el=e.target.closest('[data-name]');if(el) choose(el.dataset.name);};
  $('ask-form').onsubmit=e=>{e.preventDefault();ask();};
  $('back-tools').onclick=browse;
  $('request').oninput=()=>{group='All';message('tool-error','');refresh();};
  $('run-tool').onclick=()=>run();
  $('use-example').onclick=()=>choose(current.name,current.example);
  $('tool-inputs').oninput=()=>{
    clearResult();
    try {$('raw').value=JSON.stringify(values(current),null,2);}
    catch {$('raw').value='';}
  };
  $('raw').oninput=()=>{clearResult();};
  $('raw-editor').ontoggle=()=>{
    if(!current || $('raw-editor').open || !$('raw').value) return;
    try {const obj=parseJSON($('raw').value);if(plain(obj)) controls(current,obj);}
    catch(e) {error(e);}
  };
  $('tool-error').onclick=e=>{
    const id=e.target.closest('[data-choice]')?.dataset.choice;
    if(!id) return;
    if(current) {
      try {
        const obj=$('raw-editor').open?parseJSON($('raw').value):values(current);
        if(own(obj,'place')) {obj.place=Number(id);controls(current,obj);run(obj);}
        else message('tool-error','Use place ID '+id+' in the ambiguous input.');
      } catch(err) {error(err);}
    } else {
      const p=api.world.resolve(Number(id));
      $('assistant-note').textContent='Use '+p.name+', '+(p.regionCode?p.regionCode+', ':'')+p.country+' to disambiguate this request.';
      message('tool-error','');
    }
  };
  $('tool-dialog').onclose=()=>{current=null;clearResult();};
  return {open:(name,args)=>{choose(name,args);showDialog('tool-dialog');}};
}
