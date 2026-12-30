// Independent analytic controls for the drawing kernels.
import assert from 'node:assert/strict'
import {sketch} from '../sketch.mjs'
import {validate} from '../schema.mjs'
const tools=new Map(sketch.map(t=>[t.id.slice(7),t]))
const positive=new Set()
let comparisons=0,refusals=0
function call(id,values={}){
  const t=tools.get(id),input={...t.example,...values}
  validate(t.input,input)
  const value=t.run(input)
  validate(t.output,value)
  positive.add(id)
  return value
}
function reject(id,values){
  assert.throws(()=>call(id,values),Error,id+' incorrectly accepted input')
  refusals++
}
function close(a,b,epsilon=1e-8){
  assert(Number.isFinite(a)&&Number.isFinite(b)&&Math.abs(a-b)<=epsilon*Math.max(1,Math.abs(b)),a+' ≠ '+b)
  comparisons++
}
const distance=([x,y],[u,v]=[0,0])=>Math.hypot(x-u,y-v)
const pair=(a,b,eps)=>{close(a[0],b[0],eps);close(a[1],b[1],eps)}
const area=p=>Math.abs(p.reduce((s,[x,y],i)=>s+x*p[(i+1)%p.length][1]-y*p[(i+1)%p.length][0],0))/2
const circumference=p=>p.slice(1).reduce((s,b,i)=>s+distance(b,p[i]),0)
const seq=(n,fn)=>Array.from({length:n},(_,i)=>fn(i))
const polygon=(n,r)=>seq(n,i=>[r*Math.cos(2*Math.PI*i/n),r*Math.sin(2*Math.PI*i/n)])
const shift=(p,x,y)=>p.map(([a,b])=>[a+x,b+y])
const rectangle=(w,h)=>[[0,0],[w,0],[w,h],[0,h]]
const square=rectangle(10,10), pi=Math.PI

for(const t of sketch){
  const pristine=JSON.stringify(t.example)
  validate(t.input,t.example)
  const value=t.run(t.example)
  validate(t.output,value)
  assert.deepEqual(value,t.run(t.example))
  assert.equal(pristine,JSON.stringify(t.example))
  if(value.profile){
    assert.notDeepEqual(value.profile.at(-1),value.profile[0])
    close(call('measure',{profile:value.profile}).area,area(value.profile))
  }
  reject(t.id.slice(7),{unsupported:true})
  reject(t.id.slice(7),{[t.input.required[0]]:null})
}

