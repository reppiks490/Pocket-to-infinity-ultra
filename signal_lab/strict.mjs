// Parse JSON with duplicate field detection, including equivalent escaped keys.
// JSON.parse owns syntax. The second scan sees only structurally valid tokens.
export function strictJSON(text){
 let data
 try{data=JSON.parse(text)}catch{throw Error('Invalid JSON.')}
 const stack=[]
 for(let i=0;i<text.length;i++){
  const ch=text[i]
  if(ch==='{')stack.push(new Set())
  else if(ch==='[')stack.push(null)
  else if(ch==='}'||ch===']')stack.pop()
  else if(ch==='"'){
   const start=i++
   for(;text[i]!=='"';i++)if(text[i]==='\\')i++
   let j=i+1
   while(' \t\r\n'.includes(text[j])&&j<text.length)j++
   if(text[j]===':'){
    const key=JSON.parse(text.slice(start,i+1)),keys=stack.at(-1)
    if(keys.has(key))throw Error('Duplicate JSON field.')
    keys.add(key)
   }
  }
  if(stack.length>32)throw Error('JSON nesting exceeds 32 levels.')
 }
 return data
}
