// Interpret one bounded SVG subpath. No markup, CSS, URLs or external resources.
import {requireInput as need,number,list,text} from './schema.mjs'
import {num} from './vector.mjs'
export const curve=text(18000),xy=list(number(-100000,100000),2,2)
export const wave='M 20 270 C 170 10 320 40 460 190 Q 660 360 880 95'
export function parseCurve(src){
 need(!/(?:^|[a-zA-Z,])\s*,|,\s*(?:[a-zA-Z]|$)/.test(src),'Misplaced comma in path')
 const tokens=src.match(/[a-zA-Z]|[-+]?(?:\d*\.\d+|\d+\.?\d*)/g)||[]
 need(!src.replace(/[a-zA-Z]|[-+]?(?:\d*\.\d+|\d+\.?\d*)/g,'').replace(/[ \r\n\t,]/g,'')&&tokens.length<=1800,'Use a single short M L H V C Q Z path')
 need(tokens.length>=4&&/^[Mm]$/.test(tokens[0]),'Start the path with M and a coordinate pair')
 const counts={M:2,L:2,H:1,V:1,Q:4,C:6,Z:0},parts=[],bounds=[]
 let x=0,y=0,index=0,action
 while(index<tokens.length){
  if(/^[A-Za-z]$/.test(tokens[index]))action=tokens[index++]
  const label=action.toUpperCase(),delta=label!==action
  need(Object.hasOwn(counts,label)&&parts.length<=256,'Only M L H V C Q Z commands and up to 256 segments are supported')
  need(!parts.length||label!=='M','Use one continuous path')
  const n=counts[label],nums=tokens.slice(index,index+n).map(Number)
  need(nums.length===n&&nums.every(k=>Number.isFinite(k)&&Math.abs(k)<=200000),'Invalid or missing path coordinates')
  index+=n
  if(label==='Z'){
   need(parts.length>=3&&index===tokens.length,'Z may only close the final segment')
   parts.push(['Z']);break
  }
  if(delta)for(let j=0;j<nums.length;j++)nums[j]+=label==='V'||j%2?y:x
  if(label==='H')nums.push(y)
  if(label==='V')nums.unshift(x)
  need(nums.every(k=>Math.abs(k)<=100000),'Coordinates exceed drawing limits')
  for(let j=0;j<nums.length;j++)nums[j]=Number(num(nums[j]))
  for(let i=0;i<nums.length;i+=2)bounds.push([nums[i],nums[i+1]])
  x=nums.at(-2);y=nums.at(-1)
  parts.push([['H','V'].includes(label)?'L':label,...nums])
  if(label==='M')action=delta?'l':'L'
 }
 const d=parts.map(([op,...v])=>op+v.map(num).join(' ')).join(' ')
 const shape=traversal(segments({parts})),length=shape.length
 need(Number.isFinite(length)&&length>=.001&&length<1e8,'Provide a nonzero path with finite length')
 const at=s=>{
  const p=shape.point(Math.max(0,Math.min(length,s)))
  need(Number.isFinite(p.x)&&Number.isFinite(p.y),'Path does not have a defined sample')
  return [p.x,p.y]
 }
 const pose=s=>{
  const [x,y]=at(s)
  const step=Math.min(.03,length/500)
  const a=at(s-step),b=at(s+step)
  need(Math.hypot(b[1]-a[1],b[0]-a[0])>1e-12,'Undefined tangent at cusp or zero-length segment')
  return {x,y,angle:Math.atan2(b[1]-a[1],b[0]-a[0])*180/Math.PI}
 }
 return {at,pose,length,d,bounds,parts,shape,closed:parts.at(-1)[0]==='Z'}
}
export function extent(points){
 const xs=points.map(p=>p[0]),ys=points.map(p=>p[1])
 return [Math.min(...xs),Math.min(...ys),Math.max(...xs),Math.max(...ys)]
}

