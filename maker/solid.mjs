// Pocket Maker — indexed triangular surfaces. Lengths in mm, angles in degrees.
import {num,int,bool,arr,obj,choice,point,vec,mesh,check,tool} from './schema.mjs'

const add = (a,b) => a.map((x,i)=>x+b[i])
const sub = (a,b) => a.map((x,i)=>x-b[i])
const mul = (a,k) => a.map(x=>x*k)
const dot = (a,b) => a.reduce((sum,x,i)=>sum+x*b[i],0)
const cross = ([x,y,z],[X,Y,Z]) => [y*Z-z*Y,z*X-x*Z,x*Y-y*X]
const norm = a => Math.hypot(...a)
const unit = a => {
  const length = norm(a)
  check(length>1e-12,'A direction or normal has zero length')
  return mul(a,1/length)
}
const angle = x => x*Math.PI/180
const edgeKey = (u,v) => Math.min(u,v)*12000+Math.max(u,v)
const list = (n,fn) => Array.from({length:n},(_,i)=>fn(i))
const zero = () => [0,0,0]
const flip = ([a,b,c]) => [a,c,b]
function sized(n,f){
  check(n<=12000&&f<=24000,'Reduce resolution to stay within 12,000 vertices and 24,000 triangles')
}
function validated(m){
  const n=m.vertices.length
  sized(n,m.faces.length)
  for(const face of m.faces) check(face.every(i=>Number.isInteger(i)&&i>=0&&i<n),'A face references a missing vertex')
  return m
}
function triangles(m){
  validated(m)
  return m.faces.map(f=>f.map(i=>m.vertices[i]))
}
function normal([a,b,c]){
  return cross(sub(b,a),sub(c,a))
}
function clean(m){
  check(m.faces.length>0,'No triangles remain')
  for(const t of triangles(m)) check(norm(normal(t))>1e-12,'Collapsed triangle. Check dimensions or weld precision')
  return m
}
function compact({vertices,faces}){
  const used = new Map()
  const result = faces.map(face=>face.map(i=>{
    if(!used.has(i)) used.set(i,used.size)
    return used.get(i)
  }))
  return clean({vertices:Array.from(used.keys(),i=>vertices[i]),faces:result})
}
function quad(faces,a,b,c,d){
  if(a!==b&&b!==c&&a!==c) faces.push([a,b,c])
  if(a!==c&&c!==d&&a!==d) faces.push([a,c,d])
}

// Work in local XY coordinates for the orientation and ear tests.
function turn([x,y],[X,Y],[u,v]){
  return (X-x)*(v-y)-(Y-y)*(u-x)
}
function outline(points){
  const p = points.slice()
  if(norm(sub(p[0],p.at(-1)))===0) p.pop()
  check(p.length>=3&&p.length<=512,'Use a simple profile of 3–512 points')
  const n = p.length
  const scale = Math.max(...p.map(a=>norm(sub(a,p[0]))))
  const eps = Math.max(1e-12,scale*scale*1e-13)
  function sign(a,b,c){
    const t=turn(a,b,c)
    return Math.abs(t)<=eps?0:Math.sign(t)
  }
  function intersects(a,b,c,d){
    for(let k=0;k<2;k++) {
      if(Math.max(a[k],b[k])<Math.min(c[k],d[k]) || Math.max(c[k],d[k])<Math.min(a[k],b[k])) return false
    }
    return sign(a,b,c)*sign(a,b,d)<=0&&sign(c,d,a)*sign(c,d,b)<=0
  }
  let twice=0
  for(let i=0;i<n;i++){
    const a=p[i], b=p[(i+1)%n], c=p[(i+2)%n]
    twice+=turn(p[0],a,b)
    check(norm(sub(a,b))>1e-9,'Duplicate adjacent points')
    if(!sign(a,b,c)) check(dot(sub(b,a),sub(c,b))>0,'A profile edge doubles back')
    for(let j=i+2;j<n;j++){
      if(i===0&&j===n-1) continue
      check(!intersects(a,b,p[j],p[(j+1)%n]),'Self-intersecting profile')
    }
  }
  check(Math.abs(twice)>eps,'Profile area is too small')
  // Preserve the seam at point zero when changing winding.
  if(twice<0) p.splice(1,n-1,...p.slice(1).reverse())
  return {p,sign}
}

function caps({p,sign}){
  const ids=list(p.length,i=>i), faces=[]
  // Candidate ears retain collinear boundary vertices so sides remain watertight.
  let work=0
  while(ids.length>2) {
    let found=false
    for(let i=0;i<ids.length;i++){
      const a=ids.at(i-1), b=ids[i], c=ids[(i+1)%ids.length]
      if(sign(p[a],p[b],p[c])<=0) continue
      const blocked=ids.some(k=>{
        check(++work<4000000,'Simplify this profile for triangulation')
        return k!==a&&k!==b&&k!==c&&sign(p[a],p[b],p[k])>=0&&
          sign(p[b],p[c],p[k])>=0&&sign(p[c],p[a],p[k])>=0
      })
      if(!blocked){
        faces.push([a,b,c])
        ids.splice(i,1)
        found=true
        break
      }
    }
    check(found,'Cannot triangulate profile at this precision')
  }
  return faces
}
function loft({bottom,top,height}){
  const lo=outline(bottom), hi=outline(top), n=lo.p.length
  check(n===hi.p.length,'Loft profiles need equal point counts and corresponding seams')
  const vertices=[...lo.p.map(p=>[...p,0]),...hi.p.map(p=>[...p,height])]
  const faces=[...caps(lo).map(flip),...caps(hi).map(f=>f.map(i=>i+n))]
  for(let i=0;i<n;i++){
    const j=(i+1)%n
    quad(faces,i,j,n+j,n+i)
  }
  const result=clean({vertices,faces})
  return bottom===top?result:checkWalls(result,2*(n-2))
}

function revolve({profile,segments}){
  const {p}=outline(profile)
  check(p.every(([r])=>r>=0),'Radius cannot be negative')
  const axis=p.filter(([r])=>r===0).length
  check(!axis||(axis===2&&p.some(([r],i)=>!r&&!p[(i+1)%p.length][0])),
        'Use a positive radial profile or one straight closing edge on the axis')
  sized((p.length-axis)*segments+axis,2*(p.length-axis)*segments)
  const vertices=[],faces=[]
  const rings=p.map(([r,z])=>{
    if(!r) return Array(segments).fill(vertices.push([0,0,z])-1)
    return list(segments,i=>{
      const t=2*Math.PI*i/segments
      return vertices.push([r*Math.cos(t),r*Math.sin(t),z])-1
    })
  })
  rings.forEach((ring,i)=>{
    const next=rings[(i+1)%rings.length]
    for(let j=0;j<segments;j++){
      const k=(j+1)%segments
      quad(faces,ring[j],ring[k],next[k],next[j])
    }
  })
  return clean({vertices,faces})
}

