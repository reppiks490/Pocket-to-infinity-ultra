/* Optional, explicit offline retention on an owner-controlled app origin.
   Only the exact compiled assets are fetched. No runtime or user files. */
'use strict';
const pins=Object.freeze(__ASSET_MAP__);
const root=self.registration.scope;
const cacheName='pocket.home.v1:'+root+':'+pins['index.html'];
const records=new Map(Object.keys(pins).map(file=>[new URL(file,root).href,file]));
async function verified(response,file){
  if(!response||response.status!==200||response.redirected||response.type==='opaque')throw Error('Missing installation file');
  const bytes=await response.clone().arrayBuffer();
  const pin=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),n=>n.toString(16).padStart(2,'0')).join('');
  if(pin!==pins[file])throw Error('File differs from the checked build.');
  return response;
}
self.addEventListener('install',event=>{
  event.waitUntil((async()=>{
    const cache=await caches.open(cacheName);
    for(const [url,file] of records){
      const r=await fetch(url,{mode:'same-origin',credentials:'omit',cache:'no-store',redirect:'error',referrerPolicy:'no-referrer'});
      await cache.put(url,await verified(r,file));
    }
    // The old worker remains in control until its clients finish.
  })());
});
self.addEventListener('activate',event=>event.waitUntil(self.clients.claim()));
self.addEventListener('fetch',event=>{
  const req=event.request;
  if(req.method!=='GET'||req.headers.has('range'))return;
  const url=req.url===root?new URL('index.html',root).href:req.url;
  const file=records.get(url);
  if(!file)return;
  event.respondWith((async()=>{
    try{
      const cache=await caches.open(cacheName);
      return await verified(await cache.match(url),file);
    }catch{
      return new Response('Pocket could not verify this offline file. Reopen a checked copy.',{
        status:503,headers:{'Content-Type':'text/plain; charset=utf-8','Cache-Control':'no-store'}
      });
    }
  })());
});
