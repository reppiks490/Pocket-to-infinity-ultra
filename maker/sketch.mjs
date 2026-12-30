// Geometry in a right-handed xy plane. Angles in the public API are degrees.
import {num,int,arr,obj,choice,point,path,check,tool} from './schema.mjs'

const tau = 2*Math.PI, rad = Math.PI/180
const size = num(0.001,10000)
const divisions = int(1,128)
const steps = int(8,2048)
const closed = obj({profile:path})
const open = obj({curve:path})
const shape = (id,title,description,fields,example,run) =>
  tool('sketch.' + id,title,description,obj(fields),closed,example,x => {
    const profile=run(x)
    check(profile.length>=3 && profile.length<=4096,'Use 3 to 4096 distinct profile points')
    return {profile}
  })
const trace = (id,title,description,fields,example,run) =>
  tool('sketch.' + id,title,description,obj(fields),open,example,x=>({curve:run(x)}))
const add = ([a,b],[x,y]) => [a+x,b+y]
const sub = ([a,b],[x,y]) => [a-x,b-y]
const mul = ([a,b],k) => [a*k,b*k]
const dot = ([a,b],[x,y]) => a*x+b*y
const cross = ([a,b],[x,y]) => a*y-b*x
const turn = (p,q,r) => cross(sub(q,p),sub(r,p))
const left = ([a,b]) => [-b,a]
const norm = ([x,y]) => Math.hypot(x,y)
const distance = (a,b) => norm(sub(b,a))
const at = (p,q,t) => add(p,mul(sub(q,p),t))
function unit(p){
  const n=norm(p)
  check(n>1e-9,'Separate consecutive points')
  return mul(p,1/n)
}
const sample = (n,fn) => Array.from({length:n},(_,i)=>fn(i))
const polar = (r,t) => [r*Math.cos(t),r*Math.sin(t)]
const arc = (center,r,start,angle,n) =>
  sample(n+1,i=>add(center,polar(r,start+angle*i/n)))
const square = [[0,0],[36,0],[36,24],[0,24]]
const elbow = [[0,0],[32,0],[32,10],[14,10],[14,24],[0,24]]
const gear = {teeth:16,module:2,pressureAngle:20,steps:5}
const gearFields = {teeth:int(8,96),module:num(.05,100),pressureAngle:num(14,30),steps:int(2,16)}

// Angular tooth thickness decreases along the involute. Between dedendum
// and base circle the flanks are radial. The two end lands are chords.
function involute({teeth,module:m,pressureAngle,steps}){
  const pitch=m*teeth/2, pressure=pressureAngle*rad
  const base=pitch*Math.cos(pressure), tip=pitch+m, root=pitch-1.25*m
  const half= Math.PI/(2*teeth) + Math.tan(pressure)-pressure
  const section = (r) => {
    const t=Math.acos(Math.min(1,base/r))
    return half - (Math.tan(t)-t)
  }
  check(section(tip)>1e-6 && section(root)<Math.PI/teeth-1e-6,
    'Adjust the pressure angle or tooth count to leave room for root and tip lands')
  const low=Math.max(base,root)
  const radii=sample(steps+1,i=>low+(tip-low)*i/steps)
  if(low-root>1e-8) radii.unshift(root)
  const flank=radii.map(r=>[r,section(r)])
  return sample(teeth,i=>{
    const t=tau*i/teeth
    return [...flank.map(([r,h])=>polar(r,t-h)),
      ...flank.slice().reverse().map(([r,h])=>polar(r,t+h))]
  }).flat()
}

function rack({teeth,module:m,pressureAngle,base}){
  const width=m*Math.PI, slope=Math.tan(rad*pressureAngle)
  const bottom=width/4+1.25*m*slope, top=width/4-m*slope, high=base+2.25*m
  const points=[[0,0],[width*teeth,0],[width*teeth,base]]
  for(let i=teeth-1;i>=0;i--){
    const x=(i+.5)*width
    points.push([x+bottom,base],[x+top,high],[x-top,high],[x-bottom,base])
  }
  return points.concat([[0,base]])
}
function cam({radius,lift,rise,dwell,fall,steps}){
  check(rise+dwell+fall<=360,'Rise, dwell and fall must fit one turn')
  // Allocate samples to each phase, including its exact first point.
  const motion=u=>u-Math.sin(tau*u)/tau
  let start=0
  return [rise,dwell,fall,360-rise-dwell-fall].flatMap((angle,index)=>{
    if(!angle)return []
    const n=Math.max(4,Math.ceil(steps*angle/360))
    const segment=sample(n,i=>{
      const t=i/n
      const displacement=[motion(t),1,1-motion(t),0][index]
      return polar(radius+lift*displacement,(start+t*angle)*rad)
    })
    start+=angle
    return segment
  })
}
function rounded({width,height,radius,steps}){
  const x=width/2-radius, y=height/2-radius
  check(Math.min(x,y)>1e-8,'Radius must be less than half of each side')
  return [[x,y],[-x,y],[-x,-y],[x,-y]].flatMap((p,i)=>arc(p,radius,i*tau/4,tau/4,steps))
}
function slot({length,width,steps}){
  const d=(length-width)/2
  check(d>1e-8,'Overall length must exceed slot width')
  return [...arc([d,0],width/2,-tau/4,tau/2,steps),...arc([-d,0],width/2,tau/4,tau/2,steps)]
}
function keyhole({head,neck,length,steps}){
  check(neck<head && length>head/2,'Use a narrower neck and separate the cap centre from the head')
  const angle=Math.asin(neck/head)
  return [...arc([0,length],neck/2,0,Math.PI,steps),
    ...arc([0,0],head/2,tau/4+angle,tau-2*angle,steps*2)]
}