function sweep({centers,radius,segments}){
  const n=centers.length
  sized(n*segments+2,2*n*segments)
  const directions=centers.slice(1).map((v,i)=>unit(sub(v,centers[i])))
  const tangents=centers.map((_,i)=>i===0?directions[0]:i===n-1?directions.at(-1):unit(add(directions[i-1],directions[i])))
  const vertices=[], faces=[]
  let u=unit(cross(tangents[0],Math.abs(tangents[0][0])<0.8?[1,0,0]:[0,1,0]))
  tangents.forEach((t,i)=>{
    if(i) {
      const prev=tangents[i-1], v=cross(prev,t), k=1+dot(prev,t)
      check(k>1e-6,'Bend is too sharp for a stable frame')
      // Minimal rotation carrying prev into t.
      u=unit(add(add(u,cross(v,u)),mul(cross(v,cross(v,u)),1/k)))
    }
    const w=unit(cross(t,u))
    for(let j=0;j<segments;j++){
      const a=2*Math.PI*j/segments
      const pos=add(centers[i],mul(add(mul(u,Math.cos(a)),mul(w,Math.sin(a))),radius))
      if(i) check(dot(sub(pos,vertices[vertices.length-segments]),directions[i-1])>1e-9,
                  'Bend folds a wall. Reduce radius or separate the centers')
      vertices.push(pos)
      const a0=i*segments+j, a1=i*segments+(j+1)%segments
      if(i) quad(faces,a0-segments,a1-segments,a1,a0)
    }
  })
  const bottom=vertices.push(centers[0])-1, top=vertices.push(centers.at(-1))-1
  for(let j=0;j<segments;j++){
    const k=(j+1)%segments, last=(n-1)*segments
    faces.push([bottom,k,j],[top,j+last,k+last])
  }
  const result=clean({vertices,faces})
  return n===2?result:checkWalls(result)
}

function subdivide(m,project=p=>p){
  clean(m)
  sized(0,4*m.faces.length)
  const vertices=m.vertices.slice(), faces=[], splits=new Map()
  function split(a,b){
    const k=edgeKey(a,b)
    if(!splits.has(k)){
      sized(vertices.length+1,0)
      const p=project(mul(add(vertices[a],vertices[b]),0.5))
      splits.set(k,vertices.push(p)-1)
    }
    return splits.get(k)
  }
  for(const [a,b,c] of m.faces){
    const u=split(a,b),v=split(b,c),w=split(c,a)
    faces.push([a,u,w],[b,v,u],[c,w,v],[u,v,w])
  }
  return clean({vertices,faces})
}

function icosphere({radius,depth}){
  const t=(1+Math.sqrt(5))/2
  const vertices=[]
  for(const x of [-1,1]) for(const y of [-t,t]) vertices.push([x,y,0],[0,x,y],[y,0,x])
  // The icosahedron's edges all have length 2 in these coordinates.
  const near=(i,j)=>Math.abs(norm(sub(vertices[i],vertices[j]))-2)<1e-9
  const faces=[]
  for(let i=0;i<12;i++) for(let j=i+1;j<12;j++) for(let k=j+1;k<12;k++){
    if(near(i,j)&&near(i,k)&&near(j,k)){
      const outward=dot(vertices[i],normal([vertices[i],vertices[j],vertices[k]]))>0
      faces.push(outward?[i,j,k]:[i,k,j])
    }
  }
  const project=p=>mul(unit(p),radius)
  let m={vertices:vertices.map(project),faces}
  for(let i=0;i<depth;i++) m=subdivide(m,project)
  return clean(m)
}

function relief({heights,spacing,base}){
  const rows=heights.length, cols=heights[0].length
  check(heights.every(row=>row.length===cols),'Use a rectangular height grid')
  const layer=cols*rows
  sized(layer*2,4*(layer-1))
  const vertices=[], faces=[]
  for(const top of [false,true]) for(let y=0;y<rows;y++) for(let x=0;x<cols;x++){
    vertices.push([x*spacing,y*spacing,top?base+heights[y][x]:0])
  }
  for(let y=0;y<rows-1;y++) for(let x=0;x<cols-1;x++){
    const a=y*cols+x,b=a+1,c=b+cols,d=a+cols
    quad(faces,a,d,c,b)
    quad(faces,a+layer,b+layer,c+layer,d+layer)
    if(!x) quad(faces,d,a,a+layer,d+layer)
    if(!y) quad(faces,a,b,b+layer,a+layer)
    if(x===cols-2) quad(faces,b,c,c+layer,b+layer)
    if(y===rows-2) quad(faces,c,d,d+layer,c+layer)
  }
  return clean({vertices,faces})
}

function transform({mesh:m,scale,rotate,translate}){
  check(scale.every(s=>Math.abs(s)>=1e-9),'Scale factors must be nonzero')
  const rotation=rotate.map(deg=>[Math.cos(angle(deg)),Math.sin(angle(deg))])
  const vertices=m.vertices.map(p=>{
    const result=p.map((x,i)=>x*scale[i])
    rotation.forEach(([c,s],i)=>{
      const u=(i+1)%3,v=(i+2)%3
      const a=result[u],b=result[v]
      result[u]=c*a-s*b
      result[v]=s*a+c*b
    })
    return add(result,translate)
  })
  const faces=scale[0]*scale[1]*scale[2]<0?m.faces.map(flip):m.faces
  return clean({vertices,faces})
}

function weld({mesh:m,grid}){
  validated(m)
  const vertices=[], faces=[], points=new Map(), seen=new Set()
  const vertexIds=m.vertices.map(p=>{
    const cell=p.map(x=>Math.round(x/grid))
    check(cell.every(Number.isSafeInteger),'Grid is too fine for coordinate magnitude')
    const k=cell.join(',')
    if(!points.has(k)) points.set(k,vertices.push(cell.map(i=>i*grid))-1)
    return points.get(k)
  })
  for(const face of m.faces){
    const f=face.map(i=>vertexIds[i])
    const k=f.slice().sort((a,b)=>a-b).join(',')
    if(seen.has(k)||norm(normal(f.map(i=>vertices[i])))<=1e-12) continue
    seen.add(k)
    faces.push(f)
  }
  return compact({vertices,faces})
}

