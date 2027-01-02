export default async function({test,run,rejects,near,assert}){
 // Pairing the first row greedily to 'ten' incurs a lower global objective.
 const problem={left:[['pen'],['teh'],[''],['  Café  No. 2 ']],right:[['ten'],['pan'],[''],['cafe no 2']],threshold:.6,weights:[1]}
 await test('reconcile.link',problem,v=>{
  assert.deepEqual(v.matches.map(x=>[x.left,x.right,x.review]),[[0,1,true],[1,0,true],[3,3,false]])
  assert.deepEqual(v.unmatchedLeft,[2]);assert.deepEqual(v.unmatchedRight,[2])
  near(v.totalScore,7/3)
 },{...problem,weights:[1,1]})
 const tie={left:[['🐈'],['🐈']],right:[['🐈']],weights:[1],threshold:1}
 assert.deepEqual((await run('reconcile.link',tie)).result.matches,[{left:0,right:0,fields:[1],review:true,score:1}])
 const distinct=await run('reconcile.link',{left:[['-10'],['कु'],['1.2']],right:[['10'],['का'],['12']],weights:[1],threshold:1})
 assert.deepEqual(distinct.result.matches,[])
 const weight=await run('reconcile.link',{left:[['Paper','S1']],right:[['Paper','S2']],weights:[2,1],threshold:.75})
 near(weight.result.matches[0].score,5/6)
 await rejects('reconcile.link',{...tie,left:[['x'.repeat(101)]]})
 await rejects('reconcile.link',{...tie,weights:[0]})
 await rejects('reconcile.link',{...tie,left:Array(101).fill(['x'])})
 await test('reconcile.clusters',{rows:[['aaa'],['baa'],['bba'],['bbb']],weights:[1],threshold:.65},v=>{
  assert.deepEqual(v.groups.map(x=>x.members),[[0,1],[2,3]])
  near(v.groups[1].weakest,2/3)
 },{rows:[['A'],['B','X']],weights:[1],threshold:.7})
 await test('reconcile.survivorship',{rows:[[' y ','','no'],['y',' ','yes'],['X','','yes']],trust:[3,1,2]},
  {values:['y',null,null],support:[2/3,0,.5],provenance:[[0,1],[],[]],ties:[2]},
  {rows:[['X'],['Y']],trust:[1,3,2]})
 const a={base:[['x','red','32'],['z','a','1'],['v','a','1'],['w','a','0']],left:[['x','pink','32'],['z','b','1'],['w','a','0'],['n','X','0']],right:[['x','red','5'],['z','c','1'],['v','a','2'],['n','Y','0']]}
 await test('reconcile.merge',a,v=>{
  assert.deepEqual(v.merged,[['x','pink','5']])
  assert.deepEqual(v.deleted,['w'])
  assert.deepEqual(v.conflicts.map(r=>r.reason),['cell','delete-edit','new-key'])
  assert.deepEqual(v.conflicts[0].columns,[1])
  assert.equal(v.conflicts[1].left,null)
 },{...a,left:[...a.left,a.left[0]]})
 await rejects('reconcile.merge',{left:[],right:[],base:[]})
 const profiles={leftHeaders:['item','color','sku'],rightHeaders:['hue','item'],left:[['L','red','E'],['M','BLUE','F']],right:[['rád','L'],['blue','M']],threshold:.2}
 await test('reconcile.columns',profiles,v=>{
  assert.deepEqual(v.matches.map(x=>x.right),[1,0])
  assert.deepEqual(v.unmatchedLeft,[2]);near(v.matches[1].fields[1],1/3)
 },{...profiles,rightHeaders:['Hue','hue']})
 await test('reconcile.drift',{before:[['a','b'],['a','c']],after:[['z','c'],['z','b']]},v=>{
  assert.equal(v.columns[0].divergence,1);assert.equal(v.columns[1].totalVariation,0)
  assert.equal(v.columns[0].added,1);assert.equal(v.columns[0].lost,1)
 },{before:[['a','b']],after:[['a']]})
 await test('reconcile.dependency_keys',{rows:[['a','b','1',''],['a','c','2','Z'],['b','b','3','X']]},
  {keys:[[0,1],[2]],excluded:[3]},{rows:[['a'],['b','c']]})
 // Pair disagreements = 2 of 4 observed coincidence slots vs 6/12 expected.
 await test('reconcile.agreement',{ratings:[['a','a',null],[null,'a','b'],['c',null,null]]},v=>{
  near(v.alpha,0);near(v.observedDisagreement,.5);near(v.expectedDisagreement,.5)
  assert.deepEqual(v.disputes,[{item:1,disagreement:1}]);assert.equal(v.comparable,2)
 },{ratings:[['a','a'],['a',null]]})
 const em={ratings:[[true,true],[false,false],[true,false],[false,true]],known:[true,false,null,null]}
 await test('reconcile.adjudicate',em,v=>{
  assert.equal(v.converged,true);assert.deepEqual(v.probabilities,[1,0,.5,.5])
  near(v.raters[0].sensitivity,.7);near(v.raters[1].specificity,.7)
 },{...em,known:[null,true,null,null]})
 const cost={samples:[{score:.9,matched:true},{score:.9,matched:false},{score:.2,matched:true}],falsePositiveCost:2,falseNegativeCost:1}
 await test('reconcile.thresholds',cost,v=>{
  assert.equal(v.best.threshold,null);assert.equal(v.best.cost,2)
  assert.deepEqual(v.curve.map(t=>t.cost),[2,3,2])
 },{...cost,samples:[cost.samples[0],cost.samples[0]]})
 await test('reconcile.batches',{amounts:[8,5,5],target:14},
  {solutions:'0',ambiguous:false,witness:[0,1],subtotal:13,shortfall:1},
  {amounts:[1,0,2],target:2})
 const combo=await run('reconcile.batches',{amounts:Array(100).fill(1),target:50})
 assert.equal(combo.result.solutions,'100891344545564193334812497256')
 const mask={rows:[['a','x','1'],['a','z','2'],['b','x','3'],['b','z','4']],weights:[2,5,9],k:2}
 await test('reconcile.masks',mask,v=>{
  assert.deepEqual(v.keep,[1]);assert.equal(v.minimum,2);assert.equal(v.groups,2)
  assert.deepEqual(v.rows[0],[null,'x',null])
 },{...mask,k:5})
 const grouped={rows:[[' A ',''],['A','blue'],['B','blue'],['C',''],['D',''],['','C']],folds:2}
 await test('reconcile.splits',grouped,v=>{
  assert.deepEqual(v.assignment,[0,0,0,1,1,1])
  assert.deepEqual(v.sizes,[3,3])
 },{...grouped,folds:5})
 const labels={reference:['a','a','b','b'],predicted:['x','y','x','y']}
 await test('reconcile.scorecard',labels,v=>{
  near(v.adjustedRand,-.5);near(v.bcubedF1,.5)
  assert.equal(v.falseSplits,2);assert.equal(v.falseMerges,2)
  assert.deepEqual(v.splitLabels,['a','b']);assert.deepEqual(v.mergedLabels,['x','y'])
 },{...labels,predicted:['a','b']})
 const pair={matches:[[true],[true]],nonmatches:[[false],[null]],pairs:[[true],[null],[false]],prior:.5}
 await test('reconcile.evidence',pair,v=>{
  near(v.model[0].matchRate,.75);near(v.model[0].nonmatchRate,1/3)
  near(v.scored[0].posterior,9/13);near(v.scored[1].posterior,.5);near(v.scored[2].posterior,3/11)
 },{...pair,nonmatches:[[null]]})
}