function through(a,b,c){
  const ab=sub(b,a), ac=sub(c,a), d=2*cross(ab,ac)
  check(Math.abs(d)>1e-9*norm(ab)*norm(ac),'Use three distinct non-collinear points')
  const center=add(a,mul(left(sub(mul(ab,dot(ac,ac)),mul(ac,dot(ab,ab)))),1/d))
  return {center,radius:distance(a,center)}
}
function arcThrough({a,b,c,steps}){
  const {center,radius}=through(a,b,c)
  const angle=p=>Math.atan2(p[1]-center[1],p[0]-center[0])
  const sign=Math.sign(turn(a,b,c))
  const sweep=(start,end)=>sign*((sign*(angle(end)-angle(start))+tau)%tau)
  const ab=sweep(a,b),bc=sweep(b,c)
  const n=Math.max(1,Math.min(steps-1,Math.round(steps*ab/(ab+bc))))
  const result=[...arc(center,radius,angle(a),ab,n).slice(0,-1),...arc(center,radius,angle(b),bc,steps-n)]
  result[0]=a
  result[n]=b
  result[steps]=c
  return result
}

// De Boor evaluation of a clamped B-spline with unit-spaced interior knots.
function spline({controls,degree,steps}){
  const spans=controls.length-degree
  const eps=tolerance(controls)
  check(controls.some(p=>distance(p,controls[0])>eps),'Use more than one distinct spline control')
  check(spans>=1 && steps>=spans,'Supply degree + 1 or more controls and at least one sample per span')
  const knot=i=>Math.max(0,Math.min(i-degree,spans))
  return sample(steps+1,i=>{
    const t=spans*i/steps, k=Math.min(Math.floor(t)+degree,controls.length-1)
    const d=controls.slice(k-degree,k+1)
    for(let r=1;r<=degree;r++){
      for(let j=degree;j>=r;j--){
        const a=knot(j+k-degree), b=knot(j+1+k-r)
        d[j]=at(d[j-1],d[j],(t-a)/(b-a))
      }
    }
    return d[degree]
  })
}

function catenary({span,length,steps}){
  const ratio=length/span
  check(ratio>1+1e-8 && ratio<=100,'Length must exceed horizontal span by more than 1e-8 relative and at most 100 times span')
  let lo=0, hi=8
  for(let i=0;i<60;i++){
    const k=(lo+hi)/2
    if(Math.sinh(k)/k<ratio)lo=k
    else hi=k
  }
  const scale=span/(2*hi)
  return sample(steps+1,i=>[span*i/steps,
    scale*(Math.cosh(hi*(2*i/steps-1))-Math.cosh(hi))])
}

// Compare candidate edge pairs after bounding-box rejection. A distance
// tolerance scales with the part extent and coordinate precision.
function tolerance(points){
  let size=0, magnitude=0
  for(const p of points){
    magnitude=Math.max(magnitude,Math.abs(p[0]),Math.abs(p[1]))
    size=Math.max(size,distance(p,points[0]))
  }
  return Math.max(1e-9,1e-12*size,16*Number.EPSILON*magnitude)
}
function twiceArea(p){
  let sum=0
  for(let i=1;i<p.length-1;i++) sum+=turn(p[0],p[i],p[i+1])
  return sum
}
const prev=(p,i)=>p[(i+p.length-1)%p.length]
const next=(p,i)=>p[(i+1)%p.length]
function simple(points,strictConvex=false){
  const n=points.length, eps=tolerance(points)
  check(n>=3,'A closed profile needs at least three corners')
  const sign=Math.sign(twiceArea(points))
  let perimeter=0
  const edges=points.map((a,i)=>{
    const b=next(points,i), c=prev(points,i)
    const length=distance(a,b)
    check(length>eps,'Remove repeated points or vanishing edges')
    perimeter+=length
    const determinant=turn(c,a,b)
    const limit=eps*Math.max(length,distance(c,a))
    if(strictConvex)check(sign*determinant>limit,'Use a strictly convex polygon without straight corners')
    else if(Math.abs(determinant)<=limit)check(dot(sub(a,c),sub(b,a))>0,'Edges cannot double back')
    return {a,b,i,minX:Math.min(a[0],b[0]),maxX:Math.max(a[0],b[0]),
      minY:Math.min(a[1],b[1]),maxY:Math.max(a[1],b[1]),limit:eps*length}
  })
  check(Math.abs(twiceArea(points))>eps*perimeter,'Profile has no resolvable area')
  edges.sort((a,b)=>a.minX-b.minX)
  function separate(e,f){
    const d=turn(e.a,e.b,f.a), h=turn(e.a,e.b,f.b)
    return (d>e.limit && h>e.limit)||(d< -e.limit && h< -e.limit)
  }
  for(let i=0;i<n-1;i++){
    const a=edges[i]
    for(let j=i+1;j<n;j++){
      const b=edges[j]
      if(b.minX>a.maxX+eps)break
      const k=Math.abs(a.i-b.i)
      if(k===1||k===n-1||a.maxY+eps<b.minY||b.maxY+eps<a.minY)continue
      check(separate(a,b)||separate(b,a),'Profile edges intersect or nearly touch')
    }
  }
  return points
}
function convex(p){
  simple(p,true)
  return twiceArea(p)>0?p:p.slice().reverse()
}