// Oriented edge incidences are kept even when an edge has >2 incident faces.
function topology(m){
  validated(m)
  const edges=new Map(), incidence=m.vertices.map(()=>[])
  m.faces.forEach((f,index)=>{
    for(let i=0;i<3;i++){
      const a=f[i],b=f[(i+1)%3], key=edgeKey(a,b)
      incidence[a].push(index)
      if(!edges.has(key)) edges.set(key,{a,b,uses:[]})
      edges.get(key).uses.push({index,forward:a<b})
    }
  })
  const adjacency=m.faces.map(()=>[])
  for(const {uses} of edges.values()){
    const first=uses[0]
    for(let i=1;i<uses.length;i++){
      const {index,forward}=uses[i]
      const invert=first.forward===forward
      adjacency[first.index].push({index,invert})
      adjacency[index].push({index:first.index,invert})
    }
  }
  const reverse=[], components=[]
  let orientable=true
  for(let i=0;i<m.faces.length;i++){
    if(i in reverse) continue
    const group=[i]
    reverse[i]=false
    for(let k=0;k<group.length;k++){
      const u=group[k]
      for(const {index,invert} of adjacency[u]){
        const mark=reverse[u]!==invert
        if(index in reverse) orientable=orientable&&reverse[index]===mark
        else {reverse[index]=mark;group.push(index)}
      }
    }
    components.push(group)
  }
  return {edges,incidence,adjacency,reverse,components,orientable}
}

function fanCount(m,{incidence,adjacency,edges}){
  // At a manifold vertex the incident triangles form one edge-connected fan.
  const bad=new Set()
  for(const {a,b,uses} of edges.values()) if(uses.length>2){bad.add(a);bad.add(b)}
  incidence.forEach((faces,v)=>{
    if(!faces.length||bad.has(v)) return
    const seen=new Set([faces[0]])
    for(const i of seen) for(const {index} of adjacency[i]){
      if(m.faces[index].includes(v)) seen.add(index)
    }
    if(seen.size!==faces.length) bad.add(v)
  })
  return bad.size
}
function bounds(m){
  const min=m.vertices[0].slice(),max=min.slice()
  for(const p of m.vertices) for(let i=0;i<3;i++){
    min[i]=Math.min(min[i],p[i])
    max[i]=Math.max(max[i],p[i])
  }
  return {min,max}
}
function tetra([a,b,c],origin){
  return dot(sub(a,origin),cross(sub(b,origin),sub(c,origin)))/6
}
function audit({mesh:m}){
  const topo=topology(m)
  const {edges,components,incidence}=topo
  let boundaryEdges=0, nonManifoldEdges=0, misorientedEdges=0
  for(const {uses} of edges.values()){
    if(uses.length===1) boundaryEdges++
    else if(uses.length>2) nonManifoldEdges++
    else if(uses[0].forward===uses[1].forward) misorientedEdges++
  }
  const nonManifoldVertices=fanCount(m,topo)
  const unusedVertices=incidence.filter(f=>f.length===0).length
  const origin=m.vertices[m.faces[0][0]]
  let degenerateFaces=0, area=0, signedVolume=0
  for(const t of triangles(m)){
    const size=norm(normal(t))
    if(size<=1e-12) degenerateFaces++
    area+=size/2
    signedVolume+=tetra(t,origin)
  }
  const keys=new Set(m.faces.map(f=>f.slice().sort((a,b)=>a-b).join(',')))
  const duplicateFaces=m.faces.length-keys.size
  const closed=!(boundaryEdges||nonManifoldVertices||nonManifoldEdges||misorientedEdges||degenerateFaces||duplicateFaces)
  return {vertices:m.vertices.length,faces:m.faces.length,edges:edges.size,boundaryEdges,
    nonManifoldEdges,nonManifoldVertices,misorientedEdges,degenerateFaces,duplicateFaces,
    components:components.length,unusedVertices,closed,area,signedVolume,...bounds(m)}
}

function orient({mesh:m}){
  clean(m)
  const {edges,reverse,orientable,components}=topology(m)
  check(orientable&&[...edges.values()].every(e=>e.uses.length<=2),'Requires an orientable edge manifold')
  const faces=m.faces.map((f,i)=>reverse[i]?flip(f):f)
  const boundaries=new Set()
  for(const {uses} of edges.values()) if(uses.length===1) boundaries.add(uses[0].index)
  for(const group of components){
    if(group.some(i=>boundaries.has(i))) continue
    const origin=m.vertices[faces[group[0]][0]]
    let volume=0
    for(const i of group) volume+=tetra(faces[i].map(j=>m.vertices[j]),origin)
    check(Math.abs(volume)>1e-15,'A closed component encloses no measurable volume')
    if(volume<0) for(const i of group) faces[i]=flip(faces[i])
  }
  return {vertices:m.vertices,faces}
}

function smooth({mesh:m,iterations,strength}){
  clean(m)
  const {edges}=topology(m)
  const pinned=new Set(),neighbors=m.vertices.map(()=>[])
  for(const {a,b,uses} of edges.values()){
    check(uses.length<=2,'Smoothing requires an edge manifold')
    if(uses.length===1){pinned.add(a);pinned.add(b)}
    neighbors[a].push(b)
    neighbors[b].push(a)
  }
  let vertices=m.vertices
  for(let i=0;i<iterations;i++){
    vertices=vertices.map((p,j)=>{
      if(pinned.has(j)||!neighbors[j].length) return p
      const sum=neighbors[j].reduce((s,k)=>add(s,vertices[k]),zero())
      return add(mul(p,1-strength),mul(sum,strength/neighbors[j].length))
    })
  }
  return clean({vertices,faces:m.faces})
}

