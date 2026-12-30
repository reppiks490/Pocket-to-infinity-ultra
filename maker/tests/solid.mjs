import assert from 'node:assert/strict'
import {solid} from '../solid.mjs'
import {validate} from '../schema.mjs'

const tools=new Map(solid.map(t=>[t.id.slice(6),t]))
let positive=0, refused=0, comparisons=0
const tested=new Set()
function call(name,args){
  const t=tools.get(name)
  assert.ok(t,name)
  const v=t.run(validate(t.input,args))
  validate(t.output,v)
  positive++
  tested.add(name)
  return v
}
const sample=k=>tools.get(k).example
function reject(k,args){
  assert.throws(()=>call(k,args),Error,k)
  refused++
}
function close(actual,expected,rel=1e-9){
  if(Array.isArray(expected)){
    assert.equal(actual.length,expected.length)
    expected.forEach((v,i)=>close(actual[i],v,rel))
  }else{
    assert.ok(Math.abs(actual-expected)<=rel*Math.max(1,Math.abs(expected)),actual+' vs '+expected)
    comparisons++
  }
}
assert.equal(solid.length,tools.size)
for(const name of tools.keys()){
  const input=sample(name),copy=structuredClone(input)
  const first=call(name,input)
  assert.deepEqual(first,call(name,copy))
  assert.deepEqual(input,copy)
  reject(name,{...input,unknown:true})
  reject(name,{})
}
tested.clear()

// Independent oriented-edge and Euler checks, also suitable for genus-one surfaces.
function manifold(m,chi=2){
  const edges=new Set()
  for(const face of m.faces){
    assert.equal(new Set(face).size,3)
    for(let corner=0;corner<3;corner++){
      const key=[face[corner],face[(corner+1)%3]].join('/')
      assert.ok(!edges.has(key),'repeated oriented edge '+key)
      edges.add(key)
    }
  }
  for(const k of edges) assert.ok(edges.has(k.split('/').reverse().join('/')),'open edge '+k)
  assert.equal(m.vertices.length-edges.size/2+m.faces.length,chi)
  assert.equal(call('audit',{mesh:m}).closed,true)
  return m
}
const stats=m=>call('audit',{mesh:m})
const volume=m=>stats(m).signedVolume
const box=manifold(call('extrude',{profile:[[0,0],[0,3],[4,3],[4,0],[0,0]],height:2}))
const audit=stats(box)
close([audit.vertices,audit.edges,audit.faces,audit.area,audit.signedVolume],[8,18,12,52,24])
close(audit.min,[0,0,0])
close(audit.max,[4,3,2])
const lShape=manifold(call('extrude',{profile:[[0,0],[1,0],[3,0],[3,1],[1,1],[1,5],[0,5]],height:4}))
close(volume(lShape),28)
close(stats(lShape).area,78)
for(const profile of [
  [[0,0],[1,0],[2,0]],[[0,0],[1,0],[0,0],[1,1]],
  [[0,0],[3,3],[0,3],[3,0]],[[0,0],[1,1],[1,1],[2,1]],
  [[0,0],[1,0],[2,1],[2,0],[1.5,0],[1.5,1],[0,1]],
  [[0,0],[2,0],[1,0],[1,1],[0,1]]
]) reject('extrude',{profile,height:1})
reject('extrude',{profile:[[0,0],[1,0],[1,1]],height:0})

// Polygonal prisms and hollow tubes have analytic volumes regardless of tessellation.
for(const segments of [3,5,8,17,64,127,256]){
  const factor=segments*Math.sin(2*Math.PI/segments)/2
  const disk=manifold(call('revolve',{profile:[[0,0],[7,0],[7,12],[0,12]],segments}))
  const washer=manifold(call('revolve',{profile:[[3,0],[3,12],[7,12],[7,0]],segments}),0)
  close(volume(disk),49*12*factor)
  close(volume(washer),40*12*factor)
  const pole=manifold(call('sweep',{centers:[[1,2,3],[4,6,15]],radius:2,segments}))
  close(volume(pole),13*4*factor)
  const base=Array.from({length:segments},(_,i)=>[5*Math.cos(2*Math.PI*i/segments),5*Math.sin(2*Math.PI*i/segments)])
  const top=base.map(([x,y])=>[2*x+12,2*y-4])
  const frustum=manifold(call('loft',{bottom:base,top,height:3}))
  close(volume(frustum),factor*(25+50+100))
}
reject('revolve',{profile:[[-1,0],[1,0],[1,1]],segments:10})
reject('revolve',{profile:[[0,0],[1,0],[1,1]],segments:10})
reject('loft',{...sample('loft'),top:[[1,0],[1,1],[0,1]]})
reject('sweep',{...sample('sweep'),centers:[[0,0,0],[1,0,0],[0,0,0]]})
reject('sweep',{...sample('sweep'),centers:[[0,0,0],[0,0,0]]})
reject('sweep',{centers:[[0,0,0],[20,20,0],[0,20,0],[20,0,0]],radius:1,segments:12})
manifold(call('sweep',{centers:[[0,0,0],[20,20,0],[0,20,0],[20,0,10]],radius:1,segments:12}))
reject('loft',{bottom:[[0,0],[2,0],[2,2],[0,2]],top:[[2,2],[0,2],[0,0],[2,0]],height:5})
reject('sweep',{centers:Array.from({length:100},(_,i)=>[0,0,i]),radius:1,segments:256})

