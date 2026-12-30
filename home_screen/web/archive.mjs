import {bytes,canonical,hash,object,requireThat} from './contracts.mjs';
import {resultFile} from './portal.mjs';

const lookup=Uint32Array.from({length:256},(_,index)=>{
  for(let i=0;i<8;i++)index=(index>>>1)^(index&1?0xedb88320:0);
  return index>>>0;
});
function checksum(data){
  let value=0xffffffff;
  for(const octet of data)value=lookup[(value^octet)&255]^(value>>>8);
  return (~value)>>>0;
}

function record(...fields){
  const b=new Uint8Array(fields.reduce((total,[n])=>total+n,0)),view=new DataView(b.buffer);
  let at=0;
  for(const [width,n] of fields){
    if(width===2)view.setUint16(at,n,true);
    else view.setUint32(at,n,true);
    at+=width;
  }
  return b;
}
const short=n=>[2,n],long=n=>[4,n];
export function storeZip(items) {
  requireThat(Array.isArray(items) && items.length>0 && items.length<=32,'OUTPUT','Choose one to 32 files.');
  const local=[],directory=[],names=new Set();
  let offset=0,length=0;
  for(const {name,raw} of items) {
    requireThat(typeof name==='string' && /^[a-z0-9][a-z0-9_-]{0,96}\.[a-z0-9]{1,12}$/i.test(name) &&
      !/^(?:con|prn|aux|nul|com\d|lpt\d)\./i.test(name) && !names.has(name.toLowerCase()),'FILE','Unsafe or duplicate file name.');
    names.add(name.toLowerCase());
    requireThat(raw instanceof Uint8Array && raw.length && offset+raw.length<=12000000,'SIZE','Use a smaller file collection.');
    const key=bytes(name),common=[short(20),short(0x800),short(0),short(0),short(33),
      long(checksum(raw)),long(raw.length),long(raw.length),short(key.length),short(0)];
    const first=record(long(0x04034b50),...common);
    const desc=record(long(0x02014b50),short(20),...common,short(0),short(0),short(0),long(0),long(offset));
    local.push(first,key,raw);directory.push(desc,key);
    offset+=first.length+key.length+raw.length;length+=desc.length+key.length;
  }
  const end=record(long(0x06054b50),short(0),short(0),short(items.length),short(items.length),long(length),long(offset),short(0));
  const data=new Uint8Array(offset+length+end.length);
  let at=0;
  for(const part of [...local,...directory,end]){data.set(part,at);at+=part.length;}
  return data;
}

export async function packageFlow(record) {
  requireThat(record.ok && record.status==='executed' && record.receipts.length && object(record.results),'INTEGRITY','Only completed workflows can be saved.');
  const items=[],outputs=[],sources=new Set();
  for(const [key,result] of Object.entries(record.results)){
    const proof=record.receipts.find(r=>r.id===key);
    requireThat(proof && proof.externalCalls===0 && (await hash(canonical(result)))===proof.outputSha256,
      'INTEGRITY','Result does not match the receipt.');
    const file=await resultFile(result,proof.file);
    const ext=file?.name.split('.').at(-1)?.toLowerCase()||'json';
    const name=key+'.'+ext,raw=file?file.raw:bytes(canonical(result)+'\n');
    if(result.credit)sources.add(result.credit.attribution+' '+result.credit.license+' '+result.credit.sources.join(' '));
    outputs.push({key,name,bytes:raw.length,sha256:await hash(raw),receipt:proof.outputSha256});
    items.push({name,raw});
  }
  if(record.receipts.some(r=>r.name.startsWith('field.'))){
    sources.add('Place data adapted from GeoNames contributors. CC BY 4.0. https://www.geonames.org/ https://creativecommons.org/licenses/by/4.0/');
    sources.add('Natural Earth land and lakes, public domain. IAU WGSN star names, NASA/JPL orbital elements. For education and planning. No terrain or weather correction.');
  }
  const receipts=record.receipts.map(({elapsedMs,...rest})=>rest);
  const info={schema:'pocket.home.delivery/1',review:record.review,steps:receipts,outputs,sources:[...sources],externalCalls:0};
  items.push({name:'delivery.json',raw:bytes(JSON.stringify(info,null,2)+'\n')});
  const rows=await Promise.all(items.map(async f=>await hash(f.raw)+'  '+f.name+'\n'));
  items.push({name:'SHA256SUMS.txt',raw:bytes(rows.sort().join(''))});
  const raw=storeZip(items);
  return {name:'Pocket-results.zip',raw,mime:'application/zip',sha256:await hash(raw),manifest:info};
}