function hull(points){
  const sorted=points.slice().sort(([x,y],[u,v])=>x-u||y-v)
  function chain(pts){
    const out=[]
    for(const p of pts){
      while(out.length>1 && turn(out.at(-2),out.at(-1),p)<=0)out.pop()
      out.push(p)
    }
    return out.slice(0,-1)
  }
  return simple([...chain(sorted),...chain(sorted.reverse())],true)
}
function miter({profile,distance:d}){
  const poly=convex(profile)
  const out=poly.map((v,i)=>{
    const a=unit(sub(v,prev(poly,i))), b=unit(sub(next(poly,i),v))
    const scale=1+dot(a,b)
    check(scale>1e-8,'Acute corner exceeds the miter limit')
    return add(v,mul(left(add(a,b)),-d/scale))
  })
  for(let i=0;i<poly.length;i++){
    const a=sub(next(poly,i),poly[i]), b=sub(next(out,i),out[i])
    check(dot(a,b)>0,'Inset would remove a side. Use a smaller inset')
  }
  return simple(out,true)
}
function corners(profile,trim,steps){
  const p=convex(profile)
  const cuts=p.map((v,i)=>{
    const a=unit(sub(prev(p,i),v)), b=unit(sub(next(p,i),v))
    const angle=Math.atan2(Math.abs(cross(a,b)),dot(a,b))
    const offset=steps?trim/Math.tan(angle/2):trim
    const first=add(v,mul(a,offset)), last=add(v,mul(b,offset))
    if(!steps)return {offset,points:[first,last]}
    const center=add(first,mul(left(a),-trim))
    const start=Math.atan2(first[1]-center[1],first[0]-center[0])
    const points=arc(center,trim,start,Math.PI-angle,steps)
    points[0]=first
    points[steps]=last
    return {offset,points}
  })
  for(let i=0;i<p.length;i++){
    check(cuts[i].offset+next(cuts,i).offset<distance(p[i],next(p,i)),
      'Adjacent corner trims overlap. Reduce the requested dimension')
  }
  return simple(cuts.flatMap(c=>c.points),true)
}

// Intersect a convex ring with consecutive oriented half planes.
function halfPlane(poly,signed){
  const out=[]
  for(let i=0;i<poly.length;i++){
    const a=poly[i], b=next(poly,i), first=signed(a), last=signed(b)
    if(first>=0)out.push(a)
    if((first<0&&last>0)||(first>0&&last<0))out.push(at(a,b,first/(first-last)))
  }
  const eps=tolerance(out)
  const clean=out.filter((p,i)=>distance(p,prev(out,i))>eps)
  check(clean.length>=3,'Intersection has no resolvable area')
  return clean
}
function clip({profile,window}){
  let p=convex(profile)
  const w=convex(window)
  for(let i=0;i<w.length;i++){
    const a=w[i], b=next(w,i)
    p=halfPlane(p,v=>turn(a,b,v))
  }
  return simple(p)
}
function voronoi({window,site,neighbors}){
  let poly=convex(window)
  for(const other of neighbors){
    const middle=at(site,other,.5), toward=unit(sub(site,other))
    poly=halfPlane(poly,p=>dot(toward,sub(p,middle)))
  }
  return simple(poly)
}

function transform({profile,scaleX,scaleY,angle,translate}){
  check(Math.min(Math.abs(scaleX),Math.abs(scaleY))>=1e-6,'Use nonzero scales')
  const xAxis=polar(scaleX,angle*rad),yAxis=left(polar(scaleY,angle*rad))
  return simple(profile.map(([x,y])=>add(translate,add(mul(xAxis,x),mul(yAxis,y)))))
}

