// Discrete planning on caller-provided integers only. No live dispatch.
import {kit,record,list,integer,real,nullable,count,sum} from '../schema.mjs'
import {transship,clearance,perishables,roster,duties} from '../logistics-flow.mjs'
import {fleet,pickup,orienteer,noWait,jobShop} from '../logistics-routing.mjs'
import {backups,newsvendor,assembly,replenish,charge} from '../logistics-planning.mjs'
import {replay} from '../logistics-checks.mjs'

const qty=integer(0,100000),pos=integer(1,100000)
const ids=list(count,0,500),rows=list(ids,1,500)
const matrix=n=>list(list(qty,2,n),2,n)
const consecutive=order=>new Set(order).size===order.length
const permutation=(a,n)=>a.length===n&&consecutive(a)&&a.every(i=>i<n)
const dot=(a,b)=>sum(a.map((x,i)=>x*b[i]))
const drive=(route,m)=>sum(route.slice(1).map((j,i)=>m[route[i]][j]))
const tourOK=(r,n)=>r[0]===0&&r.at(-1)===0&&permutation(r.slice(1,-1).map(i=>i-1),n)&&!r.slice(1,-1).includes(0)
const sample=[[0,4,3,8,7],[4,0,2,7,6],[3,2,0,6,5],[8,7,6,0,1],[7,6,5,1,0]]
export function register(add){
 const bind=kit(add,'logistics','Pocket • discrete logistics')
 const op=(id,title,input,out,example,run,description,verify)=>bind(id,title,input,out,example,run,{
  description,verify:(r,a)=>Boolean(verify(r,a)&&replay[id](r,a))
 })
 op('transship','Route supplies through transfer hubs with mandatory lane quantities',
  {balance:list(integer(-100000,100000),2,48),arcs:list(record({from:count,to:count,lower:qty,capacity:pos,cost:qty}),1,180)},
  {shipped:ids,net:list(integer(-100000,100000)),cost:count},
  {balance:[6,2,0,-5,-3],arcs:[{from:0,to:2,lower:0,capacity:6,cost:1},{from:0,to:3,lower:1,capacity:6,cost:6},{from:1,to:2,lower:0,capacity:2,cost:1},{from:2,to:3,lower:0,capacity:5,cost:1},{from:2,to:4,lower:0,capacity:3,cost:1}]},transship,
  'Positive node balances supply stock, negative ones require it. Lane costs are per unit. Parallel directed lanes are allowed. Returns one shipment per lane and the net outbound quantity at each zero-based node.',
  (r,a)=>r.net.every((x,i)=>x===a.balance[i])&&a.arcs.every((e,i)=>r.shipped[i]>=e.lower&&r.shipped[i]<=e.capacity)&&r.cost===dot(r.shipped,a.arcs.map(e=>e.cost)))
 op('clearance','Estimate how many units can reach exits by a deadline',
  {initial:list(qty,1,10),exitRates:list(qty,1,10),horizon:integer(1,12),
   roads:list(record({from:count,to:count,time:pos,rate:pos}),0,40)},
  {cleared:count,remaining:count,totalExitTime:count,departures:rows,exits:rows},
  {initial:[10,0,0],exitRates:[0,0,3],horizon:4,roads:[{from:0,to:1,time:1,rate:3},{from:1,to:2,time:1,rate:2},{from:0,to:2,time:3,rate:2}]},clearance,
  'Discrete simulation for 1 to 500 units. Each road rate limits entries per period. Waiting is allowed at any node. Maximize departures from exits through the horizon inclusive, then minimize total exit time. Rows begin at time zero. No live conditions or operational safety guarantees.',
  (r,a)=>r.cleared+r.remaining===sum(a.initial)&&r.cleared===sum(r.exits.map(sum))&&r.totalExitTime===sum(r.exits.map((row,t)=>sum(row)*t)))
 op('perishables','Source expiring stock for a sequence of daily orders',
  {demand:list(qty,1,24),holding:qty,lots:list(record({units:pos,price:qty,available:qty,expires:qty}),1,32)},
  {allocation:rows,cost:count,buy:ids},
  {demand:[5,4,2],holding:1,lots:[{units:6,price:3,available:0,expires:1},{units:8,price:5,available:0,expires:2},{units:4,price:4,available:1,expires:2}]},perishables,
  'Minimize purchase and daily storage cost while meeting every demand. Use inclusive zero-based lot dates. Pay only for units purchased on their availability date. Allocation rows correspond to lots and columns to days.',
  (r,a)=>a.demand.every((q,j)=>sum(r.allocation.map(row=>row[j]))===q)&&a.lots.every((lot,i)=>r.buy[i]<=lot.units&&r.allocation[i].every((v,j)=>!v||j>=lot.available&&j<=lot.expires)))
 op('roster','Assign individual shifts with availability and mandatory rest',
  {rest:qty,shifts:list(record({start:qty,end:pos}),1,11),workers:list(record({limit:integer(1,11),costs:list(nullable(qty),1,11)}),1,12)},
  {assigned:ids,counts:ids,cost:count},
  {rest:8,shifts:[{start:6,end:14},{start:14,end:22},{start:30,end:38}],workers:[{limit:2,costs:[12,10,10]},{limit:2,costs:[null,15,18]}]},roster,
  'Give a separate cost for each worker and shift, using null for unavailable shifts. Use continuous integer times, including overnight. One person per shift. Returns the cheapest worker indices in shift order.',
  (r,a)=>r.assigned.length===a.shifts.length&&r.counts.every((x,i)=>x<=a.workers[i].limit)&&r.cost===sum(r.assigned.map((w,i)=>a.workers[w].costs[i])))
 op('duties','Chain timetable trips into the fewest vehicles with turnaround',
  {trips:list(record({from:count,to:count,start:qty,end:pos}),1,60),turn:qty,transfer:list(list(nullable(qty),1,32),1,32)},
  {chains:rows,vehicles:count,transferTime:count},
  {trips:[{from:0,to:1,start:0,end:20},{from:0,to:1,start:28,end:45},{from:1,to:0,start:26,end:42}],turn:5,transfer:[[0,3],[3,0]]},duties,
  'Minimize vehicle count, then empty transfer time. The matrix gives station-to-station travel, null for unavailable transfers. Turnaround applies between trips. Chains use zero-based trip positions. No initial or final depot requirement.',
  (r,a)=>r.chains.length===r.vehicles&&permutation(r.chains.flat(),a.trips.length))
 op('fleet','Split unsplittable deliveries into minimum-cost vehicle tours',
  {travel:matrix(12),demand:list(pos,1,11),capacity:pos,vehicles:integer(1,11),fixed:qty},
  {total:count,travelCost:count,loads:ids,routes:rows},
  {travel:sample,demand:[4,3,5,2],capacity:7,vehicles:3,fixed:8},fleet,
  'Use a directed cost matrix with depot zero, then customers in demand order. Vehicles share capacity and fixed cost per used vehicle. Search all feasible partitions and round trips with one vehicle per route.',
  (r,a)=>r.routes.length<=a.vehicles&&r.loads.every(x=>x<=a.capacity)&&sum(r.loads)===sum(a.demand)&&permutation(r.routes.flatMap(row=>row.slice(1,-1).map(i=>i-1)),a.demand.length)&&r.travelCost===sum(r.routes.map(row=>drive(row,a.travel)))&&r.total===r.travelCost+r.routes.length*a.fixed)
 op('pickup','Plan a capacity-limited tour of paired pickups and deliveries',
  {travel:matrix(15),orders:list(pos,1,7),capacity:pos},
  {route:ids,cost:count,loads:ids},
  {travel:sample,orders:[4,5],capacity:7},pickup,
  'A single vehicle starts empty at depot zero. For N orders use pickups 1 through N and corresponding drops N+1 through 2N. Minimize directed travel cost while collecting before dropping each order. Loads include the depot visits.',
  (r,a)=>tourOK(r.route,2*a.orders.length)&&r.loads.every(x=>x<=a.capacity)&&a.orders.every((_,i)=>r.route.indexOf(i+1)<r.route.indexOf(i+1+a.orders.length))&&drive(r.route,a.travel)===r.cost)
 op('orienteer','Choose the highest value visits that fit a round-trip time budget',
  {travel:matrix(15),prizes:list(qty,1,14),service:list(qty,1,14),budget:qty},
  {time:count,prize:count,route:ids,skipped:ids},
  {travel:sample,prizes:[8,5,22,12],service:[2,2,6,2],budget:21},orienteer,
  'Give a directed travel matrix starting with depot zero. Every other stop is optional and earns its prize once. Service consumes time. Ties favor earlier return. Stop indices in the route and skipped list correspond to matrix rows.',
  (r,a)=>r.time<=a.budget&&r.time===drive(r.route,a.travel)+sum(r.route.slice(1,-1).map(i=>a.service[i-1]))&&r.prize===sum(r.route.slice(1,-1).map(i=>a.prizes[i-1])))
 op('no_wait','Sequence a production line where jobs cannot pause between stages',
  {durations:list(list(pos,2,16),1,14)},
  {order:ids,starts:rows,makespan:count},
  {durations:[[4,3,8],[5,2,3],[1,5,2],[6,2,2]]},noWait,
  'Each job visits all machines in column order without waiting. Every machine processes jobs in the same optimized sequence. Returns the minimum finish time and operation starts indexed by original job and stage.',
  (r,a)=>permutation(r.order,a.durations.length)&&r.starts.every((row,j)=>row.every((v,i)=>i===0||v===row[i-1]+a.durations[j][i-1])))
 op('jobshop','Minimize finish time for jobs with different machine sequences',
  {jobs:list(list(record({machine:integer(0,15),duration:pos}),1,10),1,7)},
  {starts:rows,completions:ids,makespan:count},
  {jobs:[[{machine:0,duration:4},{machine:1,duration:3}],[{machine:1,duration:2},{machine:0,duration:5}],[{machine:0,duration:2}]]},jobShop,
  'Supply each job’s operations in order, up to ten total. Each machine runs one operation at a time. Waiting between steps is allowed. Jobs are available at time zero. Returns a start time per operation and completion time per job.',
  (r,a)=>Math.max(...r.completions)===r.makespan&&a.jobs.every((job,j)=>job.every((op,i)=>!i||r.starts[j][i]>=r.starts[j][i-1]+job[i-1].duration)))
 op('backups','Choose minimum-cost backup sites meeting every zone’s response target',
  {sites:list(record({cost:qty,times:list(nullable(qty),1,40)}),1,16),zones:list(record({limit:qty,required:integer(1,16)}),1,40)},
  {open:ids,cost:count,coverage:rows},
  {zones:[{limit:6,required:2},{limit:10,required:1}],sites:[{cost:8,times:[4,9]},{cost:3,times:[6,null]},{cost:4,times:[3,7]}]},backups,
  'Require several distinct in-range sites for each zone. Give fixed opening costs and one response time per zone, null for unreachable. No site throughput limits. Returns selected site indices and eligible sites per zone.',
  (r,a)=>r.cost===sum(r.open.map(i=>a.sites[i].cost))&&r.coverage.every((v,j)=>v.length>=a.zones[j].required))
 op('newsvendor','Choose seasonal stock under weighted demand scenarios',
  {scenarios:list(record({demand:integer(0,10000),weight:integer(1,1000)}),1,100),price:qty,unit:qty,salvage:qty,shortage:qty,capacity:integer(0,10000)},
  {order:count,expectedProfit:real,expectedLost:real,expectedSurplus:real,serviceProbability:real},
  {scenarios:[{demand:100,weight:2},{demand:150,weight:5},{demand:230,weight:1}],price:15,unit:7,salvage:2,shortage:3,capacity:190},newsvendor,
  'Choose one order before seeing demand. Use integer amounts per unit for selling price, cost, residual value and extra penalty per unmet sale. Service probability is the weighted share of scenarios filled completely. Ties favor less stock.',
  (r,a)=>r.order<=a.capacity&&r.serviceProbability>=0&&r.serviceProbability<=1)
 op('assembly','Balance assembly tasks across workstations with precedence limits',
  {tasks:list(record({duration:pos,after:list(count,0,15)}),1,16),cycle:pos},
  {stations:count,assignments:rows,idle:ids},
  {tasks:[{duration:4,after:[]},{duration:6,after:[]},{duration:3,after:[0]},{duration:4,after:[1,2]}],cycle:10},assembly,
  'Minimize sequential station count under a common cycle time. Supply zero-based predecessor indices per task. A predecessor may run earlier at the same station. Assignments are in processing order. Idle time is per cycle.',
  (r,a)=>permutation(r.assignments.flat(),a.tasks.length)&&r.stations===r.assignments.length&&sum(r.idle)+sum(a.tasks.map(t=>t.duration))===a.cycle*r.stations)
 op('replenish','Split an exact purchase across quantity discounts and vendor minimums',
  {vendors:list(record({fee:qty,bands:list(record({minimum:pos,maximum:pos,price:qty}),1,12)}),1,32),demand:integer(1,5000)},
  {orders:ids,total:count,costs:ids},
  {vendors:[{fee:10,bands:[{minimum:1,maximum:4,price:8},{minimum:5,maximum:10,price:5}]},{fee:2,bands:[{minimum:3,maximum:6,price:6}]}],demand:12},replenish,
  'Each vendor can be skipped or used once. Its fixed fee applies once and its qualifying band price applies to every ordered unit. Nonoverlapping inclusive bands may leave gaps. All amounts share one integer unit. Produces a plan only.',
  (r,a)=>sum(r.orders)===a.demand&&sum(r.costs)===r.total)
 op('charge','Minimize charging time on a fixed itinerary with limited top-ups',
  {legs:list(pos,1,60),stops:list(record({limit:qty,duration:pos,setup:qty}),1,60),capacity:integer(1,250),initial:qty,reserve:qty},
  {levels:ids,add:ids,time:count},
  {legs:[3,5,6],stops:[{limit:2,duration:5,setup:2},{limit:9,duration:1,setup:3},{limit:8,duration:4,setup:2}],capacity:10,initial:6,reserve:2},charge,
  'Use integer energy units. At each stop before a leg, supply maximum added units, time per unit and setup time if charging. Reserve applies on final arrival. Levels are before each stop plus final energy. Uses fixed consumption and charging rates.',
  (r,a)=>r.levels[0]===a.initial&&r.levels.at(-1)>=a.reserve&&r.add.every((v,i)=>v<=a.stops[i].limit&&r.levels[i]+v<=a.capacity&&r.levels[i]+v-a.legs[i]===r.levels[i+1]))
}
