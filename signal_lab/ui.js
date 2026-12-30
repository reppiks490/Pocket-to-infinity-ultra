'use strict'
const $=id=>document.getElementById(id)
const set=(id,s)=>{$(id).textContent=s}
const each=(query,fn)=>document.querySelectorAll(query).forEach(fn)
const format=(x,d=4)=>Number(x.toPrecision(d)).toString()
const fmt=(x,d)=>Math.abs(x)<1e-14?'0':format(x,d)
const canvas=$('chart'),ctx=canvas.getContext('2d')
const workURL=URL.createObjectURL(new Blob([WORKER_SOURCE],{type:'text/javascript'}))
const names=['Vibration sample','Frequency sweep','Two-tone beats','Paired sensors']
let packet,record,tools=[],worker,deadline,toolPacket,plotted,view='trace',cursor=null,busy=false
function setBusy(on){
 busy=on
 for(const k of ['import','repair','analyze','run','sample','tool','args','bind','search','example'])$(k).disabled=on
 $('repair').disabled=on||!packet
 $('save').disabled=on||!packet
 $('cancel').hidden=!on
 if(!on){
  $('run').disabled=$('example').disabled=$('args').disabled=!selected()
  updateBinding()
 }
}
function stop(){
 clearTimeout(deadline)
 if(worker)worker.terminate()
 worker=null;setBusy(false)
 $('repair').checked=!!record?.args.repair
}
function calculate(id,args,success,errField='status'){
 if(busy)return
 setBusy(true)
 set(errField,'Calculating on this device…')
 const fail=message=>{stop();set(errField,message)}
 try{
  const w=worker=new Worker(workURL)
  w.onerror=()=>{if(w===worker)fail('This browser could not start the offline calculation worker.')}
  w.onmessage=({data})=>{
   if(w!==worker)return
   if(data.error)return fail(data.error)
   stop();set(errField,'');success(data.value)
  }
  deadline=setTimeout(()=>fail('Time limit reached. Try fewer samples.'),15000)
  w.postMessage({id,args})
 }catch{fail('Open the file in a browser with local worker support.')}
}
$('cancel').onclick=()=>{
 stop();set('status','Cancelled. The previous recording is unchanged.');set('feedback','');set('error','')
}
function demo(index){
 if(index===3){
  const wave=i=>Math.sin(.12*i+.0006*i*i)+.35*Math.cos(.031*i)
  const csv=Array.from({length:512},(_,i)=>[.75*wave(i-5),wave(i)].join(',')).join('\n')
  return analyze({source:{csv,channel:0,sampleRate:256,header:false,separator:'comma'},referenceColumn:1},names[index])
 }
 const n=index===0?256:1024
 const samples=Array.from({length:n},(_,i)=>{
  const t=i/256,s=h=>Math.sin(2*Math.PI*t*h)
  const x=[
   (.68+.22*s(2))*s(12)+.14*Math.sin(2*Math.PI*t*37+.8)+(i===82?2.25:i===184?-2.25:0),
   Math.sin(2*Math.PI*(8*t+11*t*t)),
   .5*s(24)+.5*s(26)
  ][index]
  return x.toFixed(8)
 })
 analyze({source:{csv:samples.join('\n'),channel:0,sampleRate:256,header:false,separator:'comma'}},names[index])
}
function analyze(args,name,field='status'){
 calculate('lab.report',args,reply=>{
  packet=reply;record={args,name};cursor=null
  const {levels,clock,peaks,interpolated,indices}=reply.result
  $('loadDialog').close();$('repair').disabled=false;$('repair').checked=Boolean(args.repair)
  $('save').disabled=false
  set('title',name)
  set('summary',levels.samples.toLocaleString('en-US')+' samples  ·  '+format(clock.sampleRate)+' Hz')
  set('tone',peaks.length?format(peaks[0].frequency)+' Hz':'None')
  set('rms',format(levels.rms));set('range',format(levels.peakToPeak));set('duration',format(clock.span)+' s')
  set('clock',(interpolated?'Interpolated · original jitter '+format(clock.maxRelativeJitter*100,3)+'%':'Uniform timing')+
   '  ·  '+format(reply.result.psd.binWidth,3)+' Hz per bin')
  set('repairInfo',args.repair?indices.length+' readings replaced · radius 4, threshold 5':'Filter isolated outliers')
  const pair=reply.result.pair
  $('pair').hidden=!pair
  if(pair){
   const {referenceColumn,delay,maxLag,coherence}=pair
   set('pairTitle','Reference · column '+(referenceColumn+1)+' in mint')
   set('delay',delay?'Signal '+(delay.lag>0?'trails by ':delay.lag<0?'leads by ':'offset ')+
    Math.abs(delay.lag)+' samples · r = '+format(delay.correlation):'Lag unavailable for a flat channel.')
   const bin=peaks.length?Math.round(peaks[0].frequency/coherence.binWidth):-1
   const note=coherence.valid[bin]?'Coherence '+format(coherence.coherence[bin])+' at '+format(coherence.frequencies[bin])+' Hz. ':''
   set('coherence',note+'Searched ±'+maxLag+' samples. Repeated patterns may give ambiguous delays.')
  }
  set('status','');set('error','');resetOutput()
  if(tools.length)updateBinding()
  draw()
 },field)
}
function draw(){
 if(!packet)return
 const result=packet.result,trace=view==='trace',heat=view==='map'
 const {times,values,psd,map,indices}=result
 const xs=trace?times:heat?map.times:psd.frequencies
 const density=heat?map.density:psd.density
 const peak=trace?1:heat?Math.max(...density.map(a=>Math.max(...a))):Math.max(...density)
 const dB=x=>x&&peak?Math.max(-80,10*Math.log10(x/peak)):-80
 const ys=trace?values:heat?map.frequencies:density.map(dB)
 const dpr=Math.min(devicePixelRatio||1,3),W=canvas.clientWidth,H=canvas.clientHeight
 if(!W||!H)return
 canvas.width=Math.round(W*dpr);canvas.height=Math.round(H*dpr)
 ctx.setTransform(dpr,0,0,dpr,0,0)
 ctx.fillStyle='#171921';ctx.fillRect(0,0,W,H)
 const left=W<320?40:49,top=16,right=W-15,bottom=H-32,width=right-left,height=bottom-top
 let min=trace?Math.min(...ys):heat?0:-80,max=trace?Math.max(...ys):heat?ys.at(-1):0
 if(trace&&result.pair){min=Math.min(min,...result.pair.reference);max=Math.max(max,...result.pair.reference)}
 if(trace){const pad=(max-min)*.12||Math.abs(max)*.1||1;min-=pad;max+=pad}
 const x=i=>left+width*(heat?(i+.5)/xs.length:(xs[i]-xs[0])/(xs.at(-1)-xs[0]))
 const y=v=>bottom-height*(heat?(v/map.binWidth+.5)/ys.length:(v-min)/(max-min))
 const label=(v,n)=>fmt(v,n).replace('e+','e')
 function line(x1,y1,x2,y2,color,weight=1){
  ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);ctx.strokeStyle=color;ctx.lineWidth=weight;ctx.stroke()
 }
 function point(px,py,size,color){
  ctx.fillStyle=color;ctx.beginPath();ctx.arc(px,py,size,0,2*Math.PI);ctx.fill()
 }
 if(heat){
  const colors=[[22,22,41],[58,43,110],[113,77,190],[191,147,250],[111,233,205],[240,254,171]]
  const ramp=Array.from({length:81},(_,i)=>{
   const u=i/80*5,j=Math.min(4,Math.floor(u))
   return 'rgb('+colors[j].map((v,k)=>Math.round(v+(colors[j+1][k]-v)*(u-j))).join(',')+')'
  })
  const dw=width/xs.length,dh=height/ys.length
  density.forEach((row,i)=>row.forEach((v,j)=>{
   ctx.fillStyle=ramp[Math.round(80+dB(v))]
   ctx.fillRect(left+i*dw,bottom-(j+1)*dh,dw+.45,dh+.45)
  }))
 }
 ctx.font='11px ui-monospace,monospace';ctx.fillStyle='#a5a6b7'
 const grid=heat?'#ffffff17':'#313440',ticks=width<305?3:4
 for(let j=0;j<=4;j++){
  const v=max-(max-min)*j/4,py=y(v)
  ctx.textAlign='right';ctx.fillText(label(v,3),left-7,py+3,left-7)
  line(left,py,right,py,grid)
 }
 for(let j=0;j<=ticks;j++){
  const i=Math.round(j/ticks*(xs.length-1)),px=x(i)
  ctx.textAlign=j===0?'left':j===ticks?'right':'center'
  const tick=trace&&Math.abs(xs[0])>10*(xs.at(-1)-xs[0])?xs[i]-xs[0]:xs[i]
  const offset=trace&&tick!==xs[i]?'+':''
  ctx.fillText(offset+label(tick,3),px,bottom+20,width/ticks-3)
  line(px,top,px,bottom,grid)
 }
 if(!heat){
  if(min<0&&max>0)line(left,y(0),right,y(0),'#56556c')
  if(trace&&result.pair){
   ctx.beginPath()
   result.pair.reference.forEach((v,i)=>i?ctx.lineTo(x(i),y(v)):ctx.moveTo(x(i),y(v)))
   ctx.strokeStyle='#86e8cc';ctx.lineWidth=1.25;ctx.stroke()
  }
  const gradient=ctx.createLinearGradient(0,top,0,bottom)
  gradient.addColorStop(0,trace?'#b19bff55':'#83f0cf66');gradient.addColorStop(1,'#8882ff00')
  ctx.beginPath()
  ys.forEach((v,i)=>i?ctx.lineTo(x(i),y(v)):ctx.moveTo(x(i),y(v)))
  ctx.lineJoin='round';ctx.strokeStyle=trace?'#c5afff':'#8ef0d3';ctx.lineWidth=1.8;ctx.stroke()
  ctx.lineTo(right,bottom);ctx.lineTo(left,bottom);ctx.closePath();ctx.fillStyle=gradient;ctx.fill()
  if(trace)indices.forEach(i=>point(x(i),y(ys[i]),3.5,'#ffac92'))
  else result.peaks.forEach(p=>point(x(p.bin),y(ys[p.bin]),3.5,'#f3fac6'))
 }
 plotted={left,top,bottom,width,height,xs,ys,heat}
 let text='Drag to inspect'
 if(cursor){
  const i=Math.max(0,Math.min(xs.length-1,cursor.i)),j=Math.max(0,Math.min(ys.length-1,cursor.j))
  const px=x(i),py=y(ys[heat?j:i])
  line(px,top,px,bottom,'#f7f7ff88')
  if(heat)line(left,py,right,py,'#f7f7ff88')
  point(px,py,5,'#121421');point(px,py,3.5,'#fff')
  text=fmt(xs[i],6)+(trace||heat?' s':' Hz')+' · '+(heat?fmt(ys[j])+' Hz · '+fmt(dB(density[i][j]))+' dB':fmt(ys[i],5)+(trace?'':' dB'))
 }
 set('cursor',text)
 set('unit',cursor?'':trace?'Time (s)':heat?'Time (s) · Hz':'Hz · dB')
 canvas.setAttribute('aria-label',view+' plot. '+text+'. Use arrow keys to inspect readings.')
}
function inspect(event){
 if(!plotted)return
 const {left,top,bottom,width,height,xs,ys,heat}=plotted
 const box=canvas.getBoundingClientRect()
 const u=(event.clientX-box.left-left)/width,v=(bottom-(event.clientY-box.top))/height
 cursor={i:Math.min(xs.length-1,Math.max(0,heat?Math.floor(u*xs.length):Math.round(u*(xs.length-1)))),
  j:Math.min(ys.length-1,Math.max(0,Math.floor(v*ys.length)))}
 draw()
}
canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);inspect(e)}
canvas.onpointermove=e=>{if(e.buttons||e.pointerType==='mouse')inspect(e)}
canvas.onkeydown=e=>{
 if(!plotted||!e.key.startsWith('Arrow'))return
 const {xs,ys}=plotted
 e.preventDefault();cursor??={i:0,j:0}
 cursor.i=Math.max(0,Math.min(xs.length-1,cursor.i+(e.key==='ArrowRight')-(e.key==='ArrowLeft')))
 cursor.j=Math.max(0,Math.min(ys.length-1,cursor.j+(e.key==='ArrowUp')-(e.key==='ArrowDown')))
 draw()
}
each('[data-view]',button=>button.onclick=()=>{
 each('[data-view]',b=>b.setAttribute('aria-pressed',String(button===b)))
 view=button.dataset.view;cursor=null;draw()
})
window.addEventListener('resize',draw)
$('repair').onchange=()=>analyze({...record.args,repair:$('repair').checked},record.name)
$('import').onclick=()=>{$('loadDialog').showModal();set('error','')}
$('sample').onclick=()=>$('samples').showModal()
each('[data-demo]',b=>b.onclick=()=>{$('samples').close();demo(Number(b.dataset.demo))})
each('[data-close]',b=>b.onclick=()=>b.closest('dialog').close())
$('timing').onchange=()=>{
 const hz=$('timing').value==='hz'
 $('timeLabel').hidden=$('gapLabel').hidden=hz;$('rateLabel').hidden=!hz
}
let fileVersion=0
$('table').oninput=()=>{fileVersion++;$('file').value='';$('analyze').disabled=false;set('error','')}
$('file').onchange=async()=>{
 const file=$('file').files[0]
 if(!file)return
 const token=++fileVersion
 $('table').value=''
 $('analyze').disabled=true
 try{
  if(file.size>1000000)throw Error()
  const text=await file.text()
  if(fileVersion!==token)return
  if(!text.trim()||text.includes('\0'))throw Error()
  $('table').value=text
  const first=text.split(/\r?\n/,1)[0]
  $('sep').value=first.includes('\t')?'tab':first.includes(';')?'semicolon':'comma'
  set('error','')
 }catch{if(fileVersion===token)set('error','Choose a plain text recording up to 1 MB.')}
 finally{if(fileVersion===token)$('analyze').disabled=false}
}
$('analyze').onclick=()=>{
 const hz=$('timing').value==='hz'
 const source={csv:$('table').value,header:$('header').checked,channel:$('channel').valueAsNumber-1,separator:$('sep').value}
 if(hz)source.sampleRate=$('rate').valueAsNumber
 else source.timeColumn=$('time').valueAsNumber-1
 const args={source}
 if($('reference').value!=='')args.referenceColumn=$('reference').valueAsNumber-1
 if(!hz&&$('gap').value!=='')args.maxGap=$('gap').valueAsNumber
 analyze(args,'Recording · column '+(source.channel+1),'error')
}
function download(filename,content,type){
 const link=document.createElement('a')
 const blob=content instanceof Blob?content:new Blob([content],{type})
 link.href=URL.createObjectURL(blob);link.download='pocket-'+filename
 document.body.append(link);link.click();link.remove()
 setTimeout(()=>URL.revokeObjectURL(link.href),60000)
}
$('save').onclick=()=>$('exports').showModal()
$('saveCSV').onclick=()=>{
 const {times,before,values,indices}=packet.result,marked=new Set(indices)
 const pair=packet.result.pair,refMarked=new Set(pair?.replaced)
 const rows=times.map((v,i)=>[v,before[i],values[i],Number(marked.has(i)),
  ...(pair?[pair.reference[i],Number(refMarked.has(i))]:[])].join(','))
 download('trace.csv','time_s,before_repair,value,repaired'+(pair?',reference,reference_repaired':'')+'\r\n'+rows.join('\r\n')+'\r\n','text/csv')
 $('exports').close()
}
$('saveJSON').onclick=()=>{
 const {source:{csv,...settings},...options}=record.args
 download('report.json',JSON.stringify({settings:{source:settings,...options},...packet}),'application/json')
 $('exports').close()
}
$('saveImage').onclick=()=>{
 const image=document.createElement('canvas')
 const scale=canvas.width/canvas.clientWidth
 image.width=canvas.width;image.height=canvas.height+Math.round(84*scale)
 const g=image.getContext('2d')
 g.fillStyle='#171921';g.fillRect(0,0,image.width,image.height)
 g.drawImage(canvas,0,Math.round(56*scale));g.scale(scale,scale)
 g.fillStyle='#fafaff';g.font='bold 15px system-ui';g.fillText(record.name+' · '+view,15,23,canvas.clientWidth-30)
 g.font='12px system-ui';g.fillStyle='#b8b0ce';g.fillText($('summary').textContent,15,43)
 g.fillText(view==='trace'?'Time (s) · Amplitude':view==='map'?'Time (s) · Hz · Relative power (−80 to 0 dB)':'Frequency (Hz) · Relative density (dB)',15,canvas.clientHeight+72,canvas.clientWidth-30)
 image.toBlob(b=>{if(b)download(view+'.png',b)},'image/png');$('exports').close()
}
function selected(){return tools.find(t=>t.id===$('tool').value)}
function resetOutput(){
 toolPacket=null;$('result').hidden=true;set('feedback','');set('output','')
}
function updateBinding(){
 const t=selected()
 $('bind').disabled=!packet||!t||!t.input.properties.values
}
function choose(){
 document.documentElement.dataset.tool=$('tool').value
 resetOutput()
 const t=selected()
 $('example').disabled=$('run').disabled=$('args').disabled=!t
 $('args').value=t?JSON.stringify(t.example,null,2):''
 set('toolHelp',t?t.description:'No matches. Clear the search or try another term.')
 set('schema',t?JSON.stringify({input:t.input,output:t.output},null,2):'')
 updateBinding()
}
function search(){
 const q=$('search').value.trim().toLowerCase()
 const found=tools.filter(t=>[t.id,t.title,t.description].join(' ').toLowerCase().includes(q))
 $('tool').replaceChildren(...found.map(t=>new Option(t.title+' · '+t.id,t.id)))
 choose()
}
$('toolbox').onclick=()=>{
 $('tools').hidden=!$('tools').hidden
 $('toolbox').setAttribute('aria-expanded',String(!$('tools').hidden))
 if(!$('tools').hidden)$('tools').scrollIntoView({block:'start'})
}
$('closeTools').onclick=()=>{$('toolbox').click();$('toolbox').focus()}
$('search').oninput=search;$('tool').onchange=choose;$('example').onclick=choose;$('args').oninput=resetOutput
$('bind').onclick=()=>{
 resetOutput()
 const t=selected(),input=t.input.properties,{times,values,clock}=packet.result
 const args={...t.example,values}
 if(input.sampleRate)args.sampleRate=clock.sampleRate
 if(input.times)args.times=times
 for(const key of ['reference','pulseTimes'])if(input[key])delete args[key]
 $('args').value=JSON.stringify(args)
 set('feedback','Trace loaded. Check parameters and supply any missing reference data.')
}
$('run').onclick=()=>{
 resetOutput()
 let args
 if($('args').value.length>1000000){set('feedback','Input exceeds one million characters.');return}
 try{args=strictJSON($('args').value)}catch(e){set('feedback',e.message+' Edit the input or reload the example.');return}
 calculate(selected().id,args,reply=>{
  toolPacket=reply;$('result').hidden=false
  const output=JSON.stringify(reply.result,null,2)
  set('output',output.length>24000?output.slice(0,24000)+'\n… Save JSON for the complete result.':output)
  set('feedback','Verified output · SHA-256 '+reply.receipt.outputHash.slice(0,12)+'…')
  $('result').scrollIntoView({block:'nearest'});updateBinding()
 },'feedback')
}
$('saveTool').onclick=()=>download(selected().id+'.json',JSON.stringify(toolPacket),'application/json')
calculate('catalog',{},entries=>{
 tools=entries;set('toolbox',tools.length+' tools');search();demo(0)
 const id=location.hash.slice(1)
 if(tools.some(t=>t.id===id)){
  $('tool').value=id;choose();$('toolbox').click()
 }
})

