'use strict'
const $=id=>document.getElementById(id)
const el=(tag,text)=>{const node=document.createElement(tag);if(text!=null)node.textContent=text;return node}
const button=(label,action)=>{const b=el('button',label);b.type='button';b.onclick=action;return b}
const pretty=k=>k.replace(/([a-z])([A-Z])/g,'$1 $2').replace(/_/g,' ').replace(/^./,x=>x.toUpperCase())
const fmt=n=>typeof n==='number'?Number(n.toPrecision(6)).toLocaleString('en-US',{maximumSignificantDigits:6}):String(n)
let artwork={},worker,timer,tools=[],pending,current,view='model',yaw=-.4,pitch=.78,zoom=1,urls=[],undos=[],group='',matches=[]
const canvas=$('canvas'),ctx=canvas.getContext('2d')
const lookup=id=>tools.find(t=>t.id===id)
const say=msg=>$('notice').textContent=msg
let dirty=false,editIndex=0
function markDirty(value=true){
 dirty=value
 $('exports').hidden=dirty
 $('sheet').hidden=dirty||!$('sheet').childElementCount
 $('keep').disabled=dirty
 $('unsaved').hidden=!dirty
 if(dirty)document.documentElement.dataset.dirty='true'
 else delete document.documentElement.dataset.dirty
}
$('fields').oninput=()=>markDirty()
$('source').oninput=()=>markDirty()
function status(busy){
 $('cancel').hidden=!busy
 $('run').disabled=busy
 $('run').textContent=busy?'Building…':'Build'
 for(const id of ['source','apply','step','reset','open','choose'])$(id).disabled=busy
 $('fields').inert=busy
 $('actions').inert=busy
 $('exports').inert=busy
}
function boot(){
 const url=URL.createObjectURL(new Blob([workerText],{type:'text/javascript'}))
 worker=new Worker(url)
 URL.revokeObjectURL(url)
 const live=worker
 worker.onmessage=({data:r})=>{
  if(live!==worker)return
  if(r.error){finish();say(r.error);return}
  if(r.matches){if(r.query===$('query').value){matches=r.matches;library()}return}
  if(r.value){
   artwork=r.icons;tools=r.value;matches=tools.map(t=>t.id)
   if(!current)select(lookup(location.hash.slice(1))?location.hash.slice(1):'project.gear')
   return
  }
  if(!pending)return
  const {back}=pending
  const plan=r.restored||r.plan
  finish()
  if(back)undos.pop()
  else if(current){undos.push(current.plan);if(undos.length>8)undos.shift()}
  current={...r,plan}
  markDirty(false)
  editIndex=plan.steps.length-1
  const last=plan.steps.at(-1)
  $('stageEditor').hidden=plan.steps.length===1
  $('step').replaceChildren(...plan.steps.map((s,i)=>new Option((i+1)+' · '+lookup(s.id).title,i)))
  $('step').value=String(plan.steps.length-1)
  show(last.id,last.args||{},last.bind||{})
  $('source').value=JSON.stringify(plan)
  $('record').textContent=JSON.stringify(r.made.receipts,null,2)+'\n\n'+JSON.stringify(r.made.result,null,2).slice(0,24000)
  $('history').replaceChildren(...(plan.steps.length===1?[]:plan.steps.map((s,i)=>button((i+1)+' · '+lookup(s.id).title,()=>build({steps:plan.steps.slice(0,i+1)})))))
  $('undo').disabled=!undos.length
  view=r.model?'model':'flat';resetView()
  links();metrics();actions();createSheet()
  say((r.restored?'Project verified and reopened. ':'')+r.made.skipped.map(a=>a.reason).join(' '))
 }
 worker.onerror=()=>{finish();say('Worker stopped. Reopen Maker in a browser that supports local web workers.')}
 worker.postMessage({mode:'catalog'})
}
function finish(){clearTimeout(timer);pending=null;status(false)}
function stop(message){worker.terminate();finish();boot();say(message)}
function submit(mode,data,back=false){
 if(pending)return
 say('');status(true);pending={back}
 timer=setTimeout(()=>stop('Calculation stopped after 12 seconds. Try less detail.'),12000)
 worker.postMessage({mode,data},mode==='restore'?[data.buffer]:[])
}
function build(plan,back=false){
 submit('build',plan,back)
}
function select(id){
 if(pending)return
 if(dirty&&!confirm('Discard unbuilt edits and open another tool?'))return
 $('library').close()
 build({steps:[{id,args:lookup(id).example}]})
}
// Build the gallery only from the reviewed, bundled geometric records.
// User input supplies a slug from that set and never an element or attribute.
const iconHints={
 audio:'mic headphones speaker volume music radio',sound:'mic headphones speaker volume music radio',
 light:'sun bulb zap moon',electrical:'power zap battery activity',computer:'cpu monitor laptop hard-drive',
 safety:'alert shield lock',workshop:'tool settings scissors',weather:'cloud wind sun thermometer',
 up:'upload',home:'house',photography:'aperture camera image',photo:'camera image aperture'
}
function tile(name,action,position){
 const b=button('',action)
 b.className='symbol';b.dataset.icon=name
 const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg')
 for(const [k,v] of Object.entries({viewBox:'0 0 24 24',fill:'none',stroke:'currentColor','stroke-width':1.7,
   'stroke-linecap':'round','stroke-linejoin':'round','aria-hidden':'true'}))svg.setAttribute(k,v)
 for(const [tag,attrs] of artwork[name]){
  const shape=document.createElementNS(ns,tag)
  for(const [k,v] of Object.entries(attrs))shape.setAttribute(k,v)
  svg.append(shape)
 }
 b.append(svg,el('span',(position?position+' · ':'')+name))
 return b
}
function chooseIcon(onPick,selected){
 const query=$('symbolQuery'),list=$('symbolMatches'),dialog=$('symbolBox')
 function render(){
  const filter=query.value.trim().toLowerCase().split(/\s+/)
  const visible=Object.keys(artwork).filter(name=>filter.every(word=>
    name.includes(word)||(Object.hasOwn(iconHints,word)&&iconHints[word].split(' ').some(term=>name.includes(term)))))
  list.replaceChildren(...visible.map(name=>{
   const b=tile(name,()=>{dialog.close();onPick(name)})
   b.setAttribute('aria-pressed',name===selected)
   return b
  }))
  if(!visible.length)list.textContent='No symbols match. Try another word.'
  list.scrollTop=0
  $('symbolCount').textContent=visible.length+' of '+Object.keys(artwork).length+' Feather symbols'
 }
 query.value='';query.oninput=render;render()
 dialog.showModal()
}
$('symbolClose').onclick=()=>$('symbolBox').close()
for(const [id,title] of [['symbol','Symbol'],['plate','Sign'],['panel','Switch panel']])
 $('markTools').append(button(title,()=>select('mark.'+id)))
