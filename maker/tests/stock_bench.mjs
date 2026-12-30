// Compare single-length stock plans on deterministic synthetic orders.
// Usage from the repository root: node maker/tests/stock_bench.mjs [--check]
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFileSync} from 'node:fs'
import {performance} from 'node:perf_hooks'
import {execute,catalog} from '../engine.mjs'
import {validate} from '../schema.mjs'

const {input,output}=catalog.find(t=>t.id==='shop.bars')
const seed=170115, reuseMm=300
let state=seed
const random=n=>((state=(Math.imul(1664525,state)+1013904223)>>>0)%n)
const sum=(a,f=x=>x)=>a.reduce((n,x)=>n+f(x),0)
const hash=x=>createHash('sha256').update(JSON.stringify(x)).digest('hex')
const mm=x=>x/1000
function um(x){
  const y=Math.round(x*1000)
  assert.ok(Math.abs(y-x*1000)<1e-6,'More than three decimal places')
  return y
}
function expand(a){
  return a.pieces.flatMap(({name,length,quantity})=>
    Array.from({length:quantity},(_,i)=>({name,length,copy:i+1})))
}
const orders=[]
function order(id,family,length,trim,kerf,cents,lines){
  const pieces=lines.map(([name,length,quantity])=>({name,length,quantity}))
  orders.push({id,family,cents,request:{length,trim,kerf,pieces}})
}
// Three examples with predictable edge behavior and an adversarial case
// adapted from tests/shop.mjs to fit 3 m stock with positive trim and kerf.
order('kit','fixed',3000,5,3.2,3545,[['Long rail',1770,6],['Cross rail',1216,6]])
order('uniform','fixed',2400,4,2,2215,[['Shelf stop',596.5,12]])
order('already paired','fixed',3000,5,3.2,3545,
  Array.from({length:12},(_,i)=>['Rail '+(i+1),i%2?1216:1770,1]))
order('search limit','fixed',3000,1.5,3,3545,
  [72,21,36,27,36,20,25,19,34,44,50,64,35,20,57,70,25,19,71,59,18,47,29,23,71]
    .map((n,i)=>['Bracket '+(i+1),n*30-3,1]))
// Each order consumes its own stock. No output of one run changes later jobs.
for(let j=0;j<16;j++){
  const lines=Array.from({length:3+j%2},(_,i)=>['Trim '+(i+1),150+random(1701),1+random(3)])
  order('fixtures '+(j+1),'small',2400,4,2,2215,lines)
}
for(let j=0;j<12;j++){
  const lines=Array.from({length:6+j%3},(_,i)=>['Rail '+(i+1),250+random(1951)+random(4)/4,2+random(4)])
  order('rack '+(j+1),'mixed',3000,5,3.2,3545,lines)
}
for(let j=0;j<6;j++){
  const lines=Array.from({length:12},(_,i)=>['Section '+(i+1),400+random(4201),4+random(5)])
  order('batch '+(j+1),'bulk',6000,8,3.5,5990,lines)
}

function greedy(request,sorted){
  const {length,trim,kerf,pieces}=validate(input,request)
  const list=expand(request),lim=um(length)-um(trim),saw=um(kerf),start=um(trim)
  assert.ok(list.length<=96&&new Set(pieces.map(p=>p.name)).size===pieces.length)
  if(sorted)list.sort((a,b)=>b.length-a.length)
  const bars=[]
  for(const item of list){
    const size=um(item.length)
    assert.ok(start+size<=lim,'Cut too long')
    const fit=b=>b.next+size<=lim
    let bar=sorted?bars.find(fit):bars.at(-1)
    if(!bar||!fit(bar)){bar={cuts:[],next:start};bars.push(bar)}
    bar.cuts.push({...item,start:mm(bar.next)})
    bar.next+=size+saw
  }
  const planned=bars.map(({cuts,next})=>({cuts,offcut:mm(lim-next+saw)}))
  return validate(output,{bars:planned,count:bars.length,proven:false,lowerBound:1,
    kerfLoss:kerf*(list.length-bars.length),utilization:sum(list,p=>p.length)/(length*bars.length)})
}
const solvers={nextFit:q=>greedy(q,false),firstFitDecreasing:q=>greedy(q,true),maker:q=>execute('shop.bars',q)}
const methods=Object.keys(solvers)

