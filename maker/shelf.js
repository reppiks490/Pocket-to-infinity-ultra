// Explicit on-device storage only. Save the plan, then rebuild outputs locally on open.
// No file handles, device identifiers, network calls or automatic project writes.
function installShelf(){
 const report=message=>$('localNotice').textContent=message
 const failure=()=>report('Local storage is unavailable or full. Save a project ZIP to keep your work.')
 let database
 function connect(){
  if(!database)database=new Promise((resolve,reject)=>{
   const request=indexedDB.open('pocket-maker-projects',1)
   request.onupgradeneeded=()=>request.result.createObjectStore('plans',{keyPath:'id',autoIncrement:true})
   request.onerror=request.onblocked=()=>reject(Error('Storage unavailable'))
   request.onsuccess=()=>{
    const db=request.result
    db.onversionchange=()=>{db.close();database=null}
    resolve(db)
   }
  }).catch(e=>{database=null;throw e})
  return database
 }
 async function transaction(mode,action){
  const db=await connect()
  return new Promise((resolve,reject)=>{
   const tx=db.transaction('plans',mode)
   let result
   tx.oncomplete=()=>resolve(result)
   tx.onabort=tx.onerror=()=>reject(Error('Local save failed'))
   action(tx.objectStore('plans'),value=>{result=value})
  })
 }
 function list(){
  return transaction('readonly',(store,finish)=>{
   const request=store.getAll(null,24)
   request.onsuccess=()=>finish(request.result)
  })
 }
 function append(record){
  return transaction('readwrite',(store,finish)=>{
   const request=store.getAll(null,24)
   request.onsuccess=()=>{
    const rows=request.result
    if(rows.length>=24||rows.reduce((n,r)=>n+r.size,record.size)>12000000){
     finish(false);return
    }
    store.add(record)
    finish(true)
   }
  })
 }
 async function fingerprint(bytes){
  const sum=await crypto.subtle.digest('SHA-256',bytes)
  return Array.from(new Uint8Array(sum),b=>b.toString(16).padStart(2,'0')).join('')
 }
 async function refreshShelf(){
  try{
   const rows=await list()
   const elements=rows.reverse().map(record=>{
    const row=el('div')
    row.className='row snapshot'
    const name=String(record.name).slice(0,60)
    const open=button(name,async()=>{
     if(pending)return
     if(dirty&&!confirm('Discard unbuilt edits and open a saved project?'))return
     try{
      const bytes=new TextEncoder().encode(record.plan)
      if(bytes.length!==record.size||bytes.length>2100000||await fingerprint(bytes)!==record.hash)
       return report('This saved copy is damaged. Open a backup ZIP instead.')
      if(pending)return
      report('Opening saved dimensions. Check the build status above.')
      submit('parse',record.plan)
     }catch{failure()}
    })
    open.append(el('small',new Date(record.time).toLocaleString()))
    const remove=button('Remove',()=>{
     const confirm=button('Delete copy',async()=>{
      try{
       await transaction('readwrite',store=>store.delete(record.id))
       report('Deleted one local copy.')
       await refreshShelf()
      }catch{failure()}
     })
     const cancel=button('Cancel',()=>row.replaceChildren(open,remove))
     row.replaceChildren(el('span','Delete “'+name+'” from this browser?'),confirm,cancel)
     cancel.focus()
    })
    row.append(open,remove)
    return row
   })
   $('saved').replaceChildren(...elements)
   if(!rows.length)$('saved').textContent='No projects saved here yet.'
  }catch{failure()}
 }
 $('shelf').ontoggle=()=>{if($('shelf').open)refreshShelf()}
 $('keep').onclick=async()=>{
  if(!current||pending||dirty)return report('Finish the build before saving.')
  const name=$('localName').value.trim()||lookup(current.plan.steps.at(-1).id).title
  $('keep').disabled=true
  try{
   const plan=JSON.stringify(current.plan)
   const bytes=new TextEncoder().encode(plan)
   const hash=await fingerprint(bytes)
   const ok=await append({time:Date.now(),name,plan,size:bytes.length,hash})
   if(!ok)return report('Local shelf full. Export a ZIP or remove an older copy.')
   $('localName').value=''
   report('Saved a new local copy of the last successful build.')
   await refreshShelf()
  }catch{failure()}
  finally{$('keep').disabled=dirty}
 }
}
installShelf()
