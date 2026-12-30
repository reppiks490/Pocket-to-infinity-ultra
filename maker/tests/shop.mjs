// Independent geometric, accounting and small-instance optimality controls.
import assert from 'node:assert/strict'
import {shop} from '../shop.mjs'
import {validate} from '../schema.mjs'

const registry=new Map(shop.map(t=>[t.id.slice(5),t]))
assert.equal(registry.size,30)
const example=id=>registry.get(id).example
const run=(id,overrides={})=>{
 const t=registry.get(id),args={...t.example,...overrides}
 const input=JSON.stringify(args)
 const value=validate(t.output,t.run(validate(t.input,args)),id)
 assert.equal(JSON.stringify(args),input)
 return value
}
const near=(x,y,tol=1e-9)=>assert.ok(Math.abs(x-y)<=tol*Math.max(1,Math.abs(y)),x+' differs from '+y)
const add=(v,f=x=>x)=>v.reduce((s,x,i)=>s+f(x,i),0)
const dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1])
const area=p=>Math.abs(add(p,([x,y],i)=>x*p[(i+1)%p.length][1]-y*p[(i+1)%p.length][0]))/2
const dims=p=>[0,1].map(j=>Math.max(...p.map(v=>v[j]))-Math.min(...p.map(v=>v[j])))
const orient=([a,b],[c,d],[x,y])=>Math.sign((c-a)*(y-b)-(d-b)*(x-a))
function polygon(p){
 assert.ok(p.length>=3&&area(p)>0)
 for(let i=0;i<p.length;i++){
  const a=p[i],b=p[(i+1)%p.length]
  assert.ok(dist(a,b)>0)
  for(let j=i+2;j<p.length;j++){
   if(i===0&&j===p.length-1)continue
   const c=p[j],d=p[(j+1)%p.length]
   assert.ok(orient(a,b,c)*orient(a,b,d)>=0||orient(c,d,a)*orient(c,d,b)>=0,'crossed polygon')
  }
 }
}
let outlines=0
for(const id of registry.keys()){
 const value=run(id)
 assert.deepEqual(value,JSON.parse(JSON.stringify(run(id))))
 for(const p of value.outlines??[]){polygon(p);outlines++}
 for(const f of value.folds??[])assert.ok(dist(f[0],f.at(-1))>0)
 assert.throws(()=>run(id,{unrecognized:true}))
}

const casework=run('bookcase')
assert.deepEqual(casework.parts,[{name:'Sides',width:280,height:1200,quantity:2},
 {name:'Decks',width:280,height:724,quantity:5}])
near(casework.opening,277.5)
near(casework.area,1685600)
const coated=run('finish',{parts:casework.parts})
near(coated.faceArea,3.3712)
near(coated.edgeArea,0.018*(2*(1.2+0.28)*2+5*(0.724+0.28)*2))
near(coated.liters,(coated.faceArea+coated.edgeArea)*2*1.12/11)
assert.equal(coated.cans,1)
near(coated.liters+coated.surplusLiters,1)
assert.equal(run('nest',{parts:casework.parts}).sheets,1)

