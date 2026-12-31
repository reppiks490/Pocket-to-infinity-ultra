/* Fixed reviewed v70 artifact UI slice only, with synthetic stub promises. No real browser. */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const sha=b=>createHash('sha256').update(b).digest('hex');
const patch=readFileSync(process.argv[2]);
assert.equal(sha(patch),'d932cd32ee79db009df63ce4c8073833a943a35a7367a6e9276d51a3569c3175');
const fix=readFileSync(process.argv[4]); assert.equal(sha(fix),"7a5107a2c600a716435c491dbc823011422ced2ea36a1dd1f3577ad3aab931c5");
const reviewed=[" const artifact=document.createElement(\"div\");artifact.className=\"artifact-bar\";artifact.hidden=true;out.after(artifact);", " function clearArtifact(){if(artifactURL!==null){URL.revokeObjectURL(artifactURL);artifactURL=null}artifact.replaceChildren();artifact.hidden=true}", " function showArtifact(x){clearArtifact();let blob,name,summary={...x};", "  if(x.mime_type===\"image/png\"||x.mime_type===\"audio/wav\"){", "   const raw=atob(x.base64),bytes=Uint8Array.from(raw,c=>c.charCodeAt(0));", "   blob=new Blob([bytes],{type:x.mime_type});name=x.mime_type===\"image/png\"?\"pocket-original-grid.png\":\"pocket-original-silence.wav\";", "   delete summary.base64;", "  }else if(typeof x.compact_json===\"string\"){blob=new Blob([x.compact_json],{type:\"application/json\"});name=\"pocket-coverage.json\";}", "  if(blob){artifactURL=URL.createObjectURL(blob);artifact.hidden=false;if(x.mime_type===\"image/png\"){const img=document.createElement(\"img\");img.alt=\"Original RGBA grid preview\";img.src=artifactURL;img.width=128;img.height=128;img.style.imageRendering=\"pixelated\";img.style.objectFit=\"contain\";artifact.append(img)}", "   const link=document.createElement(\"a\");link.href=artifactURL;link.download=name;link.textContent=\"Save generated result\";artifact.append(link);}", "  out.textContent=JSON.stringify(summary,null,2)", " }"];
for(const line of reviewed)assert.ok(patch.toString().split("\n").includes("+"+line));
const fixed=[" const el=id=>document.getElementById(id),list=el(\"list\"),query=el(\"search\"),runner=el(\"runner\"),input=el(\"input\"),out=el(\"output\"),status=el(\"status\");let chosen=\"\",artifactURL=null,runIdentity=0;", " function choose(name){++runIdentity;clearArtifact();out.textContent=\"\";chosen=name;el(\"selected\").textContent=name;if(Object.hasOwn(browserCards,name)){runner.hidden=false;input.value=JSON.stringify(browserCards[name].example,null,2);input.maxLength=Object.hasOwn(newBrowserCards,name)?newBrowserCards[name].limit:65536;out.textContent=\"\";status.textContent=\"Ready. Runs on this device.\"}else{runner.hidden=true;status.textContent=\"Verified in the local Python kit. Requires a compatible host; no automatic installation.\"}}", " input.oninput=()=>{++runIdentity;clearArtifact();out.textContent=\"\";if(Object.hasOwn(browserCards,chosen))status.textContent=\"Ready. Runs on this device.\"};", " el(\"go\").onclick=async()=>{if(!Object.hasOwn(browserCards,chosen))return;const n=chosen,raw=input.value,identity=++runIdentity;try{clearArtifact();out.textContent=\"\";status.textContent=\"Running\u2026\";const x=await browserRun(n,raw);if(chosen!==n||identity!==runIdentity)return;if(Object.hasOwn(newBrowserCards,n))showArtifact(x);else out.textContent=JSON.stringify(x,null,2);status.textContent=\"Completed on this device.\"}catch(e){if(chosen!==n||identity!==runIdentity)return;clearArtifact();out.textContent=\"\";status.textContent=\"Input refused: \"+e.message}};"];
for(const line of fixed)assert.ok(fix.toString().split("\n").includes("+"+line));
const fixtures=JSON.parse(readFileSync(process.argv[3],'utf8'));
function harness(){
  const nodes=new Map(),blobs=new Map(),requests=[];let serial=0;
  const make=()=>({children:[],style:{},textContent:'',hidden:false,value:'',append(...x){this.children.push(...x)},replaceChildren(){this.children=[]},after(){}});
  const document={getElementById(id){if(!nodes.has(id))nodes.set(id,make());return nodes.get(id)},createElement:make};
  const URL={createObjectURL(b){const id='blob:fixture-'+(++serial);blobs.set(id,b);return id},revokeObjectURL(id){blobs.delete(id)}};
  const browserCards={png:{example:{}},wav:{example:{}}},newBrowserCards={png:{limit:4096},wav:{limit:4096}};
  const browserRun=(name,raw)=>new Promise((resolve,reject)=>requests.push({name,raw,resolve,reject}));
 const el=id=>document.getElementById(id),list=el("list"),query=el("search"),runner=el("runner"),input=el("input"),out=el("output"),status=el("status");let chosen="",artifactURL=null,runIdentity=0;
 const artifact=document.createElement("div");artifact.className="artifact-bar";artifact.hidden=true;out.after(artifact);
 function clearArtifact(){if(artifactURL!==null){URL.revokeObjectURL(artifactURL);artifactURL=null}artifact.replaceChildren();artifact.hidden=true}
 function showArtifact(x){clearArtifact();let blob,name,summary={...x};
  if(x.mime_type==="image/png"||x.mime_type==="audio/wav"){
   const raw=atob(x.base64),bytes=Uint8Array.from(raw,c=>c.charCodeAt(0));
   blob=new Blob([bytes],{type:x.mime_type});name=x.mime_type==="image/png"?"pocket-original-grid.png":"pocket-original-silence.wav";
   delete summary.base64;
  }else if(typeof x.compact_json==="string"){blob=new Blob([x.compact_json],{type:"application/json"});name="pocket-coverage.json";}
  if(blob){artifactURL=URL.createObjectURL(blob);artifact.hidden=false;if(x.mime_type==="image/png"){const img=document.createElement("img");img.alt="Original RGBA grid preview";img.src=artifactURL;img.width=128;img.height=128;img.style.imageRendering="pixelated";img.style.objectFit="contain";artifact.append(img)}
   const link=document.createElement("a");link.href=artifactURL;link.download=name;link.textContent="Save generated result";artifact.append(link);}
  out.textContent=JSON.stringify(summary,null,2)
 }
 function choose(name){++runIdentity;clearArtifact();out.textContent="";chosen=name;el("selected").textContent=name;if(Object.hasOwn(browserCards,name)){runner.hidden=false;input.value=JSON.stringify(browserCards[name].example,null,2);input.maxLength=Object.hasOwn(newBrowserCards,name)?newBrowserCards[name].limit:65536;out.textContent="";status.textContent="Ready. Runs on this device."}else{runner.hidden=true;status.textContent="Verified in the local Python kit. Requires a compatible host; no automatic installation."}}
 el("go").onclick=async()=>{if(!Object.hasOwn(browserCards,chosen))return;const n=chosen,raw=input.value,identity=++runIdentity;try{clearArtifact();out.textContent="";status.textContent="Running…";const x=await browserRun(n,raw);if(chosen!==n||identity!==runIdentity)return;if(Object.hasOwn(newBrowserCards,n))showArtifact(x);else out.textContent=JSON.stringify(x,null,2);status.textContent="Completed on this device."}catch(e){if(chosen!==n||identity!==runIdentity)return;clearArtifact();out.textContent="";status.textContent="Input refused: "+e.message}};
 input.oninput=()=>{++runIdentity;clearArtifact();out.textContent="";if(Object.hasOwn(browserCards,chosen))status.textContent="Ready. Runs on this device."};
  return {choose,edit(v){input.value=v;input.oninput()},run:()=>el('go').onclick(),requests,input,async state(){
    const link=artifact.children.find(x=>x.download);
    return {status:status.textContent,output:out.textContent,hidden:artifact.hidden,
      filename:link?.download??null,bytes:link?sha(Buffer.from(await blobs.get(link.href).arrayBuffer())):null,live_blobs:blobs.size};
  }};
}
const result=(kind,i)=>({mime_type:kind==='png'?'image/png':'audio/wav',base64:fixtures[kind][i],input_sha256:sha('input-'+i)});
const expected=(kind,i)=>sha(Buffer.from(fixtures[kind][i],'base64'));
const cases=[];
for(const kind of ['png','wav']){
  // Valid produced artifact survives an ordinary sequential run.
  let h=harness();h.choose(kind);h.input.value='input-1';let b=h.run();h.requests[0].resolve(result(kind,1));await b;
  let state=await h.state();assert.equal(state.bytes,expected(kind,1));assert.equal(state.live_blobs,1);
  cases.push({kind,case:'single_success',expected_sha256:expected(kind,1),actual:state,pass:true});
  // Old failure must not erase the latest valid completion.
  h=harness();h.choose(kind);h.input.value='input-0';let a=h.run();h.input.value='input-1';b=h.run();
  h.requests[1].resolve(result(kind,1));await b;const before=await h.state();h.requests[0].reject(new Error('old refusal'));await a;state=await h.state();
  assert.equal(before.bytes,expected(kind,1));assert.deepEqual(state,before);
  cases.push({kind,case:'old_error_after_latest_success',expected:before,actual:state,pass:true});
  // Leaving a tool and returning before its old result finishes is a new selection.
  h=harness();h.choose(kind);h.input.value='input-0';a=h.run();h.choose(kind==='png'?'wav':'png');h.choose(kind);const ready=await h.state();
  h.requests[0].resolve(result(kind,0));await a;state=await h.state();
  assert.equal(ready.hidden,true);assert.deepEqual(state,ready);
  cases.push({kind,case:'leave_return_old_success',expected:ready,actual:state,pass:true});
  h=harness();h.choose(kind);h.input.value='input-0';a=h.run();h.requests[0].resolve(result(kind,0));await a;
  assert.equal((await h.state()).live_blobs,1);h.input.value='input-1';b=h.run();assert.equal((await h.state()).live_blobs,0);
  h.edit('input-edited');const latest=await h.state();h.requests[1].resolve(result(kind,1));await b;state=await h.state();
  assert.deepEqual(state,latest);assert.equal(state.live_blobs,0);assert.equal(state.hidden,true);
  cases.push({kind,case:'edit_during_pending_after_previous_artifact',expected:latest,actual:state,pass:true});

}
console.log(JSON.stringify({grade:'actual isolated fixed staged handler and artifact Blob stub, not browser Save/download or deployment',source_ref:'fcfc9854768e926050ad5521b836018d6223c097',fix_sha256:sha(fix),patch_sha256:sha(patch),fixtures_sha256:sha(readFileSync(process.argv[3])),node:process.version,cases},null,2));