function measure({profile}){
  const p=simple(profile)
  const area2=twiceArea(p)
  let center=[0,0], perimeter=0, ix=0, iy=0, ixy=0
  for(let i=0;i<p.length;i++){
    const a=sub(p[i],p[0]), b=sub(next(p,i),p[0])
    center=add(center,mul(add(a,b),cross(a,b)/(3*area2)))
    perimeter+=distance(a,b)
  }
  // Integrate directly around the centroid to avoid large origin shifts.
  for(let i=0;i<p.length;i++){
    const [x,y]=sub(sub(p[i],p[0]),center),[u,v]=sub(sub(next(p,i),p[0]),center)
    const scale=(x*v-y*u)*Math.sign(area2)/12
    ix+=scale*(y*y+y*v+v*v)
    iy+=scale*(x*x+x*u+u*u)
    ixy+=scale*(x*y+.5*(x*v+y*u)+u*v)
  }
  return {area:Math.abs(area2)/2,perimeter,centroid:add(p[0],center),ix,iy,ixy,
    winding:area2>0?'ccw':'cw'}
}

function minimumBox({points}){
  const poly=hull(points)
  let best
  for(let i=0;i<poly.length;i++){
    const axis=unit(sub(next(poly,i),poly[i])), normal=left(axis)
    let minX=Infinity,minY=Infinity,maxX=-Infinity,maxY=-Infinity
    for(const v of poly){
      const t=sub(v,poly[0]), x=dot(t,axis), y=dot(t,normal)
      minX=Math.min(minX,x)
      maxX=Math.max(maxX,x)
      minY=Math.min(minY,y)
      maxY=Math.max(maxY,y)
    }
    const width=maxX-minX,height=maxY-minY,area=width*height
    if(!best||area<best.area){
      const profile=[[minX,minY],[maxX,minY],[maxX,maxY],[minX,maxY]].map(
        ([x,y])=>add(poly[0],add(mul(axis,x),mul(normal,y))))
      best={profile,width,height,area,angle:Math.atan2(axis[1],axis[0])/rad}
    }
  }
  return best
}

function locate({profile,query}){
  simple(profile)
  let inside=false, best=Infinity, nearest, edge
  for(let i=0;i<profile.length;i++){
    const a=profile[i], b=next(profile,i)
    const e=sub(b,a), t=Math.max(0,Math.min(1,dot(e,sub(query,a))/dot(e,e)))
    const closest=at(a,b,t), d=distance(query,closest)
    if(d<best){best=d;nearest=closest;edge=i}
    if((a[1]>query[1])!==(b[1]>query[1]) &&
      (query[0]-a[0])<e[0]*(query[1]-a[1])/e[1])inside=!inside
  }
  return {location:best<=tolerance(profile)?'boundary':inside?'inside':'outside',distance:best,nearest,edge}
}

// Centered least squares for x² + y² = 2 a x + 2 b y + c.
function average(points){
  const origin=points[0]
  return add(origin,mul(points.reduce((sum,p)=>add(sum,sub(p,origin)),[0,0]),1/points.length))
}
function circleFit({points}){
  const mean=average(points)
  let xx=0,xy=0,yy=0,xr=0,yr=0
  for(const point of points){
    const [x,y]=sub(point,mean), r2=x*x+y*y
    xx+=x*x
    xy+=x*y
    yy+=y*y
    xr+=x*r2
    yr+=y*r2
  }
  const det=xx*yy-xy*xy
  check(det>1e-12*(xx+yy)**2,'Circle fit needs non-collinear points')
  const offset=[(xr*yy-yr*xy)/(2*det),(yr*xx-xr*xy)/(2*det)]
  const center=add(mean,offset),radius=Math.sqrt(dot(offset,offset)+(xx+yy)/points.length)
  const residuals=points.map(p=>distance(p,center)-radius)
  const rms=Math.sqrt(residuals.reduce((sum,r)=>sum+r*r,0)/points.length)
  return {center,radius,rms,residuals}
}
function tangents({center,radius,external}){
  const q=sub(external,center),d=norm(q)
  check(d>radius,'Choose a point outside the circle')
  const axis=unit(q),ratio=radius/d
  const middle=add(center,mul(axis,radius*ratio))
  const delta=mul(left(axis),radius*Math.sqrt(1-ratio*ratio))
  return {contacts:[add(middle,delta),sub(middle,delta)],length:Math.sqrt((d-radius)*(d+radius))}
}
function intersect({a,b,radiusA:r,radiusB:s}){
  const e=sub(b,a), d=norm(e)
  check(d>Math.abs(r-s) && d<r+s,'The circles must cross at two points')
  const u=unit(e), along=(r*r-s*s+d*d)/(2*d), mid=add(a,mul(u,along))
  const h=Math.sqrt((r+s-d)*(d+r-s)*(d+s-r)*(r+s+d))/(2*d)
  const offset=mul(left(u),h)
  check(h>tolerance([a,b]),'Intersections too close to resolve')
  return {points:[add(mid,offset),sub(mid,offset)],chord:2*h}
}

