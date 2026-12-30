/* Pocket Home is a first-party front end over a frozen, by-name API.
   No provider credentials, remote embedding, account state or telemetry. */
import {escape,human,label,own,requireThat,title,why} from './contracts.mjs';
import {createPortal} from './portal.mjs';
import {bindHost} from './host.mjs';
import {icon,icons} from './icons.mjs';
import {artwork} from './art.mjs';
import {glyph,makePanels,toolRow} from './panels.mjs';
import {studio} from './studio.mjs';

const el=id=>document.getElementById(id);
const names={field:'Field Atlas',workbench:'Workbench',atlas:'Star Atlas',galaxy:'Galaxy'};
const where={all:'Everything',ready:'On device',field:'Field Atlas',local:'Python',workflow:'Workflows',provider:'Needs setup'};
const categories={all:'Everything',app:'Apps',desktop:'Portable',tools:'Python tools',sources:'Source ZIPs'};
const locale=n=>n.toLocaleString('en-US');
const suggestions={
  sun:()=> 'Sunset in Tokyo on '+new Date().toISOString().slice(0,10),
  data:()=> 'Mean of 11, 19, 24, 30',
  pdf:()=> 'Make a PDF: Night notes | Bring the telescope | Check the sunset time'
};
const projectCard=(kind,key,image,heading,detail)=>'<button class="project" data-'+kind+'="'+escape(key)+'">'+
  glyph(image)+'<span><b>'+escape(heading)+'</b><small>'+escape(detail)+'</small></span>'+icon('next')+'</button>';
function filters(root,names,selected,onSelect){
  for(const [key,label] of Object.entries(names)){
    const b=document.createElement('button');b.textContent=label;b.dataset.kind=key;
    b.setAttribute('aria-pressed',String(key===selected));
    b.onclick=()=>{
      for(const tab of root.children)tab.setAttribute('aria-pressed',String(tab===b));
      onSelect(key);
    };root.append(b);
  }
}
function directory(api,items){
  const q=el('query'),group=el('groups'),more=el('more-tools');
  let limit=28,category='all';
  const groups=[...new Set(items.map(t=>t.group))].sort();
  group.add(new Option('All topics',''));
  for(const g of groups)group.add(new Option(title(g),g));
  function render(){
    const matched=api.search(q.value,2000,category).filter(t=>!group.value||t.group===group.value);
    el('hits').textContent=locale(matched.length)+' '+(matched.length===1?'match':'matches');
    el('tool-items').innerHTML=matched.length?matched.slice(0,limit).map(row=>toolRow(row)).join(''):
      '<div class="resultbox"><p>No tools match these filters.</p><button class="outline" id="clear-filters">Reset filters</button></div>';
    if(!matched.length)el('clear-filters').onclick=()=>{q.value='';group.value='';el('kinds').firstElementChild.click();q.focus();};
    more.hidden=matched.length<=limit;
  }
  function head(){limit=28;render();}
  q.oninput=head;group.onchange=head;more.onclick=()=>{limit+=28;render();};
  filters(el('kinds'),where,category,k=>{category=k;group.value='';head();});render();
}
function downloads(cfg,modal){
  const q=el('file-query'),more=el('more-files'),files=[];
  let limit=18,category='all';
  const push=(g,k,title,detail,spec)=>files.push({group:g,key:k,title,detail,...spec});
  push('desktop','portable','Pocket Portable','Full CLI, desktop launcher and MCP for Python',cfg.kit.desktop);
  for(const k of ['workbench','field','galaxy','atlas']){
    const row=cfg.files[k]||cfg.kit.documents['Pocket-'+(k==='galaxy'?'Galaxy':'Atlas')+'.html'];
    push('app',k,names[k],'Standalone HTML',row);
  }
  for(const g of ['sources','tools']){
    for(const [k,v]of Object.entries(cfg.kit[g]))push(g,k,g==='sources'?k:label(k),v.name,v);
  }
  const glyphs={app:'globe',desktop:'box',sources:'folder',tools:'code'};
  el('featured-files').innerHTML=files.slice(0,3).map((f,i)=>projectCard('download',i,glyphs[f.group],f.title,human(f.bytes)+' · '+f.detail)).join('');
  function render(){
    const terms=q.value.toLowerCase().trim().split(/\s+/);
    const hit=files.map((f,i)=>({...f,i})).filter(f=>(category==='all'||f.group===category)&&
      terms.every(t=>[f.title,f.detail,f.key,f.name].join(' ').toLowerCase().includes(t)));
    el('file-status').textContent=locale(hit.length)+' of '+locale(files.length)+' files · Python tools need Python 3.12+';
    el('file-items').innerHTML=hit.length?hit.slice(0,limit).map(f=>'<button class="entry" data-download="'+f.i+'">'+
      glyph(glyphs[f.group])+'<span><b>'+escape(f.title)+'</b><small>'+escape(f.detail)+' · '+human(f.bytes)+'</small></span>'+icon('down')+'</button>').join(''):
      '<p>No matching downloads. Try another category or name.</p>';
    more.hidden=limit>=hit.length;
  }
  q.oninput=()=>{limit=18;render();};more.onclick=()=>{limit+=18;render();};
  filters(el('file-types'),categories,category,k=>{category=k;limit=18;render();});
  render();
  return i=>{const f=files[Number(i)];if(f)modal.download(f.group,f.key,f.title);};
}