// Exact signed tetrahedral first and second moments of the triangulated boundary.
function mass({mesh:m,density}){
  const stats=audit({mesh:m})
  check(stats.closed&&stats.components===1&&stats.signedVolume>1e-15,
    'Use one closed, outward-oriented component. Run solid.audit and solid.orient first')
  const origin=m.vertices[m.faces[0][0]], volume=stats.signedVolume
  let moment=zero()
  const second=list(3,zero)
  for(const t of triangles(m)){
    const v=tetra(t,origin), points=t.map(p=>sub(p,origin))
    const sum=points.reduce(add,zero())
    moment=add(moment,mul(sum,v/4))
    for(let i=0;i<3;i++) for(let j=i;j<3;j++){
      second[i][j]+=v/20*(sum[i]*sum[j]+points.reduce((s,p)=>s+p[i]*p[j],0))
    }
  }
  const center=mul(moment,1/volume)
  for(let i=0;i<3;i++) for(let j=i;j<3;j++){
    second[i][j]-=volume*center[i]*center[j]
    second[j][i]=second[i][j]
  }
  const trace=second.reduce((s,row,i)=>s+row[i],0)
  const inertia=second.map((row,i)=>row.map((v,j)=>((i===j?trace:0)-v)*density/1000))
  check(inertia.every((row,i)=>row[i]>=0),'Inconsistent mass distribution')
  return {volume,grams:volume*density/1000,centroid:add(origin,center),inertia}
}

// Indexed intersections preserve the same crossing vertex across adjacent triangles.
function clip({mesh:m,z},section){
  clean(m)
  const vertices=[],faces=[],ids=new Map(),lines=new Map()
  function put(key,p){
    if(!ids.has(key)) ids.set(key,vertices.push(p)-1)
    return ids.get(key)
  }
  const existing=i=>put('v'+i,m.vertices[i])
  function crossing(i,j){
    const p=m.vertices[i],q=m.vertices[j]
    if(p[2]===z) return existing(i)
    if(q[2]===z) return existing(j)
    const t=(z-p[2])/(q[2]-p[2])
    const v=add(p,mul(sub(q,p),t))
    v[2]=z
    return put('e'+edgeKey(i,j),v)
  }
  for(const f of m.faces){
    const polygon=new Set(),on=new Set()
    for(let i=0;i<3;i++){
      const a=f[i],b=f[(i+1)%3], da=m.vertices[a][2]-z,db=m.vertices[b][2]-z
      if(da===0) on.add(existing(a))
      if(!section&&da>=0) polygon.add(existing(a))
      if((da<0&&db>0)||(da>0&&db<0)){
        const id=crossing(a,b)
        polygon.add(id)
        on.add(id)
      }
    }
    if(section&&on.size===2){
      const [a,b]=on
      lines.set(Math.min(a,b)+','+Math.max(a,b),[vertices[a],vertices[b]])
    }
    if(!section&&polygon.size>=3){
      const [a,b,c,d]=polygon
      if(d===undefined) faces.push([a,b,c])
      else quad(faces,a,b,c,d)
    }
  }
  if(!section) return compact({vertices,faces})
  check(lines.size<=12000,'Section exceeds 12,000 segments')
  const segments=[...lines.values()]
  return {segments,length:segments.reduce((s,[p,q])=>s+norm(sub(q,p)),0)}
}

function normals({mesh:m}){
  clean(m)
  const sums=m.vertices.map(zero)
  const faceNormals=triangles(m).map((t,i)=>{
    const v=normal(t)
    for(const j of m.faces[i]) sums[j]=add(sums[j],v)
    return unit(v)
  })
  return {faceNormals,vertexNormals:sums.map(v=>norm(v)>1e-12?unit(v):zero())}
}

function creases({mesh:m,degrees}){
  const {faceNormals}=normals({mesh:m})
  const {edges}=topology(m), pairs=[]
  let length=0
  for(const {a,b,uses} of edges.values()){
    if(uses.length===2){
      const [first,second]=uses.map(u=>faceNormals[u.index])
      if(dot(first,second)>Math.cos(angle(degrees))+1e-12) continue
    }
    pairs.push([a,b])
    length+=norm(sub(m.vertices[a],m.vertices[b]))
  }
  return {pairs,length}
}

function project({mesh:m,view,up}){
  clean(m)
  const z=unit(view), x=unit(cross(up,z)), y=cross(z,x)
  const points=m.vertices.map(p=>[dot(x,p),dot(y,p)])
  const {edges}=topology(m)
  const pairs=[...edges.values()].map(({a,b})=>[a,b])
  const depth=m.vertices.map(p=>dot(z,p))
  return {points,pairs,depth}
}

// Closest point on the interior plane, with clamped edge candidates outside.
function nearest({mesh:m,point:q}){
  clean(m)
  let best=Infinity,result
  function consider(p,i){
    const d=norm(sub(q,p))
    if(d<best){best=d;result={point:p,face:i,distance:d}}
  }
  triangles(m).forEach((t,i)=>{
    const n=unit(normal(t))
    const foot=sub(q,mul(n,dot(n,sub(q,t[0]))))
    let inside=true
    for(let j=0;j<3;j++){
      const p=t[j], edge=sub(t[(j+1)%3],p)
      if(dot(n,cross(edge,sub(foot,p)))<0) inside=false
      const f=Math.max(0,Math.min(1,dot(edge,sub(q,p))/dot(edge,edge)))
      consider(add(p,mul(edge,f)),i)
    }
    if(inside) consider(foot,i)
  })
  return result
}

function raycast({mesh:m,origin,direction}){
  clean(m)
  const d=unit(direction)
  let best=Infinity,result={hit:false}
  triangles(m).forEach(([a,b,c],i)=>{
    const e=sub(b,a), f=sub(c,a), p=cross(d,f), det=dot(e,p)
    if(Math.abs(det)<1e-12*norm(e)*norm(f)) return
    const s=sub(origin,a), t=cross(s,e)
    const u=dot(s,p)/det,v=dot(d,t)/det
    if(u< -1e-12||v< -1e-12||u+v>1+1e-12) return
    const dist=dot(f,t)/det
    if(dist>=0&&dist<best){
      best=dist
      result={hit:true,face:i,point:add(origin,mul(d,dist)),distance:dist}
    }
  })
  return result
}

function overhang({mesh:m,degrees}){
  const stats=audit({mesh:m})
  check(stats.closed&&stats.components===1&&stats.signedVolume>0,'Use one outward-oriented closed shell')
  const faces=[]
  let area=0, footprintSum=0
  triangles(m).forEach((t,i)=>{
    if(t.every(p=>p[2]===stats.min[2])) return
    const n=normal(t), size=norm(n)
    if(-n[2]/size>Math.sin(angle(degrees))+1e-12){
      faces.push(i)
      area+=size/2
      footprintSum-=n[2]/2
    }
  })
  return {faces,area,footprintSum}
}

