export default async function({test,run,rejects,near,body,assert}){
 const svg=r=>assert.ok(body(r).toString().includes('<path'))
 const square='M0 0 h40 v40 h-40 z'
 const arc='M0 0 Q50 100 100 0'
 await test('stroke.inspect',{curve:arc},r=>{
  near(r.length,147.89428575,1e-5);assert.deepEqual(r.bounds,[0,0,100,50]);assert.equal(r.closed,false)
 },{curve:'M0 0 L2'})
 await test('stroke.sample',{curve:'M10 0 l6 8',intervals:5},r=>{
  near(r.step,2);near(r.points[2][0],12.4);near(r.points[2][1],3.2)
  assert.equal(r.points.length,6)
 },{curve:'M0 0 L0 0',intervals:5})
 const rev=await test('stroke.reverse',{curve:'M3 4 c1 2 5 6 7 8'},r=>{
  assert.equal(r.curve,'M10 12C8 10 4 6 3 4')
 },{curve:'M0 0 L10 10 z h-3'})
 const first=await run('stroke.reverse',{curve:rev.curve})
 assert.equal(first.result.curve,'M3 4C4 6 8 10 10 12')
 await test('stroke.split',{curve:arc,segment:1,t:.5},r=>{
  assert.deepEqual(r.at,[50,50]);assert.equal(r.left,'M0 0Q25 50 50 50');assert.equal(r.right,'M50 50Q75 50 100 0')
 },{curve:arc,segment:2,t:.4})
 await test('stroke.smooth',{points:[[2,2],[8,10],[14,3]],tension:.8},r=>{
  assert.ok(r.curve.includes('8 10C'));assert.equal(r.segments,2);svg(r)
 },{points:[[0,0],[0,0],[6,6]],tension:.4})
 await test('stroke.simplify',{points:[[0,0],[2,.2],[5,0],[5,5]],tolerance:.3},r=>{
  assert.deepEqual(r.points,[[0,0],[5,0],[5,5]]);near(r.error,.2);assert.equal(r.removed,1)
 },{points:[[0,0],[0,0]],tolerance:1})
 await test('stroke.pressure',{points:[[0,0],[10,0],[10,10]],pressure:[.1,1,.5],diameter:8,color:'#9f3010'},r=>{
  assert.equal(r.envelope.length,6);near(Math.abs(r.envelope[0][1]),.4);svg(r)
 },{points:[[0,0],[10,0]],pressure:[1],diameter:10,color:'#000000'})
 const hatch=await test('stroke.hatch',{boundary:[[0,0],[40,0],[40,30],[0,30]],spacing:10,angle:0},r=>{
  assert.equal(r.lines.length,3);near(r.distance,120);svg(r)
 },{boundary:[[0,0],[0,1],[0,2]],spacing:10,angle:0})
 await test('stroke.hpgl',{paths:hatch.lines,millimeters:1},r=>{
  assert.equal(r.penDown,120);near(r.travel,20);assert.ok(body(r).toString().includes('PD1600,800;'));assert.equal(r.paths,3)
 },{paths:[[[0,0],[3000,0]]],millimeters:1})
 await test('stroke.dst',{curve:square,millimeters:.5,stitch:2},r=>{
  const b=body(r);assert.equal(b.subarray(0,3).toString(),'LA:');assert.equal(b.at(-1),243)
  assert.equal(b.length,512+3*(r.stitches+1));assert.equal(r.stitches,40);near(r.width,20)
 },{curve:square,millimeters:10,stitch:2})
 await test('stroke.weave',{curve:'M0 0 L400 0',turns:5,radius:20,weight:6,colors:['#007788','#a85824']},r=>{
  assert.equal(r.crossings,10);svg(r)
 },{curve:'M0 0 L100 0',turns:4,radius:8,weight:8,colors:['#000000','#000000']})
 await test('stroke.radial',{curve:'M0 0 Q30 -100 80 0',repeats:7,radius:20,mirror:true,color:'#c05520'},r=>{
  assert.equal(r.copies,14);svg(r)
 },{curve:'M0 0 L8 9',repeats:0,radius:20,mirror:true,color:'#000000'})
 // Reversing at both interior stationary points stresses a fixed quadrature.
 const fold=await run('stroke.inspect',{curve:'M0 0 C100 0 -100 0 0 0'})
 near(fold.result.length,200/Math.sqrt(3),1e-9)
 const half=await run('stroke.sample',{curve:'M0 0 C100 0 -100 0 0 0',intervals:2})
 near(half.result.points[1][0],0,1e-6)
 for(const curve of ['M1 1L22-','M1 1 L1 2<script>','M0 0 M 200 500','M0 0 A12 20 0 0 0 30 9','M0 0 L999999 0','L0 0','M20 100'+'v3'.repeat(400)])await rejects('stroke.inspect',{curve})
}
