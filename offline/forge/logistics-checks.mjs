// Replay the returned plan against the input constraints. These check
// feasibility and accounting. Independent small cases check optimality.
import {sum} from './schema.mjs'
const every=(n,f)=>Array.from({length:n},(_,i)=>i).every(f)
const compatible=(slots,rest=0)=>{
 const sorted=slots.slice().sort((a,b)=>a.start-b.start)
 return sorted.every((s,i)=>!i||s.start>=sorted[i-1].end+rest)
}
export const replay={
 transship(r,a){
  const net=a.balance.map(()=>0)
  a.arcs.forEach(({from,to},i)=>{net[from]+=r.shipped[i];net[to]-=r.shipped[i]})
  return net.every((n,i)=>n===a.balance[i])
 },
 clearance(r,a){
  const stock=a.initial.slice()
  if(r.exits.length!==a.horizon+1||r.departures.length!==r.exits.length)return false
  for(let t=0;t<=a.horizon;t++){
   const row=r.departures[t]
   if(row.length!==a.roads.length||r.exits[t].length!==stock.length)return false
   for(const [j,road] of a.roads.entries()){
    if(row[j]>road.rate||row[j]&&t+road.time>a.horizon)return false
    if(t>=road.time)stock[road.to]+=r.departures[t-road.time][j]
    stock[road.from]-=row[j]
   }
   for(let i=0;i<stock.length;i++){
    stock[i]-=r.exits[t][i]
    if(r.exits[t][i]>a.exitRates[i]||stock[i]<0)return false
   }
  }
  return sum(stock)===r.remaining
 },
 perishables(r,a){
  const costs=a.lots.map((lot,i)=>sum(r.allocation[i].map((q,j)=>q*(lot.price+(j-lot.available)*a.holding))))
  return r.cost===sum(costs)&&a.lots.every((_,i)=>r.buy[i]===sum(r.allocation[i]))
 },
 roster(r,a){
  if(r.assigned.some((w,i)=>a.workers[w].costs[i]===null))return false
  return a.workers.every((_,i)=>{
   const shifts=a.shifts.filter((s,j)=>r.assigned[j]===i)
   return shifts.length===r.counts[i]&&compatible(shifts,a.rest)
  })
 },
 duties(r,a){
  let total=0
  for(const row of r.chains)for(let j=1;j<row.length;j++){
   const u=a.trips[row[j-1]],v=a.trips[row[j]],duration=a.transfer[u.to][v.from]
   if(duration===null||u.end+duration+a.turn>v.start)return false
   total+=duration
  }
  return total===r.transferTime
 },
 fleet(r,a){
  return r.routes.every((row,i)=>row[0]===0&&row.at(-1)===0&&row.length>=3&&sum(row.slice(1,-1).map(j=>a.demand[j-1]))===r.loads[i])
 },
 pickup(r,a){
  const n=a.orders.length
  let load=0
  return r.route.every((j,i)=>{
   if(j)load+=j>n?-a.orders[j-n-1]:a.orders[j-1]
   return load===r.loads[i]
  })
 },
 orienteer(r,a){
  const all=r.route.slice(1,-1).concat(r.skipped)
  return r.route[0]===0&&r.route.at(-1)===0&&all.length===a.prizes.length&&every(a.prizes.length,i=>all.includes(i+1))
 },
 no_wait(r,a){
  const last=r.order.at(-1)
  return r.makespan===r.starts[last].at(-1)+a.durations[last].at(-1)&&r.order.every((j,i)=>{
   const prev=r.order[i-1]
   return !i||r.starts[j].every((v,m)=>v>=r.starts[prev][m]+a.durations[prev][m])
  })
 },
 jobshop(r,a){
  const machines=Array.from({length:16},()=>[])
  for(const [i,job] of a.jobs.entries()){
   if(r.starts[i].length!==job.length)return false
   job.forEach(({machine,duration},j)=>{
    const start=r.starts[i][j]
    machines[machine].push({start,end:start+duration})
   })
   if(r.starts[i].at(-1)+job.at(-1).duration!==r.completions[i])return false
  }
  return machines.every(slots=>compatible(slots))
 },
 backups(r,a){
  return new Set(r.open).size===r.open.length&&a.zones.every((zone,j)=>{
   const cover=r.coverage[j]
   return new Set(cover).size===cover.length&&cover.every(i=>r.open.includes(i)&&a.sites[i].times[j]!==null&&a.sites[i].times[j]<=zone.limit)
  })
 },
 newsvendor(r,a){
  const weight=sum(a.scenarios.map(s=>s.weight))
  const lost=sum(a.scenarios.map(s=>s.weight*Math.max(0,s.demand-r.order)))
  const surplus=sum(a.scenarios.map(s=>s.weight*Math.max(0,r.order-s.demand)))
  const profit=weight*r.order*(a.price-a.unit)-surplus*(a.price-a.salvage)-lost*a.shortage
  return profit/weight===r.expectedProfit&&lost/weight===r.expectedLost&&surplus/weight===r.expectedSurplus
 },
 assembly(r,a){
  const seen=new Set()
  for(const [j,row] of r.assignments.entries()){
   if(sum(row.map(i=>a.tasks[i].duration))+r.idle[j]!==a.cycle)return false
   for(const i of row){
    if(a.tasks[i].after.some(p=>!seen.has(p)))return false
    seen.add(i)
   }
  }
  return true
 },
 replenish(r,a){
  return a.vendors.every(({bands,fee},i)=>{
   const q=r.orders[i]
   if(!q)return r.costs[i]===0
   const band=bands.find(b=>q>=b.minimum&&q<=b.maximum)
   return band&&q*band.price+fee===r.costs[i]
  })
 },
 charge(r,a){
  return r.add.length===a.stops.length&&r.time===sum(r.add.map((x,i)=>x?a.stops[i].setup+x*a.stops[i].duration:0))
 }
}
