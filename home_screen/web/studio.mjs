/* The Studio editor keeps selected content only in this page. Native requests
   carry file content and options, never user paths, provider IDs or credentials. */
import {escape,human,own,requireThat,saveJSON,size,why} from './contracts.mjs';
import {icon} from './icons.mjs';
import {downloadControls} from './panels.mjs';
import {resultFile} from './portal.mjs';

const binarySet=new Set(['png','xlsx','ods']);
const formats={csv:'CSV table',cashbook:'Ledger CSV',project:'Project CSV',md:'Markdown',srt:'Subtitles',ics:'Calendar',gpx:'GPS track',png:'PNG image',xlsx:'Excel',ods:'OpenDocument'};
const samples=[['manuscript.read','md','book_zip'],['timeline.read','project','project_zip'],
  ['cashbook.read','cashbook','cashbook_zip'],['caption.srt_read','srt','captions_zip']];
const limit=61440;
const today=()=>new Date().toISOString().slice(0,10);
const options=(list,key)=>Object.entries(list).map(([id,label])=>'<option value="'+escape(id)+'"'+(id===key?' selected':'')+'>'+escape(label)+'</option>').join('');
function toBase64(b){
  let text='';
  for(let i=0;i<b.length;i+=8192)text+=String.fromCharCode(...b.subarray(i,i+8192));
  return btoa(text);
}
export function readContent(name,b){
  const ext=name.split('.').at(-1).toLowerCase();
  let format=ext==='markdown'?'md':ext;
  requireThat(name.includes('.')&&own(formats,format)&&!['cashbook','project'].includes(format),
    'FORMAT','Unsupported file extension. Use CSV, Markdown, SRT, ICS, GPX, PNG, XLSX or ODS.');
  requireThat(b.length>=1&&b.length<=limit,'SIZE','Choose a non-empty file under 60 KiB.');
  if(binarySet.has(format)){
    requireThat(format==='png'?[137,80,78,71,13,10,26,10].every((n,i)=>b[i]===n):
      [80,75,3,4].every((n,i)=>b[i]===n),'TYPE','The file header does not match its extension.');
    return {format,text:toBase64(b)};
  }
  let text;
  try{text=new TextDecoder('utf-8',{fatal:true}).decode(b);}catch{throw Error('Choose a UTF-8 text file.');}
  requireThat(!text.includes('\u0000')&&text.trim(),'TEXT','Choose non-empty text without NUL characters.');
  if(format==='csv'){
    const keys=new Set(text.split(/[\r\n]/,1)[0].toLowerCase().split(',').map(s=>s.trim().replace(/^"|"$/g,'')));
    if(keys.has('amount')&&keys.has('date'))format='cashbook';
    if(keys.has('duration')&&(keys.has('task')||keys.has('id')))format='project';
  }
  return {format,text};
}
export function jobsFor(rows){
  return rows.map(({format,text,output,start,sheet})=>({format,text,output,
    ...(format==='project'?{start}:{}),...(['xlsx','ods'].includes(format)&&sheet?{sheet}:{})}));
}
export function collectionSize(jobs){
  return size(JSON.stringify({items:jobs,review:'0'.repeat(64)}));
}

