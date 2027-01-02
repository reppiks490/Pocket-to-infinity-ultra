// Integer min-cost network solver with an explicit reverse arc for each edge.
// All original costs are nonnegative. Distances become feasible potentials
// after each augmentation so a dense Dijkstra scan works on residual arcs.
import {requireInput as need,sum} from './schema.mjs'
const zeros=n=>Array(n).fill(0)
function network(n){
 const graph=Array.from({length:n},()=>[])
 function edge(u,v,capacity,cost){
  const a={to:v,left:capacity,cost},b={to:u,left:0,cost:-cost}
  a.back=b;b.back=a
  graph[u].push(a);graph[v].push(b)
  return ()=>b.left
 }
 function route(start,finish,limit){
  const potential=zeros(n)
  let flow=0,cost=0,steps=0
  while(flow<limit){
   need(++steps<=1500,'Flow requires more than 1,500 augmentations. Reduce the network.')
   const distance=Array(n).fill(Infinity),done=zeros(n),prev=Array(n)
   distance[start]=0
   for(;;){
    let u=-1
    for(let i=0;i<n;i++)if(!done[i]&&distance[i]<(u<0?Infinity:distance[u]))u=i
    if(u<0)break
    done[u]=1
    for(const e of graph[u])if(e.left){
     const v=e.to,alt=distance[u]+e.cost+potential[u]-potential[v]
     if(alt<distance[v]){prev[v]=e;distance[v]=alt}
    }
   }
   if(!prev[finish])break
   for(let i=0;i<n;i++)if(done[i])potential[i]+=distance[i]
   let qty=limit-flow
   for(let i=finish;i!==start;i=prev[i].back.to)qty=Math.min(qty,prev[i].left)
   for(let i=finish;i!==start;i=prev[i].back.to){
    const e=prev[i]
    e.left-=qty;e.back.left+=qty;cost+=qty*e.cost
   }
   flow+=qty
  }
  return {flow,cost}
 }
 return {edge,route}
}
export function transship({balance,arcs}){
 const n=balance.length,remaining=balance.slice(),{edge,route}=network(n+2)
 need(sum(balance)===0,'Supplies and demands must balance exactly')
 let fixed=0
 const reads=arcs.map(({from,to,capacity,lower,cost})=>{
  need(from<n&&to<n&&from!==to&&lower<=capacity,'Check endpoints and minimum lane quantities')
  remaining[from]-=lower; remaining[to]+=lower;fixed+=lower*cost
  return edge(from,to,capacity-lower,cost)
 })
 let total=0
 remaining.forEach((b,i)=>{
  if(b>0){edge(n,i,b,0);total+=b}
  if(b<0)edge(i,n+1,-b,0)
 })
 const plan=route(n,n+1,total)
 need(plan.flow===total,'Lane restrictions prevent the required balances')
 const shipped=reads.map((r,i)=>r()+arcs[i].lower)
 const net=zeros(n)
 arcs.forEach(({from,to},i)=>{net[from]+=shipped[i];net[to]-=shipped[i]})
 return {shipped,net,cost:plan.cost+fixed}
}
export function clearance({initial,roads,exitRates,horizon}){
 const n=initial.length,start=n*(horizon+1),end=start+1,{edge,route}=network(end+1)
 need(n===exitRates.length&&sum(exitRates)>0,'Specify an exit rate for each node and at least one exit')
 const total=sum(initial)
 need(total>0&&total<=500,'Model 1 to 500 units')
 for(const r of roads)need(r.from<n&&r.to<n&&r.from!==r.to,'Use distinct endpoints within the network')
 const exits=[],loads=[]
 initial.forEach((v,i)=>edge(start,i,v,0))
 for(let t=0;t<=horizon;t++){
  const row=[]
  for(let i=0;i<n;i++){
   if(t<horizon)edge(t*n+i,(t+1)*n+i,total,0)
   row.push(edge(t*n+i,end,exitRates[i],t))
  }
  exits.push(row)
  loads.push(roads.map(r=>t+r.time<=horizon?edge(t*n+r.from,(t+r.time)*n+r.to,r.rate,0):()=>0))
 }
 const {flow,cost}=route(start,end,total)
 return {cleared:flow,remaining:total-flow,totalExitTime:cost,
  departures:loads.map(row=>row.map(r=>r())),exits:exits.map(row=>row.map(r=>r()))}
}
export function perishables({demand,lots,holding}){
 const m=lots.length,n=demand.length,start=n+m,{edge,route}=network(start+2)
 demand.forEach((q,j)=>edge(m+j,start+1,q,0))
 const lanes=lots.map(({available,expires,units,price},i)=>{
  need(available<=expires&&available<n,'Use valid inclusive availability windows')
  edge(start,i,units,price)
  return demand.map((q,j)=>j>=available&&j<=expires?edge(i,j+m,q,holding*(j-available)):()=>0)
 })
 const {flow,cost}=route(start,start+1,sum(demand))
 need(flow===sum(demand),'Demand exceeds usable stock before expiry')
 const allocation=lanes.map(row=>row.map(f=>f()))
 return {allocation,cost,buy:allocation.map(sum)}
}
export function roster({shifts,workers,rest}){
 const n=shifts.length,m=1<<n
 need(shifts.every(s=>s.end>s.start),'Every shift must have positive duration')
 // Each worker contributes a compatible subset. The bitmask DP retains
 // the cheapest complete staff assignment for every subset seen so far.
 let dp=new Map([[0,{cost:0,assigned:[]}]])
 for(const [w,worker] of workers.entries()){
  const {costs,limit}=worker
  need(costs.length===n,'Supply one worker cost or null per shift')
  const feasible=Array(m).fill(null)
  feasible[0]=0
  for(let mask=1;mask<m;mask++){
   const bit=mask&-mask,i=31-Math.clz32(bit),prev=mask^bit
   if(costs[i]===null||feasible[prev]===null)continue
   const a=shifts[i]
   let clash=false,count=1
   for(let j=0;j<n;j++)if(prev&(1<<j)){
    const b=shifts[j]
    if(++count>limit||!(a.end+rest<=b.start||b.end+rest<=a.start)){clash=true;break}
   }
   if(!clash)feasible[mask]=feasible[prev]+costs[i]
  }
  const next=new Map(dp)
  for(const [used,plan] of dp){
   const free=(m-1)^used
   for(let take=free;take;take=(take-1)&free)if(feasible[take]!==null){
    const cost=plan.cost+feasible[take],mask=used|take
    if(next.has(mask)&&next.get(mask).cost<=cost)continue
    const assigned=plan.assigned.slice()
    for(let i=0;i<n;i++)if(take&(1<<i))assigned[i]=w
    next.set(mask,{cost,assigned})
   }
  }
  dp=next
 }
 const answer=dp.get(m-1)
 need(answer,'No complete roster respects availability, rest and shift counts')
 return {...answer,counts:workers.map((_,i)=>answer.assigned.filter(v=>v===i).length)}
}