function controlsForSymbols(t){
 if(!t.id.startsWith('mark.'))return
 const fields=$('fields')
 const input=fields.querySelector('[name=icon],[name=icons]')
 if(!input)return
 const panel=input.name==='icons'
 input.parentElement.hidden=true
 const group=el('div')
 group.className='wide'
 const slots=el('div')
 slots.className='stations'
 group.append(el('small',panel?'Stations in row order · tap to replace':'Tap to replace the symbol'),slots)
 fields.prepend(group)
 const items=panel?JSON.parse(input.value):[input.value]
 function update(){
  let count=1
  if(panel){
   const size=k=>Number(fields.querySelector('[name='+k+']')?.value)
   const boundRows=!fields.querySelector('[name=rows]'),boundColumns=!fields.querySelector('[name=columns]')
   const rows=boundRows?1:size('rows'),columns=boundColumns?items.length:size('columns')
   const bound=boundRows||boundColumns
   count=bound?items.length:Number.isInteger(rows)&&Number.isInteger(columns)&&rows>0&&columns>0?rows*columns:0
   if(!Number.isInteger(count)||count<1||count>64){
    slots.textContent='Choose whole rows and columns with 1–64 stations.'
    return
   }
   while(items.length<count)items.push('power')
   input.value=JSON.stringify(items.slice(0,count))
   slots.style.gridTemplateColumns='repeat('+(bound?3:Math.min(3,columns))+',minmax(0,1fr))'
  }else input.value=items[0]
  slots.replaceChildren(...items.slice(0,count).map((name,i)=>tile(name,()=>chooseIcon(next=>{
   items[i]=next;markDirty();update()
   slots.children[i].focus({preventScroll:true})
  },name),panel?i+1:null)))
 }
 for(const node of fields.querySelectorAll('[name=rows],[name=columns]'))node.oninput=update
 update()
}
function show(id,args,bind){
 document.documentElement.dataset.tool=id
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
 controlsForSymbols(t)
}
for(const [name,plan] of Object.entries(samples)){
 const item=button(pretty(name.replaceAll('-',' ')),()=>{
  if(pending)return
  if(dirty&&!confirm('Discard unbuilt edits and open a starter project?'))return
  $('ideas').open=false
  build(plan)
 })
 item.dataset.project=name
 $('samples').append(item)
}
$('step').onchange=()=>{
 if(dirty&&!confirm('Discard unbuilt edits and switch steps?')){
  $('step').value=String(editIndex)
  return
 }
 editIndex=Number($('step').value)
 markDirty(false)
 $('source').value=JSON.stringify(current.plan)
 const entry=current.plan.steps[editIndex]
 const active=document.documentElement.dataset.tool
 show(entry.id,entry.args||{},entry.bind||{})
 // The preview and exports still represent the final stage until a successful rebuild.
 document.documentElement.dataset.tool=active
 $('title').textContent=lookup(current.plan.steps.at(-1).id).title
 say('Editing step '+(Number($('step').value)+1)+'. Build updates all following steps.')
}
$('params').onsubmit=e=>{
 e.preventDefault()
 if(!current||pending)return
 const steps=current.plan.steps.slice(),index=Number($('step').value),s=steps[index],t=lookup(s.id)
 const fields=[]
 for(const input of $('fields').querySelectorAll('input,textarea,select')){
  const type=t.input.properties[input.name].type
  if(input.value===''&&!input.required)continue
  const value=type==='string'?JSON.stringify(input.value):input.value
  fields.push([input.name,value])
 }
 submit('edit',{plan:current.plan,index,fields})
}
$('apply').onclick=()=>submit('parse',$('source').value)
$('discard').onclick=()=>current&&build(current.plan)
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
  const prev=steps.at(-1).args||{}
  if(['shop.nest','shop.guillotine'].includes(id))for(const k of ['sheetWidth','sheetHeight','margin','kerf','rotate'])if(k in prev)args[k]=prev[k]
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
 const old=urls,files=[]
 urls=[]
 const {download,outputs}=current.made
 $('exports').replaceChildren(...[download,...outputs].map((f,i)=>{
  const a=el('a',i?f.name.split('.').pop().toUpperCase():'Save project ZIP')
  const raw=atob(f.base64),bytes=new Uint8Array(raw.length)
  for(let pos=0;pos<raw.length;pos++)bytes[pos]=raw.charCodeAt(pos)
  const payload=new File([bytes],f.name,{type:i?'application/octet-stream':'application/zip'})
  if(!i)files.push(payload)
  a.href=URL.createObjectURL(payload)
  urls.push(a.href);a.download=f.name
  if(!i){a.id='save';a.className='primary'}
  return a
 }))
 for(const u of old)URL.revokeObjectURL(u)
 if(navigator.canShare&&navigator.share){
  if(navigator.canShare({files}))$('exports').append(button('Share ZIP',async()=>{
   try{await navigator.share({files})}
   catch(e){if(e.name!=='AbortError')say('Use Save project ZIP if sharing is unavailable.')}
  }))
 }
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
for(const g of ['','project','sketch','solid','shop','letter','mark','ref','cad']){
 const b=button(({project:'Projects',ref:'Science',mark:'Symbols',cad:'Files'})[g]||pretty(g)||'All',()=>{group=g;library()})
 b.dataset.group=g;$('picks').append(b)
}
$('choose').onclick=()=>{library();$('library').showModal();$('query').focus()}
$('close').onclick=()=>$('library').close()
$('query').oninput=e=>{group='';worker.postMessage({mode:'search',data:e.target.value})}
$('open').onclick=()=>$('file').click()
$('file').onchange=async e=>{
 const f=e.target.files[0];e.target.value=''
 if(!f||pending)return
 if(dirty&&!confirm('Discard unbuilt edits and open this file?'))return
 try{
  const ext=f.name.split('.').pop().toLowerCase()
  if(ext==='zip'){
   if(f.size>24000000)throw Error('Choose a Maker ZIP up to 24 MB.')
   return submit('restore',new Uint8Array(await f.arrayBuffer()))
  }
  if(f.size>2100000)throw Error('Choose a file up to 2.1 MB.')
  if(ext==='stl'){
   let raw=''
   const bytes=new Uint8Array(await f.arrayBuffer())
   for(let i=0;i<bytes.length;i+=8192)raw+=String.fromCharCode(...bytes.subarray(i,i+8192))
   build({steps:[{id:'cad.read_stl',args:{base64:btoa(raw)}}]})
  }else{
   const text=new TextDecoder('utf-8',{fatal:true}).decode(await f.arrayBuffer())
   if(ext==='json')submit('parse',text)
   else build({steps:[{id:'cad.read_'+ext,args:{text}}]})
  }
 }catch(e){say(e.message)}
}
function resetView(){
 yaw=-.4;pitch=.78;zoom=1;draw()
}
const color='#82f4d2'
function draw(){
 if(!current)return
 const {model,flat,made}=current
 const w=canvas.clientWidth,h=canvas.clientHeight,d=Math.min(2,devicePixelRatio||1)
 if(w<1||h<1)return
 canvas.width=w*d;canvas.height=h*d
 ctx.scale(d,d)
 const is3=view==='model'&&!!model
 $('views').hidden=!(flat&&model)
 $('model').setAttribute('aria-pressed',is3);$('flat').setAttribute('aria-pressed',!is3)
 $('orientation').textContent=Math.round(zoom*100)+'%'
 $('modeLabel').textContent=is3?'DRAG TO ORBIT':flat?'PLAN  /  mm':'RESULT'
 $('controls').hidden=!model&&!flat
 if(is3)renderModel(model,w,h,d)
 else if(flat)renderPlan(flat,w,h,made.result)
 else{
  ctx.fillStyle=color;ctx.font='bold 16px system-ui'
  ctx.fillText(lookup(current.plan.steps.at(-1).id).title,20,65,w-40)
  ctx.font='13px monospace'
  const values=Object.entries(made.result).filter(([k])=>k!=='base64')
  for(const [i,[k,v]] of values.slice(0,Math.floor((h-90)/22)).entries()){
   ctx.fillStyle='#c1cee7'
   ctx.fillText(pretty(k),20,96+i*22,w*.48-22)
   ctx.fillStyle='white'
   ctx.fillText(Array.isArray(v)?v.length+' entries':typeof v==='object'?'See receipt':fmt(v),w*.5,96+i*22,w*.5-16)
  }
 }
}
// Orthographic projection and a depth buffer keep holes and concave sides visible.
function renderModel({vertices,faces},w,h,d){
 const bounds=[0,1,2].map(i=>{
  const a=vertices.map(p=>p[i]),lo=Math.min(...a),hi=Math.max(...a)
  return [(lo+hi)/2,hi-lo]
 })
 const c=Math.cos(yaw),s=Math.sin(yaw),u=Math.cos(pitch),v=Math.sin(pitch)
 const points=vertices.map(p=>{
  const [x,y,z]=p.map((a,i)=>a-bounds[i][0])
  const b=s*x+c*y
  return [x*c-y*s,-b*u-z*v,z*u-b*v]
 })
 const scale=d*zoom*Math.min((w-42)/2/Math.max(1e-9,...points.map(p=>Math.abs(p[0]))),(h-100)/2/Math.max(1e-9,...points.map(p=>Math.abs(p[1]))))
 const W=canvas.width,H=canvas.height,frame=ctx.createImageData(W,H),rgba=frame.data
 const zbuf=new Float32Array(W*H).fill(-Infinity)
 const screen=points.map(([x,y,z])=>[x*scale+W/2,y*scale+H*.472,z*scale])
 let budget=25000000
 for(const f of faces){
  const [[x,y,z],[x1,y1,z1],[x2,y2,z2]]=f.map(i=>screen[i])
  const a=x1-x,b=y1-y,e=z1-z,g=x2-x,k=y2-y,l=z2-z
  const det=a*k-b*g
  if(Math.abs(det)<1e-10)continue
  const minX=Math.max(0,Math.floor(Math.min(x,x1,x2))),maxX=Math.min(W-1,Math.ceil(Math.max(x,x1,x2)))
  const minY=Math.max(0,Math.floor(Math.min(y,y1,y2))),maxY=Math.min(H-1,Math.ceil(Math.max(y,y1,y2)))
  if(maxX<minX||maxY<minY)continue
  budget-=(maxX-minX+1)*(maxY-minY+1)
  if(budget<0){$('modeLabel').textContent='PARTIAL VIEW · FIT OR SIMPLIFY';break}
  const nx=b*l-e*k,ny=e*g-a*l,nz=det,length=Math.hypot(nx,ny,nz)
  const light=Math.sign(det)*(-.46*nx-.52*ny+.72*nz)/length
  const high=Math.pow(Math.max(0,Math.sign(det)*(-.23*nx-.36*ny+.903*nz)/length),15)
  for(let py=minY;py<=maxY;py++)for(let px=minX;px<=maxX;px++){
   const dx=px+.5-x,dy=py+.5-y
   const t=(dx*k-dy*g)/det,q=(a*dy-b*dx)/det
   if(t<0||q<0||t+q>1)continue
   const depth=z+t*e+q*l,i=py*W+px
   if(depth<=zbuf[i])continue
   zbuf[i]=depth
   const shine=Math.min(1,Math.max(0,.17+.58*light+.20*(1-py/H)+.16*px/W))
   const glint=high*33+Math.max(0,shine-.6)*31
   rgba[4*i]=16+shine*92+glint;rgba[4*i+1]=50+shine*196+glint
   rgba[4*i+2]=95+shine*130+glint;rgba[4*i+3]=255
  }
 }
 ctx.putImageData(frame,0,0)
 ctx.font='12px ui-monospace,monospace';ctx.fillStyle='#e9f1ff'
 ctx.fillText(bounds.map(a=>fmt(a[1])).join(' × ')+' mm',14,h-19,w-165)
}
function renderPlan({outlines,folds},w,h,r){
 let x0=Infinity,y0=Infinity,x1=-Infinity,y1=-Infinity
 for(const p of [...outlines,...folds])for(const [x,y] of p){x0=Math.min(x,x0);x1=Math.max(x,x1);y0=Math.min(y,y0);y1=Math.max(y,y1)}
 const s=zoom*Math.min((w-52)/Math.max(1,x1-x0),(h-104)/Math.max(1,y1-y0))
 const X=x=>w/2+(x-(x0+x1)/2)*s,Y=y=>h/2-10-(y-(y0+y1)/2)*s
 ctx.beginPath()
 for(const p of outlines){
  p.forEach(([x,y],i)=>i?ctx.lineTo(X(x),Y(y)):ctx.moveTo(X(x),Y(y)))
  ctx.closePath()
 }
 ctx.fillStyle='#67e5ce27';ctx.fill('evenodd');ctx.strokeStyle=color;ctx.lineWidth=1.4;ctx.stroke()
 ctx.beginPath()
 for(const p of folds)p.forEach(([x,y],i)=>i?ctx.lineTo(X(x),Y(y)):ctx.moveTo(X(x),Y(y)))
 ctx.setLineDash(outlines.length&&r.guide!=='engrave'&&!current.plan.steps.at(-1).id.startsWith('letter.')?[5,3]:[])
 ctx.strokeStyle='#ffc56b';ctx.stroke();ctx.setLineDash([])
 if(r.placements&&r.sheetPitch){
  ctx.textAlign='center';ctx.font='11px system-ui';ctx.fillStyle='#e3edff'
  for(const p of r.placements)if(p.height*s>13&&p.width*s>18)ctx.fillText(p.name+' '+p.copy,X(p.x+p.width/2),Y(p.y+p.height/2+(p.sheet-1)*r.sheetPitch)+3,p.width*s-4)
 }
 ctx.textAlign='left';ctx.font='12px ui-monospace,monospace';ctx.fillStyle='#e9f1ff'
 ctx.fillText(fmt(x1-x0)+' × '+fmt(y1-y0)+' mm',14,h-19,w-165)
}
let drag
canvas.onpointerdown=e=>{if(view!=='model')return;canvas.setPointerCapture(e.pointerId);drag=[e.clientX,e.clientY,yaw,pitch]}
canvas.onpointermove=e=>{
 if(!drag)return
 yaw=drag[2]+(e.clientX-drag[0])*.015
 pitch=drag[3]+(e.clientY-drag[1])*.012
 refresh()
}
canvas.onlostpointercapture=()=>drag=null
canvas.onkeydown=e=>{
 if(!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key))return
 e.preventDefault()
 yaw+=(e.key==='ArrowLeft'?-.16:e.key==='ArrowRight'?.16:0)
 pitch+=(e.key==='ArrowUp'?-.16:e.key==='ArrowDown'?.16:0)
 draw()
}
let frameId
function refresh(){cancelAnimationFrame(frameId);frameId=requestAnimationFrame(draw)}
for(const id of ['flat','model'])$(id).onclick=()=>{view=id;resetView()}
$('fit').onclick=resetView
$('plus').onclick=()=>{zoom=Math.min(4,zoom*1.25);draw()}
$('minus').onclick=()=>{zoom=Math.max(.25,zoom*.8);draw()}
new ResizeObserver(refresh).observe(canvas)
window.onresize=refresh
boot()