export function studio(api,actions,note){
  const el=id=>document.getElementById(id);
  const plan=el('plan-jobs'),create=el('create-jobs'),jobs=el('jobs'),message=el('studio-note'),save=el('saved');
  const clear=el('clear-studio'),picker=el('picker'),drop=el('drop'),stop=el('stop-jobs');
  const rows=[];let rev=0,proof=null,busy=false;
  const status=(text,error=false)=>{message.textContent=text;message.className=error?'error':'';};
  function budget(){
    const used=rows.length?collectionSize(jobsFor(rows)):0;
    el('budget').textContent=rows.length+' of 6 files · '+human(used)+' of 60 KiB, including encoding';
    el('meter').value=Math.min(used,limit);
    clear.hidden=!rows.length;stop.hidden=!busy;
    for(const id of ['browse','add-text','demo'])el(id).disabled=busy||rows.length>=(id==='demo'?3:6);
    plan.disabled=busy||!rows.length||used>limit||rows.some(r=>!r.text.trim()||r.format==='project'&&!r.start);
    create.hidden=busy||!proof;
    clear.disabled=busy;
    jobs.inert=busy;
    if(used>limit)status('The encoded collection is too large. Shorten text or remove a file.',true);
  }
  function invalidate(){
    rev++;proof=null;status('');el('job-plan').replaceChildren();save.replaceChildren();budget();
  }
  function draw(){
    jobs.replaceChildren();
    rows.forEach((row,i)=>{
      const article=document.createElement('article');article.className='job';
      const binary=binarySet.has(row.format);
      article.innerHTML='<div class="heading"><h3>'+escape(row.name)+' <small>'+human(size(row.text))+'</small></h3><button class="circle" aria-label="Remove file '+(i+1)+'">'+icon('close')+'</button></div>'+
        '<div class="job-fields"><label>Input<select data-format '+(binary?'disabled':'')+'>'+
        options(binary?{[row.format]:formats[row.format]}:Object.fromEntries(Object.entries(formats).filter(([f])=>!binarySet.has(f))),row.format)+'</select></label>'+
        '<label>Output<select data-goal>'+options(actions[row.format],row.output)+'</select></label>'+
        (row.format==='project'?'<label>Start date<input type="date" data-option="start" value="'+escape(row.start)+'"></label>':'')+
        (['xlsx','ods'].includes(row.format)?'<label>Sheet name<input data-option="sheet" maxlength="128" placeholder="First sheet" value="'+escape(row.sheet)+'"></label>':'')+'</div>'+
        (binary?'<p class="caption">Binary input · encoded locally</p>':'<details'+(!row.text?' open':'')+'><summary>Edit text</summary><textarea spellcheck="false" aria-label="File '+(i+1)+' text" rows="6" maxlength="61440"></textarea></details>');
      article.querySelector('button').onclick=()=>{rows.splice(i,1);draw();};
      article.querySelector('[data-format]').onchange=e=>{
        row.format=e.target.value;row.output=Object.keys(actions[row.format])[0];draw();
      };
      article.querySelector('[data-goal]').onchange=e=>{row.output=e.target.value;invalidate();};
      for(const input of article.querySelectorAll('[data-option]'))input.oninput=e=>{row[input.dataset.option]=input.value;invalidate();};
      const area=article.querySelector('textarea');
      if(area){
        area.value=row.text;
        area.oninput=()=>{row.text=area.value;article.querySelector('h3 small').textContent=human(size(row.text));invalidate();};
      }
      jobs.append(article);
    });
    invalidate();
  }
  function add(list){
    requireThat(rows.length+list.length<=6,'LIMIT','Choose at most six files in total.');
    const fresh=list.map(r=>({output:Object.keys(actions[r.format])[0],start:today(),sheet:'',...r}));
    requireThat(collectionSize(jobsFor([...rows,...fresh]))<=limit,'SIZE','Keep the encoded collection below 60 KiB. No new files were added.');
    rows.push(...fresh);draw();
  }
  async function load(factory){
    if(busy)return;
    const n=++rev;busy=true;budget();
    try{
      const items=await factory();
      if(n===rev)add(items);
    }catch(e){if(n===rev)status(why(e),true);}
    finally{if(n===rev||busy&&n+1===rev){busy=false;budget();}}
  }
  function handles(files){
    const a=Array.from(files);
    if(!a.length)return;
    load(async()=>{
      requireThat(a.length<=6-rows.length,'COUNT','Choose at most six files.');
      requireThat(a.every(f=>f.size>0&&f.size<=limit),'SIZE','Choose non-empty files under 60 KiB each.');
      return Promise.all(a.map(async f=>({name:f.name,...readContent(f.name,new Uint8Array(await f.arrayBuffer()))})));
    });
  }
  picker.onchange=()=>{handles(picker.files);picker.value='';};
  el('browse').onclick=()=>picker.click();
  el('add-text').onclick=()=>{
    try{
      add([{name:'Pasted text '+(rows.length+1),format:'md',text:''}]);
      jobs.lastElementChild.querySelector('textarea').focus();
    }catch(e){status(why(e),true);}
  };
  el('demo').onclick=()=>load(async()=>Promise.all(samples.map(async([name,format,output])=>({
    name:formats[format]+' example',format,text:(await api.describe(name)).args.text,output,start:'2026-04-06'
  }))));
  drop.ondragover=e=>{e.preventDefault();drop.classList.add('hot');};
  drop.ondragleave=()=>drop.classList.remove('hot');
  drop.ondrop=e=>{e.preventDefault();drop.classList.remove('hot');handles(e.dataTransfer.files);};
  clear.onclick=()=>{rows.length=0;draw();};
  stop.onclick=()=>{api.stop();busy=false;invalidate();status('Stopped. Review the files again to continue.');};
  async function send(execute){
    if(busy||!rows.length||execute&&!proof)return;
    const token=++rev;busy=true;budget();
    save.replaceChildren();
    status(execute?'Creating your collection and checking all output files…':'Checking inputs and planning local steps…');
    try{
      const r=await api.studio(jobsFor(rows),execute?proof:undefined);
      if(token!==rev)return;
      if(!execute){
        proof=r.review_sha256;
        status(r.jobs.length+' distinct jobs · '+r.duplicates.length+' duplicates skipped · no external calls');
        el('job-plan').innerHTML='<ol>'+r.jobs.map(j=>'<li><b>'+escape(rows[j.item-1].name)+'</b><br>'+escape(actions[j.format][j.output])+
          '<details><summary>'+j.steps.length+' steps</summary>'+j.steps.map(s=>'<div><code>'+escape(s.route)+'</code></div>').join('')+'</details></li>').join('')+'</ol>'+
          '<details><summary>Review checksum</summary><span class="hash">'+escape(proof)+'</span></details>';
      }else{
        const out=await resultFile(r.artifact.file);
        if(token!==rev)return;
        proof=null;
        requireThat(out,'FILE','The result did not contain a verified file.');
        status(r.jobs.length+' jobs verified. Save the collection before clearing files.');
        downloadControls(save,out,note);
        const receipt=document.createElement('button');receipt.className='link';receipt.textContent='Save execution receipt';
        receipt.onclick=()=>saveJSON({jobs:r.jobs,duplicates:r.duplicates,review:r.review_sha256,sha256:out.sha256},'Pocket-collection-receipt.json');
        save.append(receipt);
      }
    }catch(e){
      if(token===rev){proof=null;status(why(e),true);el('job-plan').replaceChildren();}
    }finally{if(token===rev){busy=false;budget();}}
  }
  plan.onclick=()=>send(false);create.onclick=()=>send(true);draw();
  return {busy:()=>busy,stop:()=>{if(busy)stop.click();}};
}
