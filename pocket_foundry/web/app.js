'use strict';
const $ = id => document.getElementById(id);
const json = value => JSON.stringify(value,null,2);
function make(tag,text,cls) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (cls) el.className = cls;
  return el;
}
function group(cls,...items) {
  const el = make('div',undefined,cls);
  el.append(...items);
  return el;
}
function button(text,fn,cls) {
  const b = make('button',text,cls);
  b.type='button';
  b.onclick=()=>perform(fn);
  return b;
}
function disclosure(title,...items) {
  const d = make('details');
  d.append(make('summary',title),...items);
  return d;
}
function field(caption,value='',lines=0) {
  const label=make('label',caption), input=make(lines?'textarea':'input');
  input.value=value;
  if(lines) { input.rows=lines; input.spellcheck=false; label.className='full'; }
  label.append(input);
  return {label,input};
}
function status(text='',error=false) {
  $('status').textContent=text;
  $('status').className=error?'error':'';
  $('status').hidden=!text;
  if(text) $('status').scrollIntoView({block:'nearest'});
}
let busy=false;
async function perform(fn) {
  if(busy) return;
  busy=true;
  status();
  document.querySelectorAll('button').forEach(b=>b.disabled=true);
  document.querySelector('main').setAttribute('aria-busy','true');
  try {await fn();}
  catch(err){status(err.message||'This operation could not finish.',true);}
  finally {
    busy=false;
    document.querySelectorAll('button').forEach(b=>b.disabled=false);
    document.querySelector('main').removeAttribute('aria-busy');
  }
}
async function api(action,payload={}) {
  const res=await fetch('/api',{
    method:'POST',headers:{'Content-Type':'application/json','X-Pocket':'1'},
    body:JSON.stringify({...payload,action})
  }).catch(()=>null);
  if (!res) {
    $('connection').textContent='Disconnected';
    $('connection').className='';
    throw Error('Pocket is offline. Check the local server and refresh.');
  }
  const data=await res.json();
  if(!data.ok || !res.ok) throw Error(data.error || 'Pocket declined this request.');
  $('connection').textContent='Local runtime';
  $('connection').className='ready';
  return data.result;
}
const pages={
  tools:['Run a tool','Choose a tool, review its inputs and run it locally.','Tool library'],
  workflows:['Build a workflow','Pass results between tools and check the dependencies before running.','Workflows'],
  history:['Run history','Inspect results, reopen inputs or turn a successful run into a new tool.','Recent runs'],
  memory:['Project memory','Keep notes in this workspace and search them later.','Search memory']
};
const types={native:'Built-in',gateway:'Gateway',saved:'Saved tool'};
let page='tools', kind='all', catalog={tools:[],workflows:[]}, historyList=[], notes=[], matched=null;
const selected={tools:'sales.dashboard'}, drafts=new Map();
const editor=$('editor'), results=$('results');
const object=v=>v!==null && typeof v==='object' && !Array.isArray(v);
const stamp=v=>v && !isNaN(Date.parse(v)) ? new Date(v).toLocaleString() : String(v||'');
function parse(text,label){
  try{return JSON.parse(text);}
  catch{throw Error('Check the JSON in '+label+'.');}
}
function readList() {
  if(page==='tools') return catalog.tools.filter(t=>kind==='all'||t.kind===kind);
  if(page==='workflows') return catalog.workflows;
  if(page==='history') return historyList.map(r=>({...r,title:r.tools.join(' → '),description:stamp(r.created)}));
  return notes.map(n=>({...n,description:n.text}));
}
function drawList(){
  const term=$('query').value.trim().toLowerCase();
  const items=matched || readList().filter(i=>page==='memory'||[i.id,i.title,i.description].join(' ').toLowerCase().includes(term));
  $('count').textContent=items.length+(items.length===1?' item':' items');
  $('items').replaceChildren();
  for (const item of items) {
    const b=button(item.title||item.id,()=>choose(item));
    b.setAttribute('aria-pressed',selected[page]===item.id);
    b.append(make('small',item.description ||types[item.kind] ||item.id));
    $('items').append(b);
  }
  if(!items.length) $('items').append(make('p','No matches. Try another search.','small'));
}
async function navigate(next,preferred,request) {
  const catalogNext=await api('catalog');
  const entries=next==='history'?await api('history'):next==='memory'?await api('search',{query:''}):[];
  page=next;
  matched=null;
  catalog=catalogNext;
  if(next==='history') historyList=entries;
  if(next==='memory') notes=entries;
  if(preferred){ selected[page]=preferred;kind='all'; }
  const [heading,subtitle,label]=pages[page];
  $('title').textContent=heading;
  $('subtitle').textContent=subtitle;
  $('query-label').textContent=label;
  $('query').value='';
  $('query').placeholder=page==='memory'?'Search saved text':'Search '+label.toLowerCase();
  $('filter').hidden=page!=='tools';
  $('match').hidden=page!=='tools';
  $('advisors').hidden=page!=='tools';
  $('import').hidden=page!=='tools';
  for(const b of document.querySelectorAll('[data-page]')){
    if(b.dataset.page===page)b.setAttribute('aria-current','page');
    else b.removeAttribute('aria-current');
  }
  for(const b of document.querySelectorAll('[data-kind]')) b.setAttribute('aria-pressed',b.dataset.kind===kind);
  const list=readList();
  const target=list.find(i=>i.id===selected[page])||list[0];
  if(request){
    selected[page]=null;
    drawList();clearOutput();
    workflowEditor({title:'Reopened workflow',request,id:'reopened'},true);
  }else if(page==='memory'||!target){
    clearOutput();drawList();editor.replaceChildren();
    if(page==='memory') noteEditor();
    else editor.append(make('h2','No entries yet'),make('p','Choose a different filter or run a tool to start.'));
  }else await choose(target,false);
}
async function choose(item,focus=true) {
  selected[page]=item.id;
  drawList();clearOutput();editor.replaceChildren();
  if(page==='tools') toolEditor(item);
  if(page==='workflows') workflowEditor(item);
  if(page==='history'){
    const run=await api('get',{id:item.id});
    editor.append(make('div',stamp(run.created),'eyebrow'),make('h2',item.title||item.id),
      disclosure('Original inputs',make('pre',json(run.request))),
      group('actions',button('Reopen inputs',()=>reopen(run.request)),button('Run again',()=>execute(run.request),'primary')));
    showRun(run);
  }
  if(page==='memory') noteEditor(item);
  if(focus && window.innerWidth<761) editor.scrollIntoView({block:'start'});
}
function formFor(args,schema,key){
  const values=Object.entries(args), fields=group('grid'), names=[];
  const store=drafts.get(key)||{};
  const raw=field('Arguments · JSON',store.raw??json(args),Math.min(16,Math.max(6,json(args).split('\n').length)));
  const toggle=make('label','Edit as JSON'), check=make('input');
  check.type='checkbox'; check.checked=!values.length || Boolean(store.rawMode);
  toggle.prepend(check); toggle.hidden=!values.length;
  const write=()=>{
    store.rawMode=check.checked;
    store.raw=raw.input.value;
    store.fields=Object.fromEntries(names.map(f=>[f.name,f.input.type==='checkbox'?f.input.checked:f.input.value]));
    drafts.set(key,store);clearOutput();
  };
  for (const [name,val] of values) {
    const structured=typeof val==='object';
    const multi=typeof val==='string' && (val.includes('\n')||val.length>80||/csv|srt|text|script/i.test(name));
    const formatted=structured?json(val):val;
    const f=field(name+(structured?' · JSON':''),formatted,structured?Math.min(14,formatted.split('\n').length+1):multi?6:0);
    if(typeof val==='number'){f.input.type='number';f.input.step='any';}
    if(typeof val==='boolean'){f.input.type='checkbox';f.input.checked=val;}
    if(store.fields && Object.hasOwn(store.fields,name)){
      if(f.input.type==='checkbox')f.input.checked=store.fields[name];else f.input.value=store.fields[name];
    }
    f.input.oninput=write;
    names.push({...f,name,val});
    fields.append(f.label);
  }
  function fromFields(){
    return Object.fromEntries(names.map(({input,name,val})=>{
      if(typeof val==='boolean')return [name,input.checked];
      if(typeof val==='number'){
        if(!Number.isFinite(input.valueAsNumber)) throw Error('Enter a number for '+name+'.');
        return [name,input.valueAsNumber];
      }
      return [name,typeof val==='object'?parse(input.value,name):input.value];
    }));
  }
  const display=()=>{fields.hidden=check.checked;raw.label.hidden=!check.checked;};
  check.onchange=()=>{
    try {
      if(check.checked) raw.input.value=json(fromFields());
      else {
        const obj=parse(raw.input.value,'arguments');
        if (!object(obj)||Object.keys(obj).length!==names.length||names.some(f=>!Object.hasOwn(obj,f.name)||typeof obj[f.name]!==typeof f.val)){
          throw Error('These fields differ from the form. Continue editing JSON or reset the example.');
        }
        for(const {name,input,val} of names) {
          if(typeof val==='boolean') input.checked=obj[name];
          else input.value=typeof val==='object'?json(obj[name]):obj[name];
        }
      }
      write();display();status();
    }catch(err){check.checked=!check.checked;status(err.message,true);}
  };
  raw.input.oninput=write;display();
  const el=group('section',toggle,fields,raw.label);
  if(schema) el.append(disclosure('Input schema',make('pre',json(schema))));
  return {el,read:()=>check.checked?parse(raw.input.value,'arguments'):fromFields()};
}