const positiveMeasure=num(0,1e22)
const moment=num(-1e42,1e42)
const cloud=arr(point,3,1024)
const two=arr(point,2,2)
export const sketch = [
  shape('gear','Involute spur gear','Sketch an external gear from tooth count, module, pressure angle in degrees and samples per flank. Uses radial roots and chord lands. No undercut correction.',
    gearFields, gear,involute),
  shape('rack','Linear gear rack','Draw straight flanks on a backing strip. Use the same module and pressure angle in degrees as the mating pinion.',
    {teeth:int(1,256),module:num(.05,100),pressureAngle:num(14,30),base:size},
    {teeth:12,module:2,pressureAngle:20,base:5},rack),
  shape('cam','Radial cam','Lay out a point-follower cam with cycloidal rise, dwell and return in degrees. Any remaining angle is low dwell.',
    {radius:size,lift:size,rise:num(1,358),dwell:num(0,358),fall:num(1,358),steps},
    {radius:18,lift:12,rise:100,dwell:60,fall:140,steps:120},cam),
  shape('rounded','Rounded panel','Create a centred panel from overall dimensions, corner radius and segments per quarter circle.',
    {width:size,height:size,radius:size,steps:divisions},
    {width:80,height:44,radius:8,steps:8},rounded),
  shape('slot','Capsule slot','Draw a horizontal slot from overall length and width, with the same segment count on each semicircle.',
    {length:size,width:size,steps:int(2,256)},
    {length:52,width:16,steps:24},slot),
  shape('keyhole','Keyhole slot','Join a circular head and smaller round-ended neck. Use head and neck diameters and centre spacing as length.',
    {head:size,neck:size,length:size,steps:int(3,256)},
    {head:22,neck:9,length:28,steps:20},keyhole),
  shape('ellipse','Elliptical section','Sample an ellipse from its horizontal and vertical semi-axes. Use a multiple of four steps to include all axis extrema.',
    {rx:size,ry:size,steps},{rx:42,ry:24,steps:64},
    ({rx,ry,steps})=>sample(steps,i=>[rx*Math.cos(tau*i/steps),ry*Math.sin(tau*i/steps)])),
  shape('polygon','Regular polygon','Draw equally spaced corners from a circumradius, starting at the positive x axis.',
    {sides:int(3,512),radius:size},{sides:6,radius:25},
    ({sides,radius})=>sample(sides,i=>polar(radius,tau*i/sides))),
  shape('star','Radial star','Alternate outer tips and inner valleys on two concentric circles. Keep the inner radius below the outer radius.',
    {tips:int(3,256),outer:size,inner:size},{tips:7,outer:34,inner:16},
    ({tips,outer,inner})=>{
      check(outer>inner,'Inner radius must be smaller than outer radius')
      return sample(2*tips,i=>polar(i%2?inner:outer,Math.PI*i/tips))
    }),
  shape('rosette','Scalloped rosette','Create a knob or ornament using a cosine variation in radius and evenly spaced lobes.',
    {lobes:int(2,64),radius:size,amplitude:size,steps},
    {lobes:8,radius:24,amplitude:5,steps:128},
    ({lobes,radius,amplitude,steps})=>{
      check(amplitude<radius && steps>=lobes*6,'Use amplitude below radius and at least six steps per lobe')
      return sample(steps,i=>polar(radius+amplitude*Math.cos(tau*i*lobes/steps),tau*i/steps))
    }),
  trace('arc','Arc through three points','Sweep from a to c through b. The middle point selects the major or minor arc.',
    {a:point,b:point,c:point,steps},{a:[-20,0],b:[0,12],c:[24,-3],steps:32},arcThrough),
  trace('spiral','Archimedean spiral','Draw a constant-pitch planar spiral using start radius and radial increase per full turn.',
    {start:num(0,10000),pitch:size,turns:num(.125,100),steps},
    {start:4,pitch:5,turns:3.5,steps:100},
    ({start,pitch,turns,steps})=>{
      check(steps>=8*turns,'Use at least eight steps per turn')
      return sample(steps+1,i=>polar(start+pitch*turns*i/steps,tau*turns*i/steps))
    }),
  trace('spline','Clamped B-spline','Trace an open uniform B-spline of degree 2 to 5 from ordered control points.',
    {controls:arr(point,3,128),degree:int(2,5),steps},
    {controls:[[0,0],[10,20],[20,24],[30,-8],[40,5],[52,10]],degree:3,steps:64},spline),
  trace('catenary','Hanging chain','Solve an equal-height catenary for horizontal span and unstretched chain length. Both support points lie at y = 0.',
    {span:size,length:num(.001,100000),steps},{span:40,length:52,steps:80},catenary),
  shape('hull','Convex outline','Find the tight convex boundary of a point cloud. Collinear interior points and duplicates are removed.',
    {points:cloud},{points:[...elbow,[8,4]]},({points})=>hull(points)),
  shape('transform','Place a profile','Scale each axis about the origin, rotate anticlockwise by an angle in degrees and translate. Negative scales flip the corresponding axis.',
    {profile:path,scaleX:num(-1000,1000),scaleY:num(-1000,1000),angle:num(-3600,3600),translate:point},
    {profile:elbow,scaleX:1.5,scaleY:1,angle:30,translate:[5,10]},transform),
  shape('offset','Parallel edge offset','Expand a strictly convex profile by signed distance at mitered corners. Negative values inset until an edge disappears.',
    {profile:path,distance:num(-10000,10000)},{profile:square,distance:2},miter),
  shape('fillet','Tangent corner rounds','Replace every strictly convex corner with an equal-radius tangent arc and the requested segments per corner.',
    {profile:arr(point,3,256),radius:size,steps:divisions},
    {profile:[[0,0],[40,0],[25,32]],radius:4,steps:12},
    ({profile,radius,steps})=>{
      check(profile.length*(steps+1)<=4096,'Reduce segments per corner')
      return corners(profile,radius,steps)
    }),
  shape('chamfer','Corner chamfers','Trim an equal distance along each adjoining edge of a strictly convex shape and join the cut ends.',
    {profile:arr(point,3,2048),distance:size},{profile:square,distance:4},
    ({profile,distance})=>corners(profile,distance,0)),
  shape('clip','Intersect convex profiles','Retain the common area of two strictly convex polygons. Reject contact-only intersections.',
    {profile:cloud,window:cloud},{profile:square,window:[[10,-4],[40,14],[14,30]]},clip),
  shape('voronoi','Bounded Voronoi cell','Find the region in a convex window closer to the selected site than any listed neighbour. Ties lie on the cell boundary.',
    {window:cloud,site:point,neighbors:arr(point,1,256)},
    {window:square,site:[14,12],neighbors:[[0,0],[28,5],[18,24],[0,16]]},voronoi),
  shape('minkowski','Convex tool envelope','Sweep a convex footprint around the convex hull of a point set. Both arguments are convexified. Supply footprint coordinates relative to the tool centre.',
    {points:arr(point,2,64),footprint:arr(point,3,64)},
    {points:[[0,0],[10,8],[25,12]],footprint:[[-3,0],[0,3],[3,0],[0,-3]]},
    ({points,footprint})=>hull(points.flatMap(a=>footprint.map(b=>add(a,b))))),
  tool('sketch.measure','Section properties','Compute area, perimeter, centroid and second moments about centroidal axes for a simple polygon. Product moment uses positive integral of xy.',
    closed,obj({area:positiveMeasure,perimeter:positiveMeasure,centroid:point,ix:moment,iy:moment,ixy:moment,winding:choice('ccw','cw')}),
    {profile:elbow},measure),
  tool('sketch.box','Minimum-area rectangle','Find the smallest enclosing rectangle over all hull edge orientations. Angle describes its width axis in degrees.',
    obj({points:cloud}),obj({profile:path,width:positiveMeasure,height:positiveMeasure,area:positiveMeasure,angle:num(-180,180)}),
    {points:[[0,0],[4,4],[3,5],[-1,1],[1,2]]},minimumBox),
  tool('sketch.locate','Point clearance','Classify a point against a simple polygon. Find its nearest boundary point, distance and zero-based edge index.',
    obj({profile:path,query:point}),obj({location:choice('inside','outside','boundary'),distance:positiveMeasure,nearest:point,edge:int(0,4095)}),
    {profile:elbow,query:[22,16]},locate),
  tool('sketch.circle_fit','Fit a circle','Fit a circle by algebraic least squares and report signed radial errors in input order and their root mean square.',
    obj({points:arr(point,3,4096)}),obj({center:point,radius:positiveMeasure,rms:positiveMeasure,residuals:arr(num(-1e12,1e12),3,4096)}),
    {points:[[8.1,0],[0,8],[-8,0],[0,-7.9],[5.65,5.65]]},circleFit),
  tool('sketch.tangents','Circle tangents','Locate both points of tangency and the straight contact length from an external point.',
    obj({center:point,radius:size,external:point}),obj({contacts:two,length:positiveMeasure}),
    {center:[0,0],radius:12,external:[28,16]},tangents),
  tool('sketch.intersections','Two-distance constraint','Solve two circle constraints for both possible joint positions and their separation.',
    obj({a:point,b:point,radiusA:size,radiusB:size}),obj({points:two,chord:positiveMeasure}),
    {a:[0,0],b:[24,0],radiusA:20,radiusB:15},intersect)
]