// For small jobs, consider every ordering via subset dynamic programming.
// With the same number of open bars, a smaller last load dominates. A state
// using fewer bars can start a fresh bar if its last bar is too full.
function optimum(a){
  const cuts=expand(a).map(x=>um(x.length))
  if(cuts.length>12)return null
  const k=um(a.kerf),capacity=um(a.length)-2*um(a.trim)
  const dp=[{count:0,last:0}]
  for(let set=1;set<(1<<cuts.length);set++){
    let best={count:Infinity,last:Infinity}
    for(let i=0;i<cuts.length;i++)if(set&(1<<i)){
      const p=dp[set^(1<<i)]
      const fits=p.count&&p.last+k+cuts[i]<=capacity
      const n=fits?p.count:p.count+1
      const last=fits?p.last+k+cuts[i]:cuts[i]
      if(n<best.count||n===best.count&&last<best.last)best={count:n,last}
    }
    dp.push(best)
  }
  return dp.at(-1).count
}

// Independent accounting using integer micrometres and exact piece identities.
// Never score missing, repeated or overlapping cuts.
function verify(order,r){
  const a=order.request,k=um(a.kerf),trim=um(a.trim),length=um(a.length)
  const pieces=expand(a),expected=new Map(pieces.map(p=>[JSON.stringify([p.name,p.copy]),um(p.length)]))
  let salvage=0,offcuts=0
  assert.equal(r.bars.length,r.count)
  for(const b of r.bars){
    assert.ok(b.cuts.length)
    let cursor=trim
    for(const [i,c] of b.cuts.entries()){
      const id=JSON.stringify([c.name,c.copy])
      assert.equal(expected.get(id),um(c.length))
      expected.delete(id)
      if(i)cursor+=k
      assert.equal(um(c.start),cursor)
      cursor+=um(c.length)
      assert.ok(cursor<=length-trim)
    }
    const left=length-trim-cursor
    assert.equal(um(b.offcut),left)
    offcuts+=left
    if(left>=um(reuseMm))salvage+=left
  }
  assert.equal(expected.size,0)
  const raw=length*r.count,usable=sum(pieces,p=>um(p.length)),kerf=k*(pieces.length-r.count)
  const trimLoss=2*trim*r.count,loss=raw-usable
  assert.equal(um(r.kerfLoss),kerf)
  assert.equal(loss,offcuts+kerf+trimLoss)
  assert.ok(Math.abs(usable/raw-r.utilization)<1e-10)
  return {bars:r.count,priceCents:r.count*order.cents,purchasedMm:mm(raw),productMm:mm(usable),
    excessMm:mm(loss),kerfMm:mm(kerf),trimMm:mm(trimLoss),offcutsMm:mm(offcuts),
    reusableMm:mm(salvage),shortWasteMm:mm(loss-salvage)}
}
function summary(rows){
  const totals={}
  for(const name of methods){
    const records=rows.map(r=>r[name])
    const data=Object.fromEntries(Object.keys(records[0]).map(key=>
      [key,mm(sum(records,r=>um(r[key])))]))
    totals[name]={...data,utilizationPercent:+(100*data.productMm/data.purchasedMm).toFixed(3),
      independentlyOptimal:rows.filter(r=>r[name].bars===r.optimum).length}
  }
  const comparison={}
  for(const name of methods.slice(0,2)){
    const change=rows.map(r=>r[name].bars-r.maker.bars)
    comparison[name]={fewer:change.filter(n=>n>0).length,equal:change.filter(n=>n===0).length,
      more:change.filter(n=>n<0).length,barsSaved:sum(change),
      costSavedCents:totals[name].priceCents-totals.maker.priceCents}
  }
  return {jobs:rows.length,cuts:sum(rows,r=>r.cuts),independentOptima:rows.filter(r=>r.optimum!==null).length,
    makerBoundedFallbacks:rows.filter(r=>!r.makerProven).length,totals,comparison}
}
const rows=[]
for(const order of orders){
  const {id,family,cents,request}=order
  const row={id,family,centsPerBar:cents,request,cuts:expand(request).length,optimum:optimum(request)}
  for(const name of methods){
    const result=solvers[name](structuredClone(request))
    row[name]=verify(order,result)
    if(row.optimum!==null)assert.ok(row[name].bars>=row.optimum)
    if(name==='maker'){
      row.makerProven=result.proven
      row.makerLowerBound=result.lowerBound
      assert.ok(result.lowerBound<=result.count)
      if(row.optimum!==null){
        assert.ok(result.lowerBound<=row.optimum)
        if(result.proven)assert.equal(result.count,row.optimum)
      }
    }
    if(id==='kit'){
      row.patterns??={}
      row.patterns[name]=result.bars.map(b=>({lengths:b.cuts.map(c=>c.length),offcut:b.offcut}))
    }
  }
  rows.push(row)
}
const kit=rows[0]
assert.equal(kit.nextFit.bars,9)
assert.equal(kit.maker.bars,6)
assert.equal(kit.optimum,6)
assert.equal(rows[1].maker.excessMm,42)
assert.equal(rows[2].nextFit.bars,6)
assert.equal(rows[3].makerProven,false)
const refuses=[
  {pieces:[{name:'Too long',quantity:1,length:2990.001}]},
  {pieces:[{name:'Duplicate',quantity:1,length:300},{name:'Duplicate',quantity:2,length:400}]},
  {pieces:[{name:'A',quantity:96,length:100},{name:'B',quantity:1,length:100}]},
  {kerf:-1},{kerf:0.0001},{trim:1500},{pieces:[]},{length:'3000'},{unexpected:true}
]
const invalid={}
for(const name of methods){
  for(const change of refuses)assert.throws(()=>solvers[name]({...kit.request,...change}))
  invalid[name]={validPlans:rows.length,validPlanFailures:0,expectedRefusals:refuses.length,invalidAccepted:0}
}
// Deliberately damage output to check the checker itself.
for(const breakPlan of [r=>r.bars[0].cuts.pop(),r=>r.bars[0].cuts[0].start+=1,
  r=>r.bars[0].offcut+=1,r=>r.bars[0].cuts[1].copy=2]){
  const result=solvers.maker(kit.request)
  breakPlan(result)
  assert.throws(()=>verify(orders[0],result))
}
// Separate adversarial control selected to expose the limit of greedy sorting.
// It stays outside all timing, totals and savings on the fixed 38 orders.
const trap={cents:3545,request:{length:3000,trim:1.5,kerf:3,pieces:[
  {name:'A',length:1797,quantity:1},{name:'B',length:1497,quantity:1},
  {name:'C',length:897,quantity:1},{name:'D',length:597,quantity:3}
]}}
const constructed={request:trap.request,optimum:optimum(trap.request)}
for(const name of methods){
  const r=solvers[name](trap.request)
  verify(trap,r)
  constructed[name]=r.bars.map(b=>b.cuts.map(c=>c.length))
}
assert.equal(constructed.optimum,2)
assert.equal(constructed.firstFitDecreasing.length,3)
assert.equal(constructed.maker.length,2)
const report={
  version:1,scope:'Synthetic linear stock orders. All prices are assumed USD cents. No warehouse or AI measurements.',
  seed,reuseMm,ordersSha256:hash(orders),overall:summary(rows),
  byFamily:Object.fromEntries(['fixed','small','mixed','bulk'].map(k=>[k,summary(rows.filter(r=>r.family===k))])),
  controls:{invalid,corruptPlansCaught:4,constructed},jobs:rows
}
if(process.argv[2]==='--check'){
  const {timing,...record}=JSON.parse(readFileSync(new URL('../evidence/stock.json',import.meta.url)))
  assert.deepEqual(report,record)
  console.log('Verified every deterministic stock result against the saved evidence. Timing was excluded.')
}else{
  const samples=Object.fromEntries(methods.map(name=>[name,[]]))
  // The first validation run above warmed all methods. Rotate measurement order.
  for(let i=0;i<9;i++)for(let j=0;j<methods.length;j++){
    const name=methods[(i+j)%methods.length]
    const start=performance.now()
    let total=0
    for(const job of orders)total+=solvers[name](job.request).count
    const elapsed=performance.now()-start
    assert.equal(total,report.overall.totals[name].bars)
    samples[name].push(+elapsed.toFixed(3))
  }
  report.timing={node:process.version,platform:process.platform,arch:process.arch,
    unit:'milliseconds per complete workload, in process',samples,
    median:Object.fromEntries(methods.map(name=>[name,samples[name].slice().sort((a,b)=>a-b)[4]]))}
  console.log(JSON.stringify(report,null,2))
}
