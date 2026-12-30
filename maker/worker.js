self.onmessage=async event=>{
 const {mode,data}=event.data
 try{
  if(mode==='catalog')return self.postMessage({value:catalog})
  if(mode==='search')return self.postMessage({matches:search(data).map(t=>t.id),query:data})
  if(mode==='parse')return self.postMessage({plan:strictJSON(data)})
  const made=await deliver(data)
  self.postMessage({made,flat:drawing(made.result),model:surface(made.result)})
 }catch(e){self.postMessage({error:e.message})}
}
