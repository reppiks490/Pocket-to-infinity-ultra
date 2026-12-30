import assert from 'node:assert/strict'
import {execute,deliver} from '../engine.mjs'
import {marks} from '../marks.mjs'
import {symbols} from '../symbols.mjs'
import {strokes} from '../glyphs.mjs'

const sample=Object.fromEntries(marks.map(t=>[t.id.slice(5),t.example]))
const icons=Object.keys(symbols)
assert.equal(icons.length,266)
assert.equal(marks.length,3)
const eps=1e-8
let calls=0,refusals=0,dots=0,layouts=0
function near(a,b){
 assert.ok(Math.abs(a-b)<eps,JSON.stringify({a,b}))
}
function box(paths){
 const pts=paths.flat(),xs=pts.map(p=>p[0]),ys=pts.map(p=>p[1])
 const l=Math.min(...xs),r=Math.max(...xs),b=Math.min(...ys),t=Math.max(...ys)
 return {l,r,b,t,w:r-l,h:t-b,x:(r+l)/2,y:(b+t)/2}
}
function run(name,args){
 const r=execute('mark.'+name,{...sample[name],...args})
 assert.equal(r.guide,'engrave')
 assert.ok(r.folds.length>0&&r.folds.length<=512&&r.outlines.length<=512)
 assert.ok(r.folds.flat().length+r.outlines.flat().length<=16000)
 let sum=0
 for(const p of r.folds){
  let length=0
  for(const [i,[x,y]] of p.slice(1).entries())length+=Math.sqrt((x-p[i][0])**2+(y-p[i][1])**2)
  assert.ok(length>0)
  sum+=length
 }
 near(sum,r.strokeLength)
 calls++
 return r
}
function reject(name,args,error){
 assert.throws(()=>execute('mark.'+name,{...sample[name],...args}),error)
 refusals++
}
function hole(r,i,[x,y],diameter){
 const p=r.outlines[i+1]
 assert.equal(p.length,72)
 assert.notDeepEqual(p[0],p.at(-1))
 for(const [u,v] of p)near(Math.hypot(x-u,y-v),diameter/2)
}
function verifyPlate(args){
 const {width,height,hole:d,margin:m,capHeight,size}=args
 const r=run('plate',args)
 assert.equal(r.outlines.length,3)
 assert.deepEqual(r.outlines[0],[[0,0],[width,0],[width,height],[0,height]])
 const y=height-m-d/2
 assert.deepEqual(r.centers,[[m+d/2,y],[width-(m+d/2),y]])
 r.centers.forEach((p,i)=>hole(r,i,p,d))
 assert.ok(r.centers[1][0]-r.centers[0][0]>=d+m-eps)
 const a=box(r.folds.slice(0,r.iconStrokes)),b=box(r.folds.slice(r.iconStrokes))
 near(a.y,b.y)
 near(a.l,width-b.r)
 near(b.l-a.r,m)
 near(Math.max(a.w,a.h),r.actualSize)
 near(r.actualSize/size,r.actualCapHeight/capHeight)
 assert.ok(r.actualSize<=size&&r.actualCapHeight<=capHeight)
 assert.ok(a.l>=m-eps&&b.r<=width-m+eps)
 assert.ok(Math.min(a.b,b.b)>=m-eps&&Math.max(a.t,b.t)<=height-2*m-d+eps)
 if(r.actualSize<size-eps)near(Math.min(a.l,a.b,b.b),m)
 layouts++
}
function verifyPanel(args){
 const {width,height,icons,bore,gap,columns,rows,size}=args
 const r=run('panel',args)
 assert.equal(r.stations.length,icons.length)
 assert.equal(r.outlines.length,1+icons.length)
 near(r.pitchX*columns,width)
 near(r.pitchY*rows,height)
 let next=0
 for(const [i,{boreCenter,iconCenter,firstStroke,count}] of r.stations.entries()){
  const col=i%columns,row=Math.floor(i/columns)
  const left=col*r.pitchX,bottom=height-(row+1)*r.pitchY
  const [x,y]=boreCenter
  near(x,left+r.pitchX/2)
  near(x,iconCenter[0])
  hole(r,i,boreCenter,bore)
  assert.equal(firstStroke,next)
  next+=count
  const paths=r.folds.slice(firstStroke,next),a=box(paths)
  near(a.x,x)
  near(a.y,iconCenter[1])
  near(Math.max(a.w,a.h),size)
  assert.ok(a.b>=y+bore/2+gap-eps)
  // Both the cut and its icon must stay within their own cell.
  assert.ok(Math.min(a.l,x-bore/2)>=left+gap-eps&&Math.max(a.r,x+bore/2)<=left+r.pitchX-gap+eps)
  assert.ok(y-bore/2>=bottom+gap-eps&&a.t<=bottom+r.pitchY-gap+eps)
  const ref=run('symbol',{icon:icons[i],size})
  assert.equal(paths.length,ref.folds.length)
  for(const [j,p] of paths.entries())for(const [k,[u,v]] of p.entries()){
   near(u-iconCenter[0],ref.folds[j][k][0])
   near(v-iconCenter[1],ref.folds[j][k][1])
  }
 }
 assert.equal(next,r.folds.length)
 layouts++
}