function edgePath({mesh:m,start,end}){
  clean(m)
  const n=m.vertices.length
  check(start<n&&end<n,'Path endpoints must be vertex indices')
  const neighbors=list(n,()=>[])
  for(const {a,b} of topology(m).edges.values()){
    const length=norm(sub(m.vertices[a],m.vertices[b]))
    neighbors[a].push([b,length])
    neighbors[b].push([a,length])
  }
  const pending=[]
  function push(i,d){
    let k=pending.length
    while(k>0){
      const p=(k-1)>>1
      if(pending[p][1]<=d) break
      pending[k]=pending[p]
      k=p
    }
    pending[k]=[i,d]
  }
  function pop(){
    const item=pending[0], last=pending.pop()
    if(pending.length){
      let i=0
      while(2*i+1<pending.length){
        let j=2*i+1
        if(j+1<pending.length&&pending[j+1][1]<pending[j][1]) j++
        if(last[1]<=pending[j][1]) break
        pending[i]=pending[j]
        i=j
      }
      pending[i]=last
    }
    return item
  }
  const dist=Array(n).fill(Infinity), prev=[]
  dist[start]=0
  push(start,0)
  while(pending.length){
    const [u,d]=pop()
    if(d>dist[u]) continue
    if(u===end) break
    for(const [v,l] of neighbors[u]) if(d+l<dist[v]){
      dist[v]=d+l
      prev[v]=u
      push(v,d+l)
    }
  }
  check(Number.isFinite(dist[end]),'Endpoints are disconnected')
  const indices=[end]
  while(indices.at(-1)!==start) indices.push(prev[indices.at(-1)])
  return {indices:indices.reverse(),length:dist[end]}
}

function component({mesh:m,seed}){
  check(seed<m.faces.length,'Seed must be a valid face index')
  const group=topology(m).components.find(g=>g.includes(seed))
  return compact({vertices:m.vertices,faces:group.map(i=>m.faces[i])})
}

// Incremental 3D hull. Keep the seed tetrahedron's centroid inside every face.
function hull({points:p}){
  const {min,max}=bounds({vertices:p})
  const eps=Math.max(1e-10,norm(sub(max,min))*1e-10)
  function farthest(distance){
    let best=eps,index=-1
    p.forEach((v,i)=>{
      const d=distance(v)
      if(d>best){index=i;best=d}
    })
    check(index>=0,'Provide at least four distinct noncoplanar points')
    return index
  }
  const a=0,b=farthest(v=>norm(sub(v,p[a])))
  const e=unit(sub(p[b],p[a]))
  const c=farthest(v=>norm(cross(e,sub(v,p[a]))))
  const n=unit(normal([p[a],p[b],p[c]]))
  const d=farthest(v=>Math.abs(dot(n,sub(v,p[a]))))
  const center=mul([p[a],p[b],p[c],p[d]].reduce(add),0.25)
  function plane(face){
    let normalVector=unit(normal(face.map(i=>p[i])))
    if(dot(normalVector,sub(center,p[face[0]]))>0){
      face=flip(face)
      normalVector=mul(normalVector,-1)
    }
    return {face,normalVector}
  }
  let boundary=[[a,b,c],[a,b,d],[a,c,d],[b,c,d]].map(plane)
  const seeds=new Set([a,b,c,d])
  p.forEach((point,i)=>{
    if(seeds.has(i)) return
    const horizon=new Map(),keep=[]
    for(const side of boundary){
      const {face,normalVector}=side
      if(dot(normalVector,sub(point,p[face[0]]))<=eps){
        keep.push(side)
        continue
      }
      for(let j=0;j<3;j++){
        const u=face[j],v=face[(j+1)%3],k=edgeKey(u,v)
        if(horizon.has(k)) horizon.delete(k)
        else horizon.set(k,[u,v])
      }
    }
    for(const [u,v] of horizon.values()) keep.push(plane([u,v,i]))
    boundary=keep
  })
  for(const {face,normalVector} of boundary){
    check(p.every(v=>dot(normalVector,sub(v,p[face[0]]))<=eps*4),
      'Hull is numerically ambiguous. Scale the points or remove near duplicates')
  }
  const result=compact({vertices:p,faces:boundary.map(side=>side.face)})
  check(audit({mesh:result}).closed,'Hull did not close. Check point precision')
  return result
}

// Marching tetrahedra with a globally conforming decomposition along cube diagonal 0–7.
function isosurface({values,spacing,level}){
  const nz=values.length,ny=values[0].length,nx=values[0][0].length
  check(values.every(layer=>layer.length===ny&&layer.every(row=>row.length===nx)),
        'Samples must form a rectangular volume in z, y, x order')
  const field=values.flat(2)
  check(field.every(q=>q!==level),'Choose a level between samples to avoid coincident faces')
  const vertices=[],faces=[],intersections=new Map()
  function pos(i){
    return mul([i%nx,Math.floor(i/nx)%ny,Math.floor(i/(nx*ny))],spacing)
  }
  function split(i,j){
    const key=Math.min(i,j)*field.length+Math.max(i,j)
    if(intersections.has(key)) return intersections.get(key)
    sized(vertices.length+1,faces.length)
    const t=(level-field[i])/(field[j]-field[i])
    const p=pos(i), id=vertices.push(add(p,mul(sub(pos(j),p),t)))-1
    intersections.set(key,id)
    return id
  }
  function triangle(a,b,c,outside){
    sized(vertices.length,faces.length+1)
    const f=[a,b,c]
    const v=normal(f.map(i=>vertices[i]))
    faces.push(dot(v,sub(pos(outside),vertices[a]))>0?f:flip(f))
  }
  function polygonize(tet){
    const ins=tet.filter(i=>field[i]>level),outs=tet.filter(i=>field[i]<level)
    if(!ins.length||!outs.length) return
    if(ins.length===2){
      const [a,b]=ins,[c,d]=outs
      const u=split(a,c),v=split(a,d),w=split(b,d),k=split(b,c)
      triangle(u,v,w,c)
      triangle(u,w,k,c)
    } else {
      const [single,other]=ins.length===1?[ins,outs]:[outs,ins]
      const [u,v,w]=other.map(i=>split(single[0],i))
      triangle(u,v,w,outs[0])
    }
  }
  const layer=nx*ny
  // The six successive offsets form a ring around the long diagonal.
  const ring=[1,1+nx,nx,nx+layer,layer,1+layer]
  for(let z=0;z<nz-1;z++) for(let y=0;y<ny-1;y++) for(let x=0;x<nx-1;x++){
    const i=x+nx*y+layer*z
    for(let j=0;j<6;j++) polygonize([i,i+ring[j],i+ring[(j+1)%6],i+1+nx+layer])
  }
  return clean({vertices,faces})
}