function actionBar(request,reset){
  return group('actions',
    button('Run',()=>execute(request()),'primary'),
    button('Check plan',async()=>{
      const plan=await api('plan',request());
      clearOutput();
      results.append(make('h2','Execution plan'),make('p','Steps are listed in dependency order. No tools ran.'));
      const list=make('ol',undefined,'steps');
      for(const step of plan.steps){
        const deps=step.depends||[];
        const detail=deps.length?'Needs '+deps.join(', '):'No prerequisite steps';
        list.append(groupItem(step.id+' · '+step.tool,detail));
      }
      results.append(list,disclosure('Plan JSON',make('pre',json(plan))));
      reveal();
    }),
    button('Reset example',reset));
}
function toolEditor(item){
  const key=item.id+'@'+item.version;
  const form=formFor(item.example||{},item.inputSchema,key);
  const request=()=>({tool:item.id,args:form.read()});
  editor.replaceChildren(make('div',types[item.kind]||item.kind,'eyebrow'),make('h2',item.id),
    make('p',item.description),form.el,actionBar(request,()=>{
      drafts.delete(key); clearOutput();toolEditor(item);
    }));
  editor.append(compareTools(item));
  if(item.kind==='saved'){
    const versions=group('section');
    const controls=group('actions',button('Test tool',async()=>{
      const data=await api('test',{tool:item.id});
      status(data.passed?'Replay matched the saved result.':'Replay did not match.',!data.passed);
      versions.replaceChildren(make('pre',json(data)));
    }),button('Versions',async()=>{
      const records=await api('versions',{tool:item.id});
      versions.replaceChildren(make('h3','Version history'));
      for(const entry of records){
        const label=make('code',String(entry.version).slice(0,16)+' · '+stamp(entry.created));
        versions.append(group('line',label,entry.active?make('span','Current','badge'):button('Restore',async()=>{
          if(!confirm('Make this version active for future runs?'))return;
          await api('rollback',{tool:item.id,version:entry.version});
          await navigate('tools',item.id);status('Previous version restored.');
        })));
      }
    }),button('Export pack',async()=>{
      if(!confirm('The pack includes example inputs. Export it only if those inputs are safe to share.'))return;
      const text=await api('export_text',{tool:item.id});
      saveText(item.id+'.json',text);
    }));
    editor.append(group('section',make('h3','Reusable tool'),make('p','Exported packs include example inputs. Check for private information before sharing.','small'),controls,versions));
  }
}
function workflowEditor(item,reopened=false) {
  const key='workflow:'+item.id;
  if(reopened)drafts.delete(key);
  const steps=field('Steps · JSON',drafts.get(key)?.steps??json(item.request.steps),13);
  const inputs=field('Inputs · JSON',drafts.get(key)?.inputs??json(item.request.inputs||{}),6);
  function edit(){drafts.set(key,{steps:steps.input.value,inputs:inputs.input.value});clearOutput();}
  steps.input.oninput=inputs.input.oninput=edit;
  const request=()=>({steps:parse(steps.input.value,'steps'),inputs:parse(inputs.input.value,'inputs')});
  const add=make('select');
  add.setAttribute('aria-label','Tool for next step');
  for(const i of catalog.tools)add.append(new Option(i.id,i.id));
  const append=button('Add step',()=>{
    const tool=catalog.tools.find(t=>t.id===add.value);
    const list=parse(steps.input.value,'steps');
    if(!Array.isArray(list))throw Error('Use an array of steps.');
    let n=list.length+1;
    while(list.some(s=>s?.id==='step'+n))n++;
    list.push({id:'step'+n,tool:tool.id,args:tool.example||{}});
    steps.input.value=json(list);edit();
    steps.input.scrollTop=steps.input.scrollHeight;
  });
  editor.replaceChildren(make('div','Workflow editor','eyebrow'),make('h2',item.title||item.id),
    make('p',item.description||'Edit the inputs and rerun this workflow.'),
    group('grid',inputs.label,steps.label),
    disclosure('Connect a tool or add a step',
      make('p','Use {"$input":"name"} for a named input and {"$ref":"step.field"} for a previous output. Replace the example arguments before running.'),
      add,group('actions',append)),
    actionBar(request,()=>{drafts.delete(key);clearOutput();workflowEditor(item);}));
}
async function reopen(request){
  if(request.tool){
    const tool=catalog.tools.find(t=>t.id===request.tool);
    if(!tool)throw Error('The original tool is no longer available.');
    drafts.set(tool.id+'@'+tool.version,{rawMode:true,raw:json(request.args||{})});
    await navigate('tools',tool.id);
  }else await navigate('workflows',null,request);
}
function noteEditor(note) {
  const title=field('Title',drafts.get('note')?.title||'');
  const text=field('Note',drafts.get('note')?.text||'',7);
  title.input.oninput=text.input.oninput=()=>drafts.set('note',{title:title.input.value,text:text.input.value});
  editor.replaceChildren();
  if(note)editor.append(make('div',stamp(note.created),'eyebrow'),make('h2',note.title),make('pre',note.text));
  const addFile=make('input');
  addFile.type='file';
  addFile.accept='.md,.txt,.csv,.json,text/plain';
  addFile.onchange=()=>perform(async()=>{
    const f=addFile.files[0];
    if(!f)return;
    if(f.size>100000)throw Error('Use a text file under 100 KB.');
    text.input.value=await f.text();
    title.input.value=f.name;
    text.input.oninput();
  });
  editor.append(group(note?'section':'',make('h2','Add a note'),group('grid',title.label,text.label),
    group('actions',button('Save note',async()=>{
      const data=await api('note',{title:title.input.value,text:text.input.value});
      drafts.delete('note');await navigate('memory');
      const saved=notes.find(n=>n.id===data.id);
      if(saved)await choose(saved,false);
      status('Note saved locally.');
    },'primary'))));
  const related=group('section');
  editor.append(disclosure('Load a local text file',make('p','Review the text before saving. It stays in this workspace.'),addFile),
    button('Find matching runs',async()=>{
      const query=$('query').value.trim()||note?.title;
      if(!query)throw Error('Enter a term in Search memory first.');
      const data=await api('recall',{query});
      related.replaceChildren(make('h3',data.runs.length+' matching runs'));
      for(const r of data.runs)related.append(button(stamp(r.created)+' · '+r.tools.join(' → '),async()=>{
        const run=await api('get',{id:r.id});showRun(run);reveal();
      }));
    }),related);
}

