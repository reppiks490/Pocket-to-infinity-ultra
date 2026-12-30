// Digest-check every response. Ignore all requests outside this exact static set.
const files={"manifest.webmanifest":"7c97888a1f4a94e49ee3f12485c9c3cb91ec036140512aa3bb03731d57857f17","icon.png":"d6eba547ffcaa97e806004f8e8db5ef7adca78b06c15e17cf37ed2e5d962305a","icon.svg":"0a6cc240395d5bdadb615837b762d013bcaef30fa5b8f43c0538006096ae0cd5","index.html":"806e7508bbcd950987418d3dbbe9705f38e77376eb97d07e6cd1ea47acbe42ae"}
const prefix='pocket-maker-'+self.registration.scope+'-'
const name=prefix+'57ad6f3216b8c3f18f009d3f'
const root=new URL(self.registration.scope)
const key=path=>new URL(path,root).href
async function valid(response,path){
 if(!response||response.status!==200||response.redirected)return false
 const bytes=await response.clone().arrayBuffer()
 const sum=await crypto.subtle.digest('SHA-256',bytes)
 return Array.from(new Uint8Array(sum),b=>b.toString(16).padStart(2,'0')).join('')===files[path]
}
async function download(path){
 const response=await fetch(key(path),{cache:'no-store',credentials:'omit',redirect:'error'})
 if(!await valid(response,path))throw Error('Asset missing or changed')
 return response
}
async function asset(cache,path){
 const url=key(path),cached=await cache.match(url)
 if(await valid(cached,path))return cached
 const response=await download(path)
 await cache.put(url,response.clone())
 return response
}
self.addEventListener('install',event=>event.waitUntil((async()=>{
 const assets=[]
 for(const path of Object.keys(files))assets.push([key(path),await download(path)])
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
 const path=Object.keys(files).find(p=>key(p)===url)
 if(!path)return
 event.respondWith(caches.open(name).then(cache=>asset(cache,path)).catch(()=>new Response(
  'Pocket could not verify this offline copy. Reconnect and reload.',{status:503,headers:{'Content-Type':'text/plain'}})))
})
self.addEventListener('message',event=>{
 if(event.data!=='status'||!event.ports.length)return
 event.waitUntil((async()=>{
  try{
   const cache=await caches.open(name)
   for(const path of Object.keys(files))await asset(cache,path)
   event.ports[0].postMessage(true)
  }catch{event.ports[0].postMessage(false)}
 })())
})