const circum=int(3,256), dimension=num(.001,100000), count=int(0,72000)
const index=int(0,11999),faceId=int(0,23999),pairs=arr(arr(index,2,2),0,72000)
const size=num(0,1e60), signed=num(-1e60,1e60)
const wideVec=arr(signed,3,3)
const square=[[0,0],[20,0],[20,20],[0,20]]
const block={vertices:[[0,0,0],[20,0,0],[20,20,0],[0,20,0],[0,0,10],[20,0,10],[20,20,10],[0,20,10]],
  faces:[[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]]}
const argument=obj({mesh})
const one={mesh:block}
const auditSchema=obj({vertices:count,faces:count,edges:count,boundaryEdges:count,
  nonManifoldEdges:count,nonManifoldVertices:count,misorientedEdges:count,degenerateFaces:count,
  duplicateFaces:count,components:count,unusedVertices:count,closed:bool,area:size,signedVolume:signed,min:vec,max:vec})
const sampleVolume=[[[0,0,0],[0,0,0],[0,0,0]],[[0,0,0],[0,1,0],[0,0,0]],[[0,0,0],[0,0,0],[0,0,0]]]
const profileSchema=arr(point,3,513)
const operation=(name,...args)=>tool('solid.'+name,...args)

export const solid=[
  operation('extrude','Extrude a profile','Make a closed prism from one simple XY polygon and a height in mm. Concave outlines are supported.',
    obj({profile:profileSchema,height:dimension}),mesh,
    {profile:[[0,0],[60,0],[60,18],[22,18],[22,42],[0,42]],height:10},
    ({profile,height})=>loft({bottom:profile,top:profile,height})),
  operation('revolve','Turn a radial profile','Revolve a closed radius and Z profile around the vertical axis. Use positive radii or one closing edge on the axis.',
    obj({profile:profileSchema,segments:circum}),mesh,
    {profile:[[8,0],[26,0],[26,6],[16,6],[14,22],[8,22]],segments:48},revolve),
  operation('loft','Loft between profiles','Bridge two XY contours in parallel planes, matching their seam and point count. Check wall clearance separately.',
    obj({bottom:profileSchema,top:profileSchema,height:dimension}),mesh,
    {bottom:square,top:[[3,3],[14,3],[17,12],[6,12]],height:22},loft),
  operation('sweep','Sweep a round section','Transport a circular profile along a 3D centerline, joining rings with triangles. Avoid tight bends and crossing paths.',
    obj({centers:arr(vec,2,512),radius:dimension,segments:circum}),mesh,
    {centers:[[0,0,0],[20,0,0],[35,10,6],[35,25,20]],radius:4,segments:24},sweep),
  operation('icosphere','Build a geodesic sphere','Refine an icosahedron and reproject its vertices to a sphere. Depth controls tessellation.',
    obj({radius:dimension,depth:int(0,5)}),mesh,{radius:25,depth:2},icosphere),
  operation('relief','Raise a height map','Build a closed terrain tile from nonnegative heights on a square grid, adding a base of uniform thickness. Rows follow positive Y.',
    obj({heights:arr(arr(num(0,100000),2,128),2,128),spacing:dimension,base:dimension}),mesh,
    {heights:[[0,2,3,2],[2,9,13,3],[4,12,7,2],[1,4,1,0]],spacing:10,base:3},relief),
  operation('hull','Wrap a point cloud','Build the triangular convex hull of up to 512 noncoplanar points, using a tolerance relative to cloud size.',
    obj({points:arr(vec,4,512)}),mesh,{points:[...block.vertices,[14,8,24],[10,9,6]]},hull),
  operation('isosurface','Extract a density surface','Interpolate a threshold surface through a 3D scalar grid using marching tetrahedra. Samples above the level are inside. Axis order is Z, Y, X.',
    obj({values:arr(arr(arr(num(),2,32),2,32),2,32),spacing:dimension,level:num()}),mesh,
    {values:sampleVolume,spacing:12,level:.5},isosurface),
  operation('transform','Position a model','Scale each axis about the origin, rotate around X then Y then Z in degrees, then translate in mm. Mirroring preserves winding.',
    obj({mesh,scale:vec,rotate:vec,translate:vec}),mesh,{...one,scale:[1.5,1,-1],rotate:[0,20,45],translate:[8,3,5]},transform),
  operation('weld','Weld to a grid','Snap to nearest grid points in mm, merge coincident vertices, remove collapsed and duplicate triangles, then reindex used vertices.',
    obj({mesh,grid:dimension}),mesh,
    {mesh:{vertices:[[0,0,0],[10,0,0],[10,10,0],[.002,0,0],[0,10,0]],faces:[[0,1,2],[3,2,4]]},grid:.01},weld),
  operation('orient','Repair face winding','Propagate consistent face directions across shared edges. Closed components are each oriented to positive volume.',
    argument,mesh,{mesh:{...block,faces:[flip(block.faces[0]),...block.faces.slice(1)]}},orient),
  operation('subdivide','Refine a triangle mesh','Split each triangle into four faces with shared midpoints, preserving the existing surface.',
    argument,mesh,one,({mesh:m})=>subdivide(m)),
  operation('smooth','Smooth a surface','Relax each interior vertex toward the average of its neighbors with pinned boundaries. This may shrink the model.',
    obj({mesh,iterations:int(1,20),strength:num(.001,.5)}),mesh,{...one,iterations:2,strength:.25},smooth),
  operation('trim','Trim below a plane','Keep triangles and clipped portions at or above the requested Z value. The cut is left open.',
    obj({mesh,z:num()}),mesh,{...one,z:6},args=>clip(args,false)),
  operation('component','Isolate a shell','Extract the edge-connected component containing a zero-based seed triangle and compact vertex indices.',
    obj({mesh,seed:faceId}),mesh,{mesh:{vertices:[[0,0,0],[10,0,0],[0,10,0],[0,0,10],[10,0,10],[0,10,10]],
      faces:[[0,1,2],[3,4,5]]},seed:1},component),
  operation('audit','Inspect topology and size','Check indexed manifold connectivity and winding, count defects and measure bounds, area and signed volume. Does not detect geometric intersections.',
    argument,auditSchema,one,audit),
  operation('mass','Measure mass properties','Calculate volume in mm³, mass in grams, centroid in mm and centroidal inertia tensor in g·mm² for a closed, outward shell. Density is g/cm³.',
    obj({mesh,density:num(.000001,1000)}),obj({volume:size,grams:size,centroid:wideVec,inertia:arr(wideVec,3,3)}),{...one,density:2.7},mass),
  operation('section','Section at a height','Intersect non-coplanar triangles with a horizontal plane. Return unique indexed segments and their total length in mm.',
    obj({mesh,z:num()}),obj({segments:arr(arr(vec,2,2),0,12000),length:size}),{...one,z:5},args=>clip(args,true)),
  operation('normals','Calculate shading normals','Compute oriented unit face normals and area-weighted unit vertex normals. Zero vectors mark undefined vertex normals.',
    argument,obj({faceNormals:arr(vec,1,24000),vertexNormals:arr(vec,3,12000)}),one,normals),
  operation('creases','Find sharp edges','Find boundaries, nonmanifold edges and interior edges whose face normals differ by at least the requested angle in degrees.',
    obj({mesh,degrees:num(0,180)}),obj({pairs,length:size}),{...one,degrees:30},creases),
  operation('project','Project a wireframe','Orthographic view using the direction toward the viewer and a screen-up reference. Includes hidden edges and depth.',
    obj({mesh,view:vec,up:vec}),obj({points:arr(arr(signed,2,2),3,12000),pairs,depth:arr(signed,3,12000)}),
    {...one,view:[1,-1,1],up:[0,0,1]},project),
  operation('nearest','Locate the nearest surface','Find the closest point on any triangle to a supplied location, its distance in mm and the triangle index.',
    obj({mesh,point:vec}),obj({face:faceId,point:wideVec,distance:size}),{...one,point:[22,19,12]},nearest),
  operation('raycast','Probe along a ray','Find the first forward non-parallel triangle hit from a 3D origin along a direction vector. The face index is zero-based.',
    obj({mesh,origin:vec,direction:vec}),obj({hit:bool,face:faceId,point:wideVec,distance:size},['face','point','distance']),
    {...one,origin:[12,8,30],direction:[0,0,-1]},raycast),
  operation('overhang','Assess downward faces','Flag faces steeper than the permitted overhang from vertical for a positive Z build. Sum their surface areas and projected areas, excluding bed faces.',
    obj({mesh,degrees:num(0,90)}),obj({faces:arr(faceId,0,24000),area:size,footprintSum:size}),
    {mesh:{vertices:[[0,0,0],[30,0,10],[0,30,10],[0,0,10]],faces:[[0,2,1],[1,2,3],[0,1,3],[0,3,2]]},degrees:45},overhang),
  operation('interference','Check two solid parts','Classify material overlap and surface contact of two separate, closed outward shells. Returns a pair of witness triangles on contact. Ambiguous contact stays unresolved.',
    obj({left:mesh,right:mesh}),obj({
      relation:choice('disjoint','touching','overlap','left_inside_right','right_inside_left','coincident','indeterminate'),
      surfaceContact:bool,witness:arr(faceId,2,2),tolerance:size
    },['witness']),
    {left:block,right:{vertices:block.vertices.map(([x,y,z])=>[x+13,y+2,z+3]),faces:block.faces}},interference),
  operation('thickness','Probe wall thickness','Trace an exterior ray through one outward shell and measure all solid and air intervals in mm. Avoid rays along a face or tangent to an edge.',
    obj({mesh,origin:vec,direction:vec}),obj({intervals:arr(obj({enter:size,exit:size,thickness:size}),0,12000),material:size,gaps:arr(size,0,12000)}),
    {...one,origin:[10,12,22],direction:[0,0,-1]},thickness),
  operation('edge_path','Trace a shortest edge path','Use Dijkstra’s algorithm to trace a minimum-length path along indexed mesh edges between two vertices.',
    obj({mesh,start:index,end:index}),obj({indices:arr(index,1,12000),length:size}),{...one,start:0,end:6},edgePath)
]