const urls=[];
function clearOutput(){
  results.hidden=true;
  results.replaceChildren();
  while(urls.length)URL.revokeObjectURL(urls.pop());
}
function reveal(){
  results.hidden=false;
  results.focus({preventScroll:true});
  results.scrollIntoView({block:'start'});
}
function saveText(name,text){
  const a=make('a');
  a.download=name;
  a.href=URL.createObjectURL(new Blob([text],{type:'application/json'}));
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),5000);
}
function artifactView(artifact,preview){
  const source=typeof artifact.text==='string'?artifact.text:Uint8Array.from(atob(artifact.base64),c=>c.charCodeAt(0));
  const mime=artifact.mime || 'application/octet-stream';
  const url=URL.createObjectURL(new Blob([source],{type:mime}));
  urls.push(url);
  const a=make('a','Download '+artifact.name,'download');
  a.href=url;
  a.download=artifact.name;
  const wrap=group('section',a);
  if(!preview)return wrap;
  if(mime.split(';')[0]==='text/html'){
    const iframe=make('iframe');
    iframe.title=artifact.name;
    iframe.setAttribute('sandbox','allow-scripts allow-downloads');
    iframe.referrerPolicy='no-referrer';
    iframe.src=preview;
    wrap.append(iframe);
  }else if(/^image\/(png|jpeg|webp|gif)$/.test(mime)){
    const img=make('img');img.src=url;img.alt=artifact.name;wrap.append(img);
  }else if(/^(video|audio)\//.test(mime)){
    const media=make(mime.split('/')[0]);media.controls=true;media.src=url;wrap.append(media);
  }else if(typeof source==='string')wrap.append(make('pre',source));
  return wrap;
}
function groupItem(title,description){
  const li=make('li');
  li.append(group('',make('strong',title),make('p',description,'small')));
  return li;
}
function outputFile(output){
  const file=output?.artifact||output?.file;
  return file?.name && (typeof file.text==='string'||typeof file.base64==='string') ? file : null;
}
function reviewControls(run) {
  const destination=field('Destination'), audience=field('Audience'), cost=field('Cost','0');
  const info=group('');
  const details=disclosure('Review a handoff',make('p','Record a review against this exact run and destination. Nothing is sent or purchased.'),
    group('grid',destination.label,audience.label,cost.label),group('actions',button('Preview handoff',async()=>{
      const values={id:run.id,destination:destination.input.value.trim(),audience:audience.input.value.trim(),cost:cost.input.value.trim()};
      const reviewed=await api('preview',values);
      info.replaceChildren(make('pre',json(values)),make('p','Fingerprint · '+reviewed.fingerprint,'small'),
        group('actions',button('Record approval',async()=>{
          const approved=await api('approve',{...values,fingerprint:reviewed.fingerprint});
          if(!approved.reviewed)return;
          const receipt=make('p','Local approval recorded. Nothing was sent.');
          const accept=async simulate_timeout=>{
            const reply=await api('deliver',{...values,fingerprint:reviewed.fingerprint,simulate_timeout});
            receipt.textContent=(reply.duplicate?'Already accepted locally. ':'Accepted locally. ')+
              (reply.reconciled?'Recovered after a simulated timeout. ':'')+'Receipt · '+reply.receipt;
          };
          info.replaceChildren(receipt,group('actions',
            button('Accept locally',()=>accept(false)),button('Test lost response',()=>accept(true))));
        },'primary')));
    })),info);
  details.oninput=()=>info.replaceChildren();
  return details;
}
function compareTools(item) {
  const other=make('select');
  other.setAttribute('aria-label','Candidate tool');
  for(const tool of catalog.tools)other.append(new Option(tool.id,tool.id));
  other.value=item.id;
  const cases=field('Expected results · JSON',json([{args:item.example,field:item.id==='sales.dashboard'?'count':'',expected:item.id==='sales.dashboard'?3:null}]),8);
  const report=group('');
  return disclosure('Compare with another tool',
    make('p','Use the same input and expected field value for both tools. Each case runs locally. Comparing tools does not activate a new version.'),
    other,cases.label,group('actions',button('Compare tools',async()=>{
      const data=await api('compare',{baseline:item.id,candidate:other.value,cases:parse(cases.input.value,'expected results')});
      report.replaceChildren(make('pre',json(data)));
    })),report);
}

