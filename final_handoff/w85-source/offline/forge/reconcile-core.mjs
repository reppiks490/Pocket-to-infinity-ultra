import {requireInput as need,sum,unique} from './schema.mjs'

// Quantize only composite scores, keeping assignment objectives exact below 2^53.
const scale=1e12
const rounded=x=>Math.round(x*scale)/scale
const range=n=>Array.from({length:n},(_,i)=>i)
function width(rows,n=rows[0].length){
 need(rows.every(r=>r.length===n),'Every row must have the same width as its column settings')
 return n
}
// Preserve non-Latin vowel marks, numeric signs and decimal separators.
const fold=s=>s.normalize('NFD').toLowerCase()
 .replace(/(\p{Script=Latin})\p{M}+/gu,'$1')
 .replace(/[.,]/g,(ch,i,s)=>/\d/.test(s[i+1]||'')?ch:' ')
 .replace(/[;:"'‘’“”()\p{Z}\s]/gu,' ')
 .replace(/ +/g,' ').trim()

// Bit-vector edit distance on Unicode code points. No regex comes from the caller.
function prepare(value){
 const normalized=fold(value),chars=[...normalized],mask=new Map(),small=new Map()
 need(chars.length<=180,'Expanded cell exceeds 180 code points')
 chars.forEach((ch,i)=>{
  if(chars.length<=31)small.set(ch,(small.get(ch)??0)|(1<<i))
  else mask.set(ch,(mask.get(ch)??0n)|(1n<<BigInt(i)))
 })
 return {chars,mask,small,normalized,n:chars.length}
}
function compare(a,b){
 if(!a.n||!b.n)return 0
 if(a.normalized===b.normalized)return 1
 if(a.n<b.n)[a,b]=[b,a]
 // Use the native 32-bit fast path for short names and codes.
 if(a.n<=31){
  let plus=-1,minus=0,edits=a.n
  const end=1<<(a.n-1)
  for(const ch of b.chars){
   const hit=a.small.get(ch)??0,x=hit|minus,d=(((hit&plus)+plus)^plus)|hit
   let add=minus|~(d|plus),sub=plus&d
   if(add&end)edits++
   if(sub&end)edits--
   add=(add<<1)|1
   sub<<=1
   plus=sub|~(x|add)
   minus=add&x
  }
  return 1-edits/a.n
 }
 let plus=~0n,minus=0n,edits=a.n
 const end=1n<<BigInt(a.n-1)
 for(const ch of b.chars){
  const hit=a.mask.get(ch)??0n,x=hit|minus,d=(((hit&plus)+plus)^plus)|hit
  let add=minus|~(d|plus),sub=plus&d
  if(add&end)edits++
  if(sub&end)edits--
  add=(add<<1n)|1n
  sub<<=1n
  plus=sub|~(x|add)
  minus=add&x
 }
 return 1-edits/a.n
}
function scorer(weights){
 const total=sum(weights)
 return (a,b)=>{
  const fields=a.map((v,i)=>compare(v,b[i]))
  const score=sum(fields.map((v,i)=>v*weights[i]))/total
  return {fields,score:rounded(score)}
 }
}
// Rectangular Hungarian algorithm. Dummy columns leave each source row unmatched for zero utility.
function assign(grid,threshold){
 const n=grid.length,k=grid[0].length,m=n+k
 const cost=grid.map(row=>row.map(q=>q.score>=threshold?-Math.round(q.score*scale):1).concat(Array(n).fill(0)))
 const u=Array(n+1).fill(0),v=Array(m+1).fill(0),p=Array(m+1).fill(0),prev=Array(m+1).fill(0)
 for(let i=1;i<=n;i++){
  p[0]=i
  const min=Array(m+1).fill(Infinity),used=Array(m+1).fill(false)
  let j=0
  do{
   used[j]=true
   const a=p[j]
   let step=Infinity,next=0
   for(let b=1;b<=m;b++)if(!used[b]){
    const delta=cost[a-1][b-1]-u[a]-v[b]
    if(delta<min[b]){min[b]=delta;prev[b]=j}
    if(min[b]<step){step=min[b];next=b}
   }
   for(let b=0;b<=m;b++){
    if(used[b]){u[p[b]]+=step;v[b]-=step}
    else min[b]-=step
   }
   j=next
  }while(p[j])
  do{p[j]=p[prev[j]];j=prev[j]}while(j)
 }
 const matches=[]
 for(let j=1;j<=k;j++)if(p[j]){
  const left=p[j]-1,right=j-1,r=grid[left][right]
  const close=q=>q.score>=threshold&&q.score>=r.score-.05
  const review=grid[left].some((q,b)=>b!==right&&close(q))||grid.some((row,a)=>a!==left&&close(row[right]))
  matches.push({left,right,...r,review})
 }
 matches.sort((a,b)=>a.left-b.left)
 const objective=sum(matches.map(r=>Math.round(r.score*scale))),totalScore=objective/scale
 if(v[0]!==objective)throw Error('Assignment dual objective disagrees')
 return {matches,totalScore,unmatchedLeft:range(n).filter(i=>!matches.some(r=>r.left===i)),unmatchedRight:range(k).filter(i=>!matches.some(r=>r.right===i))}
}
export function link({left,right,weights,threshold}){
 width([...left,...right],weights.length)
 const b=right.map(row=>row.map(prepare)),score=scorer(weights)
 return assign(left.map(row=>{const a=row.map(prepare);return b.map(other=>score(a,other))}),threshold)
}
export function clusters({rows,weights,threshold}){
 width(rows,weights.length)
 const items=rows.map(r=>r.map(prepare)),scores=scorer(weights)
 let groups=range(rows.length).map(i=>[i])
 const matrix=items.map((row,i)=>items.map((other,j)=>j<i?scores(row,other).score:1))
 const similarity=(a,b)=>Math.min(...a.flatMap(i=>b.map(j=>matrix[Math.max(i,j)][Math.min(i,j)])))
 // Complete linkage prevents chains of weakly related records from auto-merging.
 while(groups.length>1){
  let best=-1,x,y
  for(let i=0;i<groups.length;i++)for(let j=i+1;j<groups.length;j++){
   const score=similarity(groups[i],groups[j])
   if(score>best){best=score;x=i;y=j}
  }
  if(best<threshold)break
  groups[x].push(...groups[y]);groups.splice(y,1)
 }
 return {groups:groups.filter(g=>g.length>1).map(g=>({members:g.sort((a,b)=>a-b),weakest:similarity(g,g)})),singletons:groups.filter(g=>g.length===1).flat()}
}
export function survivorship({rows,trust}){
 const n=width(rows)
 need(rows.length===trust.length,'One trust weight per source is required')
 const values=[],support=[],provenance=[],ties=[]
 for(let i=0;i<n;i++){
  const votes=new Map()
  rows.forEach((r,j)=>{
   const token=r[i].trim()
   if(!token)return
   if(!votes.has(token))votes.set(token,{value:token,total:0,sources:[]})
   const vote=votes.get(token);vote.total+=trust[j];vote.sources.push(j)
  })
  const order=[...votes.values()].sort((a,b)=>b.total-a.total)
  const tie=order.length>1&&order[0].total===order[1].total
  if(tie)ties.push(i)
  values.push(!order.length||tie?null:order[0].value)
  provenance.push(tie?[]:order[0]?.sources??[])
  support.push(order.length?order[0].total/sum(order.map(r=>r.total)):0)
 }
 return {values,support,provenance,ties}
}
export function merge({base,left,right}){
 const rows=[...base,...left,...right]
 need(rows.length,'Supply at least one row')
 const columns=width(rows)
 function index(data){
  need(data.every(r=>r[0].trim()),'The first column must be a nonblank unique key')
  const byId=new Map(data.map(r=>[r[0],r]))
  need(data.length===byId.size,'Duplicate key in one snapshot')
  return byId
 }
 const snapshots=[base,left,right].map(index),merged=[],conflicts=[],deleted=[]
 const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
 for(const key of unique(rows.map(r=>r[0]))){
  const [old,a,b]=snapshots.map(m=>m.get(key)??null)
  if(same(a,b)||same(old,a)||same(old,b)){
   const result=same(a,b)||same(old,b)?a:b
   if(result)merged.push(result);else deleted.push(key)
  }else if(!a||!b||!old){
   conflicts.push({key,reason:old?'delete-edit':'new-key',columns:[],base:old,left:a,right:b})
  }else{
   const result=[key],bad=[]
   for(let i=1;i<columns;i++){
    if(a[i]!==b[i]&&a[i]!==old[i]&&b[i]!==old[i])bad.push(i)
    result.push(old[i]===a[i]?b[i]:a[i])
   }
   if(bad.length)conflicts.push({key,reason:'cell',columns:bad,base:old,left:a,right:b})
   else merged.push(result)
  }
 }
 return {merged,conflicts,deleted}
}
function histogram(values){
 const freq=new Map()
 for(const value of values)freq.set(value,(freq.get(value)??0)+1)
 return freq
}
export function columns({leftHeaders,rightHeaders,left,right,threshold}){
 function profile(headers,rows){
  width(rows,headers.length)
  need(headers.every(h=>fold(h))&&unique(headers.map(fold)).length===headers.length,'Supply distinct, nonblank column names')
  return headers.map((h,i)=>{
   const cells=rows.map(r=>fold(r[i])).filter(Boolean)
   return {name:prepare(h),values:new Set(cells)}
  })
 }
 const a=profile(leftHeaders,left),b=profile(rightHeaders,right)
 return assign(a.map(x=>b.map(y=>{
  const name=compare(x.name,y.name)
  let common=0
  for(const v of x.values)if(y.values.has(v))common++
  const size=x.values.size+y.values.size-common
  const overlap=size?common/size:0
  return {score:rounded(size ? .4*name+.6*overlap : name),fields:[name,overlap]}
 })),threshold)
}
export function drift({before,after}){
 const n=width([...before,...after])
 const columns=range(n).map(column=>{
  const a=histogram(before.map(r=>r[column])),b=histogram(after.map(r=>r[column]))
  const levels=unique([...a.keys(),...b.keys()]),changes=[]
  let divergence=0,totalVariation=0
  for(const value of levels){
   const p=(a.get(value)??0)/before.length,q=(b.get(value)??0)/after.length,m=(p+q)/2
   if(p)divergence+=p*Math.log2(p/m)/2
   if(q)divergence+=q*Math.log2(q/m)/2
   totalVariation+=Math.abs(p-q)/2
   if(p!==q)changes.push({value,before:p,after:q})
  }
  changes.sort((x,y)=>Math.abs(y.after-y.before)-Math.abs(x.after-x.before))
  return {column,divergence:Math.max(0,divergence),totalVariation,added:levels.length-a.size,lost:levels.length-b.size,largest:changes.slice(0,5)}
 })
 return {columns}
}
function intern(rows,n){
 const codes=range(n).map(i=>new Map(unique(rows.map(r=>r[i])).map((v,j)=>[v,j])))
 return rows.map(r=>r.map((v,i)=>codes[i].get(v)))
}
export function keys({rows}){
 const n=width(rows),valid=[],blank=range(n).filter(i=>rows.some(r=>!r[i].trim()))
 const encoded=intern(rows,n)
 for(let bits=1;bits<1<<n;bits++){
  if(valid.some(k=>(bits&k)===k)||blank.some(i=>bits&(1<<i)))continue
  const cols=range(n).filter(i=>bits&(1<<i))
  if(new Set(encoded.map(row=>cols.map(i=>row[i]).join(','))).size===rows.length)valid.push(bits)
 }
 return {keys:valid.map(bits=>range(n).filter(i=>bits&(1<<i))),excluded:blank}
}


export function agreement({ratings}){
 width(ratings)
 const kept=ratings.map(r=>r.filter(x=>x!==null))
 need(kept.every(row=>row.every(s=>s.trim())),'Use null for absent ratings')
 const usable=kept.filter(r=>r.length>1)
 need(usable.length,'No item has two ratings')
 const all=usable.flat(),freq=histogram(all),n=all.length
 const expected=1-sum([...freq.values()].map(k=>k*(k-1)))/(n*(n-1))
 need(expected>0,'Need at least two categories among comparable ratings')
 let mass=0
 const disputes=[]
 kept.forEach((values,item)=>{
  if(values.length<2)return
  const m=values.length,counted=histogram(values)
  const disagreement=1-sum([...counted.values()].map(k=>k*(k-1)))/(m*(m-1))
  mass+=disagreement*m
  if(disagreement>0)disputes.push({item,disagreement})
 })
 disputes.sort((a,b)=>b.disagreement-a.disagreement)
 return {alpha:1-mass/n/expected,observedDisagreement:mass/n,expectedDisagreement:expected,comparable:usable.length,disputes}
}

// Binary Dawid–Skene with independent Beta(3,2) priors on rater sensitivity and specificity.
// A symmetric prevalence prior keeps the log-odds finite. Known labels stay fixed.
export function adjudicate({ratings,known}){
 const m=width(ratings),n=ratings.length
 need(known.length===n,'Each item requires a reference label or null')
 need(known.includes(true)&&known.includes(false),'Anchor the model with known positive and negative items')
 need(ratings.every(row=>row.some(x=>x!==null))&&range(m).every(j=>ratings.some(r=>r[j]!==null)),'No empty ratings row or column')
 let p=ratings.map((row,i)=>known[i]!==null?Number(known[i]):(row.filter(Boolean).length+1)/(row.filter(x=>x!==null).length+2))
 function estimate(){
  return range(m).map(j=>{
   let tp=2,tn=2,pos=3,neg=3
   for(let i=0;i<n;i++){
    const vote=ratings[i][j]
    if(vote===null)continue
    pos+=p[i];neg+=1-p[i]
    if(vote)tp+=p[i];else tn+=1-p[i]
   }
   return {sensitivity:tp/pos,specificity:tn/neg}
  })
 }
 let iterations=0,change=1
 while(iterations<250&&change>1e-8){
  const raters=estimate(),prevalence=(sum(p)+1)/(n+2)
  const next=ratings.map((row,i)=>{
   if(known[i]!==null)return Number(known[i])
   let odds=Math.log(prevalence/(1-prevalence))
   row.forEach((vote,j)=>{
    if(vote===null)return
    const {sensitivity:s,specificity:t}=raters[j]
    odds+=Math.log(vote?s/(1-t):(1-s)/t)
   })
   return 1/(1+Math.exp(-odds))
  })
  change=Math.max(...p.map((x,i)=>Math.abs(x-next[i])))
  p=next;iterations++
 }
 const review=range(n).filter(i=>known[i]===null).sort((i,j)=>Math.abs(p[i]-.5)-Math.abs(p[j]-.5))
 return {probabilities:p,raters:estimate(),review,converged:change<=1e-8,iterations}
}
export function thresholds({samples,falsePositiveCost,falseNegativeCost}){
 const order=[...samples].sort((a,b)=>b.score-a.score)
 let tp=0,fp=0,fn=samples.filter(x=>x.matched).length
 need(fn>0&&fn<samples.length,'Provide both matched and unmatched calibration pairs')
 const curve=[]
 function push(threshold){
  const cost=fp*falsePositiveCost+fn*falseNegativeCost
  curve.push({threshold,cost,truePositives:tp,falsePositives:fp,falseNegatives:fn,trueNegatives:samples.length-tp-fp-fn})
 }
 push(null)
 for(let i=0;i<order.length;i++){
  if(order[i].matched){tp++;fn--}else fp++
  if(order[i].score!==order[i+1]?.score)push(order[i].score)
 }
 const best=curve.reduce((x,y)=>y.cost<x.cost?y:x)
 return {best,curve}
}
export function batches({amounts,target}){
 // Count all subsets of distinct source rows. Retain an immutable witness for each attainable value.
 const count=Array(target+1).fill(0n),path=Array(target+1).fill(null)
 count[0]=1n
 amounts.forEach((a,i)=>{
  for(let v=target;v>=a;v--)if(count[v-a]){
   if(!count[v])path[v]={index:i,previous:path[v-a]}
   count[v]+=count[v-a]
  }
 })
 let closest=target
 while(!count[closest])closest--
 const witness=[]
 for(let p=path[closest];p;p=p.previous)witness.push(p.index)
 return {solutions:String(count[target]),ambiguous:count[target]>1n,witness:witness.reverse(),subtotal:closest,shortfall:target-closest}
}
export function masks({rows,weights,k}){
 const n=width(rows,weights.length)
 need(rows.length>=k,'Group size cannot exceed row count')
 let best=null
 // Intern literal values to keep combinations cheap and unambiguous.
 const encoded=intern(rows,n)
 for(let bits=0;bits<1<<n;bits++){
  const keep=range(n).filter(i=>bits&(1<<i)),utility=sum(keep.map(i=>weights[i]))
  if(best&&best.utility>=utility)continue
  const counts=histogram(encoded.map(r=>keep.map(i=>r[i]).join(',')))
  const minimum=Math.min(...counts.values())
  if(minimum>=k)best={keep,utility,minimum,groups:counts.size}
 }
 const suppressed=range(n).filter(i=>!best.keep.includes(i))
 return {...best,suppressed,rows:rows.map(r=>r.map((value,i)=>best.keep.includes(i)?value:null))}
}


// Connect rows that share any nonempty value in the same identifier column.
// Partition connected components as units, including indirect links.
export function splits({rows,folds}){
 const n=width(rows),parent=range(rows.length)
 function root(i){
  while(parent[i]!==i){parent[i]=parent[parent[i]];i=parent[i]}
  return i
 }
 for(let j=0;j<n;j++){
  const index=new Map()
  rows.forEach((row,i)=>{
   const value=row[j].trim()
   if(!value)return
   if(index.has(value))parent[root(i)]=root(index.get(value))
   else index.set(value,i)
  })
 }
 const groups=new Map()
 rows.forEach((_,i)=>{
  const key=root(i)
  if(!groups.has(key))groups.set(key,[])
  groups.get(key).push(i)
 })
 need(groups.size>=folds,'Fewer independent components than requested folds')
 const sizes=Array(folds).fill(0),assignment=Array(rows.length)
 const components=[...groups.values()].sort((a,b)=>b.length-a.length)
 for(const group of components){
  const fold=sizes.indexOf(Math.min(...sizes))
  for(const i of group)assignment[i]=fold
  sizes[fold]+=group.length
 }
 return {assignment,sizes,components}
}
export function scorecard({reference,predicted}){
 const n=reference.length
 need(n===predicted.length&&reference.every(x=>x.trim())&&predicted.every(x=>x.trim()),'Supply a cluster label on each side of every record')
 const expected=histogram(reference),actual=histogram(predicted)
 const pairs=reference.map((label,i)=>JSON.stringify([label,predicted[i]]))
 const cells=histogram(pairs)
 const countPairs=m=>sum([...m.values()].map(x=>x*(x-1)/2))
 const total=n*(n-1)/2,positives=countPairs(expected),calls=countPairs(actual),correct=countPairs(cells)
 const chance=positives*calls/total,denominator=(positives+calls)/2-chance
 const adjustedRand=denominator===0?1:(correct-chance)/denominator
 const precision=sum(pairs.map((key,i)=>cells.get(key)/actual.get(predicted[i])))/n
 const recall=sum(pairs.map((key,i)=>cells.get(key)/expected.get(reference[i])))/n
 function broken(labels,other){
  const cross=new Map()
  labels.forEach((x,i)=>{
   if(!cross.has(x))cross.set(x,new Set())
   cross.get(x).add(other[i])
  })
  return [...cross.keys()].filter(k=>cross.get(k).size>1)
 }
 return {adjustedRand,bcubedPrecision:precision,bcubedRecall:recall,bcubedF1:2*precision*recall/(precision+recall),
  falseMerges:calls-correct,falseSplits:positives-correct,correctPairs:correct,
  splitLabels:broken(reference,predicted),mergedLabels:broken(predicted,reference)}
}
export function evidence({matches,nonmatches,pairs,prior}){
 const n=width([...matches,...nonmatches,...pairs])
 const estimate=(sample,j)=>{
  const votes=sample.map(v=>v[j]).filter(v=>v!==null)
  need(votes.length,'Each field requires training evidence from both labeled classes')
  return (votes.filter(Boolean).length+1)/(votes.length+2)
 }
 const model=range(n).map(j=>{
  const m=estimate(matches,j),u=estimate(nonmatches,j)
  return {matchRate:m,nonmatchRate:u,agreeBits:Math.log2(m/u),disagreeBits:Math.log2((1-m)/(1-u))}
 })
 const scored=pairs.map(values=>{
  const contributions=values.map((x,j)=>x===null?0:x?model[j].agreeBits:model[j].disagreeBits)
  const weight=sum(contributions),odds=Math.log2(prior/(1-prior))+weight
  return {contributions,weight,posterior:1/(1+2**(-odds))}
 })
 return {model,scored}
}