// The following probes assume embedded closed shells with no self-intersections.
function shell(m){
  const report=audit({mesh:m})
  check(report.closed&&report.components===1&&report.signedVolume>1e-15,
    'A probe requires one outward, closed, consistently oriented shell')
  const radius=norm(sub(report.max,report.min))
  const magnitude=Math.max(...report.max.map(Math.abs),...report.min.map(Math.abs))
  return {surface:triangles(m),tol:Math.max(1e-10,radius*1e-10,64*Number.EPSILON*magnitude)}
}

function thickness({mesh:m,origin,direction}){
  const {surface,tol}=shell(m),d=unit(direction)
  const events=[]
  for(const t of surface){
    const n=unit(normal(t)), cos=dot(d,n),offset=dot(sub(t[0],origin),n)
    if(Math.abs(cos)<1e-12) {
      check(Math.abs(offset)>tol,'Ray lies in a face plane. Offset the probe slightly')
      continue
    }
    const distance=offset/cos
    const p=add(origin,mul(d,distance))
    let inside=true
    for(let j=0;j<3;j++){
      const a=t[j], e=sub(t[(j+1)%3],a)
      if(dot(n,cross(e,sub(p,a)))< -tol*norm(e)){inside=false;break}
    }
    if(inside) events.push({distance,enter:cos<0})
  }
  // Group hits on a shared edge. Opposing signs indicate a grazing contact.
  events.sort((a,b)=>a.distance-b.distance)
  const hits=[]
  for(const event of events){
    if(hits.length&&event.distance-hits.at(-1).distance<=tol){
      check(event.enter===hits.at(-1).enter,'Grazing ray or wall below resolution')
    } else {
      check(event.enter===(hits.length%2===0),'Ambiguous crossing. Check shell and ray direction')
      hits.push(event)
    }
  }
  check(hits.length%2===0,'A wall crossing is unmatched')
  const intervals=[],gaps=[]
  let material=0
  for(let i=0;i<hits.length;i+=2){
    const enter=hits[i].distance,exit=hits[i+1].distance
    if(exit< -tol) continue
    check(enter>tol,'Start the probe outside the part')
    if(intervals.length) gaps.push(enter-intervals.at(-1).exit)
    intervals.push({enter,exit,thickness:exit-enter})
    material+=exit-enter
  }
  return {intervals,material,gaps}
}

