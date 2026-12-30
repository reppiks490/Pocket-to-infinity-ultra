// The worker only accepts compiled-in local routes. Never substitute arguments into source.
(() => {
 'use strict';
 const node=id=>document.getElementById(id);
 const spec=JSON.parse(node('native-tools').textContent);
 const tools=spec.tools, recipes=spec.recipes;
 const callbacks=new Map();
 let epoch=0,seq=0,worker=null,ready=null,assets=null,desktop=null;
 const active=()=>Boolean(worker&&ready);
 const stop=(message='Stopped locally. No output was accepted.')=>{
   ++epoch;
   if(worker)worker.terminate();
   worker=null;ready=null;
   for(const cb of callbacks.values()){clearTimeout(cb.timer);cb.reject(Error(message))}
   callbacks.clear()
 };
 async function checked(record){
   const raw=atob(record.data), bytes=new Uint8Array(raw.length);
   for(let j=0;j<raw.length;j++)bytes[j]=raw.charCodeAt(j);
   if(!globalThis.crypto?.subtle)throw Error('Open the saved page in a local browser with Web Crypto for verified execution.');
   const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),v=>v.toString(16).padStart(2,'0')).join('');
   if(record.bytes!==bytes.length||hash!==record.sha256)throw Error('Runtime checksum mismatch. Restore the original download.');
   return bytes
 }
 function dispatch(packet,transfer=[],limit=30000){
   if(!worker)return Promise.reject(Error('Worker is unavailable.'));
   if(callbacks.size>=8)return Promise.reject(Error('Eight computations are queued. Wait for a result before sending another.'));
   const id=++seq;
   return new Promise((resolve,reject)=>{
     const timer=setTimeout(()=>stop('Execution timed out. Reduce the input or reopen Pocket.'),limit);
     callbacks.set(id,{resolve,reject,timer});
     try{worker.postMessage({...packet,id},transfer)}
     catch(e){clearTimeout(timer);callbacks.delete(id);reject(e)}
   })
 }
 async function boot(mine){
   if(!globalThis.Worker||!globalThis.WebAssembly)throw Error('Use the desktop ZIP for Python tools on this device.');
   if(!assets){
     const block=node('native-resources');
     assets=JSON.parse(block.textContent);
     block.remove()
   }
   const [script,wasm,stdlib,lock,pocket]=await Promise.all([assets.script,assets.wasm,assets.stdlib,assets.lock,desktop()].map(checked));
   if(mine!==epoch)throw Error('Startup cancelled.');
   const link=URL.createObjectURL(new Blob([script],{type:'text/javascript'}));
   try{worker=new Worker(link,{name:'Pocket · local calculations'})}
   finally{URL.revokeObjectURL(link)}
   worker.onmessage=event=>{
     if(epoch!==mine)return;
     const message=event.data,cb=callbacks.get(message.id);
     if(!cb)return;
     clearTimeout(cb.timer);callbacks.delete(message.id);
     if(message.ready)cb.resolve(true);
     else if(message.initFailure)cb.reject(Error('Python could not start. '+message.detail));
     else {
       try{cb.resolve(JSON.parse(message.reply))}
       catch{cb.reject(Error('The worker could not verify its response.'))}
     }
   };
   worker.onerror=()=>{if(epoch===mine)stop('Worker unavailable. Open the full HTML in a modern browser or use the desktop ZIP.')};
   const init={wasm,stdlib,pocket,lock:new TextDecoder().decode(lock)};
   await dispatch({init},[wasm.buffer,stdlib.buffer,pocket.buffer],90000);
   return true
 }
 function start(){
   const mine=epoch;
   if(!ready)ready=boot(mine).catch(e=>{if(mine===epoch)stop();throw e});
   return ready
 }
 async function call(operation,request={}){
   const payload=JSON.stringify({operation,request});
   if(new TextEncoder().encode(payload).length>65536)throw Error('Request exceeds 64 KiB.');
   await start();
   return dispatch({payload})
 }
 const fast=window.PocketOffline;
 const js=new Set(fast.tools.map(x=>x.route));
 const work=new Set(recipes.map(x=>x.route));
 const native=new Set(tools.map(x=>x.route));
 const engine=route=>js.has(route)?'JavaScript':work.has(route)||native.has(route)?'Python':'Unavailable';
 const run=(route,args)=>js.has(route)?fast.run(route,args):
     work.has(route)?call('workflow',{steps:args?.steps,mode:'execute'}):call('execute',{route,arguments:args});
 const attach=loader=>{if(!desktop)desktop=loader};
 const notices=()=>spec.notices;
 window.PocketNative=Object.freeze({start,active,stop,engine,run,call,tools,recipes,attach,notices});
})();