// Geodesic sphere vertices all lie on the analytic radius, volume converges from below.
let previous=0
for(let depth=0;depth<=4;depth++){
  const ball=manifold(call('icosphere',{radius:3,depth}))
  assert.equal(ball.faces.length,20*4**depth)
  assert.equal(ball.vertices.length,10*4**depth+2)
  for(const p of ball.vertices) close(Math.hypot(...p),3)
  const v=volume(ball)
  assert.ok(v<36*Math.PI&&v>previous)
  previous=v
  if(depth===4) assert.ok(v>0.997*36*Math.PI)
}
reject('icosphere',{radius:1,depth:6})
reject('subdivide',{mesh:sample('audit').mesh,extra:1})
const relief=manifold(call('relief',{heights:[[0,1,2],[1,2,3]],spacing:4,base:1}))
close(volume(relief),32*2.5)
reject('relief',{heights:[[0,1],[2,3,4]],spacing:1,base:1})
reject('relief',{heights:Array.from({length:100},()=>Array(100).fill(1)),spacing:1,base:1})
const cloud=[...box.vertices,[1,2,1],[2,2,1],box.vertices[0]]
for(let i=0;i<cloud.length;i++){
  const wrapper=manifold(call('hull',{points:cloud.slice(i).concat(cloud.slice(0,i))}))
  close(volume(wrapper),24)
}
reject('hull',{points:[[0,0,0],[1,0,0],[1,1,0],[0,1,0]]})
const plane=call('isosurface',{values:[[[0,2],[0,2]],[[0,2],[0,2]]],spacing:4,level:.5})
for(const p of plane.vertices) close(p[0],1)
close(stats(plane).area,16)
for(const n of call('normals',{mesh:plane}).faceNormals) close(n,[-1,0,0])
const hill=manifold(call('isosurface',sample('isosurface')))
assert.ok(volume(hill)>0)
const grid=Array.from({length:8},(_,z)=>Array.from({length:8},(_,y)=>Array.from({length:8},
  (_,x)=>16-(x-3.5)**2-(y-3.5)**2-(z-3.5)**2)))
const shell=manifold(call('isosurface',{values:grid,level:7,spacing:1}))
close(call('mass',{mesh:shell,density:2}).centroid,[3.5,3.5,3.5])
reject('isosurface',{...sample('isosurface'),level:1})
reject('isosurface',{...sample('isosurface'),level:7})
reject('isosurface',{values:[[[1,1],[2,2]],[[1,1],[2,2,2]]],level:1.5,spacing:1})

