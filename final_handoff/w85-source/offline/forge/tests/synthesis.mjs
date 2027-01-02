export default async function({test,assert,run,near,rejects,body}){
 const rows=xs=>xs.map((effect,i)=>({label:'S'+i,effect,se:1}))
 const base={studies:rows([-2,0,2])},duplicate={studies:rows([1,1,1]).map(r=>({...r,label:'Same'}))}
 await test('synthesis.paule_mandel',base,r=>{
  near(r.tau2,3);near(r.se,2/Math.sqrt(3));near(r.q,2);near(r.effect,0)
  near(r.ci95[0],-4.30265272975*r.se);near(r.prediction95[1],12.706204736*Math.sqrt(13/3))
 },duplicate)
 await test('synthesis.q_profile',base,r=>{
  near(r.tau2Limits[0],8/(-2*Math.log(.025))-1)
  near(r.tau2Limits[1],8/(-2*Math.log(.975))-1)
  assert.equal(r.empty,false)
 },{studies:[{label:'A',effect:1,se:0},...base.studies]})
 const zero=await run('synthesis.q_profile',{studies:rows([1,1,1])})
 assert.deepEqual(zero.result.tau2Limits,[])
 assert.ok(zero.result.empty)
 await test('synthesis.cumulative',base,r=>{
  assert.deepEqual(r.steps.map(t=>t.effect),[-2,-1,0]);near(r.steps[1].q,2);near(r.steps[2].q,8)
 },duplicate)
 const extreme=await run('synthesis.cumulative',{studies:[{label:'A',effect:1e5,se:1e4},{label:'B',effect:0,se:1e-6}]})
 near(extreme.result.steps[1].q,100)
 near(extreme.result.steps[1].effect,1e-15,1e-23)
 const grouped={studies:rows([1,3,5,7]).map((s,i)=>({...s,group:i<2?'A':'B'}))}
 await test('synthesis.subgroup',grouped,r=>{
  near(r.q,20);near(r.between,16);near(r.within,4)
  near(r.p,.0000633424837,1e-11);assert.deepEqual(r.rows.map(t=>t.effect),[2,6])
 },{studies:grouped.studies.map(r=>({...r,group:'A'}))})
 const linear={studies:rows([1,3,5,7]).map((s,i)=>({...s,moderator:i})),tau2:0}
 await test('synthesis.moderator',linear,r=>{
  near(r.slope,2);near(r.intercept,1);near(r.q,0);near(r.se,1/Math.sqrt(5))
  near(r.p,1-Math.sqrt(10/11))
 },{...linear,studies:linear.studies.map(r=>({...r,moderator:1}))})
 const egger={studies:rows(Array(10).fill(0)).map((r,i)=>({...r,se:1/(i+1),effect:3+(2+([1,-2,1][i]??0))/(i+1)}))}
 await test('synthesis.egger',egger,r=>{
  near(r.intercept,2);near(r.slope,3);near(r.se,Math.sqrt(.75*(.1+30.25/82.5)))
 },{studies:rows(Array(10).fill(1))})
 await rejects('synthesis.egger',{studies:egger.studies.slice(1)})
 await test('synthesis.sign_flip',{studies:rows([2,2,2,2]),nullEffect:1},r=>{
  near(r.effect,2);assert.equal(r.extreme,2);assert.equal(r.permutations,16);near(r.p,.125)
 },{studies:rows(Array(21).fill(1)),nullEffect:1})
 const tied=await run('synthesis.sign_flip',{...base,nullEffect:0})
 assert.equal(tied.result.p,1)
 const preferences={studies:rows([4,-1]),direction:'positive',ratios:[1,2,4,8],target:0}
 await test('synthesis.selection',preferences,r=>{
  assert.deepEqual(r.favored,['S0'])
  near(r.tippingRatio,4);near(r.scenarios[0].effect,1.5);near(r.scenarios[2].effect,0)
  near(r.scenarios[2].effectiveStudies,25/17)
 },{...preferences,ratios:[1,4,3]})
 await rejects('synthesis.selection',{...preferences,direction:'negative'})
 const unreachable=await run('synthesis.selection',{...preferences,target:-1})
 assert.equal(unreachable.result.tippingRatio,null)
 const labels=rows([-3,0,3]);labels[1].label='<script>X</script>'
 await test('synthesis.funnel',{studies:labels},r=>{
  near(r.center,0);assert.deepEqual(r.outside,['S0','S2'])
  const xml=body(r).toString()
  assert.ok(xml.includes('&lt;script&gt;')&&!xml.includes('<script>'))
  assert.equal(xml.match(/<circle /g).length,3)
 },duplicate)
 const tables={studies:['A','B'].map(label=>({label,a:8,b:2,c:5,d:5}))}
 await test('synthesis.mantel_haenszel',tables,r=>{
  near(r.oddsRatio,4);near(r.logSE,Math.sqrt(.5125));near(r.ci95[0]*r.ci95[1],16)
 },{studies:tables.studies.map(v=>({...v,d:0}))})
 const correlations={studies:[{label:'A',r:.5,n:13},{label:'B',r:-.5,n:13}]}
 await test('synthesis.correlations',correlations,r=>{
  near(r.r,0);near(r.ci95[0],-Math.tanh(1.95996398454/Math.sqrt(20)))
  near(r.q,20*Math.atanh(.5)**2)
 },{studies:correlations.studies.map(r=>({...r,n:3}))})
 const triangle=rows([1,2,-6]).map((r,i)=>({...r,from:'ABC'[i],to:'BCA'[i]}))
 const disconnected=[...triangle,{from:'D',to:'E',label:'Other',effect:1,se:1}]
 await test('synthesis.network',{studies:triangle,reference:'A'},r=>{
  near(r.q,3);near(r.comparisons[0].effect,2);near(r.comparisons[1].effect,5)
  near(r.comparisons[2].se,Math.sqrt(2/3));assert.equal(r.df,1)
 },{studies:disconnected,reference:'A'})
 const tree=await run('synthesis.network',{studies:triangle.slice(0,2),reference:'C'})
 assert.equal(tree.result.p,null)
 await test('synthesis.node_split',{studies:triangle,from:'A',to:'C'},r=>{
  near(r.direct,6);near(r.indirect,3);near(r.difference,3);near(r.se,Math.sqrt(3))
 },{studies:triangle.slice(0,2),from:'A',to:'C'})
 const correlated={studies:rows([1,3]),correlation:[[1,.5],[.5,1]]}
 await test('synthesis.correlated',correlated,r=>{
  near(r.effect,2);near(r.se,Math.sqrt(.75));near(r.q,4);near(r.p,.0455002639)
 },{...correlated,correlation:[[1,1],[1,1]]})
 await rejects('synthesis.correlated',{...correlated,correlation:[[1,.4],[.5,1]]})
 const published={studies:[{label:'X',low:2,high:8},{label:'Y',low:1,high:4}],scale:'ratio'}
 const recovered=await test('synthesis.from_intervals',published,r=>{
  assert.equal(r.scale,'log');near(r.studies[0].effect,Math.log(4))
  near(r.studies[0].se,Math.log(2)/1.95996398454)
 },{...published,studies:published.studies.map(s=>({...s,low:-1}))})
 const chain=await run('synthesis.cumulative',{studies:recovered.studies})
 near(chain.result.steps[1].effect,Math.log(8)/2)
 const prior={studies:rows([1,3]),tau2:1,priorMean:0,priorSE:1,threshold:1}
 await test('synthesis.shrinkage',prior,r=>{
  near(r.mu,1);near(r.sd,Math.SQRT1_2);near(r.probabilityAbove,.5)
  near(r.estimates[1].posteriorMean,2);near(r.estimates[0].posteriorSD,Math.sqrt(.625))
 },{...prior,priorSE:0})

 // The network must be unchanged by reversing every edge and negating its effect.
 const reversed=triangle.map(r=>({...r,from:r.to,to:r.from,effect:-r.effect}))
 const net=await run('synthesis.network',{studies:reversed,reference:'C'})
 const cb=net.result.comparisons.find(r=>r.from==='C'&&r.to==='B')
 near(cb.effect,-3);near(cb.se,Math.sqrt(2/3))
 await rejects('synthesis.network',{studies:triangle,reference:'D'})
 await rejects('synthesis.network',{studies:[...triangle,{...triangle[0],label:'X',to:'A'}],reference:'C'})
 const untouched=await run('synthesis.paule_mandel',{studies:rows([3,3,3])})
 near(untouched.result.tau2,0);near(untouched.result.se,1/Math.sqrt(3))
 const flat=await run('synthesis.shrinkage',{...prior,tau2:0})
 for(const row of flat.result.estimates){
  near(row.posteriorMean,flat.result.mu)
  near(row.posteriorSD,flat.result.sd)
 }
 // A valid covariance can produce negative GLS weights.
 const unequal=await run('synthesis.correlated',{
  studies:[{label:'A',effect:1,se:1},{label:'B',effect:3,se:3}],
  correlation:[[1,.5],[.5,1]]
 })
 near(unequal.result.weights[1],-.5/7)
 near(unequal.result.effect,6/7)
 // Opposite zero cells need no arbitrary continuity correction once pooled.
 const sparse=await run('synthesis.mantel_haenszel',{studies:[
  {label:'X',a:1,b:0,c:2,d:3},{label:'Y',a:0,b:2,c:2,d:2}
 ]})
 near(sparse.result.oddsRatio,.75)
 const max=await run('synthesis.sign_flip',{studies:rows(Array(20).fill(1)),nullEffect:0})
 assert.equal(max.result.permutations,1048576)
 assert.equal(max.result.extreme,2)
 await rejects('synthesis.from_intervals',{...published,studies:[published.studies[0],{label:'Z',low:1,high:1}]})
 await rejects('synthesis.cumulative',{studies:rows(Array(121).fill(1))})
}
