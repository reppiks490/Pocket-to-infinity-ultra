import {kit,number,integer,text,list,choice,real,nullable,count,fileSchema,requireInput as need} from '../schema.mjs'
import {engine,derivatives,gradient,range,bracket,integrate,trajectory} from '../calculus.mjs'
import {points,plate,path,txt,fmt,ink,sub,line,circ,light,color,bounds,range as linear} from '../vector.mjs'
const scalar=number(-1e6,1e6),formula=text(700),expression={expression:formula}
const span={start:scalar,end:scalar},pair=list(real,2,2),xy={x:scalar,y:scalar}
const cart={...expression,...span},curve={x:formula,y:formula},both=['x','y']
const wave={expression:'sin(x)*exp(-x/5)',start:0,end:6}
const flower={x:'(2+sin(5*t))*cos(t)',y:'(2+sin(5*t))*sin(t)',start:0,end:2*Math.PI}
const curvePoint=(x,y,t)=>[x(t)[0],y(t)[0]]
const sweep=(a,b,n,fn)=>Array.from({length:n+1},(_,i)=>fn(i===n?b:a+(b-a)*i/n))
const dot=(p,q)=>p[0]*q[0]+p[1]*q[1]
const move=([x,y],d,h)=>[x+h*d[0],y+h*d[1]]
function draw(name,caption,detail,X,Y,body,unit=false){
 let [lo,hi]=X,[bot,top]=Y
 if(unit){
  const step=Math.max((hi-lo)/870,(top-bot)/424),xc=(hi+lo)/2,yc=(top+bot)/2
  lo=xc-435*step;hi=xc+435*step;bot=yc-212*step;top=yc+212*step
 }
 const x=linear(lo,hi,120,990),y=linear(bot,top,588,164),screen=([a,b])=>[x(a),y(b)]
 let art=''
 for(const v of sweep(lo,hi,5,v=>v))art+=line(x(v),164,x(v),588)+txt(x(v),619,fmt(v),15,sub,'middle')
 for(const v of sweep(bot,top,4,v=>v))art+=line(120,y(v),990,y(v))+txt(104,y(v)+5,fmt(v),15,sub,'end')
 if(lo<=0&&hi>=0)art+=line(x(0),164,x(0),588,sub,1.2)
 if(bot<=0&&top>=0)art+=line(120,y(0),990,y(0),sub,1.2)
 art+='<defs><clipPath id="window"><rect x="120" y="164" width="870" height="424"/></clipPath></defs><g clip-path="url(#window)">'+body(screen)+'</g>'
 return plate(name,caption,'Calculus',detail,art,1).file
}
function solveSystem({first,second,x,y}){
 const {compile}=engine(),f=compile(first,both),g=compile(second,both)
 for(let i=0;i<=60;i++){
  const u=gradient(f,x,y),v=gradient(g,x,y)
  const [a,b]=u.gradient,[c,d]=v.gradient,det=a*d-b*c
  const error=Math.hypot(u.value,v.value)
  if(error<1e-10)return {x,y,error,iterations:i}
  need(Math.abs(det)>1e-13*Math.max(1,Math.abs(a*d),Math.abs(b*c)),'Jacobian is singular. Choose a different starting point')
  const delta=[(b*v.value-d*u.value)/det,(c*u.value-a*v.value)/det]
  let advanced=false
  for(let k=0;k<24;k++){
   const [X,Y]=move([x,y],delta,2**-k)
   if(Math.hypot(f(X,Y)[0],g(X,Y)[0])<error){x=X;y=Y;advanced=true;break}
  }
  need(advanced,'No step reduced both-equation residual norm')
 }
 need(false,'Newton iteration did not converge')
}
function descent({expression,x,y}){
 const f=engine().compile(expression,both)
 for(let k=0;k<240;k++){
  const {value,gradient:g}=gradient(f,x,y)
  const norm=Math.hypot(...g)
  if(norm<1e-8){
   const {xx,yy,mixed}=gradient(f,x,y,true)
   need(xx>0&&xx*yy-mixed*mixed>1e-12,'Could not verify a strict local minimum using the Hessian')
   return {x,y,value,iterations:k,gradientNorm:norm,kind:'minimum'}
  }
  let reduced=false
  for(let i=0;i<36;i++){
   const h=2**-i,[u,v]=move([x,y],g,-h)
   if(f(u,v)[0]<=value-.0001*h*norm*norm){
    x=u;y=v;reduced=true;break
   }
  }
  need(reduced,'Line search could not reduce the objective')
 }
 need(false,'Minimum did not converge within 240 steps')
}
function area({first,second,start,end}){
 const {compile}=engine(),f=compile(first),g=compile(second)
 const diff=x=>f(x)[0]-g(x)[0]
 const {value:area}=integrate(x=>Math.abs(diff(x)),start,end)
 const {value:signed}=integrate(diff,start,end)
 const a=sweep(start,end,240,x=>[x,f(x)[0]]),b=sweep(start,end,240,x=>[x,g(x)[0]])
 const file=draw('area','Area between curves','Area '+fmt(area)+'    ·    signed integral '+fmt(signed),[start,end],bounds([...a,...b].map(r=>r[1]),.08),p=>{
  const s=a.map(p),t=b.map(p)
  return path(points(s.concat(t.slice().reverse()))+'Z',light(0))+path(points(s),'none',color(0),3)+path(points(t),'none',color(1),3)
 })
 return {area,signed,file}
}
function arc({x,y,start,end}){
 const {compile}=engine(),f=compile(x,['t']),g=compile(y,['t'])
 const {value:length}=integrate(t=>Math.hypot(f(t,0,1)[1],g(t,0,1)[1]),start,end)
 const ps=sweep(start,end,480,t=>curvePoint(f,g,t)),chord=Math.hypot(ps[0][0]-ps.at(-1)[0],ps[0][1]-ps.at(-1)[1])
 need(length>0&&length+1e-7*Math.max(1,length)>=chord,'A nonconstant curve is required')
 const file=draw('arc','Parametric path','Length '+fmt(length)+'    ·    chord '+fmt(chord),bounds(ps.map(p=>p[0]),.08),bounds(ps.map(p=>p[1]),.08),p=>{
  const q=ps.map(p)
  return line(...q[0],...q.at(-1),sub,2,'7 6')+path(points(q),'none',ink,3)+circ(...q[0],6,color(1))+circ(...q.at(-1),5,color(2))
 },true)
 return {length,chord,file}
}
function motion({x,y,t}){
 const {compile}=engine(),[u,a,c]=derivatives(compile(x,['t'])(t,0,2)),[v,b,d]=derivatives(compile(y,['t'])(t,0,2))
 const speed=Math.hypot(a,b)
 need(speed>1e-12,'Velocity must be nonzero')
 const curvature=(a*d-b*c)/speed**3,r=Math.abs(curvature)<1e-14?null:1/curvature
 return {position:[u,v],velocity:[a,b],acceleration:[c,d],speed,curvature,radius:r===null?null:Math.abs(r),
  center:r===null?null:[u-r*b/speed,v+r*a/speed]}
}
function field({expression,start,end,low,high,seeds}){
 range(low,high);range(start,end)
 need(seeds.every(y=>y>=low&&y<=high),'Initial values must be visible on the Y axis')
 const f=engine().compile(expression,both)
 const paths=seeds.map(y=>trajectory(f,start,end,y,96))
 const file=draw('slopes','Direction field',expression+'    ·    '+paths.length+' solution curves',[start,end],[low,high],p=>{
  let body=''
  for(let i=0;i<26;i++)for(let j=0;j<13;j++){
   const x=start+(i+.5)*(end-start)/26,y=low+(j+.5)*(high-low)/13
   const k=f(x,y)[0]*(end-start)/(high-low)*424/870
   const [u,v]=p([x,y]),dx=10/Math.hypot(1,k),dy=-k*dx
   body+=line(u-dx,v-dy,u+dx,v+dy,'#9caaa6',1.6)
  }
  for(const [i,r] of paths.entries())body+=path(points(r.points.map(p)),'none',color(i),3.2)
  return body
 })
 return {file,final:paths.map(r=>r.last)}
}
export function register(add){
 const bind=kit(add,'calculus','Pocket • real Taylor arithmetic')
 const op=(name,title,input,output,example,run,description)=>bind(name,title,input,output,example,run,
  {description:description+' Use explicit multiplication, natural log ln, radians, pi, e and integer powers with ^.'})
 op('jet','Compute derivatives and local Taylor coefficients by automatic differentiation',
  {...expression,x:scalar,order:integer(1,10)},{derivatives:list(real),coefficients:list(real)},
  {expression:'sin(x)*exp(x)',x:0,order:6},a=>{
   const coefficients=engine().compile(a.expression)(a.x,0,a.order)
   return {derivatives:derivatives(coefficients),coefficients}
  },'Derivatives start with the function value. Coefficients multiply ascending powers of the offset from x.')
 op('direction','Evaluate a gradient, Hessian and directional derivatives',
  {...expression,...xy,direction:pair},{value:real,gradient:pair,xx:real,yy:real,mixed:real,first:real,second:real},
  {expression:'x^2+sin(x*y)',x:1,y:.4,direction:[1,-1]},a=>{
   const f=engine().compile(a.expression,both),g=gradient(f,a.x,a.y,true),n=Math.hypot(...a.direction)
   need(n>0&&Number.isFinite(n),'Supply a nonzero finite direction')
   const [u,v]=a.direction.map(t=>t/n)
   return {...g,first:dot(g.gradient,[u,v]),second:u*u*g.xx+2*u*v*g.mixed+v*v*g.yy}
  },'Use x and y. The given direction is normalized to unit length.')
 op('root','Find a bracketed zero using safeguarded Newton steps',
  cart,{x:real,residual:real,iterations:count},{expression:'exp(-x)-x',start:0,end:2},a=>{
   const f=engine().compile(a.expression)
   return bracket(x=>f(x,0,1),a.start,a.end)
  },'Choose opposite signs on a differentiable interval in x. Requires a small residual.')
 op('stationary','Locate and classify a stationary point by its second derivative',
  cart,{x:real,value:real,kind:choice('minimum','maximum','inconclusive'),curvature:real},
  {expression:'x^3-3*x',start:0,end:2},a=>{
   const f=engine().compile(a.expression)
   const {x}=bracket(t=>derivatives(f(t,0,2)).slice(1),a.start,a.end)
   const [value,,curvature]=derivatives(f(x,0,2))
   return {x,value,curvature,kind:Math.abs(curvature)<1e-9?'inconclusive':curvature>0?'minimum':'maximum'}
  },'Bracket opposite derivative signs. Flat second derivatives are inconclusive.')
 op('system','Solve a pair of nonlinear equations with a damped Newton iteration',
  {first:formula,second:formula,...xy},{x:real,y:real,error:real,iterations:count},
  {first:'x^2+y^2-1',second:'x-y',x:.8,y:.6},solveSystem,
  'Set both functions of x and y equal to zero. Supply a starting point near a regular solution.')
 op('quadrature','Estimate a definite integral with embedded Gauss and Kronrod rules',
  cart,{value:real,error:real,samples:count},wave,a=>{
   const f=engine().compile(a.expression)
   return integrate(x=>f(x)[0],a.start,a.end)
  },'Integrate a smooth finite function of x. The reported error is an estimate. Split narrow features or discontinuities manually.')
 op('area','Plot two curves and estimate unsigned and signed area between them',
  {first:formula,second:formula,...span},{area:real,signed:real,file:fileSchema},
  {first:'sin(x)',second:'0.2*x-0.5',start:0,end:6},area,
  'Estimate the integral of absolute difference alongside first minus second over the same interval.')
 op('centroid','Find the center of area below a nonnegative function',
  cart,{area:real,x:real,y:real},{expression:'4-x^2',start:-2,end:2},a=>{
   const f=engine().compile(a.expression),I=fn=>integrate(x=>{
    const y=f(x)[0];need(y>=0,'Curve must be above the horizontal axis throughout')
    return fn(x,y)
   },a.start,a.end).value
   const area=I((x,y)=>y)
   need(area>1e-12,'Choose a region with positive area')
   return {area,x:I((x,y)=>x*y)/area,y:I((x,y)=>y*y/2)/area}
  },'Use a filled region from the x axis to the graph, with uniform density.')
 op('solid','Compute washer volume and curved area of a solid of revolution',
  {outer:formula,inner:formula,...span},{volume:real,lateralArea:real},
  {outer:'2+x/4',inner:'1',start:0,end:4},a=>{
   const {compile}=engine(),outer=compile(a.outer),inner=compile(a.inner)
   const volume=integrate(x=>{
    const u=outer(x)[0],v=inner(x)[0]
    need(u>=v&&v>=0,'Use nonnegative radii with the outer radius at least the inner radius')
    return Math.PI*(u*u-v*v)
   },a.start,a.end).value
   const lateralArea=integrate(x=>[outer,inner].reduce((s,f)=>{
    const [r,d]=f(x,0,1)
    return s+2*Math.PI*r*Math.hypot(1,d)
   },0),a.start,a.end).value
   return {volume,lateralArea}
  },'Enter outer and inner radius as functions of x. Area includes both curved surfaces and excludes end caps.')
 op('arc','Measure and draw the arc length of a parametric plane curve',
  {...curve,...span},{length:real,chord:real,file:fileSchema},flower,arc,
  'Specify x and y as functions of t. The dashed chord joins endpoints.')
 op('motion','Recover velocity, acceleration and the osculating circle from a trajectory',
  {...curve,t:scalar},{position:pair,velocity:pair,acceleration:pair,speed:real,curvature:real,radius:nullable(real),center:nullable(pair)},
  {x:'2*cos(t)',y:'sin(t)',t:1},motion,
  'Specify x and y as functions of t. Signed curvature distinguishes turns. Straight motion has no finite osculating circle.')
 op('work','Integrate the work of a planar vector field along a path',
  {...curve,...span,horizontal:formula,vertical:formula},{work:real,error:real,samples:count},
  {x:'cos(t)',y:'sin(t)',horizontal:'-y',vertical:'x',start:0,end:Math.PI},a=>{
   const {compile}=engine(),x=compile(a.x,['t']),y=compile(a.y,['t']),f=compile(a.horizontal,both),g=compile(a.vertical,both)
   const {value:work,error,samples}=integrate(t=>{
    const [u,dx]=x(t,0,1),[v,dy]=y(t,0,1)
    return f(u,v)[0]*dx+g(u,v)[0]*dy
   },a.start,a.end)
   return {work,error,samples}
  },'Use t for the path and x and y for the field components. Positive orientation follows increasing t.')
 op('trajectory','Integrate a nonlinear scalar differential equation with adaptive steps',
  {...cart,initial:scalar,intervals:integer(1,600)},
  {points:list(pair),last:real,evaluations:count,accepted:count,rejected:count},
  {expression:'y*(1-y)',initial:.1,start:0,end:9,intervals:30},
  a=>trajectory(engine().compile(a.expression,both),a.start,a.end,a.initial,a.intervals),
  'The expression is dy/dx. Set y at start. RK4 step doubling gives uniform report points. Use smooth nonstiff equations.')
 op('field','Draw a direction field and overlay numerical solution curves',
  {...cart,low:scalar,high:scalar,seeds:list(scalar,1,7)},{file:fileSchema,final:list(real)},
  {expression:'sin(x)-y/2',start:0,end:12,low:-3,high:3,seeds:[-2.5,-1,1,2.5]},field,
  'Give dy/dx as a function of x and y, the vertical bounds and initial values at the left edge.')
 op('descent','Find and test a strict local minimum in two variables',
  {...expression,...xy},{x:real,y:real,value:real,iterations:count,gradientNorm:real,kind:choice('minimum')},
  {expression:'(x-2)^2+3*(y+1)^2+x*y/4',x:1,y:-1},descent,
  'Backtracking gradient descent starts at (x,y). A positive definite Hessian at a stationary point is required. No global optimality guarantee.')
}
