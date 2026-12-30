// Generate the offline, attributed public lookup examples from the catalog's example inputs.
// Run from project root using Node 20+. Reads public API metadata only, no credentials.
// Optionally pass a directory of locally captured public API responses to avoid network reads.
// Cache records are JSON objects with url, final, cors, observed_at (UTC ISO time) and row. They never ship in the build.
import {readFileSync as read,writeFileSync as write} from 'node:fs';
import {runInNewContext} from 'node:vm';
import {join} from 'node:path';
import {setTimeout as delay} from 'node:timers/promises';
const cache=process.argv[2],catalog=JSON.parse(read('dist/catalog.json','utf8'));
const origin='https://pocket-to-infinity-atlas.icarus-5-dot-3598.chatgpt.site';
const rows=Object.fromEntries(catalog.rows.filter(r=>r[0]==='remote').map(r=>[r[1],r[4]]));
const saved=new Map(),cachedByRoute=new Map();
function check(condition,message){if(!condition)throw Error(message)}
function observationTime(value){
  check(typeof value==='string'&&/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{3})?Z$/.test(value),'Missing or invalid UTC observation timestamp');
  const d=new Date(value),normalized=value.length===20?value.slice(0,-1)+'.000Z':value;
  check(Number.isFinite(d.getTime())&&d.toISOString()===normalized&&d.getTime()<=Date.now(),'Invalid or future observation timestamp');
  return normalized;
}
async function fetchMetadata(url,options){
  if(saved.has(url))return saved.get(url).clone();
  const reply=await fetch(url,{...options,headers:{Origin:origin,'User-Agent':'Pocket-Atlas/2.0 (public catalog metadata examples)'}});
  check([origin,'*'].includes(reply.headers.get('access-control-allow-origin')),'Missing browser read access for '+url);
  return reply;
}
const env={URL,URLSearchParams,AbortController,TextDecoder,DOMException,setTimeout,clearTimeout,fetch:fetchMetadata};
const Providers=runInNewContext(read('dist/providers.js','utf8')+'\nProviders;',env);
const groups=new Map(),examples={};
for(const route of Providers.routes){
  check(Object.hasOwn(rows,route),'Missing catalog row '+route);
  const url=Providers.url(route,rows[route]),host=new URL(url).hostname;
  if(!groups.has(host))groups.set(host,[]);
  groups.get(host).push(route);
  if(cache){
    const d=JSON.parse(read(join(cache,route+'.json'),'utf8'));
    check(d.url===url&&d.final===url&&[origin,'*'].includes(d.cors),'Check response metadata for '+route);
    cachedByRoute.set(route,{row:d.row,observed_at:observationTime(d.observed_at)});
  }
}
async function capture(routes){
  for(const name of routes){
    if(!cache)await delay(name.startsWith('crossref.')?1200:550);
    const args=rows[name],url=Providers.url(name,args),record=cachedByRoute.get(name);
    if(cache)check(record,'Missing cached route observation '+name);
    // Routes sharing a URL may have distinct captures. Bind the cached body
    // only to this route's invocation, never globally overwrite another.
    if(record)saved.set(url,new Response(JSON.stringify(record.row)));
    try{
      const data=await Providers.run(name,args);
      if(data.rows)check(data.rows.every(r=>Object.keys(r).length>0),'Empty row in '+name);
      examples[name]={url,data,observed_at:record?record.observed_at:observationTime(new Date().toISOString())};
    }finally{if(record)saved.delete(url)}
  }
}
const batches=[...groups.values()];
const worker=async()=>{while(batches.length)await capture(batches.shift())};
await Promise.all(Array.from({length:4},worker));
const days=new Set(Object.values(examples).map(x=>x.observed_at.slice(0,10)));
// Existing UI displays one snapshot date. Refuse mixed-date bundles rather
// than use generation time or mislabel any individual historical observation.
check(days.size===1,'Snapshot observations must share one UTC day');
const serial={date:[...days][0],examples:Object.fromEntries(Providers.routes.map(n=>[n,examples[n]]))};
const source='const PROVIDER_SAMPLES='+JSON.stringify(serial).replaceAll('<','\\u003c').replaceAll('>','\\u003e').replaceAll('&','\\u0026')+';\n';
const bundle=runInNewContext(source+read('dist/providers.js','utf8')+'\nProviders;',{...env});
for(const name of bundle.routes)check(bundle.sample(name,rows[name]),'Missing offline example '+name);
write('dist/provider-samples.js',source);
console.log('Public metadata snapshots',Providers.routes.length,'·',groups.size,'hosts ·',Buffer.byteLength(source),'bytes ·',serial.date);
