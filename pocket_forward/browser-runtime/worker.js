// Local resources only. Module and stdlib bytes are taken from the pinned build.
// No generic evaluator, external URL resolver, extra packages or write-through storage.
'use strict';
(() => {
  const prefix='https://pocket.invalid/runtime/';
  const files=new Map();
  const off=()=>{throw new Error('No such offline resource')};
  globalThis.fetch=async key=>{
    const id=typeof key==='string'?key:key?.url??String(key);
    const file=files.get(id);
    if(!file)return off();
    return new Response(file,{status:200,headers:{'Content-Type':id.endsWith('.wasm')?'application/wasm':'application/zip'}})
  };
  for(const name of ['XMLHttpRequest','WebSocket','EventSource','importScripts','WebTransport']){
    try{Object.defineProperty(globalThis,name,{value:off,writable:false,configurable:false})}catch{}
  }
  let invoke,started=false;
  onmessage=async event=>{
    const {id,init,payload}=event.data;
    if(init&&!started){
      started=true;
      try{
        files.set(prefix+'pyodide.asm.wasm',init.wasm);
        files.set(prefix+'python_stdlib.zip',init.stdlib);
        const runtime=await loadPyodide({indexURL:prefix, lockFileContents:init.lock, fullStdLib:false,packages:[],
            jsglobals:Object.create(null),stdout:()=>{},stderr:()=>{}});
        files.clear();
        runtime.FS.writeFile('/Pocket.zip', init.pocket);
        runtime.runPython(/*POCKET_BRIDGE*/);
        invoke=runtime.globals.get('invoke');
        postMessage({id,ready:true});
      }catch(e){
        postMessage({id,initFailure:true,detail:String(e).slice(-800)});
        close()
      }
      return
    }
    if(!invoke||typeof payload!=='string')return;
    try{postMessage({id,reply:invoke(payload)})}
    catch{postMessage({id,failed:true})}
  }
})();
