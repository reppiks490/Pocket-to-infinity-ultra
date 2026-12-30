import {sum,requireInput as need} from './schema.mjs'
const ix=bit=>31-Math.clz32(bit)
const zeros=n=>Array(n).fill(0)
// Minimum directed Hamiltonian path for each subset and terminal. Pickup,
// delivery and return constraints depend only on the visited set and end.
function paths(first,transition,fits=()=>true){
 const n=first.length,size=1<<n
 const costs=new Float64Array(size*n).fill(Infinity)
 const previous=new Int16Array(size*n).fill(-1)
 for(let i=0;i<n;i++)if(fits(0,i))costs[(1<<i)*n+i]=first[i]
 for(let mask=1;mask<size;mask++){
  for(let i=0;i<n;i++){
   const cost=costs[mask*n+i]
   if(!Number.isFinite(cost))continue
   for(let rest=(size-1)^mask;rest;rest&=rest-1){
    const bit=rest&-rest,j=ix(bit)
    if(!fits(mask,j))continue
    const k=(mask|bit)*n+j,target=cost+transition[i][j]
    if(target<costs[k]){costs[k]=target;previous[k]=i}
   }
  }
 }
 function finish(mask,last){
  if(!mask)return {cost:0,order:[]}
  let cost=Infinity,current=-1
  for(let i=0;i<n;i++){
   const value=costs[mask*n+i]+last[i]
   if(value<cost){cost=value;current=i}
  }
  const order=[]
  while(current!==-1){
   order.push(current)
   const index=mask*n+current
   mask^=1<<current
   current=previous[index]
  }
  return {cost,order:order.reverse()}
 }
 return {size,finish}
}
function tours(travel,n,fits){
 need(travel.length===n+1&&travel.every((r,i)=>r.length===n+1&&r[i]===0),'Supply a square travel matrix starting with depot zero and zeros on its diagonal')
 const stops=travel.slice(1)
 const {size,finish}=paths(travel[0].slice(1),stops.map(row=>row.slice(1)),fits)
 const back=stops.map(row=>row[0])
 return {size,tour(mask){
  const {order,cost}=finish(mask,back)
  return {cost,route:[0,...order.map(i=>i+1),0]}
 }}
}
const totals=values=>{
 const a=zeros(1<<values.length)
 for(let i=1;i<a.length;i++)a[i]=a[i&(i-1)]+values[ix(i&-i)]
 return a
}
export function fleet({travel,demand,capacity,vehicles,fixed}){
 need(Math.max(...demand)<=capacity&&sum(demand)<=capacity*vehicles,'The available fleet cannot carry this load')
 const load=totals(demand),{size,tour}=tours(travel,demand.length)
 const routes=load.map((value,mask)=>value>capacity?null:tour(mask))
 const memo=new Map()
 function split(mask,count){
  if(!mask)return {total:0,parts:[]}
  if(!count||load[mask]>count*capacity)return null
  const key=mask+count*size
  if(memo.has(key))return memo.get(key)
  let best=null
  // Break the symmetry of identical vehicles by taking the first stop.
  for(let part=mask;part;part=(part-1)&mask){
   if(!(part&(mask&-mask))||!routes[part])continue
   const rest=split(mask^part,count-1)
   if(!rest)continue
   const total=routes[part].cost+fixed+rest.total
   if(!best||total<best.total||(total===best.total&&rest.parts.length+1<best.parts.length)){
    best={total,parts:[part,...rest.parts]}
   }
  }
  memo.set(key,best)
  return best
 }
 const plan=split(size-1,vehicles)
 need(plan,'No feasible partition without splitting orders')
 return {total:plan.total,travelCost:plan.total-fixed*plan.parts.length,
  loads:plan.parts.map(mask=>load[mask]),routes:plan.parts.map(mask=>routes[mask].route)}
}
export function pickup({travel,orders,capacity}){
 const k=orders.length
 need(Math.max(...orders)<=capacity,'Every pickup must fit the vehicle')
 const load=totals([...orders,...orders.map(x=>-x)])
 const {size,tour}=tours(travel,2*k,(mask,j)=>j>=k?!!(mask&(1<<(j-k))):load[mask]+orders[j]<=capacity)
 const out=tour(size-1)
 let mask=0
 const loads=out.route.map(node=>{
  if(node)mask|=1<<(node-1)
  return load[mask]
 })
 return {...out,loads}
}
export function orienteer({travel,prizes,service,budget}){
 const n=prizes.length
 need(n===service.length,'Supply one service duration per stop')
 const scores=totals(prizes),work=totals(service),{size,tour}=tours(travel,n)
 let best={time:0,prize:0,route:[0,0]}
 for(let mask=1;mask<size;mask++){
  if(scores[mask]<best.prize||work[mask]>budget)continue
  const {cost,route}=tour(mask),time=cost+work[mask]
  if(time<=budget&&(scores[mask]>best.prize||time<best.time))best={time,prize:scores[mask],route}
 }
 const skipped=prizes.map((_,i)=>i+1).filter(i=>!best.route.includes(i))
 return {...best,skipped}
}
export function noWait({durations}){
 const n=durations.length,m=durations[0].length
 need(durations.every(row=>row.length===m),'Supply the same stages for every job')
 const prefixes=durations.map(row=>{
  const p=[0]
  for(const duration of row)p.push(p.at(-1)+duration)
  return p
 })
 // A job cannot wait between stages. The next job starts late enough
 // that its arrival at every stage is after the prior job's completion.
 const gaps=prefixes.map(u=>prefixes.map(v=>Math.max(...u.slice(1).map((end,i)=>end-v[i]))))
 const {size,finish}=paths(zeros(n),gaps)
 const {order,cost}=finish(size-1,durations.map(sum))
 let clock=0
 const starts=Array(n)
 order.forEach((job,i)=>{
  if(i)clock+=gaps[order[i-1]][job]
  starts[job]=prefixes[job].slice(0,-1).map(v=>clock+v)
 })
 return {order,starts,makespan:cost}
}
export function jobShop({jobs}){
 const n=sum(jobs.map(job=>job.length))
 need(n<=10,'Use at most ten operations across all jobs')
 const ready=zeros(jobs.length),busy=zeros(16),ptr=zeros(jobs.length)
 const starts=jobs.map(j=>zeros(j.length))
 // Enumerate all topological orders of the per-job chains, arranging
 // each operation at its earliest feasible start in a given order.
 const remaining=jobs.map(job=>sum(job.map(op=>op.duration)))
 let best=Infinity,schedule
 function solve(depth,maxtime){
  if(maxtime>=best)return
  if(depth===n){best=maxtime;schedule=starts.map(r=>r.slice());return}
  if(ready.some((t,i)=>t+remaining[i]>=best))return
  for(let j=0;j<jobs.length;j++){
   const k=ptr[j]
   if(k===jobs[j].length)continue
   const {machine,duration}=jobs[j][k],u=ready[j],v=busy[machine]
   const start=Math.max(u,v),finish=start+duration
   if(finish>=best)continue
   busy[machine]=ready[j]=finish;ptr[j]++;starts[j][k]=start;remaining[j]-=duration
   solve(depth+1,Math.max(finish,maxtime))
   busy[machine]=v;ready[j]=u;ptr[j]--;remaining[j]+=duration
  }
 }
 solve(0,0)
 const completions=jobs.map((job,i)=>schedule[i].at(-1)+job.at(-1).duration)
 return {starts:schedule,completions,makespan:best}
}
