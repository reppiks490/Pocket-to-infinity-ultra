import {requireInput as need,sum} from './schema.mjs'
// Minimum fixed cost subject to at least k independent in-range sites.
// Unlimited site throughput. This model checks coverage, not assignment cost.
export function backups({sites,zones}){
 const n=sites.length
 need(sites.every(s=>s.times.length===zones.length),'Supply travel times to all zones in each site row')
 const masks=zones.map(({limit},j)=>sites.reduce((mask,s,i)=>s.times[j]!==null&&s.times[j]<=limit?mask|(1<<i):mask,0))
 const cardinality=new Uint8Array(1<<n),costs=new Float64Array(1<<n)
 let best=Infinity,selected=0
 for(let mask=1;mask<1<<n;mask++){
  const prev=mask&(mask-1)
  cardinality[mask]=cardinality[prev]+1
  const cost=costs[mask]=costs[prev]+sites[31-Math.clz32(mask&-mask)].cost
  if(cost>best||cost===best&&cardinality[mask]>=cardinality[selected])continue
  if(masks.every((available,j)=>cardinality[mask&available]>=zones[j].required)){
   best=cost;selected=mask
  }
 }
 need(selected,'Not enough independent sites within one or more time limits')
 const open=sites.map((_,i)=>i).filter(i=>selected&(1<<i))
 return {open,cost:best,coverage:masks.map(mask=>open.filter(i=>mask&(1<<i)))}
}
export function newsvendor({scenarios,price,unit,salvage,shortage,capacity}){
 need(salvage<=unit&&price>=unit,'Use salvage at or below unit cost and selling price at or above cost')
 const weight=sum(scenarios.map(s=>s.weight))
 // The expected profit is piecewise linear. Integer endpoints and distinct
 // demands therefore contain an optimum, even at capacity or on a tie.
 const quantities=new Set([0,capacity,...scenarios.map(s=>Math.min(s.demand,capacity))])
 let best
 for(const order of quantities){
  let profit=0,lost=0,surplus=0,covered=0
  for(const s of scenarios){
   const sold=Math.min(order,s.demand),miss=s.demand-sold,excess=order-sold
   profit+=s.weight*(price*sold-unit*order+salvage*excess-shortage*miss)
   lost+=s.weight*miss;surplus+=s.weight*excess
   if(!miss)covered+=s.weight
  }
  if(!best||profit>best.profit||profit===best.profit&&order<best.order)best={order,profit,lost,surplus,covered}
 }
 return {order:best.order,expectedProfit:best.profit/weight,expectedLost:best.lost/weight,
  expectedSurplus:best.surplus/weight,serviceProbability:best.covered/weight}
}
export function assembly({tasks,cycle}){
 const n=tasks.length
 const requires=tasks.map(({duration,after},i)=>{
  need(duration<=cycle,'Each indivisible task must fit a workstation cycle')
  need(after.every(j=>j<n&&j!==i)&&new Set(after).size===after.length,'Check predecessor indices')
  return after.reduce((mask,k)=>mask|(1<<k),0)
 })
 // For a given set of completed tasks, fewer stations dominates any
 // higher count. At equal count the smaller final workload dominates.
 const dp=Array(1<<n).fill(null)
 dp[0]={stations:1,load:0}
 for(let mask=0;mask<dp.length;mask++){
  const state=dp[mask]
  if(!state)continue
  for(let i=0;i<n;i++){
   const bit=1<<i
   if(mask&bit||requires[i]&~mask)continue
   const d=tasks[i].duration,overflow=state.load+d>cycle
   const stations=state.stations+Number(overflow),load=overflow?d:state.load+d
   const dest=mask|bit,old=dp[dest]
   if(!old||stations<old.stations||stations===old.stations&&load<old.load){
    dp[dest]={stations,load,i}
   }
  }
 }
 const answer=dp.at(-1)
 need(answer,'Cyclic task dependencies are infeasible')
 const assignments=Array.from({length:answer.stations},()=>[])
 for(let mask=dp.length-1;mask;){
  const {stations,i}=dp[mask]
  assignments[stations-1].unshift(i)
  mask^=1<<i
 }
 return {stations:answer.stations,assignments,idle:assignments.map(row=>cycle-sum(row.map(i=>tasks[i].duration)))}
}
export function replenish({vendors,demand}){
 // Compare discrete buying bands by prefix minima on the previous row.
 // A vendor charges one fixed fee and the qualifying price on all units.
 let dp=Array(demand+1).fill(Infinity)
 dp[0]=0
 const chosen=[]
 for(const {bands,fee} of vendors){
  const next=dp.slice(),take=Array(demand+1).fill(0)
  let last=0
  for(const {minimum,maximum,price} of bands){
   need(minimum>last&&maximum>=minimum,'List nonoverlapping quantity bands in ascending order')
   last=maximum
   // Minimize dp[k] + (q-k)*price over admissible previous totals k.
   const deque=[]
   let head=0
   for(let q=minimum;q<=demand;q++){
    const k=q-minimum,score=dp[k]-k*price
    while(deque.length>head&&deque.at(-1).score>=score)deque.pop()
    deque.push({k,score})
    while(deque[head].k<q-maximum)head++
    const cost=deque[head].score+q*price+fee
    if(cost<next[q]){next[q]=cost;take[q]=q-deque[head].k}
   }
  }
  chosen.push(take);dp=next
 }
 need(Number.isFinite(dp[demand]),'No combination of acceptable order bands meets demand exactly')
 const orders=vendors.map(()=>0)
 for(let i=vendors.length-1,q=demand;i>=0;i--){orders[i]=chosen[i][q];q-=orders[i]}
 return {orders,total:dp[demand],costs:orders.map((q,i)=>q?vendors[i].fee+q*vendors[i].bands.find(b=>q>=b.minimum&&q<=b.maximum).price:0)}
}
export function charge({legs,stops,capacity,initial,reserve}){
 need(legs.length===stops.length,'Provide one stop before every leg')
 need(initial<=capacity&&reserve<=capacity&&legs.every(v=>v<=capacity),'Check energy limits against vehicle capacity')
 let costs=Array(capacity+1).fill(Infinity)
 costs[initial]=0
 const traces=[]
 for(let i=0;i<legs.length;i++){
  const next=Array(capacity+1).fill(Infinity),prev=Array(capacity+1)
  const {limit,duration,setup}=stops[i]
  for(let level=0;level<=capacity;level++){
   if(!Number.isFinite(costs[level]))continue
   for(let add=Math.max(0,legs[i]-level);add<=Math.min(capacity-level,limit);add++){
    const after=level+add-legs[i]
    const target=costs[level]+(add===0?0:setup+duration*add)
    if(target<next[after]){next[after]=target;prev[after]=level}
   }
  }
  costs=next;traces.push(prev)
 }
 const time=Math.min(...costs.slice(reserve))
 need(Number.isFinite(time),'No charging schedule reaches the destination with the specified reserve')
 let level=costs.indexOf(time,reserve)
 const levels=[level],add=[]
 for(let i=legs.length-1;i>=0;i--){
  const from=traces[i][level]
  add.unshift(level+legs[i]-from);levels.unshift(from)
  level=from
 }
 return {levels,add,time}
}