for(const t of marks){
 const name=t.id.slice(5)
 const {outlines,folds,guide}=run(name)
 reject(name,{extra:1},/unknown field/)
 for(const k of t.input.required){
  const args={...t.example}
  delete args[k]
  assert.throws(()=>execute(t.id,args),/requires/)
  refusals++
 }
 const result=await deliver({steps:[{id:t.id,args:t.example}]})
 assert.deepEqual(result.skipped,[])
 assert.equal(result.outputs.length,3)
 const get=ext=>Buffer.from(result.outputs.find(o=>o.name.endsWith(ext)).base64,'base64').toString()
 assert.match(get('.pdf'),/Orange = engrave/)
 assert.ok(!get('.svg').includes('stroke-dasharray'))
 const text=get('.dxf')
 assert.match(text,/ENGRAVE/)
 assert.deepEqual(execute('cad.read_dxf',{text}),{outlines,folds,guide})
}
for(const [i,icon] of icons.entries()){
 const size=[1,14.6,10000][i%3]
 const a=run('symbol',{icon,size}),b=run('symbol',{icon,size,mirror:true,angle:90})
 const tilted=run('symbol',{icon,size,angle:-33.7})
 for(const r of [a,b,tilted]){
  const d=box(r.folds)
  near(d.x,0)
  near(d.y,0)
  near(r.width,d.w)
  near(r.height,d.h)
  near(Math.max(d.w,d.h),size)
  assert.deepEqual(r.outlines,[])
 }
 const raw=strokes(symbols[icon])
 assert.equal(a.folds.length,raw.length)
 for(const [j,p] of a.folds.entries()){
  for(const [k,[x,y]] of p.entries()){
   near(b.folds[j][k][0],-y)
   near(b.folds[j][k][1],-x)
  }
  if(raw[j].every(([u,v])=>Math.hypot(u-raw[j][0][0],v-raw[j][0][1])<=.02)){
   assert.deepEqual(p[0],p.at(-1))
   const d=box([p])
   assert.ok(d.w>0)
   for(const [u,v] of p)near(Math.hypot(u-d.x,v-d.y),d.w/2)
   dots++
  }
 }
 verifyPlate({...sample.plate,icon,text:'jQ()',width:i%2?54:180,face:['Simplex','Gothic','Script','Triplex'][i%4]})
}
assert.equal(dots,34)
assert.deepEqual(run('symbol',{icon:'arrow-up',size:14}).folds,[[[0,-7],[0,7]],[[-7,0],[0,7],[7,0]]])
for(let i=0;i<icons.length;i+=7){
 verifyPanel({...sample.panel,icons:icons.slice(i,i+7),columns:7,rows:1,width:91,height:21})
}
for(const [columns,rows] of [[1,1],[5,3],[8,8],[1,64],[64,1]]){
 verifyPanel({...sample.panel,bore:10,columns,rows,width:columns*14,height:rows*25,icons:Array(columns*rows).fill('power')})
}
verifyPlate({...sample.plate,text:'|',width:22,height:21})
verifyPlate({...sample.plate,icon:'minus',text:'-',width:100,height:40})
for(const icon of ['__proto__','constructor','invalid',false])reject('symbol',{icon},/valid text/)
reject('symbol',{angle:361},/number/)
reject('symbol',{size:NaN},/number/)
reject('symbol',{mirror:1},/true or false/)
reject('plate',{text:'   '},/printable ASCII/)
reject('plate',{text:'é'},/printable ASCII/)
reject('plate',{text:'A\nB'},/printable ASCII/)
reject('plate',{text:'WWWWWWWWWWWWWWWWWWWWWWWW',width:22},/too small/)
reject('plate',{width:21.99},/mounting holes/)
reject('plate',{height:17},/mounting holes/)
reject('panel',{rows:2.5},/integer/)
reject('panel',{icons:['cpu']},/one icon/)
reject('panel',{icons:['cpu','unknown']},/valid text/)
reject('panel',{width:38.99},/cannot fit/)
reject('panel',{height:41.99},/cannot fit/)
reject('panel',{bore:33},/cannot fit/)
const dense={width:200,height:200,columns:8,rows:8}
reject('panel',{...dense,icons:Array(64).fill('cpu')},/512 paths/)
reject('panel',{...dense,icons:Array(64).fill('settings')},/16,000 points/)
console.log(JSON.stringify({suite:'marks',icons:icons.length,dots,layouts,calls,refusals,exports:9}))
