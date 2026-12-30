import {marks} from './marks.mjs'
import {check,validate} from './schema.mjs'
import {utf8,archive,file,binary} from './files.mjs'
import {strictJSON} from '../signal_lab/strict.mjs'
import {projects} from './projects.mjs'
import {sketch} from './sketch.mjs'
import {solid} from './solid.mjs'
import {shop} from './shop.mjs'
import {reference} from './reference.mjs'
import {letter} from './letter.mjs'
import {exchange} from './exchange.mjs'

const registry=new Map()
for(const t of [...projects,...sketch,...solid,...shop,...reference,...letter,...marks,...exchange]){
 check(!registry.has(t.id)&&/^[a-z]+\.[a-z0-9_]+$/.test(t.id),'Conflicting operation')
 registry.set(t.id,t)
}
export const catalog=[...registry.values()].map(({run,...t})=>t)
export const descriptors=catalog.map(t=>({name:t.id,description:t.title+' — '+t.description,inputSchema:t.input,outputSchema:t.output}))
const bytes=x=>utf8(JSON.stringify(x)).length
const canonical=x=>Array.isArray(x)?x.map(canonical):x&&typeof x==='object'?
 Object.fromEntries(Object.keys(x).sort().map(k=>[k,canonical(x[k])])):x
export async function digest(x){
 const raw=await crypto.subtle.digest('SHA-256',x instanceof Uint8Array?x:utf8(JSON.stringify(canonical(x))))
 return [...new Uint8Array(raw)].map(b=>b.toString(16).padStart(2,'0')).join('')
}
export function execute(id,args){
 const t=registry.get(id)
 check(t,'Unknown Maker operation')
 check(bytes(args)<=2100000,'Input exceeds 2.1 MB')
 validate(t.input,args)
 const result=validate(t.output,t.run(args),'result')
 check(bytes(result)<=8000000,'Result exceeds 8 MB')
 return result
}
function record(o,keys){
 check(o&&typeof o==='object'&&!Array.isArray(o)&&Object.keys(o).every(k=>keys.includes(k)),'Unexpected request fields')
}
export async function chain(plan){
 record(plan,['steps'])
 const {steps}=plan
 check(Array.isArray(steps)&&steps.length>0&&steps.length<=12&&bytes(plan)<=2100000,'Use 1–12 steps and at most 2.1 MB')
 const receipts=[],results=[],cache=new Map()
 let budget=16000000
 for(const [index,step] of steps.entries()){
  record(step,['id','args','bind'])
  const {id,args={},bind={}}=step,t=registry.get(id)
  check(t,'Unknown Maker step')
  const fields=Object.keys(t.input.properties)
  record(args,fields);record(bind,fields)
  const input={...args}
  for(const [k,ref] of Object.entries(bind)){
   check(!Object.hasOwn(args,k)&&typeof ref==='string'&&/^([0-9]|1[01])(\.[a-zA-Z][a-zA-Z0-9_]*)?$/.test(ref),'Use one source per field')
   const [i,field]=ref.split('.')
   check(Number(i)<index,'Bindings must refer to earlier results')
   const src=results[i]
   check(!field||Object.hasOwn(src,field),'Missing source field')
   input[k]=field?src[field]:src
  }
  validate(t.input,input)
  const hash=await digest({id,args:input}),reused=cache.has(hash)
  const result=reused?cache.get(hash):execute(id,structuredClone(input))
  budget-=bytes(result)
  check(budget>=0,'Combined results exceed 16 MB')
  receipts.push({id,inputHash:hash,outputHash:await digest(result),reused})
  results.push(result);cache.set(hash,result)
 }
 return {result:results.at(-1),receipts}
}
const terms=s=>s.toLowerCase().replace(/[_./-]/g,' ').match(/[a-z0-9]+/g)||[]
const hints=[
 ['cabinet shelving shelf plywood panels furniture wood bookshelves','project.bookcase'],
 ['cog wheel pinion toothed gears shaft','project.gear'],
 ['inspect manifold watertight defects broken holes','solid.audit'],
 ['engrave sign plaque emblem signboard signage label','mark.plate'],
 ['control switches dials audio amplifier mixer switchboard','mark.panel'],
 ['pictogram artwork stencil vector icon shapes','mark.symbol'],
 ['printer slicing additive manufacturing','cad.three_mf'],
 ['flatpack package packaging box paper cardboard','shop.carton'],
 ['laser cut cnc vector','cad.dxf'],
 ['print paper actual size pages poster','cad.pdf'],
 ['weight material center gravity','solid.mass'],
 ['generate prism raise thickness','solid.extrude'],
 ['arrange sheets optimize packing stock offcuts','shop.nest'],
 ['repair inside out flipped inverted faces','solid.orient']
]
export function search(q){
 check(typeof q==='string'&&q.length<=200,'Search must fit 200 characters')
 const words=[...new Set(terms(q))]
 return catalog.map(t=>{
  const title=terms(t.id+' '+t.title),body=terms(t.description),related=terms(hints.find(a=>a[1]===t.id)?.[0]||'')
  const score=words.reduce((s,w)=>s+(title.includes(w)?8:related.includes(w)?6:title.some(k=>k.startsWith(w))?4:body.includes(w)?2:0),0)
  return {id:t.id,title:t.title,description:t.description,score}
 }).filter(t=>!words.length||t.score).sort((a,b)=>b.score-a.score)
}
export function drawing(result){
 if(result.outlines)return {outlines:result.outlines,folds:result.folds||[]}
 if(result.profile)return {outlines:[result.profile],folds:[]}
 if(result.curve)return {outlines:[],folds:[result.curve]}
}
export function surface(r){return r.mesh?.faces?r.mesh:(r.vertices&&Array.isArray(r.faces)?r:null)}
export async function deliver(plan){
 const {result,receipts}=await chain(plan)
 const entries={'project.json':JSON.stringify(plan),'result.json':JSON.stringify(result)}
 const outputs=[],skipped=[]
 const add=(id,input)=>{
  try{
   const f=execute(id,input)
   entries[f.name]=binary(f.base64)
   outputs.push(f)
  }catch(e){skipped.push({id,reason:e.message})}
 }
 if(result.base64&&result.name){entries[result.name]=binary(result.base64);outputs.push(result)}
 const flat=drawing(result),mesh=surface(result)
 if(flat){
  if(plan.steps.at(-1).id.startsWith('letter.')||result.guide==='engrave')flat.guide='engrave'
  for(const id of ['cad.svg','cad.dxf'])add(id,flat)
  add('cad.pdf',{...flat,paper:'A4'})
 }
 if(mesh){
  const report=execute('solid.audit',{mesh})
  entries['inspection.json']=JSON.stringify(report,null,2)
  add('cad.binary_stl',{mesh})
  if(report.closed&&report.signedVolume>0)add('cad.three_mf',{mesh})
  else skipped.push({id:'cad.three_mf',reason:'Check surface closure and orientation first.'})
 }
 const hashes={}
 for(const [name,body] of Object.entries(entries))hashes[name]=await digest(typeof body==='string'?utf8(body):body)
 entries['receipt.json']=JSON.stringify({version:1,receipts,hashes,skipped},null,2)
 const zipped=archive(entries)
 check(zipped.length<=24000000,'Reduce detail for project ZIP')
 return {result,receipts,outputs,skipped,download:file('Pocket-Maker.zip',zipped)}
}
export async function handle(mode,data){
 if(mode==='parse')return strictJSON(data)
 if(mode==='chain')return chain(data)
 if(mode==='deliver')return deliver(data)
 if(mode==='replay'){
  record(data,['plan','receipts'])
  const r=await chain(data.plan)
  check(await digest(r.receipts)===await digest(data.receipts),'Receipt differs from the current calculation')
  return r
 }
 throw Error('Unknown request')
}
