import assert from 'node:assert/strict'
import {strokes} from '../glyphs.mjs'

const draw=(tag,attrs)=>strokes([[tag,attrs]])
const path=d=>draw('path',{d})
const closed=points=>assert.deepEqual(points[0],points.at(-1))
const pi=Math.PI
let checks=0,largestError=0,refusals=0

// Independent point-to-segment projection, across dense samples of known curves.
function checkCurve(line,truth){
 for(let j=0;j<=1024;j++){
  const [x,y]=truth(j/1024)
  let best=Infinity
  for(let k=1;k<line.length;k++){
   const [a,b]=line[k-1], [u,v]=line[k]
   const dx=u-a,dy=v-b
   const t=Math.min(1,Math.max(0,((x-a)*dx+(y-b)*dy)/(dx*dx+dy*dy||1)))
   best=Math.min(best,Math.hypot(x-a-dx*t,y-b-dy*t))
  }
  assert.ok(best<=.008000001,'Deviation '+best+' at '+[x,y])
  largestError=Math.max(largestError,best)
  checks++
 }
}

assert.deepEqual(path('m1,2 3-1 4,2H5v-1z m1,2L9 4 8 1'),[
 [[1,2],[4,1],[8,3],[5,3],[5,2],[1,2]],[[2,4],[9,4],[8,1]]
])
assert.deepEqual(path('M2.5.5l-.5.5h3 2V7Zl2e-1 3'),[
 [[2.5,.5],[2,1],[5,1],[7,1],[7,7],[2.5,.5]],[[2.5,.5],[2.7,3.5]]
])
assert.deepEqual(strokes([
 ['line',{x1:'12',y1:'8',x2:'12',y2:'8'}],
 ['polygon',{points:'0,0 1,1 2,0'}],
 ['polyline',{points:'0 0 1 1 2 0'}],
 ['rect',{x:'1',y:'2',width:'7',height:'4'}]
]),[
 [[12,8],[12,8]],[[0,0],[1,1],[2,0],[0,0]],[[0,0],[1,1],[2,0]],[[1,2],[8,2],[8,6],[1,6],[1,2]]
])
const [round]=draw('rect',{x:'1',y:'2',width:'12',height:'4',rx:'3'})
closed(round)
checkCurve(round,t=>[10+3*Math.sin(pi*t/2),4-2*Math.cos(pi*t/2)])
checkCurve(round,t=>[4-3*Math.sin(pi*t/2),4+2*Math.cos(pi*t/2)])
assert.deepEqual(draw('rect',{width:'8',height:'4',ry:'9'}),draw('rect',{width:'8',height:'4',rx:'4',ry:'2'}))
const [circle]=draw('circle',{cx:'12',cy:'12',r:'11'})
const [ellipse]=draw('ellipse',{cx:'14',cy:'13',rx:'9',ry:'2'})
closed(circle);closed(ellipse)
checkCurve(circle,t=>[12+11*Math.cos(2*pi*t),12+11*Math.sin(2*pi*t)])
checkCurve(ellipse,t=>[14+9*Math.cos(2*pi*t),13+2*Math.sin(2*pi*t)])

for(const [big,cw,c,start,span] of [
 [0,1,12,0,1],[1,0,12,0,-3],[0,0,19,-1,-1],[1,1,19,-1,3]
]){
 const [arc]=path('M19 12A7 7 0 '+big+' '+cw+' 12 19')
 assert.deepEqual(arc.at(-1),[12,19])
 checkCurve(arc,t=>[c+7*Math.cos((start+span*t)*pi/2),c+7*Math.sin((start+span*t)*pi/2)])
}
// Rotated ellipse, insufficient radii correction, compact flags, degenerate arcs.
checkCurve(path('M12 19a7 3 90 01-3-7')[0],t=>[12-3*Math.sin(pi*t/2),12+7*Math.cos(pi*t/2)])
checkCurve(path('M6 12A1 1 0 0118 12')[0],t=>[12-6*Math.cos(pi*t),12-6*Math.sin(pi*t)])
assert.deepEqual(path('M2 3a0 4 0 0 1 2 3 3 3 0 0 1 0 0'),[[[2,3],[4,6]]])

const [curve]=path('M0 0C0 20 20 20 20 0')
checkCurve(curve,t=>[60*t*t-40*t**3,60*t*(1-t)])
assert.deepEqual(path('M0 0c0 2 2 2 2 0s2-2 2 0 2 2 2 0'),
 path('M0 0C0 2 2 2 2 0 2-2 4-2 4 0 4 2 6 2 6 0'))
assert.deepEqual(path('M0 0C0 2 2 2 2 0H4S6 0 8 2'),path('M0 0C0 2 2 2 2 0H4C4 0 6 0 8 2'))

for(const bad of [
 null,{},['path'],['script',{}],['use',{href:'#foo'}],['__proto__',{}],
 ['line',{x1:'1',x2:'2',y1:'3',y2:'4',transform:'scale(2)'}],
 ['rect',{width:'10',height:'3',rx:'-2'}],['rect',{height:'3'}],
 ['ellipse',{rx:'2',ry:'1e309'}],['circle',{r:'0'}],['circle',{r:1}],
 ['polygon',{points:'1,2 3,4'}],['polyline',{points:'1 2 3 4 5'}],
 ['path',{d:'M1 1h3',onclick:''}],
 ...['','L1 2','M1 2 l3','M1 2 Q3 4 5 6','M1 2<','M,,0 1','M1 1ZZ','M2 2Z1 2',
     'M1 1a3 3 0 2 1 1 2','M1 1H1e999','M1 1H4097','M1 1 '+'h1'.repeat(4096)].map(d=>['path',{d}])
]){
 assert.throws(()=>strokes([bad]),/Invalid or unsupported/)
 refusals++
}
assert.throws(()=>strokes(Array(257).fill(['circle',{r:'1'}])))
console.log(JSON.stringify({checks,largestError,refusals:refusals+1}))