function range(points,d,origin){
  let lo=Infinity,hi=-Infinity
  for(const p of points){
    const value=(p[0]-origin[0])*d[0]+(p[1]-origin[1])*d[1]+(p[2]-origin[2])*d[2]
    lo=Math.min(lo,value)
    hi=Math.max(hi,value)
  }
  return [lo,hi]
}

function triData(t){
  const edges=t.map((v,i)=>unit(sub(t[(i+1)%3],v)))
  return {t,n:unit(normal(t)),edges,...bounds({vertices:t})}
}

function intersectsTriangles(a,b,tol){
  // Face normals, edge cross products, plus in-plane axes for coplanar triangles.
  function separated(axis){
    const length=norm(axis)
    if(length<1e-12) return false
    const [l,h]=range(a.t,axis,a.t[0]),[r,s]=range(b.t,axis,a.t[0])
    return h<r-tol*length||s<l-tol*length
  }
  if(separated(a.n)||separated(b.n)) return false
  for(const e of a.edges){
    if(separated(cross(a.n,e))) return false
    for(const f of b.edges) if(separated(cross(e,f))) return false
  }
  return !b.edges.some(e=>separated(cross(b.n,e)))
}

// Reject nonadjacent triangles meeting after a loft or sweep. Indexed neighbors
// share a vertex or an edge by construction and are excluded from this test.
function checkWalls(m,skipCaps=0){
  const {min,max}=bounds(m)
  const spans=sub(max,min),axis=spans.indexOf(Math.max(...spans))
  const tolerance=Math.max(1e-10,norm(spans)*1e-11)
  const boxes=triangles(m).slice(skipCaps).map((t,i)=>({...triData(t),indices:m.faces[i+skipCaps]}))
  boxes.sort((a,b)=>a.min[axis]-b.min[axis])
  let pairs=0,narrow=0
  for(let i=0;i<boxes.length;i++){
    const a=boxes[i]
    for(let j=i+1;j<boxes.length;j++){
      const b=boxes[j]
      if(a.max[axis]<b.min[axis]-tolerance) break
      check(++pairs<=12000000,'Reduce detail for the wall intersection check')
      let near=true
      for(let k=0;k<3;k++) if(a.max[k]<b.min[k]-tolerance||b.max[k]<a.min[k]-tolerance){
        near=false
        break
      }
      if(!near||a.indices.some(v=>b.indices.includes(v))) continue
      check(++narrow<=100000,'Too many nearby walls. Reduce the bend or seam twist')
      check(!intersectsTriangles(a,b,tolerance),'Walls intersect. Check the seam, bend or radius')
    }
  }
  return m
}

function witnessPair(left,right,tol){
  check(left.length*right.length<=4000000,'Reduce triangle counts for pairwise interference checks')
  let narrow=0
  for(let i=0;i<left.length;i++) for(let j=0;j<right.length;j++){
    const a=left[i],b=right[j]
    let near=true
    for(let k=0;k<3;k++) if(a.max[k]<b.min[k]-tol||b.max[k]<a.min[k]-tol){near=false;break}
    if(!near) continue
    check(++narrow<=100000,'Excessive close triangle pairs. Simplify the models')
    if(intersectsTriangles(a,b,tol)) return [i,j]
  }
  return null
}

// Signed solid angle gives the winding number away from a boundary, including in a through hole.
function outsideOrInside(point,faces){
  let total=0
  for(const {t} of faces){
    const [a,b,c]=t.map(v=>unit(sub(v,point)))
    total+=2*Math.atan2(dot(a,cross(b,c)),1+dot(a,b)+dot(b,c)+dot(c,a))
  }
  const w=total/(4*Math.PI)
  check(Math.abs(w)<1e-6||Math.abs(w-1)<1e-6,'Ambiguous containment. Check both parts')
  return Math.abs(w)>0.5
}

function convexRelation(a,b,va,vb,tol){
  // An inward half-space test certifies convexity. Each point must be on or inside each plane.
  function fits(sides,vertices){
    return sides.every(({t,n})=>range(vertices,n,t[0])[1]<=tol)
  }
  if(!fits(a,va)||!fits(b,vb)) return null
  const leftInRight=fits(b,va), rightInLeft=fits(a,vb)
  if(leftInRight&&rightInLeft) return 'coincident'
  if(leftInRight) return 'left_inside_right'
  if(rightInLeft) return 'right_inside_left'
  // For convex polyhedra, positive overlap along all SAT axes proves volume overlap.
  function touches(axis){
    const l=norm(axis)
    if(l<1e-12) return false
    const [m,n]=range(va,axis,va[0]), [x,y]=range(vb,axis,va[0])
    return n<=x+tol*l||y<=m+tol*l
  }
  for(const face of [...a,...b]) if(touches(face.n)) return 'touching'
  if(a.length*b.length*9*(va.length+vb.length)>8000000) return null
  for(const f of a) for(const g of b) for(const u of f.edges) for(const v of g.edges)
    if(touches(cross(u,v))) return 'touching'
  return 'overlap'
}

function interference({left,right}){
  const A=shell(left),B=shell(right),tolerance=Math.max(A.tol,B.tol)
  const a=A.surface.map(triData),b=B.surface.map(triData)
  const witness=witnessPair(a,b,tolerance)
  if(!witness){
    const l=outsideOrInside(a[0].t[0],b)
    const r=outsideOrInside(b[0].t[0],a)
    check(!(l&&r),'Inconsistent containment. Check mesh geometry')
    return {surfaceContact:false,tolerance,relation:l?'left_inside_right':r?'right_inside_left':'disjoint'}
  }
  const va=left.vertices,vb=right.vertices
  const exact=(a.length+b.length)*(va.length+vb.length)<=4000000 &&
    !audit({mesh:left}).unusedVertices&&!audit({mesh:right}).unusedVertices &&
    convexRelation(a,b,va,vb,tolerance)
  let relation=exact||'indeterminate'
  if(!exact){
    // An interior face sample witnesses material overlap. Absence of a witness is inconclusive.
    for(const [source,target] of [[a,b],[b,a]]){
      const samples=Math.min(source.length,Math.floor(100000/target.length))
      for(let i=0;i<samples;i++){
        const t=source[Math.floor(i*source.length/samples)].t
        const q=mul(t.reduce(add),1/3)
        const onPlane=target.some(({t,n})=>Math.abs(dot(n,sub(q,t[0])))<=tolerance)
        if(!onPlane&&outsideOrInside(q,target)){relation='overlap';break}
      }
      if(relation==='overlap') break
    }
  }
  return {relation,surfaceContact:true,witness,tolerance}
}