function information(modal,cfg){
  const summary=cfg.proof;
  const canKeep=window.isSecureContext && ['https:','http:'].includes(location.protocol) && !!navigator.serviceWorker &&
    /\/(?:index\.html)?$/.test(location.pathname) && !location.search;
  const v=modal.open('Pocket to Infinity','Offline options',
    '<p>This edition runs on your device. Selected files are held in memory. Save your work before closing. Clearing recent tools removes names from this tab only.</p>'+
    (canKeep?'<p>Keep a checked copy in this browser. This will fetch only the app and its icons from this app’s own server. Allow up to 100 MB of storage on a dedicated app address.</p><button class="accent" id="retain">'+icon('down')+'Keep offline</button><p role="status" id="retention"></p>':
      '<p>This single HTML file includes the runtime and data. Keep a copy in Files. A browser with local file support, WebAssembly, streams and Web Crypto is required. File previews may disable scripts.</p>')+
    '<details><summary>Add to your Home Screen</summary><p>On a trusted HTTPS installation, open this app in Safari. Tap Share, then Add to Home Screen. On Android, use the browser’s install menu. Use Keep offline here first. Browser storage can be evicted. Keep your downloaded ZIP.</p></details>'+
    '<details><summary>What is verified?</summary><p>'+locale(summary.local)+' Pocket tools and '+cfg.fieldCount+' field operations have local browser examples. '+summary.workflow_count+' workflows combine operations. The '+summary.standalone_subset+' Python downloads overlap the Pocket tools. '+summary.provider_plans+' routes need a provider and are disabled.</p>'+
    '<p>Checks compare digests and file contents. They do not guarantee that every result is right for your purpose. This build makes no live provider calls. Plans require review.</p></details>'+
    '<details><summary>Sources and limits</summary><p>Geography by GeoNames contributors, CC BY 4.0, and Natural Earth. IAU star names. JPL numerical elements. HYG 4.1 by David Nash and OpenNGC by Mattia Verga, adapted under CC BY-SA 4.0. The full sources, modifications and license are in the handoff. See Field Atlas for observing limits and Workbench for bundled software notices.</p><p>Sky and travel calculations are approximate. Avoid direct solar viewing. Do not rely on them for navigation or safety decisions.</p></details>'+
    '<button class="outline" data-open="library">Open software notices</button>');
  if(!canKeep)return;
  const btn=el('retain'),note=el('retention');
  btn.onclick=async()=>{
    btn.disabled=true;note.textContent='Verifying this installation…';
    try{
      const scope=new URL('./',location.href).href,script=new URL('sw.js',scope).href;
      const existing=await navigator.serviceWorker.getRegistration(scope);
      if(existing){
        const active=existing.active||existing.waiting||existing.installing;
        requireThat(existing.scope===scope && active?.scriptURL===script,'SCOPE','Another app manages this address. Use the standalone file.');
      }
      const reg=await navigator.serviceWorker.register(script,{scope,updateViaCache:'none'});
      const worker=reg.installing||reg.waiting||reg.active;
      requireThat(worker,'INSTALL','Offline installation is unavailable.');
      await new Promise((resolve,reject)=>{
        const time=setTimeout(()=>reject(Error('Installation timed out. Keep the original ZIP and try again.')),75000);
        const check=()=>{
          if(['activated','installed','redundant'].includes(worker.state)){
            clearTimeout(time);worker.removeEventListener('statechange',check);
            if(worker.state==='redundant')reject(Error('Files could not be verified. Check this installation and storage space.'));
            else resolve();
          }
        };
        worker.addEventListener('statechange',check);check();
      });
      if(modal.valid(v))note.textContent=worker.state==='installed'?'Files verified. Close other app tabs and reopen to finish.':
        'Verified offline copy ready. Keep the original ZIP as a backup.';
    }catch(e){if(modal.valid(v)){btn.disabled=false;note.textContent=why(e);}}
  };
}

