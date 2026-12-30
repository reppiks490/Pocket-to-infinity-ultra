import {num,int,str,bool,arr,obj,path,mesh,check,tool,validate} from './schema.mjs'
import {sketch} from './sketch.mjs'
import {solid} from './solid.mjs'
import {shop} from './shop.mjs'

const kernels=new Map([...sketch,...solid,...shop].map(t=>[t.id,t]))
const spec=id=>kernels.get(id)
function call(id,args){
 const t=spec(id)
 return validate(t.output,t.run(validate(t.input,args)),id)
}
const positive=num(.01,10000), density=num(.01,25), cost=num(0,1e6)
const report={mesh,volume:num(0,1e18),grams:num(0,1e18),surface:num(0,1e18),closed:bool}
function inspect(m,density,reference){
 const audit=call('solid.audit',{mesh:m})
 check(audit.closed&&audit.components===1&&audit.signedVolume>0,'Surface did not pass the topology check')
 const {volume,grams}=call('solid.mass',{mesh:m,density})
 check(Math.abs(volume-reference)<Math.max(1e-9,reference*1e-7),'Volume differs from the section integral')
 return {mesh:m,volume,grams,surface:audit.area,closed:true}
}
function area(p){
 return p.reduce((s,[x,y],i)=>s+x*p[(i+1)%p.length][1]-y*p[(i+1)%p.length][0],0)/2
}
// Two concentric rings with corresponding seams. Shift internal points beside
// radial flanks so that even the two triangles on that seam have positive area.
function bored(profile,r,height){
 const n=profile.length,tau=2*Math.PI
 const angles=profile.map(([x,y])=>Math.atan2(y,x))
 const step=(i,j)=>{
  const delta=(angles[j]-angles[i]+tau)%tau
  return delta>tau-1e-10?0:delta
 }
 const theta=angles.map((a,i)=>{
  const prev=(i+n-1)%n,next=(i+1)%n
  if(step(prev,i)<1e-10){
   const d=Math.hypot(...profile[i])>Math.hypot(...profile[prev])?2:-1
   return a+d*Math.min(.0002,step(i,next)/4,step((prev+n-1)%n,prev)/4)
  }
  if(step(i,next)<1e-10){
   const d=Math.hypot(...profile[next])>Math.hypot(...profile[i])?1:-2
   return a+d*Math.min(.0002,step(prev,i)/4,step(next,(next+1)%n)/4)
  }
  return a
 })
 const bore=[],caps=[]
 for(let i=0;i<n;i++){
  const j=(i+1)%n,delta=(theta[j]-theta[i]+tau)%tau
  check(delta>0&&delta<Math.PI,'Bore requires a winding profile')
  const steps=Math.ceil(delta/(tau/96))
  caps.push([i,j,n+bore.length])
  for(let k=0;k<steps;k++){
   const a=theta[i]+delta*k/steps,b=n+bore.length
   bore.push([r*Math.cos(a),r*Math.sin(a)])
   caps.push([j,k===steps-1&&j===0?n:b+1,b])
  }
 }
 const p=profile.concat(bore),count=p.length
 const vertices=[...p.map(q=>[...q,0]),...p.map(q=>[...q,height])]
 const faces=[]
 for(const tri of caps){
  check(area(tri.map(i=>p[i]))>1e-10,'Reduce bore or enlarge the profile')
  faces.push(tri.map(i=>i+count),tri.slice().reverse())
 }
 for(let i=0;i<count;i++){
  const j=i===n-1?0:i===count-1?n:i+1
  const [a,b]=i<n?[i,j]:[j,i]
  faces.push([a,b,b+count],[a,b+count,a+count])
 }
 return {mesh:{vertices,faces},bore}
}
function gear({teeth,module,pressureAngle,bore,height,density}){
 const profile=call('sketch.gear',{teeth,module,pressureAngle,steps:5}).profile
 const pitch=module*teeth
 check(bore<(pitch-2.5*module)*Math.cos(Math.PI/teeth),'Bore reaches the root land. Use a smaller bore.')
 const model=bored(profile,bore/2,height)
 const reference=(area(profile)-area(model.bore))*height
 return {...inspect(model.mesh,density,reference),outlines:[profile,model.bore],folds:[],pitchDiameter:pitch}
}

function bookcase({width,height,depth,thickness,shelves,sheetWidth,sheetHeight,margin,kerf,rotate,price}){
 const cents=Math.round(price*100)
 check(Math.abs(price*100-cents)<1e-6,"Use a price with at most two decimal places")
 const {parts,opening,area}=call('shop.bookcase',{width,height,depth,thickness,shelves})
 const settings={parts,sheetWidth,sheetHeight,margin,kerf,rotate}
 const plan=call('shop.nest',settings)
 const units=new Set()
 const eps=1e-7
 for(const [i,p] of plan.placements.entries()){
  const src=parts.find(a=>a.name===p.name)
  const token=p.name+'-'+p.copy
  check(src&&p.copy>=1&&p.copy<=src.quantity&&!units.has(token),'Cut list has a missing or repeated piece')
  units.add(token)
  check((rotate||!p.rotated)&&p.width===(p.rotated?src.height:src.width)&&p.height===(p.rotated?src.width:src.height),'Incorrect panel size')
  check(p.x>=margin-eps&&p.y>=margin-eps&&p.x+p.width<=sheetWidth-margin+eps&&p.y+p.height<=sheetHeight-margin+eps,'Panel exceeds the sheet')
  for(const a of plan.placements.slice(0,i))if(a.sheet===p.sheet){
   check(Math.max(a.x-p.x-p.width,p.x-a.x-a.width,a.y-p.y-p.height,p.y-a.y-a.height)>=kerf-eps,'Panel spacing check failed')
  }
 }
 check(units.size===parts.reduce((s,p)=>s+p.quantity,0)&&plan.area===area,'Panel totals differ')
 return {...plan,parts,opening,total:plan.sheets*cents/100}
}

const flat=obj({outlines:arr(path,1,512),folds:arr(path,0,512)})
export const projects=[
 tool('project.gear','Bored gear blank','Design a spur gear with a polygonal bore. Check manifold edges and compare volume with section area times height. Density in g/cm³. Concept dimensions only.',
  obj({teeth:int(8,64),module:num(.1,50),pressureAngle:num(14,30),bore:positive,height:positive,density}),
  obj({...report,...flat.properties,pitchDiameter:positive}),
  {teeth:20,module:2,pressureAngle:20,bore:12,height:9,density:1.24},gear),
 tool('project.bookcase','Bookcase cut plan','Size a bookcase, arrange its panels on sheet stock and verify quantities, placement, kerf and purchase cost. Use a price per sheet with up to two decimal places.',
  obj({...spec('shop.bookcase').input.properties,...Object.fromEntries(Object.entries(spec('shop.nest').input.properties).filter(([k])=>k!=='parts')),price:cost}),
  obj({...spec('shop.nest').output.properties,parts:spec('shop.bookcase').output.properties.parts,opening:spec('shop.bookcase').output.properties.opening,total:num(0,1e10)}),
  {width:760,height:1200,depth:280,thickness:18,shelves:3,sheetWidth:1220,sheetHeight:2440,margin:10,kerf:3.2,rotate:true,price:48},bookcase)
]
