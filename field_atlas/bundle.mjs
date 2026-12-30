/* Optional CLI-only materialization. No MCP request has a write surface. */
import {mkdirSync,writeFileSync,readFileSync,lstatSync,realpathSync} from 'node:fs';
import {basename,dirname,resolve,join} from 'node:path';
import {createHash} from 'node:crypto';
import {Fault,demand} from './lib/core.mjs';

const digest=b=>createHash('sha256').update(b).digest('hex');
const extensions=new Map([
  ['application/vnd.openxmlformats-officedocument.spreadsheetml.sheet','xlsx'],
  ['application/vnd.openxmlformats-officedocument.wordprocessingml.document','docx'],
  ['application/vnd.google-earth.kml+xml','kml'],['application/geo+json','geojson'],
  ['application/gpx+xml','gpx'],['text/calendar','ics'],['application/pdf','pdf'],['image/png','png']
]);
function physical(dir) {
  demand(lstatSync(dir).isDirectory() && realpathSync(dir)===dir,'DESTINATION','Use a physical, existing parent directory.');
}
function write(dir,name,bytes) {
  const path=join(dir,name);
  writeFileSync(path,bytes,{flag:'wx',mode:0o600,flush:true});
  const sha256=digest(bytes);
  demand(digest(readFileSync(path))===sha256,'WRITE_CHECK','File readback failed.');
  return {filename:name,bytes:bytes.length,sha256};
}
export function saveBundle(dir,record) {
  const parts=[];
  const complete=record.receipts.map(r=>({...r}));
  const outputs={};
  for(const [id,value] of Object.entries(record.results)) {
    const item=record.receipts.find(r=>r.step===id);
    demand(item && /^[A-Za-z][A-Za-z0-9_]{0,31}$/.test(id),'EXPORT','Use a valid step label.');
    let bytes,name,expected;
    if(item.scope==='offline' && value.file && typeof value.file.content==='string') {
      demand(/^field-[a-z0-9-]+\.(ics|html|geojson|csv|svg)$/.test(value.file.filename),'EXPORT','Unknown local output.');
      bytes=Buffer.from(value.file.content);
      name=id+'-'+value.file.filename;
      expected=value.file.sha256;
    } else if(item.scope==='pinned-portable-207') {
      const raw=value.file?.base64??value.data_base64;
      const media=(value.file?.mime??value.mime??'').split(';')[0];
      if(typeof raw==='string' && extensions.has(media)) {
        bytes=Buffer.from(raw,'base64');
        name='portable-'+id+'.'+extensions.get(media);
        demand(bytes.length===value.bytes && bytes.toString('base64')===raw,'EXPORT','Invalid portable file encoding.');
        expected=value.sha256;
      }
    }
    if(bytes) {
      demand(digest(bytes)===expected,'EXPORT','File checksum did not match the generation receipt.');
      parts.push([name,bytes]);outputs[id]={filename:name,sha256:expected};
    } else outputs[id]=value;
  }
  parts.push(['results.json',Buffer.from(JSON.stringify({receipts:complete,outputs},null,2)+'\n')]);
  const root=resolve(dir);
  try {
    physical(dirname(root));
    demand(basename(root) && basename(root)!=='.','DESTINATION','Choose a new folder.');
    mkdirSync(root,{mode:0o700});
    const saved=parts.map(([name,data])=>write(root,name,data));
    const manifest=saved.map(f=>f.sha256+'  '+f.filename+'\n').join('');
    saved.push(write(root,'SHA256SUMS.txt',Buffer.from(manifest)));
    return {ok:true,saved,steps:complete.length};
  } catch(e) {
    if(e instanceof Fault) throw e;
    throw new Fault('DESTINATION','Use a new directory in a writable parent. Only trust a bundle with a complete checksum file.');
  }
}
export function savePack(dir,pack) {
  demand(/^pocket-field-\d{4}-\d\d-\d\d\.zip$/.test(pack.filename) && pack.content instanceof Uint8Array &&
    pack.bytes===pack.content.length && pack.sha256===digest(pack.content),'EXPORT','Invalid packaged output.');
  try {
    const folder=resolve(dir);
    physical(folder);
    const saved=write(folder,pack.filename,pack.content);
    return {ok:true,saved,files:pack.files,omitted:pack.omitted};
  } catch(e) {
    if(e instanceof Fault) throw e;
    throw new Fault('DESTINATION','Choose an existing, writable directory without a ZIP of the same name.');
  }
}
export function saveOne(dir,record) {
  const file=record?.result?.file;
  demand(record?.ok && record.receipt.scope==='offline' && file &&
    /^field-[a-z0-9-]+\.(ics|html|geojson|csv|svg)$/.test(file.filename),
    'EXPORT','This command did not produce a standalone Field Atlas file.');
  try {
    const folder=resolve(dir);
    physical(folder);
    const saved=write(folder,file.filename,Buffer.from(file.content));
    demand(saved.sha256===file.sha256,'WRITE_CHECK','Output readback did not match.');
    return {ok:true,name:record.name,saved:{...saved,mediaType:file.mediaType},receipt:record.receipt};
  } catch(e) {
    if(e instanceof Fault) throw e;
    throw new Fault('DESTINATION','Choose a writable directory without a file of the same name.');
  }
}