function showRun(run){
  clearOutput();
  const output=run.result;
  const file=outputFile(output);
  const short=object(output)?Object.fromEntries(Object.entries(output).filter(([k])=>!['artifact','file','attachments'].includes(k))):output;
  const finalId=run.output_step ?? run.request.steps?.at(-1)?.id ?? 'result';
  const summary=json(short);
  const slug=field('Tool name'),desc=field('Description');
  slug.input.placeholder='weekly-sales';
  desc.input.placeholder='What does this tool do?';
  const save=button('Save tool',async()=>{
    const name=slug.input.value.trim();
    if(!/^[a-z][a-z0-9_-]{1,47}$/.test(name))throw Error('Use 2–48 lowercase letters, digits, hyphens or underscores. Begin with a letter.');
    const existing=catalog.tools.some(t=>t.id==='saved.'+name);
    if(existing && !confirm('Save a new version of this tool?'))return;
    const saved=await api('save',{id:run.id,name,description:desc.input.value.trim()});
    await navigate('tools',saved.tool);
    status('Saved '+saved.tool+'. Verify it with Test tool.');
  },'primary');
  const saveForm=disclosure('Save as a reusable tool',make('p','This run becomes the test example. Exported packs include these inputs. Use nonprivate examples.'),
    group('grid',slug.label,desc.label),group('actions',save));
  const receipt=make('ol',undefined,'steps');
  for(const step of run.steps){
    const li=groupItem(step.id+' · '+step.tool,(step.cached?'Reused':'Computed')+' · '+step.ms+' ms');
    const fileForStep=outputFile(step.output);
    if(step.id!==finalId) {
      const path='/preview/'+encodeURIComponent(run.id)+'/'+encodeURIComponent(step.id);
      if(fileForStep)li.firstChild.append(artifactView(fileForStep,step.output.artifact?path:false));
      for(const extra of step.output.attachments||[]) {
        if(outputFile({file:extra}))li.firstChild.append(artifactView(extra,false));
      }
    }
    li.firstChild.append(disclosure('Inputs and dependencies',make('pre',json({
      arguments:run.request.steps?.find(s=>s.id===step.id)?.args??run.request.args,
      inputs:run.request.inputs,depends:step.depends,version:step.version,
      input_hash:step.input_hash,output_hash:step.output_hash,children:step.children
    }))));
    li.firstChild.append(disclosure('Step output',make('pre',json(step.output))));
    receipt.append(li);
  }
  results.append(group('line',make('h2','Run result'),make('span',run.steps.length+(run.steps.length===1?' step':' steps'),'badge')),
    make('p',stamp(run.created)+' · '+run.id,'small'),saveForm);
  if (object(short)) {
    const facts=Object.entries(short).filter(([,v])=>typeof v==='number'||typeof v==='boolean'||(typeof v==='string'&&v.length>0&&v.length<=34)).slice(0,6);
    if(facts.length)results.append(group('facts',...facts.map(([name,value])=>group('fact',make('span',name.replaceAll('_',' ')),make('strong',String(value))))));
  }
  const preview='/preview/'+encodeURIComponent(run.id)+'/'+encodeURIComponent(finalId);
  if(file)results.append(artifactView(file,preview));
  if(Array.isArray(output?.attachments)) {
    for(const attachment of output.attachments) {
      if(outputFile({file:attachment}))results.append(artifactView(attachment,false));
    }
  }
  if(summary && summary!=='{}') {
    const pre=make('pre',summary);
    results.append(file?disclosure('Result data',pre):pre);
  }
  results.append(reviewControls(run),group('section',make('h3','Execution record'),receipt),
    group('actions',button('Download run JSON',()=>saveText('pocket-run-'+run.id+'.json',json(run)))));
  const rate=async verdict=>{
    await api('rate',{id:run.id,verdict});
    status('Feedback saved. It breaks ties in future tool searches.');
  };
  results.append(group('actions',make('span','Did this help?'),button('Useful',()=>rate('useful')),button('Missed the goal',()=>rate('miss'))));
  results.hidden=false;
}
async function execute(request){
  clearOutput();
  results.append(make('p','Running locally…'));results.hidden=false;
  try {showRun(await api('run',request));reveal();}
  catch(err){clearOutput();throw err;}
}

