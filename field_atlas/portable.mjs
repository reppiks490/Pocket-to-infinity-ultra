/* Optional local integration. Strict pins before launching the frozen gateway.
 * No dynamic imports from arguments. Use only in a trusted, read-only checkout.
 */
import {spawn} from 'node:child_process';
import {dirname,delimiter,join,isAbsolute,resolve,basename} from 'node:path';
import {tmpdir} from 'node:os';
import {mkdtempSync,rmSync,accessSync,constants,realpathSync,statSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {once} from 'node:events';
import {pinned} from './runtime.mjs';
import {VERSION,demand,Fault,checkTree,plain} from './lib/core.mjs';
import {canonical,sha} from './lib/outputs.mjs';
import {chain} from './lib/engine.mjs';
import {probe,prerequisites} from './requirements.mjs';

const hash={
  'unified.py':'59d3b4b1b170b1dd6bb3c1cc74c3bbdb58650273cf44ddb6c25844be2f403505',
  'manifest.json':'0b18559500e402c9338bdfeabd2ee17396be3b4b9e7aeecb984e4712c956be6a',
  'source_pins.json':'bd44942b394d34b77970104641112174aa8c85ae7c494bc46886b49c41830268'
};
const entry=key=>new URL('../portable_unified/'+key,import.meta.url);
function verify() {
  for(const [key,pin] of Object.entries(hash)) pinned(entry(key),pin);
}
function systemPython() {
  // Honor an activated, trusted Python environment. Never accept an executable
  // name or search path from a request. Do not propagate the host environment.
  const command=process.platform==='win32'?'python.exe':'python3';
  for (const dir of (process.env.PATH||'').split(delimiter)) {
    if(!isAbsolute(dir) || resolve(dir)===process.cwd()) continue;
    try {
      const path=join(dir,command),actual=realpathSync(path);
      accessSync(path,constants.X_OK);
      if(!/^python(?:3(?:\.\d+)?)?(?:\.exe)?$/i.test(basename(actual)) || !statSync(actual).isFile()) continue;
      if(process.platform!=='win32' && ((statSync(dir).mode|statSync(actual).mode)&2)) continue;
      return path;
    } catch {}
  }
  throw new Fault('PORTABLE_UNAVAILABLE','Select a trusted Python 3 environment before starting the optional gateway.');
}
async function child(args,input,limit) {
  verify();
  const python=systemPython();
  const work=mkdtempSync(join(tmpdir(),'pocket-field-'));
  const isWin=process.platform==='win32';
  const path=[dirname(process.execPath),...(isWin?[process.env.SystemRoot+'\\System32']:['/usr/bin','/bin','/usr/local/bin','/opt/homebrew/bin'])].join(delimiter);
  const env={PATH:path,LANG:'C.UTF-8',LC_ALL:'C.UTF-8',HOME:work,TMPDIR:work,TMP:work,TEMP:work};
  if(isWin) env.SystemRoot=process.env.SystemRoot;
  let proc,timer,reason=null;
  function abort(code) {
    if(reason || !proc?.pid || proc.exitCode!==null) return;
    reason=code;
    try { if(!isWin) process.kill(-proc.pid,'SIGKILL'); else proc.kill(); } catch {}
  }
  const interrupt=()=>abort('INTERRUPTED');
  try {
    const command=args===null?['-c',probe]:[fileURLToPath(entry('unified.py')),...args];
    proc=spawn(python,['-I','-B',...command],{
      cwd:work,env,stdio:['pipe','pipe','ignore'],shell:false,windowsHide:true,detached:!isWin});
    const chunks=[];
    let bytes=0;
    timer=setTimeout(()=>abort('TIMEOUT'),50000);
    process.once('SIGINT',interrupt);process.once('SIGTERM',interrupt);
    proc.stdout.on('data',buf=>{
      bytes+=buf.length;
      if(bytes>limit) abort('OUTPUT_BOUNDS');
      else chunks.push(buf);
    });
    proc.stdin.on('error',()=>{});
    const done=once(proc,'close');
    proc.stdin.end(input);
    const [code]=await done;
    demand(!reason,reason,'The local worker was interrupted or exceeded a budget.');
    demand(code===0 && bytes>0 && bytes<=limit,'PORTABLE_REFUSED','The local gateway refused this call. Check inputs, runtime and source pins.');
    return JSON.parse(new TextDecoder('utf8',{fatal:true}).decode(Buffer.concat(chunks)));
  } catch(e) {
    if(e instanceof Fault) throw e;
    throw new Fault('PORTABLE_UNAVAILABLE','The verified local gateway needs a compatible system Python installation.');
  } finally {
    clearTimeout(timer);
    process.removeListener('SIGINT',interrupt);process.removeListener('SIGTERM',interrupt);
    rmSync(work,{recursive:true,force:true,maxRetries:2});
  }
}
export async function combine(atlas) {
  const host=await child(null,'',8000);
  demand(host.python311===true,'PORTABLE_UNAVAILABLE','Select an existing trusted Python 3.11+ runtime for the optional gateway.');
  const inventory=await child(['list'],'',500000);
  demand(Array.isArray(inventory) && inventory.length===207,'PORTABLE_INVENTORY','The selected portable edition differs.');
  const groups=JSON.parse(pinned(entry('manifest.json'),hash['manifest.json']).toString('utf8'));
  const {missing,conditional}=prerequisites(groups,host);
  const listed=inventory.filter(t=>!missing.has(t.name));
  const native=new Map(listed.map(t=>[t.name,t]));
  demand(native.size+missing.size===207 && !inventory.some(t=>atlas.byName.has(t.name)),'COLLISION','The tool sets overlap by name.');
  const availability={method:'source pins and host prerequisite discovery',host,
    setupRequired:[...missing].map(([name,requires])=>({name,requires})),conditional};
  function available(name,input) {
    if(missing.has(name)) throw new Fault('SETUP_REQUIRED','Missing an installed prerequisite for this operation.',
      {requires:missing.get(name)});
    if(name==='pocket_native_schedule' && input?.render_png===true && !host.inkscape)
      throw new Fault('SETUP_REQUIRED','PNG requires Inkscape. Leave render_png false for SVG.',{requires:['inkscape']});
  }
  const all=[...atlas.list(),...listed];
  async function call(name,input) {
    available(name,input);
    if (!native.has(name)) return atlas.call(name,input);
    checkTree(input,35000,true);
    demand(plain(input),'INPUT','Use an argument object.');
    const raw=JSON.stringify(input);
    demand(Buffer.byteLength(raw)<=516096,'BOUNDS','Reduce the request.');
    const result=await child(['call',name],raw,4001024);
    demand(plain(result),'PORTABLE_OUTPUT','The gateway returned an invalid result.');
    checkTree(result,500000,true);
    return {ok:true,name,result,receipt:{version:VERSION,scope:'pinned-portable-207',
      inputSha256:await sha(canonical({name,input})),outputSha256:await sha(canonical(result)),
      checked:['source_pins','gateway_contract','object','finite'],externalActions:0}};
  }
  const search=(text,limit=6)=>{
    const words=text.toLowerCase().split(/[^\p{L}\p{N}]+/u).filter(w=>w.length>=3);
    const ranked=listed.map(t=>{
      const d=t.description.toLowerCase();
      const score=words.reduce((s,w)=>s+(t.name.includes(w)?7:0)+(d.includes(w)?3:0),0);
      return {score,name:t.name,description:t.description,needs:t.inputSchema.required||[]};
    }).filter(r=>r.score>0);
    return [...atlas.search(text,limit),...ranked].sort((a,b)=>b.score-a.score).slice(0,limit);
  };
  return {...atlas,call,availability,list:()=>all,get:name=>{available(name);return native.get(name)??atlas.get(name);},
    search,flow:p=>chain(p,call)};
}