// Rigid transform, negative determinant, physical centroid and inertia under translation.
const reflect={mesh:box,scale:[-2,1,3],rotate:[0,0,90],translate:[100,200,30]}
const mirror=manifold(call('transform',reflect))
close(volume(mirror),144)
close(stats(mirror).min,[97,192,30])
close(stats(mirror).max,[100,200,36])
const props=call('mass',{mesh:mirror,density:2.5})
close(props.grams,.36)
close(props.centroid,[98.5,196,33])
close(props.inertia,[[3,0,0],[0,1.35,0],[0,0,2.19]])
const far=call('transform',{mesh:box,scale:[1,1,1],rotate:[0,0,0],translate:[9e8,-9e8,2e8]})
close(volume(far),24)
close(call('mass',{mesh:far,density:1000}).inertia,[[26,0,0],[0,40,0],[0,0,50]])
reject('transform',{...reflect,scale:[1,0,1]})
reject('transform',{...reflect,translate:[1e9,1e9,1e9]})
const open={...box,faces:box.faces.slice(1)}
assert.equal(stats(open).boundaryEdges,3)
reject('mass',{mesh:open,density:1})
const reversed={...box,faces:box.faces.map(f=>f.slice().reverse())}
reject('mass',{mesh:reversed,density:1})
close(volume(manifold(call('orient',{mesh:reversed}))),24)
const offset={...box,faces:box.faces.map((f,i)=>i%2?f.slice().reverse():f)}
assert.ok(stats(offset).misorientedEdges>0)
close(volume(manifold(call('orient',{mesh:offset}))),24)
const repeated={...box,faces:[...box.faces,box.faces[0]]}
assert.equal(stats(repeated).duplicateFaces,1)
assert.equal(stats(repeated).nonManifoldEdges,3)
reject('orient',{mesh:repeated})
assert.equal(stats({...box,faces:[...box.faces,[0,0,0]]}).degenerateFaces,1)
reject('audit',{mesh:{...box,faces:[[0,1,20]]}})
const fan={vertices:[[0,0,0],[1,0,0],[0,1,0],[-1,0,0],[0,-1,0]],faces:[[0,1,2],[0,3,4]]}
assert.equal(stats(fan).nonManifoldVertices,1)
assert.equal(stats(fan).components,2)
close(call('component',{mesh:fan,seed:1}).vertices,[fan.vertices[0],fan.vertices[3],fan.vertices[4]])
reject('component',{mesh:box,seed:100})
const welded=call('weld',{...sample('weld'),mesh:{...sample('weld').mesh,faces:[[0,1,2],[3,2,4],[0,3,4],[0,2,1]]}})
close([welded.vertices.length,welded.faces.length,stats(welded).area],[4,2,100])
reject('weld',{mesh:box,grid:100})
const refined=manifold(call('subdivide',{mesh:box}))
close([refined.faces.length,refined.vertices.length,volume(refined),stats(refined).area],[48,26,24,52])
const peak={vertices:[[0,0,0],[2,0,0],[2,2,0],[0,2,0],[1,1,4]],faces:[[0,1,4],[1,2,4],[2,3,4],[3,0,4]]}
close(call('smooth',{mesh:peak,iterations:2,strength:.5}).vertices,[...peak.vertices.slice(0,4),[1,1,1]])
reject('smooth',{mesh:repeated,iterations:1,strength:.25})

// Clipping, face queries, graph path and overhang limits.
for(const z of [0,.5,1,2]){
  const section=call('section',{mesh:box,z})
  close(section.length,14)
  assert.ok(section.segments.flat().every(p=>p[2]===z))
}
close(call('section',{mesh:box,z:3}).length,0)
const cut=call('trim',{mesh:box,z:.75})
close(stats(cut).area,12+14*1.25)
assert.ok(cut.vertices.every(p=>p[2]>=.75))
assert.ok(stats(cut).boundaryEdges>0)
reject('trim',{mesh:box,z:3})
const edges=call('creases',{mesh:box,degrees:45})
close([edges.pairs.length,edges.length],[12,36])
const projection=call('project',{mesh:box,view:[0,0,1],up:[0,1,0]})
close(projection.points,box.vertices.map(v=>v.slice(0,2)))
close(projection.depth,box.vertices.map(v=>v[2]))
assert.equal(projection.pairs.length,18)
reject('project',{mesh:box,view:[1,1,1],up:[1,1,1]})
const normals=call('normals',{mesh:box})
for(const n of [...normals.faceNormals,...normals.vertexNormals]) close(Math.hypot(...n),1)
for(let i=0;i<70;i++){
  const q=[i/4-8,6*Math.sin(i),4*Math.cos(i)]
  const clamped=q.map((x,j)=>Math.max(0,Math.min(x,[4,3,2][j])))
  if(clamped.every((x,j)=>x===q[j])) continue
  const near=call('nearest',{mesh:box,point:q})
  close(near.point,clamped)
  close(near.distance,Math.hypot(...clamped.map((x,j)=>x-q[j])))
}
const hit=call('raycast',{mesh:box,origin:[2,2,3],direction:[0,0,-5]})
close(hit.point,[2,2,2])
close(hit.distance,1)
assert.deepEqual(call('raycast',{mesh:box,origin:[2,2,3],direction:[0,0,5]}),{hit:false})
reject('raycast',{mesh:box,origin:[2,2,3],direction:[0,0,0]})
close(call('overhang',{mesh:box,degrees:0}).area,0)
close(call('overhang',{...sample('overhang'),degrees:63}).footprintSum,450)
close(call('overhang',{...sample('overhang'),degrees:66}).footprintSum,0)
reject('overhang',{mesh:open,degrees:45})
// Floyd–Warshall solution as an independent small graph reference.
const matrix=box.vertices.map((_,i)=>box.vertices.map((_,j)=>i===j?0:Infinity))
for(const face of box.faces) for(const i of face) for(const j of face){
  matrix[i][j]=Math.hypot(...box.vertices[i].map((v,k)=>v-box.vertices[j][k]))
}
for(let k=0;k<8;k++) for(let i=0;i<8;i++) for(let j=0;j<8;j++){
  matrix[i][j]=Math.min(matrix[i][j],matrix[i][k]+matrix[k][j])
}
for(let i=0;i<8;i++) for(let j=0;j<8;j++){
  const result=call('edge_path',{mesh:box,start:i,end:j})
  close(result.length,matrix[i][j])
  assert.equal(result.indices[0],i)
  assert.equal(result.indices.at(-1),j)
}
reject('edge_path',{mesh:box,start:0,end:999})


