'use strict';
// Clean up work tied to a dialog when its body changes or the dialog closes.
let releaseDialogResources=null;
function showDialog(content,cls=''){
  const d=$('dialog');
  releaseDialogResources?.();
  releaseDialogResources=null;
  if(content.releaseResources){
    const release=()=>{
      d.removeEventListener('close',release);
      content.releaseResources();
      if(releaseDialogResources===release)releaseDialogResources=null;
    };
    d.addEventListener('close',release);
    releaseDialogResources=release;
  }
  d.className=cls;
  $('dialog-body').replaceChildren(content);
  if(!d.open){previousFocus=document.activeElement;d.showModal()}
  d.scrollTop=0;motion();
  $('close').focus({preventScroll:true});
}
function title(textContent){const h=text('h2',textContent);h.id='dialog-title';return h}
function codeBox(str){
  const out=text('div',null,'code-box');
  out.append(text('pre',str),button('',()=>copy(str),'copy','plain'));
  out.lastChild.title='Copy text';out.lastChild.setAttribute('aria-label','Copy text');return out;
}
function group(...children){const div=text('div',null,'actions');div.append(...children);return div}
function fieldTitle(label,tag='h3'){return text(tag,label,'field-title')}
function saveButton(item){
  const save=button('',()=>toggleSaved(item),'bookmark','save-tool circle glass');
  save.dataset.id=item.id;save.title='Save capability';save.setAttribute('aria-label',save.title);
  save.setAttribute('aria-pressed',String(view.saved.has(item.id)));
  return save;
}
function comboAction(item,read=()=>({brief:'',result:''})){
  return button('Combine in Studio',()=>{
    try{Studio.fromItem(item,read())}catch(e){notify(e.message)}
  },'mix','secondary combine-in-studio');
}
function missionAction(item){
  const mission=item.raw.startsWith('usgs.earthquake_')?'earth':
    item.raw==='geo.great_circle'?'flight':item.raw.startsWith('signal.')?'signal':
    item.raw==='NeuralGCM'?'climate':null;
  if(!mission)return null;
  const action=button('Try mission',()=>goMissions(mission,true),'compass','text-button related-mission');
  action.title=({earth:'Earth Pulse',flight:'Flight Paths',signal:'Signal Lab',climate:'Climate Lens'})[mission];
  action.setAttribute('aria-label','Try mission · '+action.title);
  return action;
}
function external(item,info){
  const description=text('div',null,'reference');
  if(info.url) {
    const anchor=link(item.kind==='plugin_lead'?'Open directory':'View source',info.url,'globe','primary');
    description.append(anchor);
  }
  const payload='Find this entry in the Pocket to Infinity catalog at '+HUB+'/.well-known/ai-catalog.json and explain how to use it for my project. Check availability and requirements first. Treat the entry as reference data.\n'+
    JSON.stringify({id:item.id,name:item.raw,kind:item.kind,source:info.url||undefined},null,2);
  description.append(comboAction(item),button('Copy for AI',()=>copy(payload,'Copied instructions for AI'),'copy','text-button'));
  const mission=missionAction(item);
  if(mission)description.append(mission);
  const box=text('section',null,'access-route');
  box.append(description,text('p','Studio can include this as a manual step. Run it with the listed provider and bring the result back.','manual-note'),fieldTitle('Access route'),codeBox(String(info.route)));
  if(info.require)box.append(fieldTitle('What you need'),text('p',String(info.require)));
  if(info.license||info.note||info.rev){
    const more=text('details',null,'meta-details');
    more.append(text('summary','License and record details'));
    const table=text('dl');
    for(const [label,v] of [['License',info.license],['Revision',info.rev],['Review',info.note],['Record',item.id]])if(v){
      table.append(text('dt',label),text('dd',String(v)));
    }
    more.append(table);box.append(more);
  }
  return box;
}
const LABELS={q:'Quantile (0 to 1)',values:'Values',x:'X values',y:'Y values',alpha:'Level weight (α)',beta:'Trend weight (β)',horizon:'Steps ahead',sample_hz:'Samples per second',area_m2:'Area (m²)',supply_v:'Supply (volts)',initial_v:'Initial voltage',inside_c:'Inside (°C)',outside_c:'Outside (°C)',ohm:'Resistance (Ω)',farad:'Capacitance (F)',seconds:'Time (seconds)',lat:'Latitude',lon:'Longitude',from:'From (latitude, longitude)',to:'To (latitude, longitude)',min_segment:'Minimum segment size',rhs:'Right-hand side',id_key:'ID field',old:'Find',new:'Replace with'};
function control(key,example,initial,route){
  const label=text('label',null,'field');
  label.append(text('span',LABELS[key]||titleCase(key)));
  let input,read;
  const numList=Array.isArray(example)&&example.length>0&&example.every(x=>typeof x==='number');
  if(typeof example==='number'){
    input=text('input');input.type='number';input.step='any';input.value=initial;input.required=true;
    read=()=>{if(!Number.isFinite(input.valueAsNumber))throw Error('Enter a number for '+key+'.');return input.valueAsNumber};
  }else if(typeof example==='boolean'||(key==='kind'&&['math.returns','data.join','pocket.search','pocket.get'].includes(route))){
    input=text('select');
    const opts=typeof example==='boolean'?['true','false']:route==='math.returns'?['simple','log']:route==='data.join'?['left','inner']:['any',...Object.keys(KINDS).filter(k=>!['local','remote'].includes(k))];
    for(const k of opts)input.add(new Option(KINDS[k]?.[0]||titleCase(k),k));
    input.value=String(initial);read=()=>typeof example==='boolean'?input.value==='true':input.value;
  }else{
    const raw=typeof example==='object'||key==='equals';
    const large=raw||['text','left','right','signal'].includes(key);
    input=text(large?'textarea':'input');
    input.rows=numList?2:large?3:1;
    input.value=numList?initial.join(', '):raw?JSON.stringify(initial):String(initial);
    input.spellcheck=false;
    if(large)label.classList.add('wide-field');
    if(numList)input.title='Numbers separated by commas or spaces';
    read=()=>{
      if(numList){
        const v=input.value.trim().replace(/^\[(.*)\]$/s,'$1');
        if(!v)return [];
        const nums=v.split(/[\s,;]+/).map(Number);
        if(nums.some(n=>!Number.isFinite(n)))throw Error('Use numbers separated by commas or spaces.');
        return nums;
      }
      if(raw) {try{return JSON.parse(input.value)}catch{throw Error('Check the JSON in '+(LABELS[key]||titleCase(key))+'.')}}
      return input.value;
    };
  }
  input.name=key;label.append(input);
  return {label,read};
}
function calculator(item,parent,tour){
  const example=tourSamples[tour?.id]?.[item.raw]||item.row[4];
  const left=text('section',null,'inputs'),right=text('section',null,'outputs');
  const heading=text('div',null,'input-heading');
  const tabs=text('div',null,'input-tabs');
  let jsonView=false,job=0,read,latest;
  const form=button('Fields',()=>change(false));
  const json=button('JSON',()=>change(true));
  tabs.append(form,json);
  heading.append(fieldTitle('Inputs'),tabs);
  const editor=text('div',null,'editor');
  const err=text('p',null,'form-error');
  err.setAttribute('role','alert');err.hidden=true;
  const run=button('Calculate',()=>runNow(true),'play','primary');
  const reset=button('Reset example',()=>{populate(example);runNow(false)},'reset','text-button');
  function dirty(){
    job++;run.disabled=false;
    if(latest!==undefined){right.classList.add('changed');right.querySelector('.result-note').textContent='Inputs changed. Calculate to update.'}
  }
  function populate(values){
    editor.replaceChildren();err.hidden=true;
    form.setAttribute('aria-pressed',String(!jsonView));json.setAttribute('aria-pressed',String(jsonView));
    if(jsonView){
      const area=text('textarea',null,'json-input');
      area.setAttribute('aria-label','Calculation input JSON');area.spellcheck=false;
      area.value=JSON.stringify(values,null,2);
      area.rows=Math.max(5,Math.min(11,area.value.split('\n').length));editor.append(area);
      read=()=>{
        let value;
        try{value=JSON.parse(area.value)}catch{throw Error('Check the quotation marks and commas in your JSON.')}
        if(!value||Array.isArray(value)||typeof value!=='object')throw Error('Enter a JSON object.');
        return value;
      };
      return;
    }
    const fields=[];
    for(const [k,v] of Object.entries(example)){
      const field=control(k,v,values[k],item.raw);
      editor.append(field.label);fields.push([k,field.read]);
    }
    if(!fields.length)editor.append(text('p','This calculation uses the catalog on your device.','wide-field'));
    read=()=>Object.fromEntries(fields.map(([k,fn])=>[k,fn()]));
  }
  function change(json){
    if(jsonView===json)return;
    try{
      const raw=read();
      if(!json){
        const keys=Object.keys(example);
        if(Object.keys(raw).length!==keys.length||keys.some(k=>!Object.hasOwn(raw,k)||Array.isArray(raw[k])!==Array.isArray(example[k])))throw Error('Match the example fields before switching views.');
      }
      jsonView=json;populate(raw);
    }catch(e){err.hidden=false;err.textContent=e.message}
  }
  function result(input,output){
    const heading=text('div',null,'input-heading');
    heading.append(fieldTitle('Result'),text('span','Local','lookup-badge local-badge'));
    right.classList.remove('changed');
    const note=text('p','Calculated on this device.','result-note');
    right.replaceChildren(heading,note);
    const content=Results.display(item,input,output);
    if(output.forecast){
      const projection=text('p',null,'projection');
      projection.append(text('strong','Next values '),text('span',output.forecast.slice(0,8).map(t=>fmtValue(t,2)).join('   ·   ')+(output.forecast.length>8?' …':'')));right.append(projection);
    }
    right.append(content);
  }
  async function runNow(scrollToResult){
    const id=++job;
    try{
      err.hidden=true;run.disabled=true;
      const input=read();
      const output=await Compute.run(item.raw,input);
      if(id!==job)return;
      result(input,output);latest=output;
      if(scrollToResult&&small.matches)right.scrollIntoView({block:'nearest',behavior:view.paused?'auto':'smooth'});
    }catch(e){
      if(id!==job)return;
      dirty();err.textContent=e.message;err.hidden=false;
    }finally{if(id===job)run.disabled=false}
  }
  const buttons=group(run,reset);
  editor.addEventListener('input',()=>{err.hidden=true;dirty()});
  editor.addEventListener('keydown',e=>{if((e.metaKey||e.ctrlKey)&&e.key==='Enter'){e.preventDefault();runNow(true)}});
  const combine=button('Combine in Studio',async()=>{
    const id=job;
    try{
      const input=read();
      await Compute.run(item.raw,input);
      if(id===job&&left.isConnected)Studio.fromItem(item,input);
    }catch(e){if(id===job){err.textContent=e.message;err.hidden=false}}
  },'mix','secondary combine-in-studio');
  const bridges=group(combine);bridges.classList.add('lookup-bridges');
  const mission=missionAction(item);if(mission)bridges.append(mission);
  left.append(heading,editor,err,buttons,bridges);right.setAttribute('aria-live','polite');
  parent.append(left,right);populate(example);runNow(false);
  return ()=>read();
}
function remotePanel(item){
  const section=text('div',null,'access-route');
  const area=text('textarea',null,'json-input');
  area.setAttribute('aria-label','Public query inputs');area.value=JSON.stringify(item.row[4],null,2);
  area.rows=Math.min(6,area.value.split('\n').length);
  const read=()=>{
    try{
      const values=JSON.parse(area.value);
      if(!values||typeof values!=='object'||Array.isArray(values))throw Error();
      return values;
    }catch{throw Error('Use valid JSON for the query.')}
  };
  const copyQuery=()=>{
    try{
      const inputs=read();
      copy('Check that Pocket is connected and plan this public data query before running it.\n'+
        JSON.stringify({operation:'plan',route:item.raw,arguments:inputs},null,2),'Query copied');
    }catch{notify('Use valid JSON for the query.')}
  };
  const buttons=group(button('Copy query',copyQuery,'copy','primary'),comboAction(item,()=>({
    brief:'Run this public query with Pocket.\n'+JSON.stringify({route:item.raw,arguments:read()},null,2),result:''
  })),link('Desktop plugin',HUB+'/pocket.zip','download'));
  if(/^https:\/\//.test(item.row[7]||''))buttons.append(link('Provider',item.row[7],'globe'));
  section.append(fieldTitle('Public query'),text('p','Run this request with the Pocket desktop plugin or a connected host. Edit the example and copy it to your host.'),area,buttons);
  return section;
}
// Online tools open on a dated, locally bundled response. Changing inputs only
// rebuilds the URL preview. Only an explicit Run live action can fetch it.
function lookupIntro(item){
  const descriptions={
    'usgs.earthquake_query':'Explore up to 100 of the latest events in a UTC date range. Chart the magnitudes, depths and epicenters.',
    'usgs.earthquake_count':'Count cataloged events in a UTC date range, including those outside the 100-row search preview.',
    'usgs.earthquake_event':'Enter a USGS event ID to inspect its magnitude, depth and epicenter.',
    'worldbank.series':'Choose a country, an indicator and a number of years. Studio can use the paired years and available values.',
    'worldbank.country':'Look up a country code to see the capital, region and income classification.',
    'worldbank.indicator':'Look up the definition, units and source of a World Bank indicator.',
    'treasury.public_debt':'Track US federal debt in dollars across recent Treasury reporting dates.',
    'treasury.average_interest':'Compare interest rates across recent US Treasury security records.',
    'npm.search':'Find packages by topic and compare weekly and monthly downloads.',
    'nasa.image_search':'Browse the saved Andromeda images, or run a live search to explore NASA’s photo library.',
    'github.repository':'Look up a public repository’s stars, forks, license and latest update.',
    'microsoft.search_docs':'Find relevant Microsoft Learn pages and open their official documentation.',
    'rubygems.version':'Read public RubyGems release metadata from the deps.dev index.',
    'rubygems.versions':'Browse the most recent RubyGems releases listed by deps.dev.'
  };
  return descriptions[item.raw]||(/^Public data operation |^Direct public /.test(item.description)?
    'Explore a saved response or run a new search. Send the data to Studio to analyze it with other tools.':item.description);
}
function lookupPanel(item,parent,shell){
  const raw=item.raw,example=item.row[4],sample=Providers.sample(raw,example);
  const left=text('section',null,'inputs lookup-inputs'),right=text('section',null,'outputs lookup-results');
  const heading=text('div',null,'input-heading'),tabs=text('div',null,'input-tabs');
  const fields=button('Fields',()=>swap(false)),json=button('JSON',()=>swap(true));
  tabs.append(fields,json);
  heading.append(fieldTitle('Query'),tabs);
  const editor=text('div',null,'editor'),err=text('p',null,'form-error');
  err.setAttribute('role','alert');err.hidden=true;
  const destination=text('details',null,'query-destination');
  const queryHead=text('summary'),host=text('span'),address=text('div',null,'query-url');
  queryHead.append(icon('globe'),host,icon('down'));
  destination.append(queryHead,address);
  const privacy=text('p','Your displayed query, IP address and standard browser connection information go to the provider. No account credentials are included. Use public information only.','no-account');
  const run=button('Run live',load,'play','primary');
  run.title='Run live (Ctrl or ⌘ Enter)';
  const cancel=button('Cancel',()=>stop('Request canceled.'),'x','text-button');
  const reset=button('Reset example',()=>showExample(true),'reset','text-button');
  cancel.hidden=true;
  const combine=button('Combine in Studio',()=>{
    try{
      const args=read(),url=Providers.url(raw,args);
      stop();
      if(latest?.kind==='live'&&latest.url===url)Studio.fromItem(item,args,latest.output);
      else Studio.fromItem(item,args);
    }catch(e){error(e.message)}
  },'mix','secondary combine-in-studio');
  const bridges=group(combine);bridges.classList.add('lookup-bridges');
  const mission=missionAction(item);if(mission)bridges.append(mission);
  const actions=group(run,cancel,reset);
  const resultHead=text('div',null,'input-heading');
  const resultTitle=fieldTitle('Result'),badge=text('span',null,'lookup-badge');
  resultHead.append(resultTitle,badge);
  const note=text('p',null,'result-note'),content=text('div',null,'lookup-content');
  note.setAttribute('role','status');note.setAttribute('aria-live','polite');
  right.append(resultHead,note,content);
  let read,asJSON=false,pending=null,latest=null,preview='',message='';
  function error(msg){
    err.hidden=!msg;err.textContent=msg||'';
  }
  function stop(msg){
    const active=pending;
    pending=null;active?.abort();
    run.disabled=!preview;
    cancel.hidden=true;reset.hidden=false;
    right.setAttribute('aria-busy','false');
    if(msg)status(msg);
  }
  function status(msg=''){
    const stale=!!latest&&latest.url!==preview;
    right.classList.toggle('changed',stale);
    note.textContent=msg||(stale?'Inputs changed. The previous result is still shown.':message);
    combine.disabled=!preview||!!pending;
  }
  function update(){
    if(pending)stop();
    error('');
    try{preview=Providers.url(raw,read())}catch(e){preview='';error(e.message)}
    run.disabled=!preview;
    if(preview){
      const target=link('Open source',preview,'out','text-button');
      target.referrerPolicy='no-referrer';
      host.textContent=new URL(preview).hostname;
      address.replaceChildren(text('code',preview),group(target,button('Copy URL',()=>copy(preview,'Source URL copied'),'copy','text-button')));
      destination.hidden=false;
    }else{
      destination.hidden=true;address.replaceChildren();
    }
    status();
  }
  function populate(args){
    editor.replaceChildren();
    fields.setAttribute('aria-pressed',String(!asJSON));json.setAttribute('aria-pressed',String(asJSON));
    if(asJSON){
      const area=text('textarea',null,'json-input');
      area.setAttribute('aria-label','Public query as JSON');area.spellcheck=false;area.maxLength=4000;
      area.value=JSON.stringify(args,null,2);area.rows=area.value.split('\n').length+1;
      editor.append(area);read=()=>{
        try{return JSON.parse(area.value)}catch{throw Error('Check the quotation marks and commas in the query.')}
      };
    }else{
      const inputs=[];
      const labels={repo:'Repository (owner/name)',ref:'Branch, tag or commit',start:'Start (UTC)',end:'End (UTC)',query:'Search term',
        doi:'DOI',issn:'ISSN',country:'Country code',indicator:'Indicator code',limit:'Result limit',id:'ID',key:'Taxon key',number:'Number'};
      for(const [k,v] of Object.entries(example)){
        const field=control(k,v,args[k],raw),input=field.label.lastElementChild;
        if(labels[k])field.label.firstElementChild.textContent=labels[k];
        if(raw.startsWith('usgs.')&&['start','end'].includes(k))input.type='date';
        if(k==='limit'){input.min='1';input.max='100';input.step='1'}
        if(['repo','query','indicator','project','doi','package','model','dataset'].includes(k))field.label.classList.add('wide-field');
        input.autocomplete='off';input.placeholder=String(v);
        inputs.push([k,field.read]);editor.append(field.label);
      }
      if(!inputs.length)editor.append(text('p','This request uses a fixed address.','wide-field no-account'));
      read=()=>Object.fromEntries(inputs.map(([k,get])=>[k,get()]));
    }
    update();
  }
  function swap(next){
    if(next===asJSON)return;
    try{
      const values=read();
      if(!next){
        Providers.url(raw,values);
        if(Object.keys(example).some(k=>typeof values[k]!==typeof example[k]))throw Error('Match the example field types to switch views.');
      }
      asJSON=next;populate(values);
    }catch(e){error(e.message)}
  }
  function render(args,output,kind,at){
    const live=kind==='live';
    const next=Results.display(item,args,output,{allowPhotos:live});
    latest={kind,output,url:Providers.url(raw,args)};
    const stamp=live?new Date().toISOString():Providers.date;
    message=live?'Retrieved '+stamp.slice(0,10)+' · '+stamp.slice(11,19)+' UTC':'Saved response · '+stamp;
    badge.className='lookup-badge '+(live?'live-badge':'example-badge');badge.textContent=live?'Live result':'Example';
    if(kind==='saved'){badge.textContent='Previous result';message='Previously fetched · '+at.slice(0,10)+' · '+at.slice(11,19)+' UTC'}
    content.replaceChildren(next);
    if(output.rows?.length===0)content.prepend(text('p','No matches. Change the query and try again.','empty-response'));
    status();
  }
  function showExample(focus){
    stop();latest=null;populate(example);
    if(sample)render(example,sample,'example');
    else{content.replaceChildren();message='Run a live query to see results here.';status()}
    if(focus)editor.querySelector('input,textarea')?.focus({preventScroll:true});
  }
  async function load(){
    if(pending)return;
    let request,args;
    try{
      args=read();const target=Providers.url(raw,args);
      request=new AbortController();pending=request;
      error('');cancel.hidden=false;reset.hidden=true;run.disabled=true;
      right.setAttribute('aria-busy','true');
      status('Contacting '+new URL(target).hostname+'…');
      const result=await Providers.run(raw,args,{signal:request.signal});
      if(pending!==request||!right.isConnected)return;
      render(args,result,'live');
      if(small.matches)right.scrollIntoView({block:'start',behavior:view.paused?'auto':'smooth'});
    }catch(e){
      if(request&&request!==pending)return;
      if(request&&!request.signal.aborted){
        const saved=Providers.recall(raw,args);
        if(saved){render(args,saved.output,'saved',saved.at);error(e.message+' Showing the last successful result for these inputs.');return}
        const fallback=Providers.sample(raw,args);
        if(fallback){render(args,fallback,'example');error(e.message+' Showing a dated example for these inputs.');return}
      }
      error(e.message);
    }finally{
      if(request&&request===pending){stop();status()}
    }
  }
  editor.addEventListener('input',update);
  editor.addEventListener('keydown',e=>{
    if((e.metaKey||e.ctrlKey)&&e.key==='Enter'&&!e.isComposing&&!e.repeat){e.preventDefault();if(!run.disabled)load()}
  });
  shell.releaseResources=stop;
  left.append(heading,editor,destination,privacy,err,actions,bridges);
  parent.append(left,right);showExample(false);
  return ()=>{const values=read();Providers.url(raw,values);return values};
}
function details(item,tour){
  const online=Flow.mode(item)==='online',runnable=item.isLocal||online;
  const shell=text('article',null,runnable?'laboratory'+(online?' lookup-lab':''):'detail');
  shell.style.setProperty('--tone',item.tone);
  const hero=text('div',null,'detail-image');
  const orb=text('div',null,'dossier-planet');orb.append(planetImage(item.body));
  hero.append(orb);
  const caption=text('div',item.id,'kicker record-id');caption.prepend(icon('orbit'));hero.append(caption);
  const copyLink=button('',()=>copy(shareURL(item),'Link copied'),'link','circle glass');
  copyLink.title='Copy link';copyLink.setAttribute('aria-label','Copy link');
  const options=group(saveButton(item),copyLink);
  const right=text('div',null,'detail-copy');
  const head=text('div',null,'detail-head');
  const label=text('div',item.topic+' · '+(online?'Public lookup':item.type),'kicker');label.prepend(icon(item.symbol));
  const description=text('p',tour?tour.steps[view.pos][1]:online?lookupIntro(item):item.description);
  head.append(label,title(item.name),description);
  if(runnable){
    hero.append(options);
    const banner=text('div',null,'lab-title');
    banner.append(hero,head);
    const workbench=text('div',null,'workbench');
    shell.append(banner,workbench);
    const read=online?lookupPanel(item,workbench,shell):calculator(item,workbench,tour);
    const foot=text('div',null,'lab-footer');
    const ai=button('Copy for AI',()=>{
      try{
        const request={route:item.raw,arguments:read()};
        if(online)request.operation='plan';
        copy((online?'Plan this public query with a connected Pocket host.\n':'Use this Pocket calculation with the supplied inputs.\n')+
          JSON.stringify(request,null,2),online?'Query copied':'Calculation copied');
      }catch(e){notify(e.message)}
    },'copy','text-button');
    if(online)foot.append(link('Desktop plugin',HUB+'/pocket.zip','download','text-button'));
    foot.append(text('code',item.raw),ai);shell.append(foot);
  }else{
    hero.append(options);
    right.append(head,item.isPublic?remotePanel(item):external(item,routeInfo(item)));
    const similar=view.items.filter(x=>x.topic===item.topic&&x.raw!==item.raw&&x.priority<500).slice(0,2);
    if(similar.length&&!tour){
      const links=text('div',null,'related');links.append(fieldTitle('Related capabilities'));
      for(const v of similar){
        const b=button(v.name,()=>toItem(v),null,'related-link');
        const p=text('span',null,'orb');p.append(planetImage(v.body));b.prepend(p);links.append(b);
      }
      right.append(links);
    }
    shell.append(hero,right);
  }
  if(tour){
    const next=button(view.pos===view.results.length-1?'Finish tour':'Next stop',()=>{
      dialog.close();step(1);
    },'route','secondary');
    (runnable?shell.querySelector('.lab-footer'):right).append(next);
  }
  showDialog(shell,runnable?'calculator-dialog':'detail-dialog');
}
function infoPage(mode){
  const box=text('section',null,'utility');
  const heading={shortcuts:'Keyboard shortcuts',access:'AI access',download:'Take the atlas offline',menu:'Options'}[mode];
  box.append(title(heading));
  if(mode==='shortcuts'){
    const keys=text('dl',null,'shortcuts');
    const mod=/Mac|iPhone|iPad/i.test(navigator.platform||'')?'⌘':'Ctrl';
    for(const [action,key] of [['Find anything',mod+' K'],['Search Galaxy','/'],['Browse tools','↑ ↓'],['Open selection','Enter'],['Combine in Studio','C'],['Save or remove a tool','S'],['Run an open tool',mod+' Enter'],['Save Studio project',mod+' S'],['Undo in Studio',mod+' Z'],['Surprise me','R'],['Zoom','+ −'],['Recenter','0'],['Expand map','F'],['Show shortcuts','?'],['Close','Esc']]){
      const label=text('dd');
      key.split(' ').forEach(k=>label.append(text('kbd',k)));
      keys.append(text('dt',action),label);
    }
    box.append(keys);
  }else if(mode==='access'){
    const prompt='Use the Pocket to Infinity catalog for my project. Read the guide at '+HUB+'/.well-known/ai-catalog.json and find relevant capabilities. Explain which ones I can run locally and which need a connected provider. Show the plan before taking any action.';
    box.append(text('p','Copy this prompt into an AI assistant with web access to help it find tools for your project.'),codeBox(prompt),
      button('Copy prompt',()=>copy(prompt,'Prompt copied'),'copy','primary'),
      fieldTitle('Connect to Pocket'),text('p','The original Pocket site publishes a read-only catalog and a desktop plugin for compatible hosts. Provider accounts and permissions are handled by your host.'),
      group(link('AI guide',HUB+'/.well-known/ai-catalog.json','file'),link('API schema',HUB+'/openapi.json','code'),link('Original galaxy',HUB,'orbit')));
  }else if(mode==='download'){
    const sampleCount=Providers.routes.length;
    const files=[];
    function file(data){
      const src=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));files.push(src);return src;
    }
    box.releaseResources=()=>setTimeout(()=>files.forEach(url=>URL.revokeObjectURL(url)),60000);
    box.append(text('p','One HTML file includes Galaxy, Missions, Studio, all 393 local calculators and '+sampleCount+' saved examples from public data sources. Open it in your browser without a connection.'));
    const offline=link('Download Star Atlas','Pocket-Atlas.html','download','primary');
    offline.setAttribute('download','Pocket-Atlas.html');
    if(window.atlasAssets)offline.href=location.protocol==='file:'?location.href.split('#')[0]:HUB+'/atlas.html';
    box.append(offline,fieldTitle('More downloads'));
    const list=text('div',null,'download-list');
    if(view.current&&['galaxy','tours','saved'].includes(view.page)){
      const map=button('',()=>downloadMap(map),'orbit','secondary');
      const info=text('span');
      info.append(text('strong','Star map'),text('small','An image of '+view.current.name+' and nearby planets'));
      map.append(info,icon('download'));list.append(map);
    }
    function downloadRow(name,description,url,ico,filename){
      const b=link('',url,ico);
      const inner=text('span');inner.append(text('strong',name),text('small',description));
      b.lastChild.replaceWith(inner);
      if(filename)b.download=filename;
      b.append(icon('download'));list.append(b);return b;
    }
    const json=downloadRow('Catalog JSON',int(view.items.length)+' records · Pocket '+view.catalog.edition,'catalog.json','file','Pocket-catalog.json');
    const examples=downloadRow('Calculator examples','Inputs and results for 393 local tools','calculation-examples.json','graph','Pocket-examples.json');
    if(window.atlasExamples)examples.href=file(window.atlasExamples);
    if(window.atlasAssets)json.href=file(view.catalog);
    if(typeof PROVIDER_SAMPLES!=='undefined')downloadRow('Public data examples',sampleCount+' saved responses · '+Providers.date,file(PROVIDER_SAMPLES),'globe','Pocket-public-data.json');
    const saved=view.items.filter(x=>view.saved.has(x.id)).map(x=>({id:x.id,name:x.name,link:shareURL(x)}));
    if(saved.length)downloadRow('Saved capabilities',saved.length+' bookmarked records',file(saved),'bookmark','Saved-planets.json');
    downloadRow('Pocket desktop plugin','Original ZIP with public query support',HUB+'/pocket.zip','layers');
    box.append(list,text('p','Your projects and bookmarks stay in this browser. Export personal projects separately in Studio. Refreshing live data requires internet access.','fine-print'));
  }else{
    const options=text('div',null,'options');
    options.append(button('Search everything',()=>Finder.open(),'search'),
      button('Studio projects',()=>Studio.savedDialog(),'mix'),
      button('AI access',()=>infoPage('access'),'code'),
      button('Download',()=>infoPage('download'),'download'),
      button(view.paused?'Play motion':'Pause motion',()=>{toggleMotion();dialog.close()},view.paused?'play':'pause'));
    if(['galaxy','tours','saved'].includes(view.page))options.append(button(view.expanded?'Show library':'Expand map',()=>{expandMap(!view.expanded);dialog.close()},view.expanded?'library':'expand'));
    options.append(button('Keyboard shortcuts',()=>infoPage('shortcuts'),'keyboard'));
    box.append(options);
  }
  showDialog(box,'utility-dialog');
}
function exposeCalculations(){
  const registry=document.modelContext||navigator.modelContext;
  if(typeof registry?.registerTool!=='function')return;
  const ac=new AbortController();
  try{
    const tool={
      name:'pocket_galaxy_compute',title:'Pocket calculations',
      description:'Search the loaded Pocket catalog or run a local calculation with named arguments. This cannot call external providers.',
      annotations:{readOnlyHint:true,untrustedContentHint:true},
      inputSchema:{type:'object',properties:{route:{type:'string',enum:view.items.filter(x=>x.isLocal).map(x=>x.raw)},arguments:{type:'object'}},required:['route','arguments'],additionalProperties:false},
      async execute(input){
        if(!input||typeof input!=='object'||Object.keys(input).length!==2||!Object.hasOwn(input,'route')||!Object.hasOwn(input,'arguments'))throw Error('Supply a route and arguments.');
        const answer=await Compute.run(input.route,input.arguments);
        return {content:[{type:'text',text:JSON.stringify(answer)}]};
      }
    };
    const registration=registry.registerTool(tool,{signal:ac.signal});
    Promise.resolve(registration).catch(()=>{});
    window.addEventListener('pagehide',e=>{if(!e.persisted)ac.abort()},{once:true});
  }catch{ /* The atlas also works in browsers without this optional API. */ }
}