let seed=2981
function random(n){
 seed=(Math.imul(1664525,seed)+1013904223)>>>0
 return Math.floor(seed/2**32*n)
}
function checkSheet(args){
 const plan=run('nest',args),{margin,kerf,rotate,sheetWidth:w,sheetHeight:h,parts}=args
 const remaining=new Set(parts.flatMap(p=>Array.from({length:p.quantity},(_,i)=>p.name+'#'+(i+1))))
 const eps=1e-8
 for(const [i,p] of plan.placements.entries()){
  assert.ok(remaining.delete(p.name+'#'+p.copy))
  const q=parts.find(x=>x.name===p.name)
  assert.ok(rotate||!p.rotated)
  assert.equal(p.width,p.rotated?q.height:q.width)
  assert.equal(p.height,p.rotated?q.width:q.height)
  assert.ok(p.sheet>0&&p.sheet<=plan.sheets)
  assert.ok(p.x>=margin&&p.y>=margin&&p.x+p.width<=w-margin+eps&&p.y+p.height<=h-margin+eps)
  const outline=plan.outlines[i]
  near(outline[0][0],p.x);near(outline[0][1],p.y+(p.sheet-1)*plan.sheetPitch)
  near(area(outline),p.width*p.height)
  for(const b of plan.placements.slice(0,i)){
   if(b.sheet!==p.sheet)continue
   assert.ok(p.x+p.width+kerf<=b.x+eps||b.x+b.width+kerf<=p.x+eps||
    p.y+p.height+kerf<=b.y+eps||b.y+b.height+kerf<=p.y+eps,'overlap or kerf violation')
  }
 }
 assert.equal(remaining.size,0)
 near(plan.area,add(parts,p=>p.width*p.height*p.quantity))
 near(plan.area+plan.unusedArea,plan.sheets*w*h)
 near(plan.utilization,plan.area/(plan.sheets*w*h))
 return plan
}
for(let i=0;i<80;i++){
 const parts=Array.from({length:2+random(9)},(_,k)=>({name:'P'+k,width:5+random(450),height:10+random(330),quantity:1+random(6)}))
 checkSheet({sheetWidth:500,sheetHeight:400,margin:random(20),kerf:random(40)/10,rotate:!!(i%2),parts})
}
const constrained={sheetWidth:125,sheetHeight:80,margin:10,kerf:5,rotate:true,
 parts:[{name:'Pair',width:60,height:50,quantity:2}]}
assert.equal(checkSheet(constrained).sheets,1)
assert.equal(checkSheet({...constrained,kerf:5.1}).sheets,2)
assert.equal(checkSheet({...constrained,rotate:false}).sheets,2)
assert.throws(()=>run('nest',{...constrained,rotate:false,parts:[{name:'Oversize',width:60,height:80,quantity:1}]}))

// Exhaustive subset dynamic programming, independent of the stock search.
function exact(lengths,length,kerf,trim){
 const ways=[0]
 for(let set=1;set<1<<lengths.length;set++){
  let best=Infinity
  for(let part=set;part;part=(part-1)&set){
   const stock=lengths.filter((_,i)=>part&(1<<i))
   if(add(stock)+(stock.length-1)*kerf+2*trim<=length)
    best=Math.min(best,ways[set^part]+1)
  }
  ways.push(best)
 }
 return ways.at(-1)
}
function checkBars(lengths,length,kerf,trim){
 const pieces=lengths.map((length,i)=>({name:''+i,length,quantity:1}))
 const plan=run('bars',{pieces,length,kerf,trim}),seen=new Set()
 for(const b of plan.bars){
  let stop=trim
  for(const cut of b.cuts){
   near(cut.start,stop)
   assert.equal(cut.length,lengths[+cut.name])
   seen.add(cut.name)
   stop+=cut.length+kerf
  }
  near(stop-kerf+b.offcut+trim,length)
 }
 assert.equal(seen.size,pieces.length)
 near(plan.utilization,add(lengths)/(plan.count*length))
 near(plan.kerfLoss,(pieces.length-plan.count)*kerf)
 return plan
}
for(let i=0;i<64;i++){
 const a=Array.from({length:3+random(6)},()=>5+random(80)),k=random(5),t=random(4)
 const plan=checkBars(a,100,k,t)
 assert.equal(plan.proven,true)
 assert.equal(plan.count,exact(a,100,k,t))
}
assert.equal(checkBars([4.998,4.999],10,0.001,0.001).count,1)
const hard=checkBars([72,21,36,27,36,20,25,19,34,44,50,64,35,20,57,70,25,19,71,59,18,47,29,23,71],100,0,0)
assert.equal(hard.proven,false)
assert.ok(hard.lowerBound<hard.count)
const frame=run('frame')
near(add(frame.outlines,area),390*290-320*220)
assert.equal(run('bars',{pieces:frame.pieces}).count,1)

