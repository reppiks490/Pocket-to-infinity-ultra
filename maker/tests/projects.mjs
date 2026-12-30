// Independent checks of the consumer-facing project workflows and exported data.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {chain,deliver,execute,handle} from '../engine.mjs'

const gear={teeth:20,module:2,pressureAngle:20,bore:12,height:9,density:1.24}
const book={width:760,height:1200,depth:280,thickness:18,shelves:3,
  sheetWidth:1220,sheetHeight:2440,margin:10,kerf:3.2,rotate:true,price:48}
const counts={gearModels:0,checkedTriangles:0,books:0,checkedPanels:0,refusals:0}
function near(a,b,eps=1e-8){
  assert.ok(Math.abs(a-b)<=eps*Math.max(1,Math.abs(b)),a+' differs from '+b)
}
const sum=(list,fn)=>list.reduce((value,item,index)=>value+fn(item,index),0)
const minus=(a,b)=>a.map((x,i)=>x-b[i])
const cross=([x,y,z],[u,v,w])=>[y*w-z*v,z*u-x*w,x*v-y*u]
const length=a=>Math.hypot(...a)
const integrate=ring=>Math.abs(sum(ring,([x,y],i)=>{
  const [u,v]=ring.at(i-1)
  return (u+x)/2*(y-v)
}))
const perimeter=ring=>sum(ring,(p,i)=>length(minus(p,ring.at(i-1))))

function inspectGear(a){
  const data=execute('project.gear',{...a})
  const {mesh:{vertices,faces},outlines:[outside,inside]}=data
  assert.equal(data.closed,true)
  assert.equal(data.folds.length,0)
  near(data.pitchDiameter,a.teeth*a.module)
  const radii=outside.map(length)
  const tip=Math.max(...radii)
  near(tip,(a.teeth+2)*a.module/2)
  near(Math.min(...radii),(a.teeth-2.5)*a.module/2)
  assert.equal(radii.filter(r=>Math.abs(r-tip)<1e-7).length,2*a.teeth)
  const edgeCount=new Map()
  for(const p of inside)near(length(p),a.bore/2)
  const holeArea=integrate(inside)
  assert.ok(holeArea<=Math.PI*a.bore*a.bore/4)
  near(holeArea,Math.PI*a.bore*a.bore/4,8e-4)
  const section=integrate(outside)-holeArea
  near(data.volume,a.height*section)
  near(data.grams,section*a.height*a.density/1000)
  near(data.surface,2*section+a.height*(perimeter(outside)+perimeter(inside)))
  let shellArea=0,flux=0
  for(const f of faces){
    const [p,q,r]=f.map(i=>vertices[i])
    const normal=cross(minus(q,p),minus(r,p))
    assert.ok(length(normal)>0)
    shellArea+=length(normal)/2
    // Flux of (0,0,z) has divergence 1. No tetrahedral volume routine.
    flux+=normal[2]*(p[2]+q[2]+r[2])/6
    if(p[2]===q[2]&&q[2]===r[2])assert.ok(p[2]===0?normal[2]<0:normal[2]>0)
    for(let i=0;i<3;i++){
      const u=f[i],v=f[(i+1)%3]
      const key=Math.min(u,v)+':'+Math.max(u,v)
      const bit=u<v?1:2
      const mask=edgeCount.get(key)||0
      assert.equal(mask&bit,0,'Duplicate directed mesh edge')
      edgeCount.set(key,mask|bit)
    }
  }
  assert.ok([...edgeCount.values()].every(mask=>mask===3))
  assert.equal(vertices.length-edgeCount.size+faces.length,0,'Expected a single through-bore')
  near(shellArea,data.surface)
  near(flux,data.volume)
  counts.gearModels++
  counts.checkedTriangles+=faces.length
  return data
}

const sample=inspectGear(gear)
for(const teeth of [8,17,32,48,64])for(const pressureAngle of [14,20,30]){
  const module=teeth===8?.5:teeth===64?50:2.5
  const maxBore=(teeth-2.5)*module*Math.cos(Math.PI/teeth)
  inspectGear({...gear,teeth,module,pressureAngle,bore:maxBore*(pressureAngle===14?.98:.18)})
}
const scaled=inspectGear({...gear,module:6,bore:36,height:27})
near(scaled.volume,27*sample.volume)
near(scaled.surface,9*sample.surface)
const heavier=inspectGear({...gear,density:7.85})
near(heavier.grams/sample.grams,7.85/1.24)
assert.deepEqual(heavier.mesh,sample.mesh)

