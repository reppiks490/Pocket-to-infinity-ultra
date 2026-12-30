// Only same-scope, named static assets. Install a complete, digest-checked copy.
const files=/*FILES*/
const prefix='pocket-maker-'+self.registration.scope+'-'
const name=prefix+'/*VERSION*/'
const root=new URL(self.registration.scope)
const key=path=>new URL(path,root).href
self.addEventListener('install',event=>event.waitUntil((async()=>{
 const assets=[]
 for(const [path,hash] of Object.entries(files)){
  const response=await fetch(key(path),{cache:'no-store',credentials:'omit',redirect:'error'})
  if(!response.ok)throw Error('Asset missing')
  const bytes=await response.clone().arrayBuffer()
  const sum=await crypto.subtle.digest('SHA-256',bytes)
  if(Array.from(new Uint8Array(sum),b=>b.toString(16).padStart(2,'0')).join('')!==hash)
   throw Error('Asset mismatch')
  assets.push([key(path),response])
 }
 const cache=await caches.open(name)
 for(const [url,res] of assets)await cache.put(url,res)
})()))
self.addEventListener('activate',event=>event.waitUntil((async()=>{
 for(const n of await caches.keys())if(n.startsWith(prefix)&&n!==name)await caches.delete(n)
 await self.clients.claim()
})()))
self.addEventListener('fetch',event=>{
 if(event.request.method!=='GET')return
 const normalized=new URL(event.request.url)
 normalized.hash=''
 const url=normalized.href===root.href?key('index.html'):normalized.href
 if(!Object.keys(files).some(p=>key(p)===url))return
 event.respondWith(caches.open(name).then(cache=>cache.match(url)).then(v=>v||fetch(event.request)))
})
self.addEventListener('message',event=>{
 if(event.data!=='status'||!event.ports.length)return
 event.waitUntil((async()=>{
  const cache=await caches.open(name)
  for(const path of Object.keys(files))if(!await cache.match(key(path)))return event.ports[0].postMessage(false)
  event.ports[0].postMessage(true)
 })())
})