export const distance=([x,y],[u,v])=>Math.hypot(u-x,v-y)
export function segments({parts}){
 const start=parts[0].slice(1)
 let p=start
 return parts.slice(1).map(([op,...nums])=>{
  const nodes=[p]
  if(op==='Z')nodes.push(start)
  for(let i=0;i<nums.length;i+=2)nodes.push(nums.slice(i,i+2))
  p=nodes.at(-1)
  return nodes
 })
}
export function serialize(segments,close=false){
 const pair=p=>p.map(num).join(' ')
 let out='M'+pair(segments[0][0])
 for(const nodes of segments){
  out+=['','','L','Q','C'][nodes.length]+nodes.slice(1).map(pair).join(' ')
 }
 return out+(close?'Z':'')
}
export function split(nodes,t){
 let ps=nodes
 const left=[],right=[]
 while(ps.length){
  left.push(ps[0]);right.unshift(ps.at(-1))
  ps=ps.slice(1).map((p,i)=>p.map((v,j)=>ps[i][j]*(1-t)+v*t))
 }
 return {left,right,at:left.at(-1)}
}
function roots(a,b,c){
 if(Math.abs(a)<1e-14)return Math.abs(b)<1e-14?[]:[-c/b]
 const d=b*b-4*a*c
 return d>0?[(-b+Math.sqrt(d))/(2*a),(-b-Math.sqrt(d))/(2*a)]:d===0?[-b/(2*a)]:[]
}
export function exactBounds(paths){
 const ps=[]
 for(const nodes of paths){
  ps.push(nodes[0],nodes.at(-1))
  if(nodes.length===2)continue
  for(let j=0;j<2;j++){
   const [a,b,c,d]=nodes.map(r=>r[j])
   const ts=d==null?roots(0,a-2*b+c,b-a):roots(-a+3*b-3*c+d,2*(a-2*b+c),b-a)
   for(const t of ts)if(t>0&&t<1)ps.push(split(nodes,t).at)
  }
 }
 return extent(ps)
}
export function validStroke(ps){
 need(ps.every((p,i)=>!i||distance(p,ps[i-1])>.001),'Separate consecutive points')
 return ps
}
export function segmentDistance([x,y],[a,b],[c,d]){
 const u=c-a,v=d-b
 const t=Math.max(0,Math.min(1,((x-a)*u+(y-b)*v)/(u*u+v*v||1)))
 return Math.hypot(x-a-u*t,y-b-v*t)
}
export function reduceStroke(ps,tolerance){
 const keep=new Set([0,ps.length-1]),stack=[[0,ps.length-1]]
 let error=0
 while(stack.length){
  const [i,j]=stack.pop()
  let d=0,chosen
  for(let k=i+1;k<j;k++){
   const dist=segmentDistance(ps[k],ps[i],ps[j])
   if(dist>d){d=dist;chosen=k}
  }
  if(d>tolerance){
   keep.add(chosen);stack.push([i,chosen],[chosen,j])
  }else error=Math.max(error,d)
 }
 return {points:ps.filter((_,i)=>keep.has(i)),error,removed:ps.length-keep.size}
}
export function smoothStroke(ps,tension){
 const curves=[]
 for(let i=1;i<ps.length;i++){
  const p=ps[i-1],q=ps[i]
  const a=ps[i-2]||p,b=ps[i+1]||q
  curves.push([p,p.map((v,j)=>v+(q[j]-a[j])*tension/6),q.map((v,j)=>v-(b[j]-p[j])*tension/6),q])
 }
 return curves
}

// Adaptive Gauss–Legendre integration. Cache monotone intervals and invert
// the arc metric locally, keeping distances and tangent placement consistent.
function span(nodes){
 const start=nodes[0],end=nodes.at(-1)
 if(nodes.length===2){
  const length=distance(start,end)
  return {length,point:s=>{
   const t=length?s/length:0
   return {x:start[0]+t*(end[0]-start[0]),y:start[1]+t*(end[1]-start[1])}
  }}
 }
 const d=nodes.length-1
 const [a,b,c]=nodes.slice(1).map((p,i)=>p.map((v,j)=>(v-nodes[i][j])*d))
 const speed=t=>{
  const u=1-t
  if(d===2)return Math.hypot(u*a[0]+t*b[0],u*a[1]+t*b[1])
  return Math.hypot(u*u*a[0]+2*t*u*b[0]+t*t*c[0],u*u*a[1]+2*t*u*b[1]+t*t*c[1])
 }
 const integrate=(lo,hi)=>{
  const m=(lo+hi)/2,h=(hi-lo)/2,s=h*.5384693101056831,l=h*.906179845938664
  return h*(speed(m)*.5688888888888889+(speed(m-s)+speed(m+s))*.4786286704993665+(speed(m-l)+speed(m+l))*.2369268850561891)
 }
 const table=[]
 let length=0
 const refine=(lo,hi,base,depth)=>{
  const m=(lo+hi)/2,p=integrate(lo,m),q=integrate(m,hi)
  if(depth>=18||Math.abs(p+q-base)<1e-11*(1+p+q)){
   table.push({lo,hi,s:length});length+=p+q
   return
  }
  refine(lo,m,p,depth+1);refine(m,hi,q,depth+1)
 }
 refine(0,1,integrate(0,1),0)
 function point(s){
  if(s<=0)return {x:start[0],y:start[1]}
  if(s>=length)return {x:end[0],y:end[1]}
  const interval=locate(table,s)
  let {lo,hi}=interval
  const k=s-interval.s
  for(let i=0;i<32;i++){
   const m=(lo+hi)/2
   if(integrate(interval.lo,m)<k)lo=m
   else hi=m
  }
  const [x,y]=split(nodes,(lo+hi)/2).at
  return {x,y}
 }
 return {length,point}
}
function locate(items,s){
 let lo=0,hi=items.length
 while(hi-lo>1){
  const i=(lo+hi)>>1
  if(items[i].s<=s)lo=i
  else hi=i
 }
 return items[lo]
}
function traversal(paths){
 let length=0
 const spans=[]
 for(const nodes of paths){
  const part=span(nodes)
  if(part.length>0){
   spans.push({...part,s:length})
   length+=part.length
  }
 }
 return {length,spans,point:s=>{
  const p=locate(spans,s)
  return p.point(s-p.s)
 }}
}