// Interference must distinguish touching surfaces from overlap, and a cavity from solid material.
const shift=(m,translate,scale=[1,1,1],rotate=[0,0,0])=>call('transform',{mesh:m,translate,scale,rotate})
const inspect=(left,right)=>call('interference',{left,right})
for(const [delta,expected] of [
  [[0,0,0],'coincident'],[[1,0,0],'overlap'],[[3.999,2.999,1.999],'overlap'],
  [[4,0,0],'touching'],[[4,3,0],'touching'],[[4,3,2],'touching'],
  [[4.001,0,0],'disjoint'],[[-4.01,0,0],'disjoint'],[[0,3.0001,0],'disjoint']
]){
  const shifted=shift(box,delta),result=inspect(box,shifted)
  assert.equal(result.relation,expected)
  assert.equal(result.surfaceContact,expected!=='disjoint')
  assert.equal(inspect(shifted,box).relation,expected)
  if(result.surfaceContact){
    assert.ok(box.faces[result.witness[0]])
    assert.ok(shifted.faces[result.witness[1]])
  }
}
const small=shift(box,[.1,.1,.1],[.4,.4,.4])
assert.equal(inspect(small,box).relation,'left_inside_right')
assert.equal(inspect(box,small).relation,'right_inside_left')
assert.equal(inspect(box,small).surfaceContact,false)
assert.equal(inspect(box,shift(box,[0,0,0],[.25,.25,.25])).relation,'right_inside_left')
assert.equal(inspect(box,shift(box,[1,1,0],[1,1,1],[0,0,45])).relation,'overlap')
const ring=call('revolve',{profile:[[2,0],[8,0],[8,8],[2,8]],segments:32})
const pin=call('revolve',{profile:[[0,-2],[1,-2],[1,10],[0,10]],segments:16})
const bore=inspect(ring,pin)
assert.equal(bore.relation,'disjoint')
assert.equal(bore.surfaceContact,false)
assert.equal(inspect(ring,shift(pin,[2,0,0])).relation,'overlap')
assert.equal(inspect(ring,shift(small,[3,0,1])).relation,'right_inside_left')
const separated=inspect(lShape,shift(small,[1.1,1.1,0]))
assert.equal(separated.relation,'disjoint')
reject('interference',{left:open,right:box})
reject('interference',{left:reversed,right:box})
// Two diagonal hits on a triangulated face are one crossing. A through hole produces two walls.
const axial=call('thickness',{mesh:box,origin:[2,1.5,20],direction:[0,0,-10]})
assert.deepEqual(axial,{intervals:[{enter:18,exit:20,thickness:2}],material:2,gaps:[]})
const radial=call('thickness',{mesh:ring,origin:[-20,0,4],direction:[1,0,0]})
close(radial.material,12)
close(radial.gaps,[4])
close(radial.intervals.map(v=>v.thickness),[6,6])
close(call('thickness',{mesh:ring,origin:[0,0,4],direction:[1,0,0]}).material,6)
close(call('thickness',{mesh:ring,origin:[0,0,-2],direction:[0,0,1]}).material,0)
close(call('thickness',{mesh:box,origin:[1,1,4],direction:[0,0,1]}).material,0)
reject('thickness',{mesh:box,origin:[1,1,1],direction:[0,0,1]})
reject('thickness',{mesh:box,origin:[0,1,4],direction:[0,0,-1]})
reject('thickness',{mesh:box,origin:[1,1,4],direction:[0,0,0]})
reject('thickness',{mesh:open,origin:[1,1,4],direction:[0,0,1]})
assert.deepEqual([...tools.keys()].sort(),[...tested].sort())
console.log(JSON.stringify({solidTools:tools.size,positiveCalls:positive,refusals:refused,scalarComparisons:comparisons,
 scope:'Deterministic synthetic CAD controls. Indexed manifold, analytic dimensions and signed volumes, centroidal inertia, short paths, wall intervals and material interference.'}))