const bend=run('bend')
near(bend.setback,5);near(bend.allowance,1.9*Math.PI)
near(bend.blank,90+1.9*Math.PI);near(bend.center,55+0.95*Math.PI)
near(area(bend.outlines[0]),80*bend.blank)
for(const id of ['tray','carton','envelope']){
 const r=run(id),[w,h]=dims(r.outlines[0])
 near(w,r.blankWidth);near(h,r.blankHeight)
}
assert.equal(run('carton').folds.length,6)
near(area(run('tray').outlines[0]),160*100+(160+100)*2*34+4*18*(34-18/4))
near(run('envelope').blankWidth,354)
const cone=run('cone',{baseRadius:40,topRadius:10,height:40,segments:512})
near(cone.slant,50);near(cone.sweepDegrees,216)
near(cone.outer*cone.sweepDegrees/360,40);near(cone.inner*cone.sweepDegrees/360,10)
near(area(cone.outlines[0]),Math.PI*2500,0.00002)
const pointed=run('cone',{topRadius:0});near(pointed.inner,0)
const wrap=run('miter',{angle:45,diameter:50,length:80})
near(wrap.minimum,55);near(wrap.maximum,105);near(wrap.span,50*Math.PI)
near(area(wrap.outlines[0]),4000*Math.PI)
const globe=run('gores',{segments:512})
near(area(globe.outlines[0])*globe.copies,Math.PI*180**2,0.000005)
const transition=run('transition',{base:100,top:40,sides:4,height:40})
near(transition.faceAltitude,50);near(transition.area,14000)
near(area(transition.outlines[0]),14000)
for(let i=0;i<4;i++){
 const p=transition.outlines[0]
 near(dist(p[i],p[i+1]),100);near(dist(p.at(-1-i),p.at(-2-i)),40)
}
const bolts=run('bolts',{phase:90,count:4})
near(bolts.centers[0][0],0);near(bolts.centers[0][1],43)
near(bolts.web,Math.sqrt(2)*43-8)
assert.equal(run('bolts',{bore:0}).outlines.length,9)
const pegs=run('pegboard')
assert.equal(pegs.count,51)
near(pegs.openFraction,Math.PI*16*51/(250*160))
for(const [x,y] of pegs.centers)assert.ok(x>=14&&x<=236&&y>=14&&y<=146)
const vent=run('honeycomb')
near(add(vent.outlines.slice(1),area),220*140*vent.openFraction)
const comb=run('box_joint')
near(comb.pitch,150/13)
near(add(comb.outlines,area),150*(55+60-12))
const grid=run('dividers')
near(grid.bayWidth,91.25);near(grid.bayDepth,290/3)
near(add(grid.outlines,area),(380*2+300*3)*55-2*3*5.2*55)
const door=run('hinge',{edge:'right'})
assert.deepEqual(door.centers,[[358.5,90],[358.5,360],[358.5,630]])
const neck=run('fretboard',{frets:24})
near(neck.positions[11],324);near(neck.positions[23],486)
const tiled=run('tiles')
near(add(tiled.outlines,area)+tiled.jointArea,1540*1080)
near(tiled.edgeWidth,280);near(tiled.edgeHeight,127.5)
assert.equal(run('tiles',{width:100,height:100}).outlines.length,1)
const stitches=run('stitch',{profile:[[0,0],[12,0],[12,12],[0,12]],offset:0,targetPitch:4})
assert.equal(stitches.count,12);near(stitches.pitch,4)
assert.deepEqual(stitches.centers[6],[12,12])
const roll=run('roll',{outerDiameter:80,coreDiameter:60,thickness:1,width:1000,gsm:500})
near(roll.lengthMeters,Math.PI*0.7);near(roll.layers,10);near(roll.materialKg,Math.PI*0.35)
const arch=run('arch',{innerRadius:100,outerRadius:200,count:10,sweep:360,joint:0})
near(arch.innerArc*10,200*Math.PI);near(arch.pieceArea*10,Math.PI*30000)
near(add(arch.outlines,area),Math.PI*30000,0.001)

