'use strict'
const $=id=>document.getElementById(id)
const el=(tag,text)=>{const node=document.createElement(tag);if(text!=null)node.textContent=text;return node}
const button=(label,action)=>{const b=el('button',label);b.type='button';b.onclick=action;return b}
const pretty=k=>k.replace(/([a-z])([A-Z])/g,'$1 $2').replace(/_/g,' ').replace(/^./,x=>x.toUpperCase())
const fmt=n=>typeof n==='number'?Number(n.toPrecision(6)).toLocaleString('en-US',{maximumSignificantDigits:6}):String(n)
let worker,timer,tools=[],pending,current,view='model',yaw=-.4,pitch=.78,zoom=1,urls=[],undos=[],group='',matches=[]
const canvas=$('canvas'),ctx=canvas.getContext('2d')
const lookup=id=>tools.find(t=>t.id===id)
const say=msg=>$('notice').textContent=msg
const status=busy=>{$('cancel').hidden=!busy;$('run').disabled=busy;$('run').textContent=busy?'Building…':'Build'}
function boot(){
 const url=URL.createObjectURL(new Blob([workerText],{type:'text/javascript'}))
 worker=new Worker(url)
 URL.revokeObjectURL(url)
 worker.onmessage=({data:r})=>{
  if(r.error){finish();say(r.error);return}
  if(r.matches){if(r.query===$('query').value){matches=r.matches;library()}return}
  if(r.value){
   tools=r.value;matches=tools.map(t=>t.id)
   if(!current)select('project.gear')
   return
  }
  if(r.plan!==undefined){build(r.plan);return}
  const {plan,back}=pending
  finish()
  if(back)undos.pop()
  else if(current){undos.push(current.plan);if(undos.length>8)undos.shift()}
  current={...r,plan}
  const last=plan.steps.at(-1)
  show(last.id,last.args||{},last.bind||{})
  $('source').value=JSON.stringify(plan)
  $('record').textContent=JSON.stringify(r.made.receipts,null,2)+'\n\n'+JSON.stringify(r.made.result,null,2).slice(0,24000)
  $('history').replaceChildren(...(plan.steps.length===1?[]:plan.steps.map((s,i)=>button((i+1)+' · '+lookup(s.id).title,()=>build({steps:plan.steps.slice(0,i+1)})))))
  $('undo').disabled=!undos.length
  view=r.model?'model':'flat';resetView()
  links();metrics();actions()
  say(r.made.skipped.map(a=>a.reason).join(' '))
 }
 worker.onerror=()=>{finish();say('Worker stopped. Reopen Maker in a browser that supports local web workers.')}
 worker.postMessage({mode:'catalog'})
}
function finish(){clearTimeout(timer);pending=null;status(false)}
function stop(message){worker.terminate();finish();boot();say(message)}
function build(plan,back=false){
 if(pending)return
 say('');status(true);pending={plan,back}
 timer=setTimeout(()=>stop('Calculation stopped after 12 seconds. Try less detail.'),12000)
 worker.postMessage({mode:'build',data:plan})
}
function select(id){
 if(pending)return
 $('library').close()
 build({steps:[{id,args:lookup(id).example}]})
}
function show(id,args,bind){
 const t=lookup(id)
 $('category').textContent=pretty(id.split('.')[0])+'  /  '+id.split('.')[1].replace(/_/g,' ')
 $('title').textContent=t.title
 $('facts').textContent=t.description
 $('fields').replaceChildren()
 for(const [k,s] of Object.entries(t.input.properties)){
  const label=el('label',pretty(k))
  if(k in bind){
   label.className='wide';label.append(el('small',' · from step '+(1+parseInt(bind[k],10))))
  }else{
   const complex=['object','array'].includes(s.type)
   const options=s.enum||(s.type==='boolean'?['true','false']:null)
   const input=el(options?'select':complex||s.type==='string'?'textarea':'input')
   if(options)for(const item of options)input.append(el('option',item))
   else if(complex||s.type==='string')label.className='wide'
   else{
    input.type='number';input.min=s.minimum;input.max=s.maximum
    input.step=s.type==='integer'?'1':'any'
   }
   input.name=k
   input.required=t.input.required.includes(k)
   input.value=args[k]===undefined?'':complex?JSON.stringify(args[k]):String(args[k])
   label.append(input)
  }
  $('fields').append(label)
 }
}
$('params').onsubmit=e=>{
 e.preventDefault()
 const steps=current.plan.steps.slice(),s=steps.at(-1),t=lookup(s.id)
 const fields=[]
 for(const input of $('fields').querySelectorAll('input,textarea,select')){
  const type=t.input.properties[input.name].type
  if(input.value===''&&!input.required)continue
  const value=type==='string'?JSON.stringify(input.value):input.value
  fields.push(JSON.stringify(input.name)+':'+value)
 }
 // Use the worker's duplicate-aware parser for nested JSON fields too.
 steps.pop()
 const prefix=steps.length?JSON.stringify(steps).slice(1,-1)+',':''
 worker.postMessage({mode:'parse',data:'{"steps":['+prefix+'{"id":'+JSON.stringify(s.id)+',"args":{'+fields.join(',')+'},"bind":'+JSON.stringify(s.bind||{})+'}]}'})
}
$('apply').onclick=()=>worker.postMessage({mode:'parse',data:$('source').value})
$('reset').onclick=()=>select(current.plan.steps.at(-1).id)
$('undo').onclick=()=>undos.length&&build(undos.at(-1),true)
$('cancel').onclick=()=>stop('Cancelled. Your last successful design is still open.')
function actions(){
 const {made:{result:r},plan:{steps}}=current
 const bar=$('actions');bar.replaceChildren()
 const n=String(steps.length-1)
 if(steps.length>=12)return
 function add(label,id,bindings){
  const args={...lookup(id).example}
  for(const k of Object.keys(bindings))delete args[k]
  bar.append(button(label,()=>build({steps:[...steps,{id,args,bind:bindings}]})))
 }
 if(r.profile){
  add('Extrude','solid.extrude',{profile:n+'.profile'})
  add('Measure','sketch.measure',{profile:n+'.profile'})
  add('Transform','sketch.transform',{profile:n+'.profile'})
 }
 if(current.model){
  const ref={mesh:r.mesh?n+'.mesh':n}
  add('Inspect','solid.audit',ref);add('Mass','solid.mass',ref);add('Section','solid.section',ref)
  add('Reorient','solid.orient',ref);add('Transform','solid.transform',ref)
 }
 if(r.parts){
  add('Nest panels','shop.nest',{parts:n+'.parts'})
  add('Cut sequence','shop.guillotine',{parts:n+'.parts'})
 }
 if(r.pieces)add('Cut stock','shop.bars',{pieces:n+'.pieces'})
}
function metrics(){
 const {result:r}=current.made,items=[]
 const labels={grams:'Mass · g',volume:'Volume · mm³',pitchDiameter:'Pitch Ø · mm',opening:'Opening · mm',sheets:'Sheets',total:'Cost',area:'Area · mm²'}
 const keys=r.sheets?['sheets','utilization','total','unusedArea']:r.grams!==undefined?['grams','volume','pitchDiameter']:Object.keys(r)
 for(const k of keys)if(['number','boolean','string'].includes(typeof r[k])&&k!=='base64')
  items.push([labels[k]||pretty(k),k==='utilization'?fmt(r[k]*100)+'%':fmt(r[k]).slice(0,50)])
 if(current.model)items.push(['Vertices',current.model.vertices.length],['Triangles',current.model.faces.length])
 if(current.flat){
  const pts=[...current.flat.outlines,...current.flat.folds].flat()
  for(const axis of [0,1]){
   let min=Infinity,max=-Infinity
   for(const p of pts){min=Math.min(min,p[axis]);max=Math.max(max,p[axis])}
   if(pts.length)items.push([axis?'Height · mm':'Width · mm',fmt(max-min)])
  }
  items.push(['Contours',current.flat.outlines.length])
 }
 $('stats').replaceChildren(...items.slice(0,3).map(([k,v])=>{const d=el('div');d.append(el('small',k),v);return d}))
}
function links(){
 for(const u of urls)URL.revokeObjectURL(u)
 urls=[]
 const {download,outputs}=current.made
 $('exports').replaceChildren(...[download,...outputs].map((f,i)=>{
  const a=el('a',i?f.name.split('.').pop().toUpperCase():'Save project ZIP')
  const bytes=Uint8Array.from(atob(f.base64),c=>c.charCodeAt(0))
  a.href=URL.createObjectURL(new Blob([bytes],{type:i?'application/octet-stream':'application/zip'}))
  urls.push(a.href);a.download=f.name
  if(!i){a.id='save';a.className='primary'}
  return a
 }))
}
function library(){
 const list=matches.map(lookup).filter(t=>!group||t.id.startsWith(group+'.'))
 $('matches').replaceChildren(...list.map(t=>{
  const b=button(t.title,()=>select(t.id))
  b.append(el('small',t.description));return b
 }))
 $('matches').scrollTop=0
 $('count').textContent=list.length+' of '+tools.length+' tools · Select to load a working example'
 for(const b of $('picks').children)b.setAttribute('aria-pressed',b.dataset.group===group)
}
for(const g of ['','project','sketch','solid','shop','cad']){
 const b=button(({project:'Projects',cad:'Files'})[g]||pretty(g)||'All',()=>{group=g;library()})
 b.dataset.group=g;$('picks').append(b)
}
$('choose').onclick=()=>{library();$('library').showModal();$('query').focus()}
$('close').onclick=()=>$('library').close()
$('query').oninput=e=>{group='';worker.postMessage({mode:'search',data:e.target.value})}
$('open').onclick=()=>$('file').click()
$('file').onchange=async e=>{
 const f=e.target.files[0];e.target.value=''
 if(!f||pending)return
 try{
  if(f.size>2000000)throw Error('Choose a file up to 2 MB.')
  const ext=f.name.split('.').pop().toLowerCase()
  if(ext==='stl'){
   let raw=''
   const bytes=new Uint8Array(await f.arrayBuffer())
   for(let i=0;i<bytes.length;i+=8192)raw+=String.fromCharCode(...bytes.subarray(i,i+8192))
   build({steps:[{id:'cad.read_stl',args:{base64:btoa(raw)}}]})
  }else{
   const text=new TextDecoder('utf-8',{fatal:true}).decode(await f.arrayBuffer())
   if(ext==='json')worker.postMessage({mode:'parse',data:text})
   else build({steps:[{id:'cad.read_'+ext,args:{text}}]})
  }
 }catch(e){say(e.message)}
}
