export default async function({test,assert,run,near,rejects,body}){
 const circumference={x:'2*cos(t)',y:'2*sin(t)'},circle={...circumference,start:0,end:Math.PI*2}
 const square={expression:'x^2',start:0,end:1}
 const svg=r=>assert.ok(body(r).toString().includes('<path'))
 await test('calculus.jet',{expression:'ln(1+x)*exp(x)',x:0,order:4},r=>{
  assert.equal(r.derivatives.length,5);r.derivatives.forEach((v,i)=>near(v,[0,1,1,2,0][i],1e-12))
 },{expression:'sqrt(x)',x:0,order:2})
 await test('calculus.direction',{expression:'3*x^2+2*x*y+4*y^2',x:1,y:2,direction:[3,4]},r=>{
  assert.deepEqual(r.gradient,[10,18]);near(r.first,20.4);near(r.mixed,2);near(r.second,9.2)
 },{expression:'x+y',x:1,y:2,direction:[0,0]})
 await test('calculus.root',{expression:'cos(x)-x',start:0,end:1},r=>{
  near(r.x,.7390851332);assert.ok(Math.abs(r.residual)<1e-9)
 },{expression:'1/x',start:-1,end:1})
 await test('calculus.stationary',{expression:'sin(x)',start:1,end:2},r=>{
  near(r.x,Math.PI/2);assert.equal(r.kind,'maximum');near(r.value,1)
 },{expression:'x',start:1,end:3})
 await test('calculus.system',{first:'x^2+y^2-25',second:'x+y-7',x:2,y:5},r=>{
  near(r.x,3);near(r.y,4);assert.ok(r.error<1e-8)
 },{first:'x+y',second:'x+y-1',x:2,y:3})
 await test('calculus.quadrature',{expression:'sin(x)',start:0,end:Math.PI},r=>{
  near(r.value,2);assert.ok(r.samples>20&&r.error<1e-7)
 },{expression:'sqrt(x)',start:-1,end:1})
 await test('calculus.area',{first:'x',second:'1-x',start:0,end:1},r=>{
  near(r.area,.5);near(r.signed,0);svg(r)
 },{first:'x',second:'0',start:0,end:0})
 await test('calculus.centroid',square,r=>{
  near(r.area,1/3);near(r.x,.75);near(r.y,.3)
 },{expression:'x-1',start:0,end:1})
 await test('calculus.solid',{outer:'3',inner:'1',start:0,end:2},r=>{
  near(r.volume,16*Math.PI);near(r.lateralArea,16*Math.PI)
 },{outer:'1',inner:'2',start:0,end:1})
 await test('calculus.arc',circle,r=>{near(r.length,4*Math.PI);near(r.chord,0);svg(r)},{...circle,x:'x'})
 await test('calculus.motion',{...circumference,t:0},r=>{
  near(r.speed,2);near(r.acceleration[0],-2);near(r.curvature,.5);near(r.radius,2);near(r.center[0],0)
 },{x:'t^2',y:'t^3',t:0})
 await test('calculus.work',{...circle,horizontal:'-y',vertical:'x'},r=>{
  near(r.work,8*Math.PI)
 },{...circle,horizontal:'1/0',vertical:'x'})
 await test('calculus.trajectory',{expression:'x*y',start:0,end:2,initial:1,intervals:16},r=>{
  near(r.last,Math.exp(2),1e-7);assert.equal(r.points.length,17);assert.ok(r.evaluations>=96)
 },{expression:'1/y',start:0,end:1,initial:0,intervals:10})
 await test('calculus.field',{expression:'x-y',start:0,end:1,low:-1,high:2,seeds:[0,1]},r=>{
  svg(r);near(r.final[0],1/Math.E);near(r.final[1],2/Math.E)
 },{expression:'x*y',start:0,end:1,low:0,high:1,seeds:[-1]})
 await test('calculus.descent',{expression:'(x-3)^2+2*(y+1)^2',x:0,y:0},r=>{
  near(r.x,3);near(r.y,-1);near(r.value,0);assert.equal(r.kind,'minimum')
 },{expression:'-(x^2)-(y^2)',x:0,y:0})
 const rootIntegral=await run('calculus.quadrature',{expression:'sqrt(x*(1-x))',start:0,end:1})
 near(rootIntegral.result.value,Math.PI/8,2e-9)
 const regular=await run('calculus.quadrature',{expression:'sqrt(x)',start:0,end:1})
 near(regular.result.value,2/3,2e-9)
 await rejects('calculus.quadrature',{expression:'1/(x-.343)',start:0,end:1})
 await rejects('calculus.root',{expression:'tan(x)',start:1,end:2})
 await rejects('calculus.jet',{expression:'eval(x)',x:0,order:1})
 await rejects('calculus.jet',{expression:'exp(900)',x:1,order:1})
 await rejects('calculus.jet',{expression:'0^0',x:1,order:1})
 await rejects('calculus.quadrature',{expression:'1/(x-.25)',start:0,end:1})
}