const rejected={
 bookcase:{height:30},nest:{parts:[...example('nest').parts,...example('nest').parts]},
 bars:{kerf:0.0005},frame:{rail:60000},bend:{angle:170,legA:1},carton:{tab:121},
 tray:{tab:65},envelope:{overlap:56},cone:{topRadius:77},miter:{length:10},
 gores:{diameter:-10},transition:{top:150},bolts:{count:128},pegboard:{pitchX:1},
 honeycomb:{width:100000,height:100000},box_joint:{thickness:55},dividers:{clearance:95},
 hinge:{setback:365},fretboard:{frets:100},tiles:{joint:320},finish:{coverage:0},
 stitch:{profile:[[0,0],[90,0],[90,100],[0,0]]},roll:{outerDiameter:76},arch:{joint:80},
 guillotine:{margin:800},coupon:{thickness:0.1},bands:{tape:300},stack:{minGap:6},
 unfold:{strip:[[1,0,0],[2,0,0],[3,0,0]]},moulding:{apothem:99999,sides:3}
}
assert.equal(Object.keys(rejected).length,registry.size)
for(const [id,bad] of Object.entries(rejected))assert.throws(()=>run(id,bad),id)
assert.throws(()=>run('bars',{kerf:0,pieces:[{name:'No room',quantity:1,length:2991}]}))
assert.throws(()=>run('nest',{parts:[{name:'One',quantity:96,width:10,height:10},{name:'Extra',quantity:1,width:1,height:2}]}))
assert.throws(()=>run('stitch',{diameter:6}))
assert.throws(()=>run('pegboard',{width:3000,height:4000}))



