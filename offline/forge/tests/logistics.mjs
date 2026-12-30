import {register} from '../packs/logistics.mjs'
export default async function({test,run,rejects,assert,near}){
 const arc=(from,to,cost,lower=0)=>({from,to,cost,capacity:2,lower})
 // The first cheapest pairing has to be rerouted after hitting capacity.
 const flow={balance:[2,2,-2,-2],arcs:[arc(0,2,1),arc(0,3,2),arc(1,2,2),arc(1,3,9)]}
 await test('logistics.transship',flow,{shipped:[0,2,2,0],net:flow.balance,cost:8},{...flow,balance:[2,3,-2,-2]})
 const mandatory=await run('logistics.transship',{...flow,arcs:[arc(0,2,1,1),...flow.arcs.slice(1)]})
 assert.deepEqual(mandatory.result.shipped,[1,1,1,1]);assert.equal(mandatory.result.cost,14)
 await rejects('logistics.transship',{...flow,arcs:flow.arcs.slice(0,2)})
 const jam={initial:[6,0],exitRates:[0,1],roads:[{from:0,to:1,time:2,rate:3}],horizon:4}
 await test('logistics.clearance',jam,r=>{
  assert.equal(r.cleared,3);assert.equal(r.remaining,3);assert.equal(r.totalExitTime,9)
  assert.deepEqual(r.exits.map(row=>row[1]),[0,0,1,1,1])
 },{...jam,initial:[501,0]})
 const box={demand:[2,2,1],holding:2,lots:[{available:0,expires:1,units:4,price:1},{available:1,expires:2,units:3,price:2}]}
 await test('logistics.perishables',box,{cost:10,buy:[2,3],allocation:[[2,0,0],[0,2,1]]},{...box,demand:[2,1,4]})
 const roster={shifts:[{start:1,end:2},{start:3,end:4},{start:5,end:6}],rest:2,workers:[{costs:[2,1,3],limit:2},{costs:[null,4,2],limit:2}]}
 await test('logistics.roster',roster,{cost:9,assigned:[0,1,0],counts:[2,1]},{...roster,rest:4})
 const timetable={trips:[{from:1,to:0,start:7,end:8},{from:0,to:1,start:1,end:4},{from:0,to:1,start:8,end:9}],transfer:[[0,1],[3,0]],turn:1}
 await test('logistics.duties',timetable,r=>{
  assert.equal(r.vehicles,2);assert.equal(r.transferTime,0);assert.deepEqual(r.chains,[[1,0],[2]])
 },{...timetable,transfer:[[0],[3,0]]})
 const travel=[[0,1,2,3,4],[1,0,1,2,3],[2,1,0,1,2],[3,2,1,0,1],[4,3,2,1,0]]
 const fleet={travel,demand:[2,2,2,2],capacity:4,vehicles:2,fixed:7}
 await test('logistics.fleet',fleet,r=>{
  assert.equal(r.total,26);assert.equal(r.travelCost,12);assert.deepEqual(r.loads,[4,4])
 },{...fleet,capacity:3})
 await rejects('logistics.fleet',{...fleet,demand:[3,3,3,1],capacity:5})
 const pair={travel,orders:[3,3],capacity:4}
 await test('logistics.pickup',pair,r=>{
  assert.equal(r.cost,10);assert.deepEqual(r.route,[0,1,3,2,4,0]);assert.deepEqual(r.loads,[0,3,0,3,0,0])
 },{...pair,orders:[3,5]})
 const visits={travel,prizes:[4,5,0,6],service:[1,1,2,1],budget:9}
 await test('logistics.orienteer',visits,r=>{
  assert.equal(r.time,6);assert.equal(r.prize,9);assert.deepEqual(r.skipped,[3,4])
 },{...visits,travel:travel.slice(1)})
 const line={durations:[[3,7],[6,1]]}
 await test('logistics.no_wait',line,{order:[0,1],starts:[[0,3],[4,10]],makespan:11},{durations:[[3,7],[6,1,2]]})
 const cell={jobs:[[{machine:0,duration:2},{machine:1,duration:3}],[{machine:1,duration:4},{machine:0,duration:1}]]}
 await test('logistics.jobshop',cell,{starts:[[0,4],[0,4]],completions:[7,5],makespan:7},{jobs:[...cell.jobs,...cell.jobs,...cell.jobs]})
 const cover={zones:[{required:2,limit:4}],sites:[{cost:1,times:[null]},{cost:7,times:[2]},{cost:4,times:[4]},{cost:3,times:[3]}]}
 await test('logistics.backups',cover,{open:[2,3],coverage:[[2,3]],cost:7},{...cover,zones:[{required:2,limit:2}]})
 const seasonal={scenarios:[{demand:1,weight:1},{demand:5,weight:2}],unit:4,price:10,salvage:2,shortage:1,capacity:4}
 await test('logistics.newsvendor',seasonal,r=>{
  near(r.expectedProfit,(0+2*23)/3);near(r.expectedLost,2/3);near(r.expectedSurplus,1)
  near(r.serviceProbability,1/3);assert.equal(r.order,4)
 },{...seasonal,salvage:5})
 const assembly={tasks:[{duration:4,after:[1]},{duration:2,after:[]},{duration:3,after:[0]}],cycle:6}
 await test('logistics.assembly',assembly,{stations:2,assignments:[[1,0],[2]],idle:[0,3]},{...assembly,tasks:[{duration:1,after:[1]},{duration:2,after:[0]}]})
 const order={demand:9,vendors:[{fee:2,bands:[{minimum:2,maximum:4,price:12},{minimum:6,maximum:8,price:3}]},{fee:5,bands:[{minimum:2,maximum:10,price:7}]}]}
 await test('logistics.replenish',order,{orders:[7,2],costs:[23,19],total:42},{...order,demand:1})
 const battery={legs:[4,3],initial:2,capacity:6,reserve:1,stops:[{limit:5,duration:1,setup:4},{limit:5,duration:3,setup:1}]}
 await test('logistics.charge',battery,{levels:[2,2,1],add:[4,2],time:15},{...battery,reserve:6})
 // Corrupt individual witness fields while preserving their JSON types.
 // The postconditions must detect impossible records even if a later
 // implementation regresses without changing the shape of the output.
 const mutate={
  transship:r=>r.shipped[0]++,clearance:r=>r.departures[0][0]+=500,
  perishables:r=>r.cost++,roster:r=>r.assigned[0]=1,
  duties:r=>r.transferTime++,fleet:r=>r.routes[0][0]=1,
  pickup:r=>r.loads[0]++,orienteer:r=>r.skipped.push(0),
  no_wait:r=>r.makespan++,jobshop:r=>r.starts[0][0]++,
  backups:r=>r.coverage[0].push(r.coverage[0][0]),newsvendor:r=>r.expectedLost++,
  assembly:r=>r.idle[0]++,replenish:r=>r.costs[0]++,charge:r=>r.time++
 }
 const definitions=[]
 register(t=>definitions.push(t))
 for(const t of definitions){
  const value=(await run(t.id,t.example)).result
  assert.equal(t.verify(value,t.example),true,t.id+' original result')
  mutate[t.id.split('.')[1]](value)
  assert.equal(t.verify(value,t.example),false,t.id+' tampered result')
 }
}