function gearPair({driver,driven,module,pressureAngle,steps,angle}){
  const minimumTeeth=Math.ceil(2/Math.sin(pressureAngle*rad)**2-1e-12)
  check(Math.min(driver,driven)>=minimumTeeth,'For this pressure angle each gear needs at least '+minimumTeeth+' teeth to avoid nominal undercut')
  const base={module,pressureAngle,steps}
  const centerDistance=module*(driver+driven)/2
  const speedRatio= -driver/driven
  function place(teeth,cx,rotation){
    const c=Math.cos(rotation),s=Math.sin(rotation)
    return involute({...base,teeth}).map(([x,y])=>[cx+x*c-y*s,x*s+y*c])
  }
  const first=angle*rad
  const second=Math.PI+Math.PI/driven+speedRatio*first
  const outlines=[place(driver,0,first),place(driven,centerDistance,second)]
  const cos=Math.cos(pressureAngle*rad)
  const reach=n=>Math.sqrt((n/2+1)**2-(cos*n/2)**2)
  const pathLength=reach(driver)+reach(driven)-(driver+driven)/2*Math.sin(pressureAngle*rad)
  const contactRatio=pathLength/(Math.PI*cos)
  return {outlines,folds:[[[0,0],[centerDistance,0]]],centerDistance,speedRatio,contactRatio,minimumTeeth}
}