// Reconstruct every leaf from just the returned sequence and the raw stock.
function replay(args){
 const {parts,sheetWidth,sheetHeight,kerf,margin,rotate}=args
 const r=run('guillotine',args)
 const w=sheetWidth-2*margin,h=sheetHeight-2*margin
 const leaves=new Map(r.roots.map((id,i)=>[id,{x:margin,y:margin,width:w,height:h,sheet:i+1}]))
 const allIds=new Set(r.roots)
 assert.equal(leaves.size,r.sheets)
 for(const {source,axis,offset,keep,rest,length} of r.cuts){
  const stock=leaves.get(source)
  assert.ok(stock&&leaves.delete(source),'parent exists exactly once')
  assert.ok(!allIds.has(keep));allIds.add(keep)
  const dim=axis==='x'?'width':'height'
  near(length,stock[axis==='x'?'height':'width'])
  const remaining=stock[dim]-kerf-offset
  assert.ok(remaining>=-1e-8)
  leaves.set(keep,{...stock,[dim]:offset})
  if(rest){
   assert.ok(!allIds.has(rest));allIds.add(rest)
   assert.ok(remaining>0)
   leaves.set(rest,{...stock,[dim]:remaining,[axis]:stock[axis]+offset+kerf})
  }else near(remaining,0)
 }
 for(const item of [...r.placements,...r.remnants]){
  const leaf=leaves.get(item.id)
  assert.ok(leaf&&leaves.delete(item.id))
  for(const key of ['x','y','width','height','sheet'])near(leaf[key],item[key])
 }
 assert.equal(leaves.size,0)
 const expected=new Set(parts.flatMap(p=>Array.from({length:p.quantity},(_,i)=>p.name+'#'+(i+1))))
 for(const p of r.placements){
  const src=parts.find(q=>q.name===p.name)
  assert.ok(src&&expected.delete(p.name+'#'+p.copy))
  assert.ok(rotate||!p.rotated)
  near(p.width,p.rotated?src.height:src.width);near(p.height,p.rotated?src.width:src.height)
 }
 assert.equal(expected.size,0)
 near(r.kerfArea,kerf*add(r.cuts,c=>c.length))
 near(add(r.remnants,p=>p.width*p.height)+r.kerfArea+add(parts,p=>p.width*p.height*p.quantity),w*h*r.sheets)
 return r
}
const cutPlan=replay(example('guillotine'))
assert.equal(cutPlan.sheets,1)
for(let i=0;i<80;i++){
 const parts=Array.from({length:2+random(8)},(_,k)=>({name:'P'+k,width:5+random(450),height:10+random(330),quantity:1+random(6)}))
 replay({sheetWidth:500,sheetHeight:400,margin:random(20),kerf:random(40)/10,rotate:!!(i%2),parts})
}
const exactBlank={sheetWidth:125,sheetHeight:80,margin:10,rotate:false,kerf:4}
const single=(width,height)=>[{name:'Single',width,height,quantity:1}]
assert.equal(replay({...exactBlank,parts:single(105,60)}).cuts.length,0)
assert.equal(replay({...exactBlank,parts:single(101,56)}).remnants.length,0)
assert.throws(()=>run('guillotine',{...exactBlank,parts:single(103,60)}))
const coupon=run('coupon')
assert.equal(coupon.nominalSlot,6)
near(coupon.widths[5],3)
near(area(coupon.outlines[0]),(12*4+11*3)*23-11*3*13)
const bands=run('bands',{parts:casework.parts})
assert.deepEqual(bands.parts.map(p=>[p.width,p.height]),[[278,1198],[278,722]])
near(bands.trimLoss,448)
near(bands.tapeLength,2*(2*278+2*1200)+5*(2*278+2*724)+448)
assert.equal(run('nest',{parts:bands.parts}).sheets,1)
assert.throws(()=>run('bands',{left:false,right:false,top:false,bottom:false}))
const stack=run('stack')
near(stack.nominal,4);near(stack.lower,2.9);near(stack.upper,5.1)
near(stack.rss,Math.sqrt(0.43))
assert.equal(stack.status,'overlap')
assert.equal(run('stack',{minGap:2,maxGap:6}).status,'within')
assert.equal(run('stack',{minGap:8,maxGap:11}).status,'outside')
const net=run('unfold'),{strip}=example('unfold')
for(let i=1;i<strip.length;i++)for(let j=Math.max(0,i-2);j<i;j++)
 near(dist(net.flat[i],net.flat[j]),Math.hypot(...strip[i].map((v,k)=>v-strip[j][k])))
near(net.area,150*45);near(area(net.outlines[0]),net.area)
assert.equal(net.folds.length,5)
for(let i=0;i<20;i++){
 const section=Array.from({length:14},(_,j)=>[Math.floor(j/2)*10,j%2*10,random(4)])
 const developed=run('unfold',{strip:section})
 near(area(developed.outlines[0]),developed.area)
 for(let k=2;k<section.length;k++){
  const [a,b,c]=section.slice(k-2,k+1)
  const da=Math.hypot(...a.map((n,k)=>n-c[k])),db=Math.hypot(...b.map((n,k)=>n-c[k]))
  near(dist(developed.flat[k-2],developed.flat[k]),da)
  near(dist(developed.flat[k-1],developed.flat[k]),db)
 }
}
const square=run('moulding',{sides:4})
near(square.miter,45);near(square.shortPoint,360)
near(square.pieces[0].length,424)
near(add(square.outlines,area),424**2-360**2)
assert.equal(run('bars',{pieces:square.pieces}).count,1)
console.log(JSON.stringify({tools:registry.size,extraFieldRefusals:registry.size,otherRefusals:Object.keys(rejected).length+7,
 checkedPolygons:outlines,randomSheetPlans:80,randomCutTreeReplays:80,randomDevelopments:20,
 exactBarComparisons:64,unprovenFallbackChecked:true,
 bookcase:{sheets:cutPlan.sheets,cuts:cutPlan.cuts.length,kerfArea:cutPlan.kerfArea,
 area:casework.area,finishLiters:coated.liters}}))
