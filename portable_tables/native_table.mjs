// Fixed local CLI. Processes bounded JSON data only.
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const base=new URL('./',import.meta.url);
const pins=JSON.parse(readFileSync(new URL('source_pins.json',base),'utf8'));
if(Object.keys(pins).sort().join()!==['manifest_candidate.json','table_ops.mjs'].join())throw Error('Wrong source pins');
for(const f of ['manifest_candidate.json','table_ops.mjs']){
 if(createHash('sha256').update(readFileSync(new URL(f,base))).digest('hex')!==pins[f])throw Error('Source pin mismatch');
}
const manifest=JSON.parse(readFileSync(new URL('manifest_candidate.json',base),'utf8'));
const {operations}=await import('./table_ops.mjs');
const allowed=['table.parse_delimited','table.group_summary','table.pivot_summary','table.join_exact','table.profile','table.unpivot'];
if(JSON.stringify(operations.names)!==JSON.stringify(allowed)||JSON.stringify(manifest.map(r=>r.name))!==JSON.stringify(allowed))throw Error('Wrong route inventory');
// JSON.parse alone accepts repeated object keys. A separate bounded lexical pass
// checks unique decoded key strings (including Unicode escapes) and depth.
function strictJSON(s){
 let i=0, tokens=0;
 const fail=()=>{throw Error('Invalid JSON input')};
 const ws=()=>{while(i<s.length&&/[\x20\t\r\n]/.test(s[i]))i++};
 function quoted(){
  if(s[i]!=='"')fail();const start=i++;
  while(i<s.length){
   const c=s[i++];if(c==='"')return JSON.parse(s.slice(start,i));
   if(c==='\\'){if(i>=s.length)fail();i++;}
   else if(c.charCodeAt(0)<32)fail();
  }fail();
 }
 function val(depth){
  if(depth>32||++tokens>70000)fail();ws();const c=s[i];
  if(c==='{'){
   i++;ws();let seen=new Set();if(s[i]==='}') {i++;return;}
   for(;;){ws();const key=quoted();if(seen.has(key)||['__proto__','constructor','prototype'].includes(key))fail();seen.add(key);ws();if(s[i++]!==':')fail();val(depth+1);ws();const next=s[i++];if(next==='}')return;if(next!==',')fail();}
  }
  if(c==='['){
   i++;ws();if(s[i]===']'){i++;return;}for(;;){val(depth+1);ws();const next=s[i++];if(next===']')return;if(next!==',')fail();}
  }
  if(c==='"'){quoted();return;}
  const re=/(?:true|false|null|-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?)/y;re.lastIndex=i;const p=re.exec(s);if(!p)fail();i=re.lastIndex;
 }
 val(0);ws();if(i!==s.length)fail();
 return JSON.parse(s,(_k,v)=>{if(typeof v==='number'&&!Number.isFinite(v))fail();return v;});
}
if(process.argv.length===3&&process.argv[2]==='list'){
 console.log(JSON.stringify(manifest));
}else if(process.argv.length===4&&process.argv[2]==='call'){
 try{
  if(!allowed.includes(process.argv[3]))throw Error('Unknown route');
  let size=0,chunks=[];for await(const b of process.stdin){size+=b.length;if(size>400000)throw Error('Input too large');chunks.push(b)}
  const args=strictJSON(new TextDecoder('utf8',{fatal:true}).decode(Buffer.concat(chunks)));
  const value=operations.call(process.argv[3],args);const out=JSON.stringify(value);
  if(Buffer.byteLength(out)>4000000)throw Error('Output too large');console.log(out);
 }catch{console.error('Invalid or unsupported bounded table operation');process.exitCode=2;}
}else{console.error('Use list or call EXACT_NAME');process.exitCode=2;}