function inspectBook(a){
  const result=execute('project.bookcase',{...a})
  const {opening,sheets,parts,placements,area,total,unusedArea,utilization,sheetPitch,outlines}=result
  const decks=a.shelves+2
  const span=a.width-2*a.thickness
  near(opening*(a.shelves+1)+a.thickness*decks,a.height)
  near(area,(2*a.height+decks*span)*a.depth)
  near(total,sheets*Math.round(a.price*100)/100)
  near(unusedArea+area,sheets*a.sheetWidth*a.sheetHeight)
  near(utilization,area/(area+unusedArea))
  assert.equal(new Set(placements.map(p=>p.sheet)).size,sheets)
  assert.equal(parts.length,2)
  const expected=new Map()
  for(const [type,qty,height] of [['Sides',2,a.height],['Decks',decks,span]]){
    assert.deepEqual(parts.find(p=>p.name===type),{name:type,width:a.depth,height,quantity:qty})
    for(let i=1;i<=qty;i++)expected.set(type+i,height)
  }
  const occupied=[]
  assert.equal(outlines.length,placements.length)
  for(const [i,p] of placements.entries()){
    const key=p.name+p.copy
    assert.ok(expected.has(key))
    const dims=p.rotated?[p.height,p.width]:[p.width,p.height]
    near(dims[0],a.depth)
    near(dims[1],expected.get(key))
    expected.delete(key)
    assert.ok(a.rotate||!p.rotated)
    assert.ok(p.sheet>=1&&p.sheet<=sheets)
    assert.ok(p.x>=a.margin&&p.y>=a.margin)
    assert.ok(p.x+p.width<=a.sheetWidth-a.margin+1e-8)
    assert.ok(p.y+p.height<=a.sheetHeight-a.margin+1e-8)
    const y=p.y+sheetPitch*(p.sheet-1)
    near(integrate(outlines[i]),p.width*p.height)
    near(Math.min(...outlines[i].map(q=>q[0])),p.x)
    near(Math.min(...outlines[i].map(q=>q[1])),y)
    // Expand each rectangle by half of the kerf, then check overlap.
    const radius=a.kerf/2
    const rect={left:p.x-radius,right:p.x+p.width+radius,bottom:p.y-radius,top:p.y+p.height+radius,sheet:p.sheet}
    for(const r of occupied)if(r.sheet===rect.sheet){
      const dx=Math.min(rect.right,r.right)-Math.max(rect.left,r.left)
      const dy=Math.min(rect.top,r.top)-Math.max(rect.bottom,r.bottom)
      assert.ok(dx<1e-7||dy<1e-7)
    }
    occupied.push(rect)
  }
  assert.equal(expected.size,0)
  counts.books++
  counts.checkedPanels+=placements.length
  return result
}

const built=inspectBook(book)
assert.equal(built.sheets,1)
assert.equal(built.area,1685600)
assert.equal(built.opening,277.5)
for(const rotate of [false,true])for(const shelves of [0,1,3,8,22,92])for(const kerf of [0,3.225]){
  inspectBook({...book,shelves,rotate,kerf,height:shelves===92?2400:1200,price:47.29})
}
const exact=inspectBook({...book,shelves:0,depth:100,width:250,height:210,thickness:20,
  sheetWidth:210,sheetHeight:430,rotate:false,margin:5,kerf:0})
assert.equal(exact.sheets,1)
assert.equal(exact.utilization,84000/(210*430))
const tall=inspectBook({...book,height:15000,sheetHeight:20000,shelves:0,price:1.01})
assert.equal(tall.opening,14964)
const forced=inspectBook({...book,sheetWidth:1200,sheetHeight:280,margin:0,kerf:0})
assert.ok(forced.placements.every(p=>p.rotated))

