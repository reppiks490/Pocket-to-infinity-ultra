// Portable, deterministic discovery. No prompts, external embeddings, tools or example execution.
import {check} from '../engine.mjs'
import {record,integer,text,object} from './schema.mjs'

export const suggestionSchema=record({query:text(1000),'limit?':integer(1,12),'args?':object,'pack?':text(32),'fileType?':text(48)})
export const briefSchema=record({...Object.fromEntries(Object.entries(suggestionSchema.properties).map(([k,v])=>[k+(k==='query'?'':'?'),v])),'maxBytes?':integer(256,24000)})
const ignored=new Set('the a an it am is are of that into how do me this than to i file for user here help from my and with using use please would should you need want like can has have also be at by so where what on as now just if will let based'.split(' '))
const normalize=s=>String(s).replace(/([a-z])([A-Z])/g,'$1 $2').normalize('NFKD').toLowerCase().replace(/\p{M}/gu,'')
const stem=s=>s.length<4?s:s.replace(/ies$/,'y').replace(/(.*[aeiou].{1,})ing$/,'$1').replace(/(.*[aeiou].{1,})ed$/,'$1').replace(/(.*[^saiu])s$/,'$1')
const words=s=>[...new Set((normalize(s).match(/[\p{L}\d]+/gu)||[]).filter(w=>!ignored.has(w)&&w.length<65).map(stem))]
const size=s=>new TextEncoder().encode(JSON.stringify(s)).length
const handoff=/\b(?:send|email|mail|share|publish|upload|push|deploy|post|tweet|purchase|buy|pay|sell|trade|transfer|subscribe|sign in|log in|book|order|install)\b.{0,64}\b(?:email|message|sms|team|online|via|site|website|shares?|stocks?|money|account|card|it|social|to|on|for|plan|package|flight|appointment|meeting|ticket|from|database|now|my|all)\b|\b(?:delete|destroy|erase|wipe|remove)\b.{0,40}\b(?:folder|directory|account|payment|post|drive|bucket|server|database|workspace|files?|repository)\b|\b(?:sign|log)\s*in\b|\b(?:buy|pay|publish|sell|deploy|post|email|send|upload|transfer|trade)\b\s*(?:$|[0-9$])/i
// Additional vocabulary describes intent, never aliases or registrations.
const cues={
 'validation.purge':'avoid leakage event time series training split cross validation purged overlapping labels embargo',
 'validation.rolling':'time series walk forward backtest prediction hold out past forecasts seasonal baseline',
 'validation.segments':'detect change points in level segment mean shifts',
 'validation.point':'point forecasts error scores mean absolute error root mean squared error MAE RMSE accuracy bias',
 'validation.conformal':'prediction uncertainty bands from calibration errors',
 'validation.reliability':'forecast event probability calibration brier score',
 'validation.paired':'compare two forecasts loss difference correlated errors newey west standard errors',
 'logistics.transship':'distribution warehouses network flows freight transshipment depots hubs',
 'logistics.perishables':'fresh food shelf life spoilage expiry grocery procurement inventory expiry dates',
 'logistics.roster':'staff nurse scheduling rest periods rota shifts employee availability',
 'logistics.duties':'fleet bus timetables trips minimum vehicles turnaround layover',
 'logistics.fleet':'capacitated vehicle routing delivery vans routes tours depot mileage',
 'logistics.pickup':'courier parcel collect pickup before delivery paired stops',
 'logistics.orienteer':'sightseeing choose attractions time budget itinerary round trip',
 'logistics.jobshop':'factory job shop scheduling machine order makespan',
 'logistics.newsvendor':'seasonal inventory stock level demand uncertainty maximize expected profit unsold copies newsvendor',
 'logistics.charge':'electric vehicle EV road trip itinerary battery charging stops duration',
 'logistics.replenish':'quantity discount price breaks suppliers bulk purchasing minimum vendor order',
 'reconcile.link':'fuzzy join match names customers across lists one to one pairs record linkage',
 'reconcile.clusters':'deduplicate near duplicate customer records fuzzy clustering',
 'reconcile.survivorship':'resolve conflicting duplicate master records sources provenance',
 'reconcile.merge':'three way conflicts common ancestor spreadsheet divergent edits',
 'reconcile.dependency_keys':'unique columns combinations minimal candidate keys composite primary key',
 'reconcile.splits':'cross validation folds prevent data leakage same person group',
 'reconcile.drift':'distribution shift categorical frequencies population stability',
 'reconcile.batches':'which invoices payments bank deposit match sum ledger',
 'reconcile.agreement':'inter rater reliability missing labels categorical agreement judges',
 'synthesis.paule_mandel':'pool study estimates random effects meta analysis heterogeneity prediction interval',
 'synthesis.q_profile':'confidence interval tau squared between studies variance',
 'synthesis.from_intervals':'extract standard errors study estimates confidence limits',
 'synthesis.moderator':'study covariates meta regression explain variation',
 'synthesis.egger':'small study effects publication bias Egger asymmetry test',
 'synthesis.funnel':'chart study estimates against standard error funnel plot',
 'synthesis.correlations':'combine pearson coefficients correlations studies Fisher transformation',
 'synthesis.node_split':'inconsistency direct versus indirect evidence comparisons network',
 'synthesis.network':'network meta analysis pairwise comparisons contrasts trials',
 'synthesis.shrinkage':'partially pool noisy study estimates empirical Bayes shrinkage',
 'calculus.jet':'automatic differentiation evaluate derivatives Taylor coefficients jets',
 'calculus.direction':'gradient Hessian first second directional derivative x y',
 'calculus.root':'find bracketed scalar equation root bisection Newton',
 'calculus.stationary':'local min max stationary point derivative critical function graph turning maxima minima',
 'calculus.system':'solve two nonlinear equations Newton starting point',
 'calculus.quadrature':'adaptive gauss kronrod definite integral smooth function error',
 'calculus.area':'shade compute unsigned signed area between curves',
 'calculus.centroid':'centroid center of area under graph',
 'calculus.solid':'washer disk volume surface area revolution radii',
 'calculus.arc':'parametric curve arc length distance to chord',
 'calculus.motion':'trajectory velocity acceleration speed curvature osculating circle',
 'calculus.work':'line integral work vector field along parametric path',
 'calculus.trajectory':'solve initial value ordinary differential equation ode adaptive rk4',
 'calculus.field':'draw slope field differential equations numerical trajectories',
 'calculus.descent':'find local minimum numerical gradient descent Hessian',
 'stroke.dst':'export embroidery stitch pattern from path',
 'stroke.hpgl':'hpgl plot pen paths plt file plotter',
 'stroke.hatch':'fill polygon parallel lines hatching shading',
 'stroke.smooth':'smooth drawing by hand spline curve',
}
const related=['word docx','excel xlsx workbook spreadsheet','zip archive','picture image photo photograph','js javascript','ts typescript','make build create generate produce','write export save','read extract open load parse','check verify validate test','chart plot visualize graph','geo geographic location gps','average mean','forecast predict','remove delete drop','column field','rows records','similar distance','calculate compute determine','detect identify find','sketch draw','markdown md','convert transform','combine merge']
const synonyms=new Map()
for(const s of related){
 const group=words(s)
 for(const w of group)synonyms.set(w,group)
}
function edits(a,b,n){
 if(Math.abs(a.length-b.length)>n)return false
 let prev=Array.from({length:b.length+1},(_,i)=>i),prev2=[]
 for(let i=1;i<=a.length;i++){
  const d=[i]
  let min=i
  for(let j=1;j<=b.length;j++){
   let v=Math.min(d[j-1]+1,prev[j]+1,prev[j-1]+(a[i-1]===b[j-1]?0:1))
   if(i>1&&j>1&&a[i-1]===b[j-2]&&a[i-2]===b[j-1])v=Math.min(v,prev2[j-2]+1)
   d.push(v);min=Math.min(min,v)
  }
  if(min>n)return false
  prev2=prev;prev=d
 }
 return prev[b.length]<=n
}
function fit(t,args){
 const input=t.input||{},props=input.properties||{}
 const missing=(input.required||[]).filter(k=>!Object.hasOwn(args||{},k))
 const outputs=Object.keys(t.output?.properties||{}).slice(0,16)
 const invalid=[]
 let extra=false,contract_invalid=false
 if(args!==undefined){
  for(const [k,v] of Object.entries(args)){
   if(!Object.hasOwn(props,k)){if(input.additionalProperties===false)extra=true;continue}
   try{check(v,props[k])}catch{invalid.push(k)}
  }
 }
 // Field checks are insufficient for root-level constraints (such as
 // exclusive alternatives or property counts). Never advertise a full shape
 // check without validating the complete reviewed input schema.
 if(args!==undefined&&!missing.length&&!invalid.length&&!extra){
  try{check(args,input)}catch{contract_invalid=true}
 }
 return {missing,invalid,extra,outputs,...(contract_invalid?{contract_invalid:true}:{}),
  fit:invalid.length||extra||contract_invalid?'invalid':missing.length?'incomplete':args===undefined?'unprovided':'shape_checked'}
}
function handOff(query){
 const ts=normalize(query).replace(/\s+/g,' ')
 return handoff.test(ts)
}
export function createGuide(tools){
 const allowed=tools.filter(t=>!['python','lua'].includes(t.pack)&&t.permission==='local_compute')
 const byId=new Map(allowed.map(t=>[t.id,t]))
 const postings=new Map(),total=allowed.length
 for(const t of allowed){
  const fields=[[t.id,2.65],[t.title,2.5],[t.description||'',1],[(t.tags||[]).join(' '),1.8],
   [cues[t.id.slice(6)]||'',2.45],[Object.keys(t.input?.properties||{}).join(' '),.5],[t.pack,.6],[t.provider||'',.45]]
  for(const [text,weight] of fields){
   for(const term of words(text)){
    if(!postings.has(term))postings.set(term,new Map())
    const row=postings.get(term)
    row.set(t,Math.max(weight,row.get(t)||0))
   }
  }
 }
 const vocab=[...postings.keys()]
 function rank(query,pack,fileType){
  const q=query.trim().toLowerCase()
  if(!q)return allowed.filter(t=>!pack||t.pack===pack).map(t=>({t,score:0,hits:[]}))
  const target=byId.get(q)
  if(target&&(!pack||target.pack===pack))return [{t:target,score:10000,hits:[target.id],exact:true}]
  const terms=words(query).slice(0,36)
  const out=new Map()
  const add=(tool,term,value,key)=>{
   if(pack&&tool.pack!==pack)return
   if(!out.has(tool))out.set(tool,new Map())
   const map=out.get(tool)
   if(!map.has(term)||map.get(term).value<value)map.set(term,{key,value})
  }
  for(const term of terms){
   const weight=new Map([[term,1]])
   for(const t of synonyms.get(term)||[])if(t!==term)weight.set(t,.42)
   if(!postings.has(term)&&term.length>=3&&term.length<=30){
    let guesses=0
    for(const t of vocab){
     if(t[0]!==term[0]||guesses>=14)continue
     if(t.startsWith(term)){weight.set(t,.55);guesses++}
     else if(term.length>=5&&edits(t,term,term.length>=9?2:1)){weight.set(t,.49);guesses++}
    }
   }
   for(const [k,m] of weight){
    const docs=postings.get(k)
    if(!docs)continue
    const idf=Math.log(1+(total-docs.size+.5)/(docs.size+.5))
    for(const [t,v] of docs)add(t,term,m*idf*v,k)
   }
  }
  const result=[]
  for(const [t,map] of out){
   let score=0
   const hits=[]
   for(const {key,value} of map.values()){score+=value;hits.push(key)}
   score*=.5+.5*map.size/Math.max(1,terms.length)
   const slug=normalize(t.id.split('.').slice(1).join(' ')).replace(/_/g,' ')
   if(slug.length>3&&(' '+q+' ').includes(' '+slug+' '))score+=4
   if(t.id.startsWith(q)&&q.length>=2)score+=10
   if(fileType){
    const ext=fileType.toLowerCase().replace(/^\./,'')
    if(Object.values(t.input.properties||{}).some(s=>typeof s.accept==='string'&&s.accept.toLowerCase().split(',').some(a=>a.trim().replace(/^\./,'')===ext)))score*=1.8
   }
   result.push({t,score,hits:[...new Set(hits)]})
  }
  return result.sort((a,b)=>b.score-a.score||a.t.id.localeCompare(b.t.id))
 }
 function search(query,pack=''){
  return rank(String(query).slice(0,1000),pack).map(item=>item.t)
 }
 function suggest(input){
  check(input,suggestionSchema)
  const {query,limit=5,args,pack,fileType}=input
  if(!query.trim())throw Error('Enter a task or exact ID')
  if(args&&size(args)>1_000_000)throw Error('Use at most one megabyte to check argument shapes')
  const empty=action=>({action,dispatches:0,candidates:[]})
  if(handOff(query)&&!byId.has(query.toLowerCase().trim()))return {...empty('host_required'),advice:'Use a separately authorized host and review the exact destination, action and data. No external operation is bound here.'}
  const minimum=words(query).length>=4?2:1
  const candidates=rank(query,pack,fileType).filter(row=>row.score>=2.2&&(row.exact||row.hits.length>=minimum)).slice(0,limit).map(({t,score,hits,exact})=>({
    id:t.id,title:t.title,pack:t.pack,permission:t.permission,score:+score.toFixed(3),matched:hits.slice(0,10),exact:!!exact,...fit(t,args)
  }))
  const best=candidates[0]
  if(!best)return {...empty('clarify'),advice:'Name the desired output or supply an exact tool ID.'}
  const action=best.fit==='invalid'?'correct_inputs':best.missing.length?'collect_inputs':'review'
  const advice={correct_inputs:'Read the input contract. Correct invalid fields, root constraints and unrecognized keys.',collect_inputs:'Collect required fields and confirm the selected tool before planning.',review:'Review the exact contract, then request a plan. Argument checks do not guarantee execution.'}[action]
  return {action,dispatches:0,candidates,advice}
 }
 function compact(input){
  check(input,briefSchema)
  const {maxBytes=3000,...rest}=input
  return brief({...suggest(rest),maxBytes})
 }
 return {search,suggest,compact}
}
export function brief({candidates,action='review',maxBytes=3000}){
 if(!Number.isInteger(maxBytes)||maxBytes<256||maxBytes>24000)throw Error('Context budget outside 256 to 24000 bytes')
 // Query text, user values, free-form errors, examples and payloads are deliberately absent.
 const r={action,dispatches:0,candidates:[],omitted:candidates.length}
 for(const {id,title,missing,outputs,fit} of candidates){
  const options=[{id,title,fit,missing,outputs},{id,fit,missing},{id}]
  const allowed=options.find(t=>size({...r,candidates:[...r.candidates,t]})<=maxBytes)
  if(!allowed)break
  r.candidates.push(allowed);r.omitted--
 }
 return r
}
export function decision(receipt){
 const code=receipt?.error_code||receipt?.code
 let recommendation='inspect_provider'
 if(['CANCELLED','DEADLINE_EXCEEDED','ABORTED'].includes(code))recommendation='stop'
 else if(receipt?.status==='REFUSED'||code==='INPUT_INVALID')recommendation='correct_inputs'
 else if(receipt?.status==='EXECUTED')recommendation=receipt.validated_output?'verify_receipt':'inspect_result'
 else if(receipt?.status==='UNBOUND')recommendation='select_available_tool'
 else if(receipt?.attempted===false&&['ASSET_TEMPORARY','EAGAIN'].includes(code))recommendation='retry_pre_dispatch'
 return {recommendation,dispatches:0}
}