function belt({radiusA:a,radiusB:b,spacing,steps}){
  check(spacing>a+b,'Separate the two pitch circles')
  const theta=Math.acos((a-b)/spacing)
  const arcA=tau-2*theta,arcB=2*theta
  const profile=[...arc([0,0],a,theta,arcA,steps),...arc([spacing,0],b,-theta,arcB,steps)]
  const length=2*Math.sqrt(spacing*spacing-(b-a)**2)+a*arcA+b*arcB
  return {profile,length,wrapA:arcA/rad,wrapB:arcB/rad}
}

// Fit a non-reflecting similarity by centered least squares on matched landmarks.
function register({profile,source,target}){
  check(source.length===target.length,'Use equal numbers of source and target landmarks')
  const origin=average(source), destination=average(target)
  let power=0, cosine=0, sine=0
  for(let i=0;i<source.length;i++){
    const u=sub(source[i],origin),v=sub(target[i],destination)
    power+=dot(u,u)
    cosine+=dot(u,v)
    sine+=cross(u,v)
  }
  check(power>tolerance(source)**2,'Use distinct source landmarks')
  const axis=[cosine/power,sine/power],scale=norm(axis)
  check(scale>=1e-6,'Landmarks do not determine a stable direct similarity')
  const place=p=>{
    const [x,y]=sub(p,origin)
    return add(destination,add(mul(axis,x),mul(left(axis),y)))
  }
  const residual=source.map((p,i)=>distance(place(p),target[i]))
  return {profile:simple(profile.map(place)),scale,angle:Math.atan2(sine,cosine)/rad,
    translate:place([0,0]),rms:Math.sqrt(residual.reduce((sum,d)=>sum+d*d,0)/source.length)}
}

// A full revolution is possible only if the rocker and coupler circles
// intersect strictly at BOTH extrema of the crank-tip to ground-pivot distance.
function linkage({ground,crank,coupler,rocker,along,normal,branch,steps}){
  const low=Math.abs(ground-crank), high=ground+crank
  const safety=1e-9*high
  check(low>Math.abs(coupler-rocker)+safety && high<coupler+rocker-safety,
    'This linkage cannot complete a full crank turn without a toggle or separation')
  const curve=[],joints=[]
  for(let i=0;i<steps;i++){
    const a=polar(crank,tau*i/steps)
    const b=intersect({a,b:[ground,0],radiusA:coupler,radiusB:rocker}).points[branch==='left'?0:1]
    const axis=unit(sub(b,a))
    joints.push(b)
    curve.push(add(a,add(mul(axis,along),mul(left(axis),normal))))
  }
  return {curve:[...curve,curve[0]],joints:[...joints,joints[0]]}
}

// Natural cubic parametric interpolation. Solve the tridiagonal system
// for internal second derivatives, using chord length as knot spacing.
function interpolate({points,steps}){
  const n=points.length
  check((n-1)*steps+1<=4096,'Reduce samples per span')
  const h=points.slice(1).map((q,i)=>distance(q,points[i]))
  check(Math.min(...h)>tolerance(points),'Remove coincident consecutive knots')
  const second=sample(n,()=>[0,0]),upper=[0]
  for(let i=1;i<n-1;i++){
    const a=h[i-1],b=h[i]
    const slope0=mul(sub(points[i],points[i-1]),1/a)
    const slope1=mul(sub(points[i+1],points[i]),1/b)
    const pivot=2*(a+b)-a*upper[i-1]
    upper.push(b/pivot)
    second[i]=mul(sub(mul(sub(slope1,slope0),6),mul(second[i-1],a)),1/pivot)
  }
  for(let i=n-2;i>=1;i--)second[i]=sub(second[i],mul(second[i+1],upper[i]))
  const result=[]
  for(let i=0;i<n-1;i++){
    for(let j=0;j<steps;j++){
      const b=j/steps,a=1-b
      const correction=add(mul(second[i],a**3-a),mul(second[i+1],b**3-b))
      result.push(add(at(points[i],points[i+1],b),mul(correction,h[i]**2/6)))
    }
  }
  return [...result,points.at(-1)]
}

