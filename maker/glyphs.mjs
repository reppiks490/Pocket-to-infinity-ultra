// Decoder for curated geometry records only. No markup parser, style, references or transforms.
const fields={
 line:'x1 y1 x2 y2', polygon:'points', polyline:'points', path:'d',
 circle:'cx cy r', ellipse:'cx cy rx ry', rect:'x y width height rx ry'
}
const decimal=/[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?/y
const tau=Math.PI*2
function check(ok){
 if(!ok)throw new Error('Invalid or unsupported symbol geometry')
}
function scalar(value){
 const n=Number(value)
 check(Number.isFinite(n)&&Math.abs(n)<=4096)
 return n
}
function tokens(source){
 check(typeof source==='string'&&source.length<=8192)
 const result=[]
 let arcIndex=-1
 for(let i=0;i<source.length;){
  const c=source[i]
  if(/\s/.test(c)){i++;continue}
  if(c===','){
   check(typeof result.at(-1)==='number'&&/^\s*[+.\d-]/.test(source.slice(i+1)))
   i++;continue
  }
  if(/[MmLlVvHhCcSsAaZz]/.test(c)){
   arcIndex=c==='a'||c==='A'?0:-1
   result.push(c);i++;continue
  }
  if(arcIndex>=0){
   // Flags consume one digit each, even with no delimiter before the next value.
   const flag=arcIndex===3||arcIndex===4
   arcIndex=(arcIndex+1)%7
   if(flag){check(c==='0'||c==='1');result.push(Number(c));i++;continue}
  }
  decimal.lastIndex=i
  const match=decimal.exec(source)
  check(match)
  result.push(scalar(match[0]))
  i=decimal.lastIndex
 }
 return result
}

// Piecewise linear interpolation has maximum error <= max|f''| * step^2 / 8.
// For cubic curves f'' is linear. Ellipse acceleration is bounded by the major radius.
function sample(out,end,bound,point,quarters=1){
 const n=quarters*Math.max(1,Math.ceil(Math.sqrt(bound/(8*.008))/quarters))
 check(out.length+n<=16384)
 for(let i=1;i<n;i++)out.push(point(i/n))
 out.push(end)
}
function cubic(out,b,c,d){
 const a=out.at(-1)
 const bend=(p,q,r)=>Math.hypot(p[0]-2*q[0]+r[0],p[1]-2*q[1]+r[1])
 sample(out,d,6*Math.max(bend(a,b,c),bend(b,c,d)),t=>{
  const u=1-t
  return [0,1].map(k=>u**3*a[k]+3*u*u*t*b[k]+3*u*t*t*c[k]+t**3*d[k])
 })
}
function arc(out,rx,ry,rotation,large,sweep,end){
 check((large===0||large===1)&&(sweep===0||sweep===1)&&rx>=0&&ry>=0)
 const [x,y]=out.at(-1), [u,v]=end
 if(x===u&&y===v)return
 if(!rx||!ry){out.push(end);return}
 // SVG endpoint to center conversion in the rotated unit circle.
 const phi=rotation*Math.PI/180, cs=Math.cos(phi), sn=Math.sin(phi)
 let dx=(cs*(x-u)+sn*(y-v))/(2*rx),dy=(cs*(y-v)-sn*(x-u))/(2*ry)
 const norm=Math.hypot(dx,dy)
 check(Number.isFinite(norm)&&norm>0)
 const scale=Math.max(1,norm)
 rx*=scale;ry*=scale;dx/=scale;dy/=scale
 const shift=(large===sweep?-1:1)*Math.sqrt(Math.max(0,1-norm*norm))
 const cx=shift*dy/Math.min(1,norm), cy=-shift*dx/Math.min(1,norm)
 const start=Math.atan2(dy-cy,dx-cx)
 let span=Math.atan2(-dy-cy,-dx-cx)-start
 if(sweep&&span<0)span+=tau
 if(!sweep&&span>0)span-=tau
 sample(out,end,span*span*Math.max(rx,ry),t=>{
  const angle=start+t*span
  const a=rx*(cx+Math.cos(angle)), b=ry*(cy+Math.sin(angle))
  return [(x+u)/2+cs*a-sn*b,(y+v)/2+sn*a+cs*b]
 })
}
function close(out){
 const [x,y]=out[0], [u,v]=out.at(-1)
 if(x!==u||y!==v)out.push([x,y])
}
function path(record){
 const data=tokens(record)
 check(data[0]==='M'||data[0]==='m')
 let i=0,cmd,last,p=[0,0],out=[],finished=0
 const paths=[]
 const read=()=>{
  const n=data[i++]
  check(typeof n==='number')
  return n
 }
 while(i<data.length){
  if(typeof data[i]==='string')cmd=data[i++]
  check(cmd)
  const op=cmd.toUpperCase(),relative=cmd!==op
  const [x,y]=p, coord=k=>read()+(relative?p[k]:0)
  const point=()=>[coord(0),coord(1)]
  let next
  if(op==='M'){
   finished+=out.length
   out=[point()]
   paths.push(out)
   cmd=relative?'l':'L'
  }else if(op==='Z'){
   check(out.length)
   close(out)
   finished+=out.length
   cmd=null
   p=out[0]
   out=[]
   last=null
   continue
  }else{
   if(!out.length){out=[p];paths.push(out)}
   if(op==='L')out.push(point())
   if(op==='H')out.push([coord(0),y])
   if(op==='V')out.push([x,coord(1)])
   if(op==='C'||op==='S'){
    const c1=op==='C'?point():last?[2*x-last[0],2*y-last[1]]:p
    next=point()
    cubic(out,c1,next,point())
   }
   if(op==='A')arc(out,read(),read(),read(),read(),read(),point())
  }
  check(finished+out.length<=16384)
  last=next
  p=out.at(-1)
 }
 return paths.filter(points=>points.length>1)
}
function shape(pair){
 check(Array.isArray(pair)&&pair.length===2)
 const [tag,a]=pair
 check(typeof tag==='string'&&Object.hasOwn(fields,tag)&&a&&typeof a==='object'&&!Array.isArray(a))
 const allowed=fields[tag].split(' ')
 for(const key of Object.keys(a))check(allowed.includes(key)&&typeof a[key]==='string')
 const num=(key,fallback)=>{
  if(!Object.hasOwn(a,key)){check(fallback!==undefined);return fallback}
  const values=tokens(a[key])
  check(values.length===1&&typeof values[0]==='number')
  return values[0]
 }
 if(tag==='path')return path(a.d)
 if(tag==='polygon'||tag==='polyline'){
  const data=tokens(a.points),out=[]
  check(data.length>=(tag==='polygon'?6:4)&&data.length%2===0&&data.every(Number.isFinite))
  for(let i=0;i<data.length;i+=2)out.push([data[i],data[i+1]])
  if(tag==='polygon')close(out)
  return [out]
 }
 if(tag==='line')return [[[num('x1'),num('y1')],[num('x2'),num('y2')]]]
 if(tag==='rect'){
  const x=num('x',0),y=num('y',0),w=num('width'),h=num('height')
  const rx=Math.min(w/2,num('rx',num('ry',0))),ry=Math.min(h/2,num('ry',num('rx',0)))
  check(w>0&&h>0&&rx>=0&&ry>=0)
  if(!rx||!ry)return [[[x,y],[x+w,y],[x+w,y+h],[x,y+h],[x,y]]]
  const out=[[x+rx,y]]
  function corner(u,v,p,q){
   if(out.at(-1)[0]!==u||out.at(-1)[1]!==v)out.push([u,v])
   arc(out,rx,ry,0,0,1,[p,q])
  }
  corner(x+w-rx,y,x+w,y+ry)
  corner(x+w,y+h-ry,x+w-rx,y+h)
  corner(x+rx,y+h,x,y+h-ry)
  corner(x,y+ry,x+rx,y)
  return [out]
 }
 const x=num('cx',0),y=num('cy',0)
 const rx=num(tag==='circle'?'r':'rx'),ry=tag==='circle'?rx:num('ry')
 check(rx>0&&ry>0)
 const out=[[x+rx,y]]
 sample(out,[x+rx,y],tau*tau*Math.max(rx,ry),t=>[x+rx*Math.cos(tau*t),y+ry*Math.sin(tau*t)],4)
 return [out]
}
export function strokes(shapes){
 check(Array.isArray(shapes)&&shapes.length<=256)
 const result=[]
 let total=0
 for(const pair of shapes)for(const points of shape(pair)){
  total+=points.length
  check(total<=65536&&points.every(([x,y])=>Number.isFinite(x)&&Number.isFinite(y)))
  result.push(points)
 }
 return result
}