// Pinion symmetry, pitch-circle angular tooth thickness and base-tangent
// identity for every sampled flank point.
for(const teeth of [10,16,24,48,96]){
  const pitch=teeth, base=pitch*Math.cos(pi/9)
  const {profile:p}=call('gear',{teeth})
  const count=p.length/teeth
  assert(Number.isInteger(count)&&count%2===0)
  const first=p.slice(0,count/2)
  close(distance(first[0]),pitch-2.5)
  close(distance(first.at(-1)),pitch+2)
  for(const [x,y] of first){
    const t=Math.sqrt(Math.max(0,(x*x+y*y)/base**2-1))
    close(Math.atan2(-y,x)+t-Math.atan(t),pi/(2*teeth)+Math.tan(pi/9)-pi/9)
  }
  for(let i=0;i<count;i++){
    const [x,y]=p[i], angle=2*pi/teeth
    pair(p[count+i],[x*Math.cos(angle)-y*Math.sin(angle),x*Math.sin(angle)+y*Math.cos(angle)])
  }
  call('measure',{profile:p})
}
{
  const {profile:p}=call('rack',{module:3,teeth:8,base:4})
  close(p[1][0],24*pi)
  close(p[4][1],4+6.75)
  close((p[3][0]-p[4][0])/(p[4][1]-p[3][1]),Math.tan(pi/9))
}
{
  const {profile:p}=call('cam',{rise:90,fall:180,dwell:45,steps:360,radius:8,lift:4})
  for(const [i,r] of [[0,8],[45,10],[90,12],[128,12],[225,10],[340,8]])close(distance(p[i]),r)
}
close(area(call('rounded',{steps:96}).profile),80*44-(4-pi)*64,1e-5)
close(area(call('slot',{width:4,length:20,steps:192}).profile),4*16+4*pi,1e-5)
{
  const {profile:p}=call('keyhole',{neck:8,head:16,length:20,steps:256})
  close(Math.max(...p.map(q=>q[1])),24)
  // Disk + stem rectangle + cap - small circular cap and two triangles.
  close(area(p),pi*8**2+8*20+pi*4**2/2-(64*Math.asin(.5)+4*Math.sqrt(48)),3e-5)
}
close(area(call('ellipse',{steps:2048}).profile),pi*42*24,2e-6)
close(area(call('polygon').profile),1.5*Math.sqrt(3)*25**2)
close(area(call('star').profile),7*34*16*Math.sin(pi/7))
const flower=call('rosette').profile
for(const [i,p] of flower.entries())close(distance(p),24+5*Math.cos(pi*i/8))
{
  const {curve:p}=call('arc',{a:[2,0],b:[0,-2],c:[0,2],steps:120})
  pair(p[40],[0,-2])
  p.forEach(q=>close(distance(q),2))
  close(circumference(p),3*pi,.0001)
}
{
  const {curve:p}=call('spiral',{start:1,pitch:3,turns:3,steps:75})
  pair(p[25],[4,0])
  p.forEach((q,i)=>close(distance(q),1+9*i/75))
}
{
  const {curve:p}=call('spline',{controls:[[0,0],[0,2],[2,2],[2,0]],degree:3,steps:128})
  p.forEach((q,i)=>{
    const t=i/128
    pair(q,[6*t*t-4*t**3,6*t*(1-t)])
  })
  const quadratic=call('spline',{controls:[[0,0],[0,1],[1,2],[3,3]],degree:2,steps:8})
  pair(quadratic.curve[4],[.5,1.5])
}
{
  // Exact hanging chain with scale factor 2 and normalized half-span 1.
  const length=4*Math.sinh(1)
  const {curve:p}=call('catenary',{span:4,length,steps:1024})
  close(circumference(p),length,2e-7)
  pair(p[512],[2,2*(1-Math.cosh(1))])
}
assert.deepEqual(call('hull',{points:[...square,[10,10],[1,1],[5,0],[0,5]]}).profile,square)
assert.deepEqual(call('transform',{profile:square,scaleX:-2,scaleY:3,angle:0,translate:[0,0]}).profile,
  [[0,0],[-20,0],[-20,30],[0,30]])
close(area(call('offset',{profile:square,distance:2}).profile),196)
close(area(call('offset',{profile:square.slice().reverse(),distance:-3}).profile),16)
close(area(call('fillet',{profile:square,radius:1.5,steps:100}).profile),100-(4-pi)*2.25,4e-6)
close(area(call('chamfer',{profile:square,distance:2}).profile),92)
close(area(call('clip',{profile:square,window:shift(square,2,-3)}).profile),56)
close(area(call('clip',{profile:square,window:square}).profile),100)
close(area(call('voronoi',{window:square,site:[2,2],neighbors:[[8,2],[2,8],[8,8]]}).profile),25)
close(area(call('minkowski',{points:square,footprint:rectangle(3,5)}).profile),195)
{
  const tri=[[0,0],[6,0],[0,12]]
  for(const p of [tri,tri.slice().reverse()]){
    const q=call('measure',{profile:shift(p,900000000,700000000)})
    pair(q.centroid,[900000002,700000004],1e-15)
    close(q.area,36)
    close(q.ix,288)
    close(q.iy,72)
    close(q.ixy,-72)
    close(q.perimeter,18+Math.sqrt(180))
    assert.equal(q.winding,p===tri?'ccw':'cw')
  }
}
{
  const b=call('box')
  close(b.area,8)
  close(Math.max(b.width,b.height),Math.sqrt(32))
  const p=[[0,0],[4,0],[4,2],[2,2],[2,4],[0,4]]
  assert.equal(call('locate',{profile:p,query:[3,3]}).location,'outside')
  assert.equal(call('locate',{profile:p,query:[2,3]}).location,'boundary')
  const hit=call('locate',{profile:p,query:[1.75,3]})
  assert.equal(hit.location,'inside')
  assert.equal(hit.edge,3)
  pair(hit.nearest,[2,3])
  close(hit.distance,.25)
}
{
  const c=call('circle_fit',{points:shift(polygon(19,7.5).slice(0,14),12,7)})
  close(c.rms,0)
  close(c.radius,7.5)
  pair(c.center,[12,7])
  const t=call('tangents',{center:[1,1],radius:3,external:[6,1]})
  close(t.length,4)
  t.contacts.forEach(p=>{close(distance(p,[1,1]),3);close(distance(p,[6,1]),4)})
  const x=call('intersections',{a:[0,0],b:[6,0],radiusA:5,radiusB:5})
  pair(x.points[0],[3,4])
  pair(x.points[1],[3,-4])
  close(x.chord,8)
}

