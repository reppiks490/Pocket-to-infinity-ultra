// Truncated Taylor arithmetic. Entry i is the ith derivative divided by i factorial.
import {requireInput as need} from './schema.mjs'
import {expression,evaluate,unary} from './expression.mjs'
function finite(k){
 need(Number.isFinite(k)&&Math.abs(k)<1e120,'The expression is singular or outside the numerical range')
 return k
}
function vector(n,a,b=0){
 const t=Array(n).fill(0);t[0]=a
 if(n>1)t[1]=b
 return t
}
function add(a,b,f=1){return a.map((v,i)=>v+f*b[i])}
function product(a,b){
 const c=vector(a.length,0)
 for(let j=0;j<a.length;j++)for(let i=0;i<=j;i++)c[j]+=a[i]*b[j-i]
 return c
}
function ratio(a,b){
 need(b[0]!==0,'Division by zero')
 const c=a.slice()
 for(let j=0;j<c.length;j++){
  for(let i=1;i<=j;i++)c[j]-=b[i]*c[j-i]
  c[j]/=b[0]
 }
 return c
}
function pow(a,k){
 need(k>0||a[0]!==0,'Zero cannot have that exponent')
 if(k<0)return pow(ratio(vector(a.length,1),a),-k)
 let p=vector(a.length,1)
 for(;k;k>>=1){
  if(k&1)p=product(p,a)
  if(k>1)a=product(a,a)
 }
 return p
}
function primitive(u,rhs,value){
 const out=vector(u.length,value)
 for(let i=1;i<u.length;i++){
  for(let j=1;j<=i;j++)out[i]+=j*u[j]*rhs[i-j]
  out[i]/=i
 }
 return out
}
function calc(op,u,v){
 const n=u.length,x=u[0]
 if(op==='neg')return u.map(x=>-x)
 if(op==='+')return add(u,v)
 if(op==='-')return add(u,v,-1)
 if(op==='*')return product(u,v)
 if(op==='/')return ratio(u,v)
 if(op==='^')return pow(u,v)
 if(op==='sqrt'){
  need(x>0||n===1&&x===0,'Square root requires a nonnegative value, positive for derivatives')
  const out=vector(n,Math.sqrt(x))
  for(let i=1;i<n;i++){
   let k=u[i]
   for(let j=1;j<i;j++)k-=out[j]*out[i-j]
   out[i]=k/(2*out[0])
  }
  return out
 }
 const one=vector(n,1)
 if(op==='ln'){
  need(x>0,'Natural logarithm requires a positive value')
  return primitive(u,ratio(one,u),Math.log(x))
 }
 if(op==='atan')return primitive(u,ratio(one,add(one,product(u,u))),Math.atan(x))
 if(op==='exp'){
  const y=vector(n,Math.exp(x))
  for(let i=1;i<n;i++){
   for(let j=1;j<=i;j++)y[i]+=j*u[j]*y[i-j]
   y[i]/=i
  }
  return y
 }
 const hyper=op==='sinh'||op==='cosh'
 need(hyper||Math.abs(x)<1e12,'Trigonometric argument too large for reliable reduction')
 const s=vector(n,hyper?Math.sinh(x):Math.sin(x)),c=vector(n,hyper?Math.cosh(x):Math.cos(x))
 for(let i=1;i<n;i++){
  for(let j=1;j<=i;j++){
   s[i]+=j*u[j]*c[i-j]
   c[i]+=(hyper?1:-1)*j*u[j]*s[i-j]
  }
  s[i]/=i;c[i]/=i
 }
 if(op==='tan'){
  need(Math.abs(c[0])>1e-13,'Tangent is singular at this angle')
  return ratio(s,c)
 }
 return op==='sin'||op==='sinh'?s:c
}
export function engine(limit=3000000){
 let operations=0,calls=0
 function compile(text,names=['x']){
  const ast=expression(text,names,unary,['pi','e'])
  return (x,y=0,order=0,dx=1,dy=0)=>{
   operations+=ast.length*(order+1)**2
   calls++
   need(operations<=limit,'Computation budget reached. Reduce the interval or simplify the formula')
   const n=order+1
   return evaluate(ast,(op,a,b)=>{
    if(op==='variable')return a==='y'?vector(n,finite(y),dy):vector(n,finite(x),dx)
    if(op==='constant')return vector(n,a==='pi'?Math.PI:Math.E)
    if(op==='decimal')return vector(n,Number(a))
    return calc(op,a,b).map(finite)
   })
  }
 }
 return {compile,calls:()=>calls}
}
export function derivatives(p){
 let factorial=1
 return p.map((v,i)=>finite(v*(factorial*=i||1)))
}
export function gradient(f,x,y,second=false){
 const a=f(x,y,second?2:1),b=f(x,y,second?2:1,0,1)
 const gradient=[a[1],b[1]]
 if(!second)return {value:a[0],gradient}
 const mixed=f(x,y,2,1,1)[2]-a[2]-b[2]
 return {value:a[0],gradient,mixed,xx:2*a[2],yy:2*b[2]}
}
export function range(a,b){
 need(b>a&&b-a>=1e-8,'Use an increasing interval at least 0.00000001 wide')
}
export function bracket(fn,a,b){
 range(a,b)
 const value=x=>fn(x)
 let [u]=value(a),[v]=value(b)
 if(u===0)return {x:a,iterations:0,residual:u}
 if(v===0)return {x:b,iterations:0,residual:v}
 need(Math.sign(u)!==Math.sign(v),'Choose endpoints on opposite sides of a zero')
 let x=(a+b)/2
 for(let i=1;i<=96;i++){
  const [z,g]=value(x)
  if(z===0||Math.abs(z)<=1e-11&&b-a<=1e-7*Math.max(1,Math.abs(x)))return {x,iterations:i,residual:z}
  if(Math.sign(u)===Math.sign(z)){a=x;u=z}
  else b=x
  const next=x-z/g,margin=(b-a)*.08
  x=next>a+margin&&next<b-margin?next:(a+b)/2
 }
 need(false,'Did not converge to a finite zero. Check for discontinuities')
}
// Embedded 7-point Gauss and 15-point Kronrod quadrature.
const nodes=[.9914553711208126,.9491079123427585,.8648644233597691,.7415311855993945,.5860872354676911,.4058451513773972,.20778495500789847]
const kw=[.022935322010529225,.06309209262997855,.10479001032225018,.14065325971552592,.1690047266392679,.1903505780647854,.20443294007529889]
const gw=[0,.1294849661688697,0,.27970539148927667,0,.3818300505051189,0]
export function integrate(fn,start,end){
 range(start,end)
 let samples=0,value=0,error=0
 const f=x=>{need(++samples<=45000,'Too many integration samples');return finite(fn(x))}
 const segment=(a,b,depth)=>{
  const c=(a+b)/2,h=(b-a)/2,mid=f(c)
  let k=mid*.20948214108472783,g=mid*.4179591836734694
  for(let j=0;j<7;j++){
   const step=h*nodes[j],s=f(c-step)+f(c+step)
   k+=kw[j]*s;g+=gw[j]*s
  }
  const err=Math.abs((k-g)*h)
  return {a,b,depth,value:k*h,error:err}
 }
 // Keep the tolerance global. A finite integral may have an unbounded
 // endpoint derivative even when its contribution on a short span is tiny.
 const queue=[],step=(end-start)/8
 function push(s){queue.push(s);value+=s.value;error+=s.error}
 for(let j=0;j<9;j++)f(j===8?end:start+j*step)
 for(let j=0;j<8;j++)push(segment(start+j*step,j===7?end:start+(j+1)*step,0))
 while(error>1e-10+1e-9*Math.abs(value)){
  let index=0
  for(let j=1;j<queue.length;j++)if(queue[j].error>queue[index].error)index=j
  const q=queue[index],{a,b,depth}=q,c=(a+b)/2
  need(depth<32&&a<c&&c<b,'Integration error did not converge. Check breaks, poles or rapid oscillation')
  queue[index]=queue.at(-1);queue.pop()
  error-=q.error;value-=q.value
  push(segment(a,c,depth+1));push(segment(c,b,depth+1))
 }
 return {value:finite(value),error:finite(Math.max(0,error)),samples}
}
// Adaptive RK4 step doubling with a fifth-order correction and fixed report coordinates.
export function trajectory(rhs,start,end,initial,intervals){
 range(start,end)
 let x=start,y=initial,h=(end-start)/intervals,evaluations=0,rejected=0,accepted=0
 function f(x,y){
  need(++evaluations<=48000,'Step budget reached. This equation may be stiff')
  return rhs(x,y)[0]
 }
 function rk(x,y,h){
  const a=f(x,y),b=f(x+h/2,y+h*a/2),c=f(x+h/2,y+h*b/2),d=f(x+h,y+h*c)
  return finite(y+h*(a+2*b+2*c+d)/6)
 }
 const points=[[x,y]]
 for(let i=1;i<=intervals;i++){
  const stop=i===intervals?end:start+(end-start)*i/intervals
  while(x<stop){
   h=Math.min(h,stop-x)
   need(x+h>x,'Integration step underflow')
   const full=rk(x,y,h),partial=rk(x,y,h/2),half=rk(x+h/2,partial,h/2)
   const correction=(half-full)/15,tolerance=1e-10*(1+Math.max(Math.abs(y),Math.abs(half)))
   const scale=Math.abs(correction)/tolerance
   if(scale<=1){
    y=finite(half+correction)
    x=h===stop-x?stop:x+h
    accepted++
   }else rejected++
   h*=Math.min(3,Math.max(.12,.9*scale**-.2))
  }
  points.push([stop,y])
 }
 return {points,last:y,evaluations,accepted,rejected}
}