export function start(){
  const cfg=JSON.parse(el('catalog').textContent);
  const portal=createPortal(cfg,el('portal')),api=bindHost(portal);
  Object.defineProperty(window,'PocketHome',{value:api});
  const items=api.list();
  let timer,opened=null,lastButton,token=0,position=0,recents=[];
  function note(s){
    clearTimeout(timer);el('notice').textContent=s;el('notice').hidden=!s;
    if(s)timer=setTimeout(()=>{el('notice').hidden=true;},4100);
  }
  function remember(name){
    recents=name?[name,...recents.filter(n=>n!==name)].slice(0,6):[];
    el('recent').hidden=!recents.length;
    el('recents').innerHTML=recents.map(n=>'<button data-tool="'+escape(n)+'">'+escape(label(n))+'</button>').join('');
  }
  function page(k){
    const section=el(k);if(!section?.hasAttribute('data-section'))return;
    if(el('panel').open)modal.close();
    for(const p of document.querySelectorAll('[data-section]'))p.hidden=p!==section;
    for(const chip of document.querySelectorAll('nav [data-page]')){
      if(chip.dataset.page===k)chip.setAttribute('aria-current','page');else chip.removeAttribute('aria-current');
    }
    el('suggestions').hidden=true;
    window.scrollTo(0,0);
    el('content').focus({preventScroll:true});
  }
  const modal=makePanels(api,{note,page,remember});
  const queue=studio(api,cfg.studio,note);
  function leave(){
    token++;portal.hide();el('portal').hidden=true;el('shell').hidden=false;
    opened=null;el('export-app').disabled=false;note('');window.scrollTo(0,position);lastButton?.focus({preventScroll:true});
  }
  async function launch(key,control){
    if(queue.busy()){note('Wait for File Studio or stop its current action first.');return;}
    if(el('panel').open)modal.close();
    const k=key==='library'?'workbench':key;
    if(!own(names,k))return;
    const s=++token;position=window.scrollY;lastButton=control;
    el('suggestions').hidden=true;el('app-name').textContent=names[k];opened=k;
    el('export-app').disabled=true;el('shell').hidden=true;el('portal').hidden=false;note('Opening '+names[k]+'…');
    try{
      const frame=await portal.show(k,()=>s===token);
      if(!frame||s!==token)return;
      if(key==='library')frame.contentDocument.getElementById('library')?.click();
      el('export-app').disabled=false;note('');
    }catch(e){if(s===token){leave();modal.fail(e);}}
  }
  el('leave').onclick=leave;
  el('export-app').onclick=()=>{if(opened)modal.download('app',opened,names[opened]);};
  el('clear-recent').onclick=()=>remember();
  icons(document);
  el('projects').innerHTML=api.recipes().map(p=>projectCard('flow',p.id,p.glyph,p.name,p.detail)).join('');
  el('catalog-count').textContent=locale(cfg.proof.local+cfg.fieldCount)+' local operations · '+cfg.proof.workflow_count+
    ' workflows · '+cfg.proof.provider_plans+' need setup';
  directory(api,items);
  const download=downloads(cfg,modal);
  el('install').onclick=el('about').onclick=()=>information(modal,cfg);
  const ask=el('ask'),input=el('intent'),list=el('suggestions');
  ask.onsubmit=e=>{
    e.preventDefault();list.hidden=true;
    if(!input.value.trim()){input.focus();note('Type a task or choose an example.');return;}
    modal.ask(input.value);
  };
  input.oninput=()=>{
    const q=input.value.trim();
    const rows=q.length>=2&&q.length<=130&&!/[{}:\r\n]/.test(q)?api.search(q,5):[];
    list.hidden=!rows.length;
    list.innerHTML=rows.map(item=>toolRow(item,true)).join('');
  };
  ask.onkeydown=e=>{
    if(e.key==='Escape'){list.hidden=true;input.focus();return;}
    if(list.hidden||!['ArrowDown','ArrowUp'].includes(e.key))return;
    const all=[input,...list.querySelectorAll('button')];
    e.preventDefault();all[(all.indexOf(e.target)+(e.key==='ArrowUp'?-1:1)+all.length)%all.length].focus();
  };
  document.addEventListener('focusin',e=>{if(!ask.contains(e.target))list.hidden=true;});
  document.addEventListener('click',e=>{
    const b=e.target.closest('button');
    if(!ask.contains(e.target))list.hidden=true;
    if(!b)return;
    const d=b.dataset;
    if(d.page)page(d.page);
    if(d.open)launch(d.open,b);
    if(d.example){input.value=suggestions[d.example]();input.focus();input.setSelectionRange(0,input.value.length);}
    if(d.tool){list.hidden=true;modal.tool(d.tool);}
    if(d.flow)modal.project(d.flow);
    if(d.download!==undefined)download(d.download);
  });
  document.addEventListener('keydown',e=>{
    if(e.key==='/'&&!e.ctrlKey&&!e.metaKey&&!e.altKey&&!el('panel').open&&!opened&&
       !e.target.matches('input,textarea,select,[contenteditable]')&&!el('home').hidden){
      e.preventDefault();input.focus();
    }
  });
  if(['https:','http:'].includes(location.protocol)){
    for(const [rel,href] of [['manifest','app.webmanifest'],['apple-touch-icon','icon-180.png']]){
      const link=document.createElement('link');link.rel=rel;link.href=href;document.head.append(link);
    }
  }
  requestAnimationFrame(()=>artwork(cfg.earth));
}