// Adversarial geometry, including non-adjacent contacts and collapsed insets.
const bow=[[0,0],[8,6],[0,6],[4,0]]
const touching=[[0,0],[8,0],[8,8],[4,0],[0,4]]
for(const profile of [bow,touching,[[0,0],[4,0],[2,0],[2,2]],square.concat([[0,0]])]){
  reject('measure',{profile})
  reject('locate',{profile})
  reject('transform',{profile})
}
for(const [id,values] of [
  ['gear',{pressureAngle:31,teeth:8}],['rack',{teeth:1.2}],['cam',{rise:300}],
  ['rounded',{width:12}],['slot',{length:8}],['keyhole',{neck:24}],
  ['ellipse',{rx:0}],['polygon',{sides:2}],['star',{inner:40}],['rosette',{steps:12}],
  ['arc',{a:[0,0],b:[1,1],c:[2,2]}],['spiral',{steps:8}],['spline',{controls:square,degree:4}],
  ['catenary',{length:30}],['hull',{points:[[1,2],[4,8],[3,6]]}],
  ['transform',{scaleX:0}],['offset',{profile:square,distance:-6}],
  ['fillet',{profile:square,radius:5}],['chamfer',{profile:square,distance:12}],
  ['clip',{window:shift(square,80,1)}],['clip',{profile:square,window:shift(square,10,0)}],
  ['voronoi',{site:[0,0]}],['minkowski',{footprint:[[0,0],[0,0],[0,0]],points:[[0,0],[1,0]]}],
  ['box',{points:[[0,1],[0,4],[0,1]]}],['circle_fit',{points:[[0,0],[2,0],[5,0]]}],
  ['tangents',{external:[0,0]}],['intersections',{b:[0,0]}]
])reject(id,values)