for(const b of document.querySelectorAll('[data-page]')) b.onclick=()=>perform(()=>navigate(b.dataset.page));
for(const b of document.querySelectorAll('[data-kind]')) b.onclick=()=>perform(async()=>{
  matched=null;
  kind=b.dataset.kind;
  for(const c of document.querySelectorAll('[data-kind]'))c.setAttribute('aria-pressed',c.dataset.kind===kind);
  $('query').value='';
  $('items').scrollTop=0;
  drawList();
});
let searchToken=0;
$('list-models').onclick=()=>perform(async()=>{
  const models=await api('models');
  $('model').replaceChildren(...models.map(name=>make('option',name)));
  $('use-model').hidden=$('council').hidden=!models.length;
  status(models.length?'Select an installed model, then describe your goal in the search field.':'No local model found. Standard tools and deterministic planning are still available.');
});
$('council').onclick=()=>perform(async()=>{
  const goal=$('query').value.trim();
  if(!goal)throw Error('Enter a goal in the search field first.');
  const data=await api('council',{goal,model:$('model').value});
  await navigate('workflows',null,data.request);
  editor.prepend(disclosure('Compare both proposals',make('pre',json(data.proposals))),make('p',data.summary));
  status('Draft only. Replace the example inputs and review the steps before running.');
});
$('match').onclick=()=>perform(async()=>{
  const goal=$('query').value.trim();
  if(!goal)throw Error('Describe a goal in the search box first.');
  const matches=await api('discover',{query:goal});
  if(goal!==$('query').value.trim())return;
  kind='all';
  for(const b of document.querySelectorAll('[data-kind]'))b.setAttribute('aria-pressed',b.dataset.kind===kind);
  matched=matches;
  drawList();
  status('Ranked '+matches.length+' tools by name and description. Select one to review its inputs.');
});
$('query').onkeydown=e=>{if(e.key==='Enter'&&page==='tools')$('match').click();};
$('query').oninput=()=>{
  matched=null;
  const token=++searchToken;
  $('items').scrollTop=0;
  if(page!=='memory')return drawList();
  setTimeout(async()=>{
    if(page!=='memory'||token!==searchToken)return;
    try {
      const data=await api('search',{query:$('query').value});
      if(page==='memory'&&token===searchToken){notes=data;drawList();}
    }catch(err){status(err.message,true);}
  },200);
};
$('refresh').onclick=()=>perform(()=>navigate(page));
$('import').onclick=()=>$('pack').click();
$('pack').onchange=()=>perform(async()=>{
  const f=$('pack').files[0];
  $('pack').value='';
  if(!f)return;
  if(f.size>2000000)throw Error('The selected file exceeds 2 MB.');
  const text=await f.text();
  parse(text,'the tool pack');
  if(!confirm('Import '+f.name+' and replay its example locally? A successful import can change the active tool version.'))return;
  const response=await api('import_text',{text});
  await navigate('tools',response.tool);
  status('Imported '+response.tool+'.');
});
perform(()=>navigate('tools'));
