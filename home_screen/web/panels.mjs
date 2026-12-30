/* Render data as inert text. Only bundled SVG icons and fixed component
   templates are HTML. The app host never mounts a user's output as a page. */
import {escape,hash,human,json,label,object,own,parse,requireThat,save,saveJSON,title,why} from './contracts.mjs';
import {resultFile} from './portal.mjs';
import {icon} from './icons.mjs';

export const glyph=(key,kind='')=>'<span class="glyph '+escape(kind)+'">'+icon(key)+'</span>';
const engine={workflow:'Workflow',field:'Field Atlas',local:'Local Python',provider:'Setup required'};
const symbols={workflow:'transfer',local:'code',field:'globe',provider:'info'};
export function toolRow(item,brief=false){
  return '<button class="entry" data-tool="'+escape(item.name)+'">'+glyph(symbols[item.kind],item.kind)+
    '<span><b>'+escape(item.label)+'</b><code>'+escape(item.name)+'</code>'+
    (brief?'':'<small>'+escape(item.description)+'</small>')+'</span>'+
    (brief?icon('next'):'<span class="tag'+(item.available?'':' blocked')+'">'+engine[item.kind]+'</span>')+'</button>';
}
const cut=(a,n=440)=>a.length>n?a.slice(0,n)+'…':a;
const display=k=>title(k.replace(/([a-z])([A-Z])/g,'$1 $2'));
const scalar=v=>typeof v==='number'||typeof v==='string'||typeof v==='boolean';
const asText=v=>String(v);
const expand=(label,v)=>'<details><summary>'+escape(label)+'</summary><pre>'+escape(cut(json(v),24000))+'</pre></details>';
function compact(v,depth=0){
  if(depth>5)return '…';
  if(Array.isArray(v))return [...v.slice(0,12).map(e=>compact(e,depth+1)),...(v.length>12?['… '+(v.length-12)+' more']:[])];
  if(object(v))return Object.fromEntries(Object.entries(v).slice(0,40).map(([k,e])=>[k,k==='base64'?'[binary output]':compact(e,depth+1)]));
  return typeof v==='string'?cut(v,600):v;
}
export function summary(value,subject=''){
  if(scalar(value))return '<div class="resultbox"><strong class="big-answer">'+escape(cut(String(value)))+'</strong></div>';
  const data=object(value)?value:{rows:value};
  const pairs=Object.entries(data).filter(([,v])=>scalar(v) && asText(v).length<190);
  const terms=new Set(subject.toLowerCase().match(/[a-zA-Z0-9_]+/g)||[]);
  if(terms.has('average'))terms.add('mean');
  const first=pairs.find(([k])=>terms.has(k.toLowerCase()))||
    pairs.find(([k])=>['mean','result','converted','distanceKm','totalKm','answer','output','value'].includes(k));
  let html='';
  if(first){
    html+='<div class="resultbox" data-answer><span class="caption">'+escape(display(first[0]))+'</span><b class="big-answer">'+escape(first[1])+'</b></div>';
  }
  const details=pairs.filter(entry=>entry!==first).slice(0,10);
  if(details.length)html+='<div class="resultbox"><dl>'+details.map(([k,v])=>'<dt>'+escape(display(k))+'</dt><dd>'+escape(v)+'</dd>').join('')+'</dl></div>';
  const table=Object.values(data).find(e=>Array.isArray(e)&&e.length&&object(e[0])&&Object.values(e[0]).some(scalar));
  if(table){
    const cols=Object.keys(table[0]).filter(k=>scalar(table[0][k])).slice(0,9);
    html+='<div class="table-box"><table><thead><tr>'+cols.map(k=>'<th scope="col">'+escape(display(k))+'</th>').join('')+'</tr></thead><tbody>'+
    table.slice(0,22).map(r=>'<tr>'+cols.map(k=>'<td>'+escape(object(r)&&scalar(r[k])?cut(asText(r[k]),150):'')+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'+
    '<small>Showing '+Math.min(22,table.length)+' of '+table.length+' rows. Download the JSON for all columns and rows.</small>';
  }
  if(!html)html='<pre>'+escape(cut(json(compact(data)),2600))+'</pre>';
  return html;
}

export function downloadControls(root,item,note=()=>{}){
  const {raw,name,mime,sha256}=item;
  const block=document.createElement('div');block.className='resultbox';
  block.innerHTML='<strong>'+escape(name)+'</strong><span class="caption">'+human(raw.length)+' · SHA-256 checked</span>'+
    '<div class="actions"><button type="button" class="accent" data-save>'+icon('down')+'Save file</button></div>'+
    '<details><summary>File checksum</summary><p class="hash">'+escape(sha256)+'</p></details>';
  root.append(block);
  block.querySelector('[data-save]').onclick=()=>{
    try{save(raw,name,mime);note('Download requested. Check your browser’s downloads.');}catch(e){note(why(e));}
  };
  let file;
  try{
    file=new File([raw],name,{type:mime});
    if(!navigator.share||!navigator.canShare?.({files:[file]}))return;
  }catch{return;}
  const share=document.createElement('button');share.type='button';share.className='outline';share.innerHTML=icon('external')+'Share';
  share.onclick=async()=>{
    try{await navigator.share({files:[file]});}catch(e){if(e.name!=='AbortError')note('Sharing is unavailable. Use Save file.');}
  };
  block.querySelector('.actions').append(share);
}

function editor(form,defaults,schema={},limit=64512){
  const set=document.createElement('div');set.className='form-fields';
  const source=document.createElement('textarea');source.className='mono';source.spellcheck=false;
  source.setAttribute('aria-label','Arguments as JSON');source.rows=10;
  const toggle=document.createElement('button');toggle.type='button';toggle.className='link';
  const reset=document.createElement('button');reset.type='button';reset.className='link';reset.textContent='Reset example';
  const actions=document.createElement('div');actions.className='actions';actions.append(toggle,reset);
  const warn=document.createElement('p');warn.className='error';warn.setAttribute('role','alert');
  let access=[],advanced=false;
  const read=()=>{
    const out=advanced?parse(source.value,limit):Object.fromEntries(access.map(f=>f()));
    requireThat(object(out),'TYPE','Use named inputs in a JSON object.');
    return out;
  };
  function render(values,mode){
    advanced=mode || Object.keys(values).length>24;
    source.hidden=!advanced;set.hidden=advanced;toggle.hidden=Object.keys(values).length>24;
    toggle.textContent=advanced?'Use form':'Edit JSON';
    source.value=json(values);set.replaceChildren();access=[];
    if(advanced)return;
    for(const [name,v] of Object.entries(values)){
      const spec=own(schema.properties||{},name)?schema.properties[name]:{};
      const group=document.createElement('label');group.className='control';
      const cap=document.createElement('span');cap.textContent=display(name);
      const complex=v===null||typeof v==='object';
      const area=complex||(typeof v==='string'&&(v.length>68||v.includes('\n')||['text','content','csv','markdown','description'].includes(name)));
      const input=document.createElement(area?'textarea':'input');
      input.dataset.arg=name;input.autocomplete='off';input.spellcheck=false;
      group.append(cap,input);
      if(typeof v==='boolean'){
        input.type='checkbox';input.checked=v;input.style.justifySelf='start';
      }else{
        input.value=complex?json(v):String(v);
        if(complex)input.className='mono';
        if(typeof v==='number')input.inputMode='decimal';
        if(area)input.rows=Math.min(10,Math.max(3,input.value.split('\n').length));
        if(['date','start'].includes(name)&&typeof v==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(v))input.type='date';
      }
      let help=spec.description||'';
      if(Array.isArray(spec.enum))help+=' Choices include '+spec.enum.slice(0,8).join(', ')+'.';
      if(complex)help+=' Enter valid JSON.';
      if(help.trim()){
        const h=document.createElement('small');h.textContent=cut(help.trim(),320);group.append(h);
      }
      access.push(()=>{
        let value=input.value;
        if(typeof v==='boolean')value=input.checked;
        else if(typeof v==='number'){
          requireThat(/^-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?$/.test(value.trim())&&Number.isFinite(Number(value)),
            'TYPE','Enter a finite number for '+display(name)+'.');
          value=Number(value);
        }else if(complex)value=parse(value,limit);
        return [name,value];
      });
      set.append(group);
    }
  }
  toggle.onclick=()=>{
    try{render(read(),!advanced);warn.textContent='';}catch(e){warn.textContent=why(e);}
  };
  reset.onclick=()=>{render(defaults,false);warn.textContent='';};
  render(defaults,false);
  form.append(actions,set,source,warn);
  return {read,warn};
}
export function makePanels(api,handlers){
  const dialog=document.getElementById('panel'),body=document.getElementById('panel-main');
  const kind=document.getElementById('panel-kind'),heading=document.getElementById('panel-title');
  let seq=0,preview,busy=false,recover=null;
  const revoke=()=>{if(preview)URL.revokeObjectURL(preview);preview=null;};
  function close(){
    seq++;revoke();if(busy)api.stop();
    busy=false;recover=null;dialog.close();body.replaceChildren();
  }
  function open(tag,name,html=''){
    seq++;revoke();busy=false;recover=null;
    kind.textContent=tag;heading.textContent=name;
    body.innerHTML=html;
    if(!dialog.open)dialog.showModal();
    dialog.scrollTop=0;
    return seq;
  }
  const valid=s=>s===seq&&dialog.open;
  function fail(e,again){
    open('Request stopped','Check this request','<p role="alert" class="error">'+escape(why(e))+'</p>'+
      '<p>No external action was taken. Review the input, try a smaller file or choose a different tool.</p><div class="actions">'+
      (again?'<button id="retry" class="accent">Edit and retry</button>':'')+
      '<button class="outline" data-directory>Browse tools</button></div>');
    if(again)body.querySelector('#retry').onclick=again;
  }
  function wait(name,task,retry){
    const token=open('On this device',name,'<div class="loading" role="status"><span class="spinner"></span>'+escape(task)+'</div><button id="cancel" class="outline">Stop</button>');
    busy=true;recover=retry;
    body.querySelector('#cancel').onclick=()=>{
      if(!valid(token))return;
      const go=recover;api.stop();open('Stopped','Request cancelled','<p>No output was accepted.</p>');
      if(go){const b=document.createElement('button');b.textContent='Return to inputs';b.className='accent';b.onclick=go;body.append(b);}
    };
    return token;
  }
  dialog.addEventListener('cancel',e=>{e.preventDefault();close();});
  dialog.addEventListener('click',e=>{
    if(e.target.closest('[data-close]'))close();
    else if(e.target.closest('[data-directory]')){close();handlers.page('tools');}
  });
  async function picture(file,token){
    if(!valid(token)||!file||!['image/svg+xml','image/png','image/jpeg'].includes(file.mime?.split(';')[0]))return;
    preview=URL.createObjectURL(new Blob([file.raw],{type:file.mime}));
    const img=document.createElement('img');img.alt='Preview of '+file.name;img.className='preview';img.src=preview;
    img.onerror=()=>img.remove();body.prepend(img);
  }
  function actions(buttons){
    const div=document.createElement('div');div.className='actions';
    for(const [text,act] of buttons){
      const b=document.createElement('button');b.type='button';b.className='outline';b.textContent=text;
      b.onclick=()=>{try{act();}catch(e){handlers.note(why(e));}};
      div.append(b);
    }
    body.append(div);
  }
  function output(file,token){
    downloadControls(body,file,handlers.note);picture(file,token);
  }
  async function showResult(response,token,subject,again){
    const {name,result,receipt}=response;
    const file=await resultFile(result,receipt.file);
    if(!valid(token))return;
    const view=open('Result · '+receipt.engine,label(name),'<div class="status-line"><span class="light"></span>Verified · '+receipt.elapsedMs+' ms · 0 external calls</div>');
    handlers.remember(name);
    if(file)output(file,view);
    body.insertAdjacentHTML('beforeend',summary(result,subject)+expand('Inspect output',compact(result))+expand('Execution receipt',receipt));
    actions([['Edit inputs',again],['Save JSON',()=>saveJSON(result,name+'.json')],['Save receipt',()=>saveJSON({name,receipt},name+'.receipt.json')]]);
  }
  async function run(name,args,subject=''){
    const again=()=>tool(name,args);
    const s=wait(label(name),'Running locally and checking the output…',again);
    try{await showResult(await api.run(name,args),s,subject,again);}
    catch(e){if(valid(s))fail(e,again);}
  }
  async function tool(name,previous){
    const s=wait(label(name),'Loading input contract…');
    try{
      const item=await api.describe(name);
      if(!valid(s))return;
      if(!item.available){
        open('Setup required',item.label,'<p>'+escape(item.description)+'</p><code>'+escape(name)+'</code>'+
          '<p>This route requires a provider and explicit permission. No request was sent. Do not paste keys here.</p><button class="outline" data-directory>Browse local tools</button>');
        return;
      }
      open(engine[item.kind],item.label,'<p>'+escape(item.description)+'</p><code>'+escape(name)+'</code><p>'+(previous?'Check your inputs.':'Example inputs are ready to edit.')+' Everything runs on this device.</p><form class="editor" id="arguments"></form>');
      const form=body.querySelector('form'),args=editor(form,previous||item.args,item.schema,item.kind==='field'?516096:64512);
      const submit=document.createElement('button');submit.className='accent wide';submit.type='submit';submit.innerHTML=icon('play')+'Run tool';form.append(submit);
      const extra=document.createElement('div');extra.innerHTML=expand('Input contract',item.schema);body.append(extra);
      form.onsubmit=e=>{e.preventDefault();try{run(name,args.read());}catch(e){args.warn.textContent=why(e);}};
    }catch(e){if(valid(s))fail(e);}
  }
  async function ask(q){
    const id=wait('Your request','Matching a local tool…');
    try{
      const p=await api.plan(q);
      if(!valid(id))return;
      if(p.status==='ready')return run(p.name,p.args,q);
      if(p.status==='inputs')return tool(p.name);
      open(p.status==='choose'?'Local matches':'Needs attention',p.status==='choose'?'Choose a tool':'Try a different request',
        '<p>'+escape(p.message)+'</p>'+(p.options?.length?'<div class="compact">'+p.options.map(item=>toolRow(item,true)).join('')+'</div>':'')+
        '<button class="outline" data-directory>Browse tools</button>');
    }catch(e){if(valid(id))fail(e);}
  }
  async function download(group,key,title){
    const s=wait('Preparing download','Verifying '+title+'…');
    try{
      const f=await api.artifact(group,key);f.sha256=await hash(f.raw);
      if(!valid(s))return;
      const view=open('Checked on device',title,'<p>Save the full file to your device. Keep its checksum with it.</p>');
      output(f,view);
      actions([['Save checksum',()=>save(f.sha256+'  '+f.name+'\n',f.name+'.sha256','text/plain')]]);
    }catch(e){if(valid(s))fail(e);}
  }
  function project(id,previous){
    const preset=api.recipes().find(t=>t.id===id);
    if(!preset)return;
    open('Project · on device',preset.name,'<p>'+escape(preset.detail)+'. Edit these sample inputs before reviewing the steps.</p>'+
      '<p>'+({night:'Use a UTC instant with Z and a catalog target such as M42. A finder chart does not guarantee visibility.',
        days:'The start date is local to the named place. The study uses geometric daylight.',
        trip:'Enter UTC departure with Z and a constant speed in km/h. Arrival is a simple illustration without stops or weather.'})[id]+
      '</p><form class="editor" id="recipe"></form>');
    const form=body.querySelector('form'),inputs=editor(form,previous||preset.sample);
    const b=document.createElement('button');b.className='accent';b.textContent='Review project';b.type='submit';form.append(b);
    form.onsubmit=async e=>{
      e.preventDefault();
      let args;
      try{args=inputs.read();}catch(err){inputs.warn.textContent=why(err);return;}
      const again=()=>project(id,args);
      const s=wait('Reviewing project','Checking each step…',again);
      try{
        const spec=api.recipe(id,args),plan=await api.flow(spec);
        if(!valid(s))return;
        open('Review · no external calls',preset.name,'<p>'+plan.outline.length+' steps will run locally. Download a checked ZIP when complete.</p>'+
          '<ol>'+plan.outline.map(r=>'<li><b>'+escape(label(r.name))+'</b><br><code>'+escape(r.name)+'</code></li>').join('')+'</ol>'+
          expand('Review all inputs and connections',spec)+'<button class="accent" id="execute-project">'+icon('play')+'Create project ZIP</button>');
        actions([['Edit inputs',again],['Save plan',()=>saveJSON({spec,plan},id+'-plan.json')]]);
        body.querySelector('#execute-project').onclick=async()=>{
          const t=wait(preset.name,'Running '+plan.outline.length+' local steps and checking each result…',again);
          try{
            const r=await api.flow(spec,plan.review);
            if(!valid(t))return;
            const item=await api.bundle(r);
            if(!valid(t))return;
            const v=open('Verified · '+r.receipts.length+' steps',preset.name,
              '<p class="status-line"><span class="light"></span>ZIP ready · 0 external calls</p>');
            output({...item,name:'Pocket-'+id+'.zip'},v);
            const entries=r.results;
            body.insertAdjacentHTML('beforeend','<ul>'+item.manifest.outputs.map(e=>'<li><b>'+escape(e.name)+'</b> · '+human(e.bytes)+'</li>').join('')+'</ul>'+
              summary(entries.daylight||entries.journey||entries.objects)+expand('Inspect receipt and sources',item.manifest));
            actions([['Edit inputs',again],['Save receipt',()=>saveJSON(item.manifest,id+'-receipt.json')]]);
            const visual=entries.frame||entries.map;
            if(visual)await picture(await resultFile(visual),v);
          }catch(e){if(valid(t))fail(e,again);else if(dialog.open)handlers.note('Preview unavailable. Use the verified download.');}
        };
      }catch(e){if(valid(s))fail(e,again);}
    };
  }
  return {open,close,wait,valid,fail,body,tool,project,run,ask,download,actions,output};
}