{
  const result=call('gear_pair')
  close(result.centerDistance,54)
  close(result.speedRatio,-.5)
  assert.equal(result.minimumTeeth,18)
  const roll=call('gear_pair',{angle:90})
  const direction=([x,y],cx)=>Math.atan2(y,x-cx)
  for(const [i,center] of [0,54].entries()){
    const tip=result.outlines[i][0],after=roll.outlines[i][0]
    close(distance(tip,[center,0]),[15.5,33.5][i])
    const turn=direction(after,center)-direction(tip,center)
    close(Math.sin(turn),Math.sin([pi/2,-pi/4][i]))
    close(Math.cos(turn),Math.cos([pi/2,-pi/4][i]))
  }
  const alpha=pi/9,basePitch=2*pi*Math.cos(alpha)
  const reach1=Math.sqrt(20**2-18**2*Math.cos(alpha)**2)
  const reach2=Math.sqrt(38**2-36**2*Math.cos(alpha)**2)
  close(result.contactRatio,(reach1+reach2-54*Math.sin(alpha))/basePitch)
}
{
  const flat=call('belt',{radiusA:10,radiusB:10,spacing:70})
  close(flat.length,140+20*pi)
  close(flat.wrapA,180)
  close(flat.wrapB,180)
  const b=call('belt',{steps:1600})
  close(circumference([...b.profile,b.profile[0]]),b.length,2e-7)
  close(b.wrapA+b.wrapB,360)
  assert(b.wrapA<b.wrapB)
}
{
  const fit=call('register',{profile:square})
  close(fit.scale,2)
  close(fit.rms,0)
  close(fit.angle,90)
  pair(fit.translate,[2,4])
  pair(fit.profile[2],[-18,24])
}
for(const branch of ['left','right']){
  const {curve,joints}=call('linkage',{branch,steps:80})
  pair(curve[0],curve.at(-1))
  for(let i=0;i<80;i++){
    const pin=[18*Math.cos(pi*i/40),18*Math.sin(pi*i/40)]
    close(distance(joints[i],pin),55)
    close(distance(joints[i],[50,0]),42)
    close(distance(curve[i],pin),Math.hypot(28,30))
    close(distance(curve[i],joints[i]),Math.hypot(27,30))
    assert.equal(joints[i][1]>0,branch==='left')
  }
}
{
  const {curve:p}=call('interpolate',{points:[[0,0],[1,1],[2,0]],steps:8})
  pair(p[4],[.5,.6875])
  pair(p[8],[1,1])
  pair(p[12],[1.5,.6875])
  const line=call('interpolate',{points:[[0,0],[4,12],[20,60],[24,72]]})
  line.curve.forEach(([x,y])=>close(y,3*x))
}
{
  const q=call('biarc',{a:[1,0],b:[0,1],start:90,end:180,steps:40})
  q.curve.forEach((p,i)=>pair(p,[Math.cos(i*pi/160),Math.sin(i*pi/160)]))
  const line=call('biarc',{a:[0,0],b:[5,0],steps:4})
  line.curve.forEach((p,i)=>pair(p,[i*5/8,0]))
}
reject('spline',{controls:[[0,0],[0,0],[0,0],[0,0]]})
reject('gear_pair',{driver:2})
reject('gear_pair',{driver:12,driven:24,pressureAngle:20})
reject('belt',{spacing:40})
reject('register',{source:[[0,0],[0,0],[0,0]]})
reject('register',{target:[[0,0],[1,0]]})
reject('linkage',{ground:100})
reject('interpolate',{points:[[1,1],[1,1]]})
reject('biarc',{a:[0,0],b:[2,0],start:180,end:180})

assert.equal(tools.size,sketch.length)
assert.equal(positive.size,tools.size)
const summary={sketchIds:tools.size,numericalComparisons:comparisons,refusals}

// Integrate the default closed sketches with independent 3D volume and
// topology calculations. Both outlines of the gear pair are included.
const {solid}=await import('../solid.mjs')
function solidCall(id,input){
  const t=solid.find(t=>t.id==='solid.'+id)
  return validate(t.output,t.run(validate(t.input,input)))
}
summary.extrusions=0
for(const t of sketch){
  const value=t.run(t.example)
  for(const profile of value.outlines||(value.profile?[value.profile]:[])){
    const mesh=solidCall('extrude',{profile,height:4})
    const audit=solidCall('audit',{mesh})
    assert(audit.closed)
    close(audit.signedVolume,4*area(profile))
    close(audit.area,2*area(profile)+4*circumference([...profile,profile[0]]))
    summary.extrusions++
  }
}
assert.equal(summary.extrusions,23)
summary.numericalComparisons=comparisons

