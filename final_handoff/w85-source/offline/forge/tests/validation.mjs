export default async function({test,assert,near,run}){
 const rolling={values:[1,2,5,7,12,0,0,0],initial:3,horizon:2,gap:1,stride:2,model:'seasonal',period:2}
 await test('validation.rolling',rolling,{origins:[2,2,4,4],targets:[4,5,6,7],actual:[12,0,0,0],predicted:[5,2,12,7]},{...rolling,period:4})
 for(const model of ['mean','last','drift','seasonal']){
  const args={...rolling,model}
  if(model!=='seasonal')delete args.period
  const expected=(await run('validation.rolling',args)).result
  const {result:changed}=await run('validation.rolling',{...args,values:[1,2,5,100,110,-1,-2,-3]})
  assert.deepEqual(expected.predicted.slice(0,2),changed.predicted.slice(0,2))
 }
 await test('validation.point',{actual:[0,0],predicted:[3,-4]},r=>{
  near(r.rmse,Math.sqrt(12.5));near(r.mae,3.5);near(r.bias,.5);assert.equal(r.wape,null)
 },{actual:[1],predicted:[1,2]})
 await test('validation.paired',{actual:[0,0,0],a:[0,1,2],b:[1,1,1],lags:1,loss:'squared'},r=>{
  const d=[-1,0,3],m=2/3
  const [x,y,z]=d.map(k=>k-m)
  near(r.meanDifference,m);near(r.standardError,Math.sqrt(x*x+y*y+z*z+x*y+y*z)/3)
 },{actual:[0,0,0],a:[1,1,1],b:[1,1,1],lags:3,loss:'absolute'})
 await test('validation.conformal',{errors:[-3,0,1],coverage:.5,future:[1,2]},
  {radius:1,rank:2,lower:[0,1],upper:[2,3]},{errors:[2],future:[0],coverage:.99})
 await test('validation.interval',{actual:[0,2,4],lower:[1,2,0],upper:[3,2,3],coverage:.5},r=>{
  near(r.meanIntervalScore,13/3);near(r.coverage,1/3);assert.equal(r.above,1);assert.equal(r.below,1)
 },{actual:[0],lower:[1],upper:[0],coverage:.5})
 await test('validation.reliability',{events:[1,0,1],probabilities:[0,.5,1],bins:2},r=>{
  near(r.brier,1.25/3);near(r.absoluteCalibrationError,.5);assert.deepEqual(r.bins.map(b=>b.n),[1,2])
 },{events:[1],probabilities:[1.1],bins:2})
 await test('validation.purge',{windows:[[0,2],[1,4],[5,5],[7,7]],first:2,width:1,gap:1},
  {folds:[{train:[0],excluded:[1],test:[2]},{train:[0,1,2],excluded:[],test:[3]}]},
  {windows:[[0,1],[1,2],[2,3]],first:1,width:2,gap:0})
 const segments={values:[0,0,8,8],minLength:2,penalty:1}
 await test('validation.segments',segments,r=>{assert.deepEqual(r.changes,[2]);near(r.loss,1)},{...segments,minLength:5})
 await test('validation.intermittent',{units:[1,0,0,5],alpha:.5},r=>{
  near(r.smoothedSize,3);near(r.smoothedGap,2);near(r.forecast,1.125);assert.equal(r.arrivals,2)
 },{units:[0,0],alpha:.5})
 await test('validation.quantiles',{actual:[3,5],levels:[.25,.75],forecasts:[[2,4],[6,4]]},
  {meanLoss:.5,byLevel:[.5,.5],crossingRows:[1]},
  {actual:[3],levels:[.25,.25],forecasts:[[2,4]]})
 // Exhaustively enumerate every split pattern, including constant and repeated inputs.
 for(let seed=0;seed<120;seed++){
  const values=Array.from({length:3+seed%7},(_,i)=>(seed*17+i*i*13+i*seed)%11)
  const penalty=(seed%9)*.75,minLength=1+seed%3
  let best=Infinity
  for(let mask=0;mask<2**(values.length-1);mask++){
   let start=0,cost=0
   for(let end=1;end<=values.length;end++){
    if(end!==values.length&&!(mask&(1<<(end-1))))continue
    if(end-start<minLength){cost=Infinity;break}
    const xs=values.slice(start,end),avg=xs.reduce((a,b)=>a+b)/xs.length
    cost+=xs.reduce((s,x)=>s+(x-avg)**2,0)+(start?penalty:0);start=end
   }
   best=Math.min(best,cost)
  }
  const {result}=await run('validation.segments',{values,penalty,minLength})
  near(result.loss,best,1e-10)
 }
}
