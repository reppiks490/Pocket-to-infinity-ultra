/* Only SHA-256 checked, built-in document payloads become executable frames.
   Results, source ZIPs and arbitrary user HTML never enter this loader. */
import {binary,bytes,canonical,checked,clean,decode,hash,inflate,object,own,registry,requireThat,size} from './contracts.mjs';

const docNames={galaxy:'Pocket-Galaxy.html',atlas:'Pocket-Atlas.html'};
const apps={...docNames,workbench:'Pocket-Infinity.html',field:'Pocket-Field-Atlas.html'};
const digestShape=h=>typeof h==='string' && /^[a-f0-9]{64}$/.test(h);
const legacyFiles=new Set(['design.chart','design.drawing','doc.csv_write','site.dashboard','site.landing_portfolio','site.quiz']);
const copy=v=>JSON.parse(JSON.stringify(v));
const entryFile=async row=>checked(binary(row.data),row);
const responseError=v=>v?.detail||v?.error?.message||v?.recovery?.[0]||v?.next_action||v?.status||'No verified answer. Check the input.';

export function createPortal(config,host) {
  const catalog=registry(config.catalog);
  const cache=new Map(),frames=new Map(),loading=new Map(),pending=new Map();
  let epoch=0;
  async function once(key,load){
    if(!cache.has(key)) cache.set(key,load().catch(e=>{cache.delete(key);throw e;}));
    return cache.get(key);
  }
  async function expand(key) {
    requireThat(own(config.files,key),'SOURCE','This component is unavailable.');
    const block=document.getElementById('asset-'+key);
    requireThat(block && block.type==='application/octet-stream','SOURCE','Missing offline payload. Download the complete file.');
    return inflate(binary(block.textContent),'gzip',config.files[key]);
  }
  function examples(){return once('examples',async()=>JSON.parse(decode(await expand('examples'))));}
  function library(){return once('kit',async()=>{
    const s=decode(await expand('workbench')),tag='<script type="application/json" id="offline-kit">';
    const start=s.indexOf(tag);
    requireThat(start>0,'KIT','Missing library.');
    const kit=JSON.parse(s.slice(start+tag.length,s.indexOf('<'+'/script>',start)));
    requireThat(kit.format==='pocket-offline-kit/1','KIT','Unsupported embedded library.');
    return kit;
  });}
  const desktop=()=>once('desktop',async()=>checked(await entryFile((await library()).desktop),config.kit.desktop));
  async function documentBytes(key) {
    requireThat(own(apps,key),'APP','Unknown application.');
    if(!own(docNames,key)) return expand(key);
    const name=docNames[key],entry=(await library()).documents[name],spec=config.kit.documents[name];
    const zip=await desktop(),part=zip.subarray(entry.start,entry.start+entry.length);
    return entry.compressed?inflate(part,'deflate-raw',spec):checked(part,spec);
  }
  async function artifact(group,key) {
    if(group==='app') return {name:apps[key],raw:await documentBytes(key),mime:'text/html'};
    if(group==='desktop') return {name:'Pocket-Portable.zip',raw:await desktop(),mime:'application/zip'};
    requireThat(['tools','sources'].includes(group) && own(config.kit[group],key),'UNAVAILABLE','This download is not bundled.');
    const spec=config.kit[group][key],raw=await entryFile((await library())[group][key]);
    return {name:spec.name,raw:await checked(raw,spec),mime:'application/zip'};
  }
  async function mount(key) {
    const raw=await documentBytes(key);
    const f=document.createElement('iframe');
    f.title=({field:'Field Atlas',workbench:'Workbench',atlas:'Star Atlas',galaxy:'Galaxy'})[key];
    f.hidden=true;f.dataset.app=key;f.referrerPolicy='no-referrer';
    // The two trusted execution frames expose their typed same-page APIs.
    // The legacy explorers work in isolated origins without parent access.
    if(own(docNames,key)) f.setAttribute('sandbox','allow-scripts allow-downloads allow-modals');
    const ready=new Promise((resolve,reject)=>{
      const timer=setTimeout(()=>reject(Error('Opening this component took too long. Try the standalone download.')),45000);
      f.onload=()=>{clearTimeout(timer);resolve();};
      f.onerror=()=>{clearTimeout(timer);reject(Error('Browser blocked this component. Use its direct download.'));};
    });
    f.srcdoc=decode(raw);host.append(f);
    try {
      await ready;
      if(key==='workbench') {
        const api=f.contentWindow.PocketNative;
        requireThat(api && api.tools.length===config.proof.local && api.recipes.length===config.proof.workflow_count,
          'ENGINE','Workbench inventory differs from the checked release.');
      } else if(key==='field'){
        const api=f.contentWindow.PocketField;
        requireThat(api && api.list().length===config.fieldCount,'ENGINE','Field inventory differs from the checked release.');
      }
      frames.set(key,f);
      return f;
    }catch(e){f.remove();throw e;}
  }
  async function frame(key) {
    requireThat(own(apps,key),'APP','Unknown application.');
    if(frames.has(key)) return frames.get(key);
    if(!loading.has(key)) loading.set(key,mount(key).finally(()=>loading.delete(key)));
    return loading.get(key);
  }
  function hide(){for(const f of frames.values()) f.hidden=true;}
  async function show(key,live=()=>true) {
    const f=await frame(key);
    if(!live()) return;
    hide();f.hidden=false;f.focus();
    if(key==='field') f.contentWindow.dispatchEvent(new f.contentWindow.Event('resize'));
    return f;
  }
  async function describe(name) {
    const item=catalog.get(name);
    requireThat(item,'UNAVAILABLE','Unknown local name. Search for a supported tool.');
    if(!item.available) return {...item,permissions:['provider_required'],attempted:false};
    const specs=await examples();
    requireThat(own(specs,name),'INTEGRITY','The example or contract is missing.');
    return {...item,...copy(specs[name]),permissions:['offline']};
  }
  async function callNative(op,request,sequence) {
    requireThat(['execute','find','task'].includes(op),'PERMISSION','Unsupported local operation.');
    const native=(await frame('workbench')).contentWindow.PocketNative;
    requireThat(sequence===epoch,'CANCELLED','Stopped before execution.');
    const packet=copy(await native.call(op,request));
    requireThat(sequence===epoch,'CANCELLED','Execution stopped. No output accepted.');
    return packet;
  }
  async function compute(item,args,sequence){
    const start=performance.now(),name=item.name;
    let result,sourceHash,steps,engine;
    if(item.kind==='field'){
      const api=(await frame('field')).contentWindow.PocketField;
      requireThat(sequence===epoch,'CANCELLED','Stopped before execution.');
      const packet=copy(await api.call(name,args));
      result=packet.result;engine='Field Atlas';
      sourceHash=packet.receipt?.outputSha256;
      requireThat(packet.ok && packet.name===name && packet.receipt.externalActions===0 &&
        await hash(canonical({name,input:args}))===packet.receipt.inputSha256 &&
        await hash(canonical(result))===sourceHash,'INTEGRITY','The field result could not be verified.');
    } else {
      const packet=await callNative('execute',{route:name,arguments:args,mode:'execute'},sequence);
      engine='Browser Python';
      if(item.kind==='local') {
        requireThat(packet.status==='EXECUTED' && packet.route===name && packet.route_kind==='local_compute' &&
          packet.attempted===true && digestShape(packet.result_sha256),'REFUSED',responseError(packet));
        // The worker verified the Python canonical result before serialization.
        result=packet.result;sourceHash=packet.result_sha256;
      } else {
        requireThat(packet.status==='WORKFLOW_EXECUTED' && packet.steps?.length && packet.steps.length<=16 &&
          packet.steps.every(s=>s.receipt.status==='EXECUTED'&&s.receipt.route_kind==='local_compute'&&
          digestShape(s.receipt.result_sha256)),'REFUSED',responseError(packet));
        steps=packet.steps.map(s=>({route:s.receipt.route,sha256:s.receipt.result_sha256}));
        result=packet.steps.at(-1).receipt.result;sourceHash=steps.at(-1).sha256;
      }
    }
    requireThat(result!==undefined && size(JSON.stringify(result))<=4194304,'OUTPUT','No bounded output available.');
    const fileProof=await fileReceipt(result,name,sourceHash);
    const [inputSha256,outputSha256]=await Promise.all([hash(canonical({name,args})),hash(canonical(result))]);
    requireThat(epoch===sequence,'CANCELLED','The previous request was stopped.');
    return {ok:true,name,result,receipt:{engine,inputSha256,outputSha256,sourceHash,externalCalls:0,
      elapsedMs:Math.round(performance.now()-start),...(fileProof?{file:fileProof}:{}),...(steps?{steps}:{})}};
  }
  async function run(name,given) {
    const item=catalog.get(name);
    requireThat(item,'UNAVAILABLE','Unknown tool. Search by name or choose a listed tool.');
    requireThat(item.available,'PROVIDER','This route needs an authorized provider. No outside call was made.');
    const args=clean(given,item.kind==='field'?516096:64512);
    requireThat(object(args),'INPUT','Supply an object of named arguments.');
    const key=canonical({name,args});
    if(pending.has(key)) return copy(await pending.get(key));
    requireThat(pending.size<4,'BUSY','Four local jobs are already running. Wait for a result.');
    const current=compute(item,args,epoch);
    pending.set(key,current);
    try{return copy(await current);}
    finally{if(pending.get(key)===current) pending.delete(key);}
  }
  async function studio(items,review) {
    const request=clean(items,60*1024);
    requireThat(Array.isArray(request) && request.length>=1 && request.length<=6,'INPUT','Select one to six local files.');
    const execute=review!==undefined;
    if(execute) requireThat(digestShape(review),'REVIEW','Review this collection before creating it.');
    const key=canonical({collection:request,review:review??null});
    if(pending.has(key)) return copy(await pending.get(key));
    requireThat(pending.size<4,'BUSY','Wait for a local result before starting another.');
    const sequence=epoch;
    async function deliver() {
      const message={collection:{items:request,...(execute?{review}:{})},mode:execute?'execute':'plan'};
      const p=await callNative('task',message,sequence);
      requireThat(p.status===(execute?'TASK_EXECUTED':'TASK_PLANNED') && p.attempted===execute &&
        digestShape(p.review_sha256),'REVIEW',responseError(p));
      if(execute){
        requireThat(review===p.review_sha256 && p.jobs?.length && p.jobs.every(j=>j.status==='VERIFIED' &&
          j.steps?.every(s=>catalog.get(s.route)?.kind==='local' && digestShape(s.result_sha256))),
          'INTEGRITY','The returned jobs do not match this review.');
        requireThat(await resultFile(p.artifact?.file),'INTEGRITY','The collection did not produce a valid download.');
      }
      requireThat(sequence===epoch,'CANCELLED','Studio stopped. No output accepted.');
      return p;
    }
    const current=deliver();pending.set(key,current);
    try{return copy(await current);}finally{if(pending.get(key)===current) pending.delete(key);}
  }
  function stop(){
    epoch++;pending.clear();
    frames.get('workbench')?.contentWindow?.PocketNative?.stop();
  }
  async function fieldPlan(query,context={}) {
    const which=epoch;
    const api=(await frame('field')).contentWindow.PocketField;
    requireThat(which===epoch,'CANCELLED','Stopped before planning.');
    return copy(api.plan(query,clean(context)));
  }
  async function find(query,fields=[],limit=8) {
    return callNative('find',clean({query,fields,limit}),epoch);
  }
  return Object.freeze({catalog,describe,artifact,show,hide,run,studio,fieldPlan,find,stop,
    status:()=>({queued:pending.size,python:!!frames.get('workbench')?.contentWindow.PocketNative?.active(),
      loaded:[...frames.keys()]})});
}
export async function fileReceipt(result,name,sourceHash) {
  // Six historical contracts predate the separate file digest. Their full
  // Python canonical object (including base64) was already checked in the
  // in-memory worker. Bind the decoded bytes to that verified result here.
  const f=result?.file;
  let supplied=null;
  if(legacyFiles.has(name) && typeof f?.base64==='string' && !own(result,'sha256')){
    requireThat(digestShape(sourceHash),'INTEGRITY','Missing enclosing result digest.');
    const raw=binary(f.base64,4194304);
    requireThat(raw.length>0 && (!own(result,'bytes')||result.bytes===raw.length),'INTEGRITY','Unexpected legacy file length.');
    supplied={bytes:raw.length,sha256:await hash(raw)};
  }
  const file=await resultFile(result,supplied);
  return file?{name:file.name,mime:file.mime,bytes:file.raw.length,sha256:file.sha256,
    proof:supplied?'decoded-from-verified-result':'source-file-digest'}:null;
}
export async function resultFile(value,supplied=null) {
  if(!object(value)||!object(value.file))return null;
  const f=value.file;
  if(typeof f.content==='string' && typeof f.filename==='string' && digestShape(f.sha256)){
    return {name:f.filename,mime:f.mediaType,sha256:f.sha256,raw:await checked(bytes(f.content),f)};
  }
  if(typeof f.base64==='string'){
    const spec=own(value,'sha256')?value:supplied;
    requireThat(typeof f.name==='string' && typeof f.mime==='string' && digestShape(spec?.sha256),'INTEGRITY','Missing output file digest.');
    if(supplied?.name) requireThat(supplied.name===f.name && supplied.mime===f.mime && spec.sha256===supplied.sha256,
      'INTEGRITY','File metadata changed.');
    return {name:f.name,mime:f.mime,sha256:spec.sha256,raw:await checked(binary(f.base64,4194304),spec)};
  }
  return null;
}