// Optional scientific reference pass. No third-party dependency at runtime.
if(process.argv.includes('--reference')){
  const {execFileSync}=await import('node:child_process')
  let seed=531
  const random=()=>{
    seed=(Math.imul(seed,1664525)+1013904223)>>>0
    return (seed/4294967296-.5)*80
  }
  const cases=[]
  function record(name,input){cases.push({name,input,result:call(name,input)})}
  for(let i=0;i<12;i++){
    const points=seq(9+i,()=>[random(),random()])
    record('hull',{points})
    record('box',{points})
    record('circle_fit',{points})
    record('register',{source:points,target:points.map(([x,y])=>
      [1.3*x+2.5*y+random()*.01,-2.5*x+1.3*y+random()*.01]),profile:square})
    record('spline',{controls:points,degree:i%4+2,steps:128})
    record('interpolate',{points,steps:10})
    record('catenary',{span:70,length:75+i*24,steps:48})
    record('voronoi',{window:shift(rectangle(100,100),-50,-50),site:[0,0],neighbors:points})
    record('clip',{profile:polygon(11,25),window:shift(polygon(13,24),random()/2,random()/2)})
  }
  const verify=String.raw`
import sys, json, numpy as np, scipy
from scipy.interpolate import BSpline, CubicSpline
from scipy.optimize import brentq
from scipy.spatial import ConvexHull, HalfspaceIntersection

n=0
def compare(actual, reference):
    global n
    np.testing.assert_allclose(actual, reference, rtol=1e-8, atol=1e-8)
    n+=np.size(actual)
cases=json.load(sys.stdin)
for case in cases:
    name=case['name']
    v=case['input']
    r=case['result']
    if name in ('hull','box','circle_fit','interpolate'):
        points=np.asarray(v['points'])
    if name=='hull':
        hull=ConvexHull(points)
        compare(sorted(r['profile']),sorted(points[hull.vertices].tolist()))
    elif name=='box':
        q=points[ConvexHull(points).vertices]
        edge=np.roll(q,-1,axis=0)-q
        edge=edge/np.linalg.norm(edge,axis=1)[:,None]
        w=np.ptp(q@edge.T,axis=0)
        h=np.ptp(q@np.array([-edge[:,1],edge[:,0]]),axis=0)
        compare(r['area'],np.min(w*h))
    elif name=='circle_fit':
        design=np.column_stack([2*points,np.ones(len(points))])
        a,b,k=np.linalg.lstsq(design,(points**2).sum(axis=1),rcond=None)[0]
        compare(r['center'],[a,b])
        compare(r['radius'],np.sqrt(a*a+b*b+k))
    elif name=='register':
        x,y=np.asarray(v['source']).T
        m=np.stack([x,-y,np.ones_like(x),np.zeros_like(x)],axis=1)
        t=np.stack([y,x,np.zeros_like(x),np.ones_like(x)],axis=1)
        a,b,dx,dy=np.linalg.lstsq(np.vstack([m,t]),np.array(v['target']).T.ravel(),rcond=None)[0]
        compare(r['translate'],[dx,dy])
        compare(r['angle'],np.rad2deg(np.arctan2(b,a)))
        compare(r['scale'],np.hypot(a,b))
    elif name=='spline':
        degree=v['degree']
        end=len(v['controls'])-degree
        knots=np.r_[np.zeros(degree),np.arange(end+1),np.full(degree,end)]
        samples=np.linspace(0,end,v['steps']+1)
        compare(r['curve'],BSpline(knots,v['controls'],degree)(samples))
    elif name=='interpolate':
        spans=np.linalg.norm(np.diff(points,axis=0),axis=1)
        t=np.r_[0,np.cumsum(spans)]
        samples=np.interp(np.arange((len(points)-1)*v['steps']+1)/v['steps'],np.arange(len(points)),t)
        compare(r['curve'],CubicSpline(t,points,bc_type="natural")(samples))
    elif name=='catenary':
        span,length=v['span'],v['length']
        c=brentq(lambda a:2*a*np.sinh(span/2/a)-length,1,1e6)
        x=np.linspace(0,span,v['steps']+1)
        compare(r['curve'],np.column_stack([x,c*(np.cosh((x-span/2)/c)-np.cosh(span/2/c))]))
    elif name in ('voronoi','clip'):
        base=ConvexHull(np.array(v['window'])).equations
        if name=='voronoi':
            q=np.asarray(v['neighbors'])
            planes=np.column_stack([2*q,-np.sum(q**2,axis=1)])
        else:
            planes=ConvexHull(np.asarray(v['profile'])).equations
        points=HalfspaceIntersection(np.vstack([base,planes]),np.zeros(2)).intersections
        compare(ConvexHull(np.asarray(r['profile'])).volume,ConvexHull(points).volume)
    else:
        raise ValueError(name)
print(json.dumps(dict(scipy=scipy.__version__,numpy=np.__version__,cases=len(cases),scalarChecks=int(n))))
`
  summary.reference=JSON.parse(execFileSync('python3',['-I','-B','-c',verify],{
    input:JSON.stringify(cases),encoding:'utf8',timeout:30000,
    env:{PATH:process.env.PATH,LANG:'C.UTF-8',OPENBLAS_NUM_THREADS:'1'}
  }))
}
console.log(JSON.stringify(summary))
