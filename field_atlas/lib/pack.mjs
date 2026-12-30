/* Local, portable ZIP32 output. Store only verified app-owned payloads.
   Fixed DOS epoch, UTF-8 filenames, no paths, comments or shell commands. */
import {demand,VERSION,S,checkTree,validate,location,pathSpec,date} from './core.mjs';
import {sha,canonical} from './outputs.mjs';

const encode=s=>new TextEncoder().encode(s);
const table=Uint32Array.from({length:256},(_,i)=>{
  let r=i;
  for(let j=0;j<8;j++) r=(r>>>1)^(r&1?0xedb88320:0);
  return r>>>0;
});
export function crc32(bytes) {
  let r=0xffffffff;
  for(const b of bytes) r=(r>>>8)^table[(r^b)&255];
  return (r^0xffffffff)>>>0;
}
function header(size) {
  const data=new Uint8Array(size);
  const view=new DataView(data.buffer);
  return {data,short:(at,v)=>view.setUint16(at,v,true),long:(at,v)=>view.setUint32(at,v,true)};
}
export function zip32(items) {
  demand(Array.isArray(items) && items.length>0 && items.length<=64,'PACK','Choose between one and 64 files.');
  const names=new Set(),local=[],central=[];
  let offset=0,dir=0;
  for(const {filename,content} of items) {
    demand(typeof filename==='string' && /^[a-z0-9][a-z0-9_-]{0,96}\.[a-z0-9]{1,12}$/i.test(filename) &&
      !/^(?:con|prn|aux|nul|com\d|lpt\d)\./i.test(filename) && !names.has(filename.toLowerCase()),
      'PACK_NAME','Use unique short filenames without paths.');
    names.add(filename.toLowerCase());
    demand(typeof content==='string' && content.length<=2000000,'PACK_SIZE','File is too large.');
    const name=encode(filename),data=encode(content);
    demand(data.length && offset+data.length<12000000,'PACK_SIZE','Reduce the total size of the pack.');
    const crc=crc32(data),a=header(30),b=header(46);
    a.long(0,0x04034b50);a.short(4,20);a.short(6,0x800);
    a.short(12,33);a.long(14,crc);a.long(18,data.length);a.long(22,data.length);a.short(26,name.length);
    b.long(0,0x02014b50);b.short(4,20);
    b.data.set(a.data.subarray(4),6);b.long(42,offset);
    local.push(a.data,name,data);central.push(b.data,name);
    offset+=a.data.length+name.length+data.length;dir+=b.data.length+name.length;
  }
  const end=header(22);
  end.long(0,0x06054b50);end.short(8,items.length);end.short(10,items.length);
  end.long(12,dir);end.long(16,offset);
  const result=new Uint8Array(offset+dir+22);
  let i=0;
  for(const buf of [...local,...central,end.data]) {result.set(buf,i);i+=buf.length;}
  return result;
}

// Build the entire field trip before presenting one download. Empty calendars
// are recorded explicitly. A numerical, input, or integrity error aborts it.
export const packSchema=S.obj({places:pathSpec(2,12),date,time:S.text(8),target:S.text(64),speedKph:S.num(.1,4000)},
  {place:location,fold:S.pick('earlier','later')});
export async function fieldPack(api,spec) {
  checkTree(spec);validate(packSchema,spec);
  const {date,time,fold,target,places,speedKph}=spec;
  const place=spec.place??places[0];
  if(spec.place!==undefined) {
    const a=api.world.resolve(place),b=api.world.resolve(places[0]);
    demand(a.lat===b.lat && a.lon===b.lon && a.zone===b.zone,'PACK_ORIGIN','Use the first route stop for the guide.');
  }
  const files=[],jobs=[],omitted=[];
  const add=(filename,content)=>files.push({filename,content});
  const step=async(name,args)=>{
    const tool='field.'+name;
    let record;
    try {record=await api.call(tool,args);}
    catch (e) {
      if(name==='calendar' && e.code==='NO_WINDOWS') {
        omitted.push({tool,arguments:args,reason:e.code});return null;
      }
      throw e;
    }
    const {result,receipt}=record;
    demand(record.ok && record.name===tool && receipt.scope==='offline' && receipt.externalActions===0 &&
      receipt.inputSha256===await sha(canonical({name:tool,input:args})) &&
      receipt.outputSha256===await sha(canonical(result)),'PACK_INTEGRITY','The result could not be verified.');
    const {file,...summary}=result;
    if(file) {
      demand(file.sha256===await sha(file.content) && file.bytes===encode(file.content).length,
        'PACK_INTEGRITY','A generated file did not match its receipt.');
      add(file.filename,file.content);
    }
    jobs.push({tool,arguments:args,receipt,filename:file?.filename??null,summary});
    return summary;
  };
  const on={place,date};
  const {at}=await step('field_guide',{...on,time,...(fold?{fold}:{}),target});
  const overhead=await step('star_chart',{place,at,target});
  if(overhead.credit) await step('finder_chart',{place,at,target});
  for(const mode of ['target','dark','golden','blue'])
    await step('calendar',{...on,mode,...(mode==='target'?{target}:{})});
  const days=Math.min(30,(Date.UTC(2050,0,1)-Date.parse(date+'T00:00Z'))/86400000);
  await step('light_almanac',{...on,days});
  await step('journey',{places,depart:at,speedKph});
  await step('route_map',{places,at});
  await step('route_geojson',{places});
  add('field-plan.json',JSON.stringify({version:VERSION,at,jobs,omitted,
    notes:['Direct travel model. No terrain, roads, weather or traffic.','Times are estimates. Never look directly at the Sun.'],
    sources:['GeoNames contributors (CC BY 4.0). Adapted city data from geonames.org. https://creativecommons.org/licenses/by/4.0/',
      'Natural Earth public domain land and lakes','IAU WGSN Catalog of Star Names, 2022-04-04','NASA/JPL Solar System Dynamics']},null,2)+'\n');
  const rows=await Promise.all(files.map(async f=>await sha(f.content)+'  '+f.filename+'\n'));
  add('SHA256SUMS.txt',rows.join(''));
  const content=zip32(files);
  return {filename:'pocket-field-'+date+'.zip',mediaType:'application/zip',content,sha256:await sha(content),
    bytes:content.length,files:files.map(f=>f.filename),omitted};
}
