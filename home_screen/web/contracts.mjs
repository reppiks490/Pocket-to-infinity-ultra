/* Small transport shared by the page, recipes and the host-facing API. */
export const bytes=s=>new TextEncoder().encode(s);
export const size=s=>bytes(s).length;
export const object=v=>!!v && typeof v==='object' && !Array.isArray(v);
export const own=(v,k)=>Object.prototype.hasOwnProperty.call(v,k);
export const dangerous=k=>['__proto__','prototype','constructor'].includes(k);
export const escape=s=>String(s??'').replace(/[&<>"']/g,c=>({'<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]);
export const json=v=>JSON.stringify(v,null,2);
export const title=s=>String(s).replaceAll('_',' ').replace(/(^|\s)([a-z])/g,(_,a,b)=>a+b.toUpperCase());
export const human=n=>n>=1048576?(n/1048576).toFixed(1)+' MiB':n>=1024?(n/1024).toFixed(1)+' KiB':n+' B';
export const abort=(code,message)=>{const e=new Error(message);e.code=code;throw e;};
export const requireThat=(ok,code,message)=>{if(!ok) abort(code,message);};
export const why=e=>e?.message || 'Try a smaller request or a verified copy of the app.';
export function clean(value,limit=65536) {
  let count=0,budget=limit;
  function visit(v,depth){
    requireThat(depth<=24 && ++count<=35000,'LIMIT','Simplify the input structure.');
    if(typeof v==='string'){
      budget-=v.length;
      requireThat(budget>=0 && !/[\u0000-\u0008\u000b\u000c\u000e-\u001f]|\p{Cs}/u.test(v),'TEXT','Use shorter UTF-8 text without control characters.');
      return v;
    }
    if(v===null || typeof v==='boolean'||Number.isFinite(v)) return v;
    requireThat(v && typeof v==='object','TYPE','Values must be finite JSON data.');
    if(Array.isArray(v)){
      requireThat(v.length<=20000,'LIMIT','Use a shorter list.');
      return Array.from(v,x=>visit(x,depth+1));
    }
    requireThat(Object.getPrototypeOf(v)===Object.prototype || Object.getPrototypeOf(v)===null,'TYPE','Pass a plain JSON object.');
    const out={};
    for(const k of Object.keys(v)){
      const d=Object.getOwnPropertyDescriptor(v,k);
      requireThat(d && own(d,'value') && !dangerous(k) && k.length<=256 && !/[\u0000-\u001f]|\p{Cs}/u.test(k),
        'KEY','Remove unsupported property names.');
      out[k]=visit(d.value,depth+1);
    }
    return out;
  }
  const clone=visit(value,0);
  requireThat(size(JSON.stringify(clone))<=limit,'LIMIT','Keep the request within '+human(limit)+'.');
  return clone;
}
export function parse(s,limit=65536) {
  requireThat(typeof s==='string' && s.length<=limit && size(s)<=limit,'LIMIT','Use at most '+human(limit)+' of JSON.');
  let v;
  try {v=JSON.parse(s);}catch{abort('JSON','Use valid JSON with double-quoted keys and no trailing commas.');}
  // JSON.parse alone silently collapses duplicate keys. Check decoded names
  // before treating any parsed value as an executable request.
  const scopes=[];
  for(let i=0;i<s.length;i++){
    if(s[i]==='{') scopes.push(new Set());
    else if(s[i]==='}') scopes.pop();
    else if(s[i]==='"'){
      const start=i;
      for(i++;i<s.length && s[i]!=='"';i++) if(s[i]==='\\') i++;
      let j=i+1;while(/\s/.test(s[j]||'')) j++;
      if(s[j]===':'){
        const key=JSON.parse(s.slice(start,i+1)),keys=scopes.at(-1);
        requireThat(!keys.has(key),'DUPLICATE','Use each key only once per object.');
        keys.add(key);
      }
    }
  }
  return clean(v,limit);
}
export const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':
  object(v)?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
export async function hash(data) {
  requireThat(globalThis.crypto?.subtle,'RUNTIME','Use a browser with Web Crypto on this local file, HTTPS or localhost.');
  const raw=typeof data==='string'?bytes(data):data;
  const h=await crypto.subtle.digest('SHA-256',raw);
  return Array.from(new Uint8Array(h),v=>v.toString(16).padStart(2,'0')).join('');
}
export function binary(s,limit=64000000) {
  requireThat(typeof s==='string' && s.length<=4*Math.ceil(limit/3) && !(s.length%4),'SIZE','Invalid file size.');
  let out,n=0;
  try {
    if(typeof Uint8Array.fromBase64==='function') out=Uint8Array.fromBase64(s,{lastChunkHandling:'strict'});
    else {
      out=new Uint8Array(s.length/4*3-(s.endsWith('==')?2:s.endsWith('=')?1:0));
      for(let pos=0;pos<s.length;pos+=65536){
        const part=atob(s.slice(pos,pos+65536));
        for(let j=0;j<part.length;j++) out[n++]=part.charCodeAt(j);
      }
      if(n!==out.length) abort('SIZE','Unexpected file length.');
    }
  }catch{abort('ENCODING','The file encoding is incomplete. Restore a verified copy.');}
  requireThat(out.length<=limit,'SIZE','Use a smaller file.');
  return out;
}
export async function checked(raw,spec) {
  requireThat(raw.length===spec.bytes && (await hash(raw))===spec.sha256,'INTEGRITY','File check failed. Restore the original download.');
  return raw;
}
export function decode(raw){return new TextDecoder('utf-8',{fatal:true}).decode(raw);}
export async function inflate(raw,format,spec) {
  requireThat(globalThis.DecompressionStream,'RUNTIME','Use a modern browser with local decompression.');
  requireThat(Number.isSafeInteger(spec.bytes)&&spec.bytes>0&&spec.bytes<=64000000,'SIZE','Invalid unpacked size.');
  let reader;
  try{reader=new Blob([raw]).stream().pipeThrough(new DecompressionStream(format)).getReader();}
  catch{abort('RUNTIME','This browser lacks '+format+' support. Use the downloaded portable ZIP.');}
  const out=new Uint8Array(spec.bytes);
  let offset=0;
  try {
    for(;;){
      const {value,done}=await reader.read();
      if(done) break;
      requireThat(offset+value.length<=out.length,'SIZE','Unexpected expanded file size.');
      out.set(value,offset);offset+=value.length;
    }
  } catch(e){await reader.cancel().catch(()=>{});abort('INTEGRITY','Cannot expand the embedded file. Download the verified build again.');}
  requireThat(offset===out.length,'SIZE','Incomplete embedded file.');
  return checked(out,spec);
}
export function save(raw,name,mime='application/octet-stream') {
  requireThat(typeof name==='string' && /^[^/\\:\u0000-\u001f]{1,220}$/u.test(name) && !['.','..'].includes(name),'FILE','Invalid file name.');
  const a=document.createElement('a'),url=URL.createObjectURL(new Blob([raw],{type:mime}));
  a.href=url;a.download=name;a.rel='noopener';
  document.body.appendChild(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),60000);
}
export const saveJSON=(v,name)=>save([json(v),'\n'].join(''),name,'application/json');
export function label(name) {
  return title(name.slice(name.indexOf('.')+1)).replace(/\b(csv|pdf|gps|html|svg|srt|xlsx|docx|png|xml|json|sql|ocr|ids|utc|ndvi|gpx|ics|zip|api|bmi|url|hsl|css|utc|rgb|cad|utm)\b/ig,s=>s.toUpperCase());
}
const hints={
  'math.summary':'average mean standard deviation distribution medians sum descriptive statistics',
  'manuscript.read':'markdown book epub chapters publication',
  'doc.pdf_create':'print download pdf document notes paragraphs',
  'doc.xlsx_create':'workbook spreadsheet excel table xlsx',
  'data.csv_parse':'comma separated values table read csv',
  'field.finder_chart':'zoom telescope galaxy printable map stars finder chart andromeda messier M31',
  'field.object_search':'objects lookup catalog galaxy nebula Pleiades constellation Messier m42 m31 HYG',
  'field.camera_frame':'telescope camera lens sensor astrophotography field of view',
  'field.daylight':'dawn sunrise sunset dusk twilight clock',
  'field.distance':'how far apart cities between kilometers bearings',
  'field.observe':'see watch look target astronomy observing telescope planets',
  'field.dark_sky':'stargazing moonless window night',
  'caption.srt_read':'read captions transcription subtitles srt',
  'cashbook.read':'parse ledger expenses spending bank statement transactions',
  'timeline.read':'import schedule project timeline gantt critical path tasks'
};
const words=s=>s.normalize('NFKD').toLowerCase().replace(/\p{M}/gu,'').match(/[\p{L}\p{N}]+/gu)||[];
const skip=new Set('what can in to the of a an and for it you is or on from my me how do i this that these into please show give with using file local create convert make turn'.split(' '));
export function registry(rows) {
  const index=new Map(),sources=new Set(['local','field','workflow','provider']);
  for(const [name,description,kind,group] of rows){
    requireThat(!index.has(name) && sources.has(kind) && typeof description==='string' && /^[\w.-]+$/.test(name),'CATALOG','Duplicate or invalid route in catalog.');
    const keys=words(name);
    const item=Object.freeze({name,description,kind,group,available:kind!=='provider',label:label(name)});
    index.set(name,{item,keys,extra:new Set(words(hints[name]||'')),terms:new Set(words(description))});
  }
  const get=name=>index.get(name)?.item;
  function search(q='',limit=20,kind='all') {
    requireThat(typeof q==='string' && q.length<=512 && Number.isSafeInteger(limit) && limit>0 && limit<=2000 &&
      (kind==='all'||kind==='ready'||sources.has(kind)),'QUERY','Use a short query and a supported filter.');
    const key=q.trim().toLowerCase(),tokens=[...new Set(words(key).filter(w=>!skip.has(w)))].slice(0,32);
    const matches=[];
    for(const {item,keys,extra,terms} of index.values()){
      if(kind!=='all' && (kind==='ready'?!item.available:item.kind!==kind)) continue;
      const exact=item.name===key;
      let score=exact?10000:key && item.name.startsWith(key)?100:0,hits=0;
      for(const w of tokens) {
        const weight=keys.includes(w)?22:extra.has(w)?17:terms.has(w)?6:
          w.length>2 && keys.some(k=>k.startsWith(w))?8:0;
        score+=weight;if(weight) hits++;
      }
      if(!key || exact || score>=100 || hits && (hits>=2||tokens.length<3||hits*3>=tokens.length))
        matches.push({item,score:score+(item.available?2:0)});
    }
    matches.sort((a,b)=>b.score-a.score || (a.item.name<b.item.name?-1:1));
    return matches.slice(0,limit).map(x=>x.item);
  }
  return Object.freeze({get,search,list:()=>[...index.values()].map(x=>x.item)});
}