export function duties({trips,transfer,turn}){
 const m=transfer.length,n=trips.length
 need(transfer.every((r,i)=>r.length===m&&r[i]===0),'Transfer times must form a square matrix with zero diagonal')
 need(trips.every(t=>t.to<m&&t.from<m&&t.end>t.start),'Every trip requires valid stations and positive duration')
 const {edge,route}=network(n*2+2),start=n*2,end=start+1
 // Pair successive scheduled trips as a bipartite matching. Positive
 // durations prevent cycles, even when transfer and turnaround are zero.
 for(let i=0;i<n;i++){edge(start,i,1,0);edge(n+i,end,1,0)}
 const links=[]
 trips.forEach((a,i)=>trips.forEach((b,j)=>{
  const time=transfer[a.to][b.from]
  if(time!==null&&a.end+turn+time<=b.start)links.push({i,j,read:edge(i,n+j,1,time)})
 }))
 const {cost,flow}=route(start,end,n)
 const next=Array(n).fill(-1),prev=Array(n).fill(-1)
 for(const {i,j,read} of links)if(read()){next[i]=j;prev[j]=i}
 const chains=[]
 for(let i=0;i<n;i++)if(prev[i]<0){
  const duty=[]
  for(let j=i;j>=0;j=next[j])duty.push(j)
  chains.push(duty)
 }
 return {chains,vehicles:n-flow,transferTime:cost}
}