function refuse(id,args){
  assert.throws(()=>execute(id,args))
  counts.refusals++
}
for(const [id,args] of [['project.gear',gear],['project.bookcase',book]]){
  for(const field of Object.keys(args)){
    const missing={...args}
    delete missing[field]
    refuse(id,missing)
    refuse(id,{...args,[field]:null})
    refuse(id,{...args,[field]:String(args[field])})
  }
  refuse(id,{...args,extra:0})
}
for(const change of [{teeth:7},{teeth:65},{teeth:20.5},{bore:0},{bore:35},{bore:36},
  {pressureAngle:31},{module:0},{height:0},{density:Infinity}])refuse('project.gear',{...gear,...change})
for(const change of [{width:36},{height:90},{shelves:93},{kerf:-.5},{price:-1},{price:1.005},
  {sheetHeight:280,sheetWidth:1200,margin:0,rotate:false},{margin:611}])refuse('project.bookcase',{...book,...change})

for(const sides of [3,4,5,6,8,9,12,32,48,96]){
  const ring={id:'shop.moulding',args:{sides,apothem:180,rail:32}}
  const stock=await chain({steps:[ring,{id:'shop.bars',args:{length:3000,trim:5,kerf:3},bind:{pieces:'0.pieces'}}]})
  const lengths=stock.result.bars.flatMap(b=>b.cuts.map(c=>c.length))
  assert.equal(lengths.length,sides)
  const exact=424*Math.tan(Math.PI/sides)
  for(const length of lengths){
    near(Math.round(length*1000),length*1000)
    assert.ok(length>=exact-1e-10&&length-exact<.001)
  }
  counts.frameSchedules=(counts.frameSchedules??0)+1
}

const step={id:'project.gear',args:gear}
const measured=await chain({steps:[step,{id:'solid.mass',bind:{mesh:'0.mesh'},args:{density:gear.density}}]})
near(measured.result.grams,sample.grams)
near(measured.result.centroid[0],0)
near(measured.result.centroid[1],0)
near(measured.result.centroid[2],gear.height/2)
const plan={steps:[{id:'project.bookcase',args:book},
  {id:'shop.guillotine',args:{sheetWidth:book.sheetWidth,sheetHeight:book.sheetHeight,
   kerf:book.kerf,margin:book.margin,rotate:book.rotate},bind:{parts:'0.parts'}}]}
const sequence=await chain(plan)
const {kerfArea,cutLength,remnants,placements,cuts,sheets}=sequence.result
near(kerfArea,cutLength*book.kerf)
const stock=sheets*(book.sheetWidth-2*book.margin)*(book.sheetHeight-2*book.margin)
near(stock,kerfArea+built.area+sum(remnants,r=>r.width*r.height))
assert.equal(placements.length,7)
assert.equal(cuts.length,10)
near(sum(remnants,r=>r.width*r.height),1191770.88)
near(kerfArea,26629.12)
assert.deepEqual(await handle('replay',{plan,receipts:sequence.receipts}),sequence)
const altered=structuredClone(plan)
altered.steps[0].args.depth++
await assert.rejects(handle('replay',{plan:altered,receipts:sequence.receipts}))
counts.refusals++
const finished=await chain({steps:[plan.steps[0],{id:'shop.finish',bind:{parts:'0.parts'},
  args:{thickness:18,faces:2,edges:true,coats:2,coverage:11,litersPerCan:1,wastePercent:12}}]})
near(finished.result.faceArea,2*built.area/1e6)
near(finished.result.edgeArea,18*(4*(1200+280)+10*(724+280))/1e6)
assert.equal(finished.result.cans,1)
const zipped=await deliver({steps:[step]})
assert.equal(zipped.skipped.length,0)
assert.deepEqual(zipped.outputs.map(o=>o.name).sort(),
 ['part.3mf','part.stl','template.dxf','template.pdf','template.svg'])
const binary=Buffer.from(zipped.download.base64,'base64')
assert.equal(binary.length,zipped.download.bytes)
assert.equal(binary.readUInt32LE(0),0x04034b50)
const stl=zipped.outputs.find(o=>o.name==='part.stl')
const copy=execute('cad.read_stl',{base64:stl.base64})
const stats=execute('solid.audit',{mesh:copy})
assert.equal(stats.closed,true)
near(stats.signedVolume,sample.volume,1e-6)
console.log(JSON.stringify({...counts,gearGrams:sample.grams,gearFiles:zipped.outputs.length,
  gearZipSha256:createHash('sha256').update(binary).digest('hex'),sheets:built.sheets,cuts:cuts.length,
  planArea:built.area,liters:finished.result.liters}))