// Static, script-free report for a recipient without the analysis workbench.
$('savePage').onclick=()=>{
 const documentData=reportDocument(packet)
 const doc=document.implementation.createHTMLDocument(documentData.title)
 doc.documentElement.lang='en'
 function add(parent,tag,text,attrs={}){
  const el=doc.createElement(tag)
  if(text!==null)el.textContent=text
  for(const [k,v] of Object.entries(attrs))el.setAttribute(k,v)
  parent.append(el)
  return el
 }
 add(doc.head,'meta',null,{charset:'utf-8'})
 add(doc.head,'meta',null,{name:'viewport',content:'width=device-width, initial-scale=1'})
 add(doc.head,'meta',null,{'http-equiv':'Content-Security-Policy',content:"default-src 'none'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'"})
 add(doc.head,'style','body{font:16px/1.55 system-ui;color:#1e1c30;max-width:720px;margin:auto;padding:20px;overflow-wrap:anywhere}h1{line-height:1.16}h2{font-size:21px;color:#584493}figure{margin:18px 0;break-inside:avoid}img{width:100%;border-radius:12px}figcaption,caption{font-size:14px;color:#47445a}table{border-collapse:collapse;width:100%}td,th,caption{text-align:left;padding:7px}td,th{border-bottom:1px solid #deddec;font-variant-numeric:tabular-nums}ul{padding-left:22px}section{break-inside:avoid;border-top:1px solid #deddec;padding-bottom:14px}')
 const main=add(doc.body,'main',null)
 add(main,'h1',documentData.title)
 add(main,'p',documentData.subtitle)
 const old={view,cursor}
 try{
  cursor=null
  for(const [name,label] of [
   ['trace','Amplitude by time in seconds. Coral markers indicate repaired samples.'+(packet.result.pair?' Mint shows the reference.':'')],
   ['spectrum','Relative density in dB by frequency in Hz.'],
   ['map','Frequency in Hz by elapsed seconds. Bright cells have higher power.']
  ]){
   view=name;draw()
   const fig=add(main,'figure',null)
   add(fig,'img',null,{alt:label,src:canvas.toDataURL('image/png')})
   add(fig,'figcaption',label)
  }
 }finally{view=old.view;cursor=old.cursor;draw()}
 for(const {heading,paragraphs,bullets,table} of documentData.sections){
  const section=add(main,'section',null)
  add(section,'h2',heading)
  paragraphs.forEach(p=>add(section,'p',p))
  if(bullets.length){
   const ul=add(section,'ul',null)
   bullets.forEach(v=>add(ul,'li',v))
  }
  if(table){
   const t=add(section,'table',null)
   add(t,'caption',table.caption)
   const head=add(add(t,'thead',null),'tr',null)
   table.headers.forEach(v=>add(head,'th',v,{scope:'col'}))
   const body=add(t,'tbody',null)
   table.rows.forEach(row=>{
    const tr=add(body,'tr',null)
    row.forEach(v=>add(tr,'td',v))
   })
  }
 }
 download('signal.html','<!doctype html>'+doc.documentElement.outerHTML,'text/html;charset=utf-8')
 $('exports').close()
}