// Equal-distance biarc. The control polygon for the two arcs has lengths
// d, 2d, d. The midpoint of the middle edge is the tangent join.
function biarc({a,b,start,end,steps}){
  const first=polar(1,start*rad),last=polar(1,end*rad),v=sub(b,a)
  check(norm(v)>tolerance([a,b]),'Use two distinct endpoints')
  const k=Math.max(0,2*(1-dot(first,last))),h=dot(v,add(first,last)),length2=dot(v,v)
  const root=Math.sqrt(h*h+k*length2)
  // Choose the less cancellation-prone form of the positive quadratic root.
  const d=h>0 ? length2/(root+h) : (root-h)/k
  check(Number.isFinite(d)&&d>0&&d<1000*norm(v),'Choose headings that permit a bounded forward join')
  const joint=add(at(a,b,.5),mul(sub(first,last),d/2))
  function piece(origin,direction){
    const chord=sub(joint,origin),height=cross(direction,chord)
    check(norm(chord)>tolerance([a,b,joint]),'A tangent segment has collapsed')
    if(Math.abs(height)<1e-10*norm(chord)){
      check(dot(chord,direction)>0,'A segment would reverse direction')
      return sample(steps+1,i=>at(origin,joint,i/steps))
    }
    const r=dot(chord,chord)/(2*height)
    const sweep=2*Math.atan2(height,dot(direction,chord))
    // Local half-angle formula keeps near-straight arcs stable.
    return sample(steps+1,i=>{
      const t=i*sweep/steps
      return add(origin,add(mul(direction,r*Math.sin(t)),mul(left(direction),2*r*Math.sin(t/2)**2)))
    })
  }
  return [...piece(a,first).slice(0,-1),joint,...piece(b,mul(last,-1)).slice(0,-1).reverse()]
}
const landmarks=arr(point,2,256)
const heading=num(-3600,3600)
sketch.push(
  tool('sketch.gear_pair','Spur gear pair','Place two standard pitch circles at nominal centre distance. Return phased outlines, signed driven/driver speed ratio, ideal contact ratio and nominal no-undercut threshold. Check physical interference separately.',
    obj({driver:gearFields.teeth,driven:gearFields.teeth,module:gearFields.module,
      pressureAngle:gearFields.pressureAngle,steps:gearFields.steps,angle:heading}),
    obj({outlines:arr(path,2,2),folds:arr(path,1,1),centerDistance:positiveMeasure,speedRatio:num(-12,0),
      contactRatio:num(0,100),minimumTeeth:int(1,100)}),
    {driver:18,driven:36,module:2,pressureAngle:20,steps:4,angle:0},gearPair),
  tool('sketch.belt','Open belt layout','Construct the outer tangents and wrap arcs of two separated pitch circles. Report exact pitch length and wrap angles in degrees for an uncrossed belt.',
    obj({radiusA:size,radiusB:size,spacing:num(.001,100000),steps:int(8,2047)}),
    obj({profile:path,length:positiveMeasure,wrapA:num(0,360),wrapB:num(0,360)}),
    {radiusA:12,radiusB:30,spacing:100,steps:48},belt),
  tool('sketch.register','Align landmarks','Fit a rotation, uniform scale and translation between paired landmark lists. Apply the fit to a profile and measure the landmark RMS in target units.',
    obj({source:landmarks,target:landmarks,profile:path}),
    obj({profile:path,scale:positiveMeasure,angle:num(-180,180),translate:point,rms:positiveMeasure}),
    {source:[[0,0],[10,0],[0,10]],target:[[2,4],[2,24],[-18,4]],profile:elbow},register),
  tool('sketch.linkage','Four-bar coupler trace','Trace one crank revolution and the moving rocker joint. Specify the pen position relative to the crank pin by distances along and left of the coupler. Branch is relative to the line from the crank pin to the fixed rocker pivot.',
    obj({ground:size,crank:size,coupler:size,rocker:size,along:num(-10000,10000),
      normal:num(-10000,10000),branch:choice('left','right'),steps}),
    obj({curve:path,joints:path}),
    {ground:50,crank:18,coupler:55,rocker:42,along:28,normal:30,branch:'left',steps:120},linkage),
  trace('interpolate','Fit a curve through knots','Interpolate ordered points with a natural cubic spline in chord length. Steps are per interval. The curve may overshoot sharp corners.',
    {points:arr(point,2,128),steps:int(2,256)},
    {points:[[0,0],[10,20],[25,15],[40,-2],[60,22]],steps:16},interpolate),
  trace('biarc','Tangent arc join','Join two points with two circular arcs sharing a tangent. Use start and end travel headings in degrees and samples per arc. Straight pieces are permitted.',
    {a:point,b:point,start:heading,end:heading,steps:int(2,1024)},
    {a:[0,0],b:[50,24],start:0,end:0,steps:24},biarc)
)
