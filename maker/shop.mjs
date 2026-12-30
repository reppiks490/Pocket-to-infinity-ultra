// Pocket Maker · metric workshop plans. The host validates input and output.
import {num,int,str,bool,arr,obj,choice,point,path,vec,check,tool} from './schema.mjs'

const mm=num(0.01,100000), gap=num(0,10000), positive=num(0,1e15)
const dimension={width:mm,height:mm}, board={...dimension,depth:mm}
const areaShape={area:positive}
const drawing=fields=>obj({outlines:arr(path,1,512),folds:arr(path,0,512),...fields})
const part=obj({name:str(1,64),...dimension,quantity:int(1,96)})
const parts=arr(part,1,96)
const linePart=obj({name:str(1,64),length:mm,quantity:int(1,96)})
const pieces=arr(linePart,1,96)
const TAU=2*Math.PI, rad=a=>a*TAU/360
const seq=(n,fn)=>Array.from({length:n},(_,i)=>fn(i))
const sum=(items,f)=>items.reduce((s,v)=>s+f(v),0)
const rect=(x,y,w,h)=>[[x,y],[x+w,y],[x+w,y+h],[x,y+h]]
const polar=(r,a,x=0,y=0)=>[x+r*Math.cos(a),y+r*Math.sin(a)]
const circle=(x,y,r,n=32)=>seq(n,i=>polar(r,i*TAU/n,x,y))
const many=(list,limit)=>{
 check(sum(list,v=>v.quantity)<=limit,'Reduce the total number of pieces to '+limit+' or fewer')
 check(new Set(list.map(x=>x.name)).size===list.length,'Use a unique name per part type')
 return list.flatMap(({quantity,...p})=>seq(quantity,i=>({...p,copy:i+1})))
}
const partArea=list=>sum(list,v=>v.width*v.height*v.quantity)

function bookcase({width,height,depth,thickness,shelves}){
 const span=width-2*thickness, opening=(height-(shelves+2)*thickness)/(shelves+1)
 check(span>=0.01&&opening>=0.01,'Panel thickness leaves no usable opening')
 const parts=[{name:'Sides',width:depth,height,quantity:2},
  {name:'Decks',width:depth,height:span,quantity:shelves+2}]
 return {parts,opening,area:partArea(parts)}
}

// Each free rectangle can overlap other free rectangles. Split *every* one
// crossed by a placed part and eliminate enclosed duplicates before continuing.
function splitFree(spaces,b){
 const next=[]
 for(const a of spaces){
  if(a.x>=b.r||a.y>=b.t||a.r<=b.x||a.t<=b.y){next.push(a);continue}
  if(b.x>a.x)next.push({...a,r:b.x})
  if(b.y>a.y)next.push({...a,t:b.y})
  if(b.r<a.r)next.push({...a,x:b.r})
  if(b.t<a.t)next.push({...a,y:b.t})
 }
 check(next.length<=1024,'Too many fragmented stock regions')
 return next.filter((a,i)=>!next.some((c,j)=>i!==j&&
  c.x<=a.x&&c.y<=a.y&&c.r>=a.r&&c.t>=a.t&&
  (i>j||c.x<a.x||c.y<a.y||c.r>a.r||c.t>a.t)))
}
function pack(list,w,h,kerf,rotate,score){
 const stock=[],placements=[]
 for(const item of list){
  let best=null
  for(let i=0;i<=stock.length;i++){
   if(i===stock.length&&best)break
   const regions=stock[i]??[{x:0,y:0,r:w+kerf,t:h+kerf}]
   for(const a of regions)for(const rotated of rotate?[false,true]:[false]){
    const {x,y}=a
    const width=rotated?item.height:item.width, height=rotated?item.width:item.height
    const r=x+width+kerf,t=y+height+kerf
    if(r>a.r+1e-9||t>a.t+1e-9)continue
    const value=score(a.r-r,a.t-t,a.r-x,a.t-y,width+kerf,height+kerf)
    if(!best||value<best.value)best={i,regions,box:{x,y,r,t},value,
     placement:{...item,sheet:i+1,x,y,width,height,rotated}}
   }
  }
  check(best,'A part does not fit the usable sheet, check grain direction and margins')
  stock[best.i]=splitFree(best.regions,best.box)
  placements.push(best.placement)
 }
 return {sheets:stock.length,placements}
}
function nest({sheetWidth,sheetHeight,margin,kerf,rotate,parts}){
 const w=sheetWidth-2*margin,h=sheetHeight-2*margin
 check(w>0&&h>0,'Margins consume the sheet')
 const items=many(parts,96)
 const ranks=[v=>v.width*v.height,v=>Math.max(v.width,v.height),v=>v.height]
 const scores=[(dx,dy)=>Math.min(dx,dy),(dx,dy,r,t,w,h)=>r*t-w*h]
 let best=null
 for(const rank of ranks)for(const score of scores){
  const list=items.slice().sort((a,b)=>rank(b)-rank(a))
  const attempt=pack(list,w,h,kerf,rotate,score)
  const end=Math.max(...attempt.placements.filter(p=>p.sheet===attempt.sheets).map(p=>p.y+p.height))
  if(!best||attempt.sheets<best.sheets||attempt.sheets===best.sheets&&end<best.end)
   best={...attempt,end}
 }
 const sheets=best.sheets,area=partArea(parts),gross=sheets*sheetWidth*sheetHeight
 const placements=best.placements.map(p=>({...p,x:p.x+margin,y:p.y+margin}))
 const sheetPitch=sheetHeight+Math.max(10,kerf)
 const outlines=placements.map(p=>rect(p.x,p.y+(p.sheet-1)*sheetPitch,p.width,p.height))
 return {placements,sheets,utilization:Math.min(1,area/gross),unusedArea:Math.max(0,gross-area),area,
  sheetPitch,outlines,folds:[]}
}

// Integer micrometres avoid claiming an exact optimum on rounded lengths.
// Represent each piece as length + kerf and give the bar one kerf back.
function microns(n){
 const u=Math.round(n*1000)
 check(Math.abs(n*1000-u)<1e-6,'Cut planning requires millimetres with up to three decimals')
 return u
}
function bars({length,trim,kerf,pieces}){
 const k=microns(kerf),capacity=microns(length)-2*microns(trim)+k
 const list=many(pieces,96).map(p=>({...p,size:microns(p.length)+k})).sort((a,b)=>b.size-a.size)
 check(list[0].size<=capacity,'A cut exceeds the available stock length after trimming both ends')
 const least=Math.ceil(sum(list,p=>p.size)/capacity)
 const initial=[]
 const makeBin=()=>({space:capacity,cuts:[]})
 const put=(b,c)=>{b.cuts.push(c);b.space-=c.size}
 for(const c of list){
  let bin
  for(const b of initial)if(b.space>=c.size&&(!bin||b.space<bin.space))bin=b
  if(!bin){bin=makeBin();initial.push(bin)}
  put(bin,c)
 }
 let budget=50000,answer=initial
 for(let n=least;n<initial.length;n++){
  const bins=seq(n,makeBin)
  function search(i){
   if(i===list.length)return true
   if(--budget<0)return false
   const tried=new Set(),item=list[i]
   for(const b of bins){
    if(item.size>b.space||tried.has(b.space))continue
    tried.add(b.space)
    put(b,item)
    if(search(i+1))return true
    b.space+=item.size;b.cuts.pop()
    if(b.space===capacity||budget<0)break
   }
   return false
  }
  if(search(0)){answer=bins;break}
  if(budget<0)break
 }
 const proven=budget>=0
 const bars=answer.map(b=>{
  let start=trim
  const cuts=b.cuts.map(({size,...p})=>{
   const cut={...p,start};start=Math.round((start+p.length+kerf)*1000)/1000
   return cut
  })
  return {cuts,offcut:b.space/1000}
 })
 const used=sum(list,p=>p.length)
 return {bars,count:bars.length,proven,lowerBound:proven?bars.length:least,
  kerfLoss:(list.length-bars.length)*kerf,utilization:Math.min(1,used/(bars.length*length))}
}
function frame({width,height,rail}){
 const w=width+2*rail,h=height+2*rail
 check(w<=100000&&h<=100000,'Frame exceeds the maximum stock dimension')
 return {pieces:[{name:'Horizontal',length:w,quantity:2},{name:'Vertical',length:h,quantity:2}],
  outlines:[[[0,0],[w,0],[w-rail,rail],[rail,rail]],[[w,0],[w,h],[w-rail,h-rail],[w-rail,rail]],
   [[w,h],[0,h],[rail,h-rail],[w-rail,h-rail]],[[0,h],[0,0],[rail,rail],[rail,h-rail]]],
  folds:[],outerWidth:w,outerHeight:h}
}
function bend({thickness,radius,angle,kFactor,legA,legB,width}){
 const allowance=rad(angle)*(radius+kFactor*thickness)
 const setback=(radius+thickness)*Math.tan(rad(angle/2))
 check(Math.min(legA,legB)>setback,'The virtual outside legs must exceed the outside setback')
 const deduction=2*setback-allowance,blank=legA+legB-deduction
 const center=legA-setback+allowance/2
 return {allowance,setback,deduction,blank,center,outlines:[rect(0,0,blank,width)],
  folds:[[[center,0],[center,width]]]}
}


function carton({width:w,depth:d,height:h,tab}){
 check(tab<Math.min(w,h),'Side seam must fit within the joining panel')
 const end=2*(w+d),xs=[0,w,w+d,2*w+d,end],b=Math.min(w,d,h,tab)/8
 function edge(y,s){
  const points=[[0,y]]
  for(let i=0;i<4;i++){
   const x=xs[i],r=xs[i+1],f=(i%2?Math.min(w,d):d)/2
   points.push([x+b,y+s*f],[r-b,y+s*f],[r,y])
  }
  return points
 }
 const outline=[...edge(0,-1),[end+tab,b],[end+tab,h-b],...edge(h,1).reverse()]
 const folds=[...xs.slice(1).map(x=>[[x,0],[x,h]]),[[0,0],[end,0]],[[0,h],[end,h]]]
 return {outlines:[outline],folds,blankWidth:end+tab,blankHeight:h+d}
}
function tray({width:w,depth:d,height:h,tab}){
 check(2*tab<d&&tab<h,'Leave space on each wall for two separate tabs')
 const b=tab/4
 const top=[[0,d],[-tab,d+b],[-tab,d+h-b],[0,d+h],[w,d+h],[w+tab,d+h-b],[w+tab,d+b],[w,d]]
 const outline=[...top,[w+h,d],[w+h,0],...top.slice().reverse().map(([x,y])=>[x,d-y]),[-h,0],[-h,d]]
 const folds=[[[0,0],[w,0]],[[0,d],[w,d]],[[0,-h],[0,d+h]],[[w,-h],[w,d+h]]]
 return {outlines:[outline],folds,blankWidth:w+2*h,blankHeight:d+2*h}
}
function envelope({width:w,height:h,overlap:o}){
 check(o<Math.min(w,h)/2,'Flaps must not project beyond the folded rectangle')
 const x=w/2,y=h/2
 const outline=[[0,0],[x-o,-y-o],[x+o,-y-o],[w,0],[w+x+o,y-o],[w+x+o,y+o],
  [w,h],[x+o,h+y+o],[x-o,h+y+o],[0,h],[-x-o,y+o],[-x-o,y-o]]
 const corners=rect(0,0,w,h)
 return {outlines:[outline],folds:corners.map((p,i)=>[p,corners[(i+1)%4]]),
  blankWidth:2*(w+o),blankHeight:2*(h+o)}
}
function cone({baseRadius,topRadius,height,segments}){
 const dr=baseRadius-topRadius
 check(dr>=0.01-1e-10,'Base radius must exceed the top by at least 0.01 mm')
 const slant=Math.hypot(dr,height),sweep=TAU*dr/slant
 const outer=baseRadius*slant/dr,inner=topRadius*slant/dr
 // Rebase at the middle of the inner arc. cos(t)-1 loses precision for
 // shallow developments, so use its equivalent half-angle expression.
 const arc=(r,offset)=>seq(segments+1,i=>{
  const t=sweep*(i/segments-0.5)
  return [r*Math.sin(t),offset-2*r*Math.sin(t/2)**2]
 })
 const outline=[...arc(outer,slant),...(inner?arc(inner,0).reverse():[[0,0]])]
 return {outlines:[outline],folds:[],slant,outer,inner,sweepDegrees:sweep*360/TAU,
  area:Math.PI*(baseRadius+topRadius)*slant}
}
function miter({diameter,length,angle,segments}){
 const span=Math.PI*diameter,rise=diameter/2*Math.tan(rad(angle))
 check(length>rise,'Center length must keep the low edge above the straight datum')
 const outline=[[0,0],[span,0],...seq(segments+1,i=>{
  const phase=1-i/segments
  return [span*phase,length+rise*Math.cos(phase*TAU)]
 })]
 return {outlines:[outline],folds:[],span,minimum:length-rise,maximum:length+rise}
}
function gores({diameter,count,segments}){
 const r=diameter/2,length=Math.PI*r,width=2*length/count
 const edge=seq(segments-1,i=>[width/2*Math.sin(Math.PI*(i+1)/segments),length*(i+1)/segments])
 const profile=[[0,0],...edge,[0,length],...edge.slice().reverse().map(([x,y])=>[-x,y])]
 return {outlines:[profile],folds:[[[0,0],[0,length]]],length,width,copies:count}
}
function transition({base,top,height,sides}){
 // Unfold a regular polygon frustum as congruent trapezoids. Geometric
 // radii lie along an edge from the common virtual apex.
 check(base>top&&base-top>=0.01-1e-10,'Base side must be larger than the top side')
 const delta=base-top
 const slope=Math.hypot(height,delta/(2*Math.tan(Math.PI/sides)))
 const step=2*Math.atan2(delta,2*slope)
 const ray=side=>seq(sides+1,i=>{
  const a=(i-sides/2)*step
  const d=side* Math.hypot(slope,delta/2)/delta
  return [d*Math.sin(a),(side===top?0:Math.hypot(slope,delta/2))-2*d*Math.sin(a/2)**2]
 })
 const outer=ray(base),inner=ray(top)
 return {outlines:[[...outer,...inner.slice().reverse()]],folds:seq(sides-1,i=>[inner[i+1],outer[i+1]]),
  faceAltitude:slope,area:sides*(top+base)*slope/2}
}

function bolts({plateDiameter,bore,boltCircle,hole,count,phase}){
 const r=boltCircle/2
 check(boltCircle+hole<plateDiameter&&bore+hole<boltCircle,'Bolt holes must clear both rims')
 check(hole<boltCircle*Math.sin(Math.PI/count),'Neighboring bolt holes overlap')
 const centers=seq(count,i=>polar(r,rad(phase)+TAU*i/count))
 return {centers,outlines:[circle(0,0,plateDiameter/2,128),...(bore?[circle(0,0,bore/2,96)]:[]),
  ...centers.map(([x,y])=>circle(x,y,hole/2))],folds:[],web:boltCircle*Math.sin(Math.PI/count)-hole}
}
function pegboard({width,height,pitchX,pitchY,edge,hole,stagger}){
 const columns=1+Math.floor((width-2*edge-hole)/pitchX+1e-10)
 const rows=1+Math.floor((height-2*edge-hole)/pitchY+1e-10)
 check(columns>=1&&rows>=1,'No holes fit with these edge clearances')
 check(!stagger||rows===1||columns>1,'Staggered rows need at least two columns')
 const count=columns*rows-(stagger?Math.floor(rows/2):0)
 check(count<=500,'At most 500 holes fit one drawing')
 check((columns===1||pitchX>hole)&&(rows===1||(stagger?Math.hypot(pitchX/2,pitchY):pitchY)>hole)&&
  (!stagger||rows<3||2*pitchY>hole),'Holes overlap or touch')
 const x=(width-(columns-1)*pitchX)/2,y=(height-(rows-1)*pitchY)/2
 const centers=seq(rows,j=>{
  const offset=stagger&&j%2?1:0
  return seq(columns-offset,i=>[x+(i+offset/2)*pitchX,y+j*pitchY])
 }).flat()
 return {count,centers,outlines:[rect(0,0,width,height),...centers.map(([x,y])=>circle(x,y,hole/2,24))],
  folds:[],openFraction:count*Math.PI*(hole/2)**2/(width*height)}
}
function honeycomb({width,height,acrossFlats,web,edge}){
 const r=acrossFlats/Math.sqrt(3),p=acrossFlats+web,dy=p*Math.sqrt(3)/2
 const cols=1+Math.floor((width-2*edge-acrossFlats)/p+1e-10)
 const rows=1+Math.floor((height-2*edge-2*r)/dy+1e-10)
 check(cols>=1&&rows>=1,'No full cell fits')
 const count=cols*rows-Math.floor(rows/2)
 check(count<=500,'At most 500 cells fit one drawing')
 const last=cols===1&&rows%2===0?rows-2:rows-1
 const x=(width-p*(cols-1))/2,y=(height-dy*last)/2
 const cells=seq(rows,j=>seq(cols-j%2,i=>
  seq(6,k=>polar(r,(k+0.5)*TAU/6,x+(i+(j%2)/2)*p,y+j*dy)))).flat()
 return {count,openFraction:count*Math.sqrt(3)*acrossFlats**2/2/(width*height),
  outlines:[rect(0,0,width,height),...cells],folds:[]}
}
function boxJoint({width,heightA,heightB,thickness,fingers}){
 check(thickness<Math.min(heightA,heightB),'Finger depth must fit both boards')
 const n=2*fingers-1,pitch=width/n
 const wall=(h,y,reverse)=>{
  const pts=[[0,y],[width,y]]
  for(let i=n-1;i>=0;i--){
   const top=y+h-((i+reverse)%2?thickness:0)
   pts.push([(i+1)*pitch,top],[i*pitch,top])
  }
  return pts
 }
 return {outlines:[wall(heightA,0,0),wall(heightB,heightA+5,1)],folds:[],pitch}
}
function dividers({width,depth,height,thickness,columns,rows,clearance}){
 const slot=thickness+clearance
 function slotted(length,count,quantity,base){
  const open=(length-(count-1)*thickness)/count
  check(open>clearance,'Slot clearance leaves no material')
  const positions=seq(count-1,i=>open+i*(open+thickness)-clearance/2)
  return seq(quantity,j=>{
   const y=(j+base)*(height+5)
   const notches=positions.flatMap(x=>[[x,y],[x,y+height/2],[x+slot,y+height/2],[x+slot,y]])
   return [[0,y],...notches,[length,y],[length,y+height],[0,y+height]]
  })
 }
 const outlines=[...slotted(width,columns,rows-1,0),...slotted(depth,rows,columns-1,rows-1)]
 return {outlines,folds:[],bayWidth:(width-(columns-1)*thickness)/columns,
  bayDepth:(depth-(rows-1)*thickness)/rows,slot}
}
function hinge({width,height,edge,bore,setback,end,count}){
 const x=edge==='left'?setback+bore/2:width-setback-bore/2
 const pitch=(height-2*end)/(count-1)
 check(setback+bore<width&&end>bore/2&&pitch>bore,'Cup holes must be separate and fit inside the door')
 const centers=seq(count,i=>[x,end+i*pitch])
 return {pitch,centers,outlines:[rect(0,0,width,height),...centers.map(([x,y])=>circle(x,y,bore/2,64))],folds:[]}
}
function fretboard({scale,nutWidth,bridgeWidth,frets,divisions}){
 check(frets<=5*divisions,'Choose a neck of at most five octaves')
 const length=n=>scale*(1-2**(-n/divisions))
 const width=x=>nutWidth+(bridgeWidth-nutWidth)*x/scale
 const positions=seq(frets,i=>length(i+1)),end=length(frets+0.5)
 return {positions,outlines:[[[0,-nutWidth/2],[end,-width(end)/2],[end,width(end)/2],[0,nutWidth/2]]],
  folds:positions.map(x=>[[x,-width(x)/2],[x,width(x)/2]])}
}


function tiles({width,height,tileWidth,tileHeight,joint}){
 // A symmetric layout with the fewest rows can leave a negative edge when
 // the remainder is smaller than the grout. Split that space across the edges.
 function fit(space,tile){
  const n=Math.max(1,Math.ceil((space+joint)/(tile+joint)-1e-12))
  const edge=n===1?space:(space-joint*(n-1)-tile*(n-2))/2
  check(edge>0&&edge<=tile+1e-8,'No symmetric tile layout fits the joint width')
  return {n,edge}
 }
 check(joint<Math.min(tileWidth,tileHeight),'Use smaller joints')
 const x=fit(width,tileWidth),y=fit(height,tileHeight)
 check(x.n*y.n<=500,'At most 500 tiles fit one drawing')
 const spans=({n,edge},size)=>seq(n,i=>[i?edge+joint+(size+joint)*(i-1):0,i===0||i===n-1?edge:size])
 const outlines=spans(y,tileHeight).flatMap(([row,h])=>spans(x,tileWidth).map(([col,w])=>rect(col,row,w,h)))
 return {columns:x.n,rows:y.n,edgeWidth:x.edge,edgeHeight:y.edge,outlines,folds:[],
  jointArea:Math.max(0,width*height-(width-joint*(x.n-1))*(height-joint*(y.n-1)))}
}
function finish({parts,thickness,faces,edges,coats,coverage,litersPerCan,wastePercent}){
 const faceArea=partArea(parts)*faces/1e6
 const edgeArea=edges?sum(parts,p=>2*(p.width+p.height)*p.quantity*thickness)/1e6:0
 const liters=(faceArea+edgeArea)*coats*(1+wastePercent/100)/coverage
 const cans=Math.ceil(liters/litersPerCan)
 return {faceArea,edgeArea,liters,cans,surplusLiters:Math.max(0,cans*litersPerCan-liters)}
}
function stitch({profile,targetPitch,diameter,offset}){
 check(profile.length>=3,'Use at least three points for a closed guide')
 const lengths=profile.map(([x,y],i)=>{
  const [u,v]=profile[(i+1)%profile.length],d=Math.hypot(x-u,y-v)
  check(d>1e-6,'Omit repeated points, including the closing point')
  return d
 })
 const perimeter=sum(lengths,x=>x),count=Math.round(perimeter/targetPitch)
 check(count>=3&&count<=500,'Adjust the pitch to get 3–500 holes')
 const pitch=perimeter/count
 let step=0,dist=0
 const centers=seq(count,i=>{
  const target=(i+offset)*pitch
  while(step<lengths.length-1&&dist+lengths[step]<target){dist+=lengths[step];step++}
  const [x,y]=profile[step],[u,v]=profile[(step+1)%profile.length],f=(target-dist)/lengths[step]
  return [x+(u-x)*f,y+(v-y)*f]
 })
 for(let i=1;i<count;i++)for(let j=0;j<i;j++)
  check(Math.hypot(centers[i][0]-centers[j][0],centers[i][1]-centers[j][1])>diameter,
   'Stitch holes overlap, reduce the diameter or increase pitch')
 return {count,centers,pitch,perimeter,outlines:centers.map(([x,y])=>circle(x,y,diameter/2,20)),folds:[]}
}
function roll({coreDiameter,outerDiameter,thickness,width,gsm}){
 check(outerDiameter>coreDiameter,'Outer diameter must exceed the core')
 const lengthMeters=Math.PI*(outerDiameter-coreDiameter)*(outerDiameter+coreDiameter)/(4000*thickness)
 const squareMeters=lengthMeters*width/1000
 return {lengthMeters,squareMeters,materialKg:squareMeters*gsm/1000,
  layers:(outerDiameter-coreDiameter)/(2*thickness)}
}
function arch({innerRadius,outerRadius,sweep,count,joint}){
 check(outerRadius>innerRadius,'Choose a larger outside radius')
 const step=rad(sweep)/count,angle=step-joint/innerRadius
 check(angle>0,'Joints consume the full inner arc')
 const n=Math.max(2,Math.ceil(angle*64/Math.PI))
 const ring=(r,center)=>seq(n+1,i=>polar(r,center+angle*(i/n-0.5)))
 const outlines=seq(count,i=>{
  const center=Math.PI/2+step*(i+0.5-count/2)
  return [...ring(outerRadius,center),...ring(innerRadius,center).reverse()]
 })
 return {outlines,folds:[],innerArc:innerRadius*angle,outerArc:outerRadius*angle,
  pieceArea:(outerRadius-innerRadius)*(outerRadius+innerRadius)*angle/2}
}

const template=(id,title,description,fields,outputs,example,run)=>
 tool('shop.'+id,title,description,obj(fields),drawing(outputs),example,run)
const flat={blankWidth:positive,blankHeight:positive}
const circles={count:int(1,500),openFraction:num(0,1)}
const centers=arr(point,1,500)
const panelSettings={parts,sheetWidth:mm,sheetHeight:mm,margin:gap,kerf:gap,rotate:bool}
const standard=[{name:'Sides',width:280,height:1200,quantity:2},{name:'Decks',width:280,height:724,quantity:5}]
const pitch=positive
export const shop=[
 tool('shop.bookcase','Bookcase cut list','Size two full-height sides and equal openings between inset decks. Width, height and depth are outside dimensions in mm. Pass parts to shop.nest or shop.finish.',
  obj({...board,thickness:mm,shelves:int(0,92)}),obj({parts,opening:positive,...areaShape}),
  {width:760,height:1200,depth:280,thickness:18,shelves:3},bookcase),
 template('nest','Sheet cutting layout','Fit up to 96 rectangular panels with edge margin, kerf between neighbors and optional 90° rotation. Six heuristic passes. Coordinates are per sheet in mm, outlines stack sheets vertically.',
  panelSettings,
  {placements:arr(obj({name:str(1,64),copy:int(1,96),sheet:int(1,96),x:positive,y:positive,...dimension,rotated:bool}),1,96),
   sheets:int(1,96),utilization:num(0,1),unusedArea:positive,...areaShape,sheetPitch:positive},
  {parts:standard,sheetWidth:1220,sheetHeight:2440,kerf:3.2,margin:10,rotate:true},nest),
 tool('shop.bars','Linear stock optimizer','Plan up to 96 cuts in mm with kerf between pieces and trim at both ends. Finite branch and bound search flags whether the minimum bar count is proven.',
  obj({length:mm,trim:gap,kerf:gap,pieces}),
  obj({bars:arr(obj({cuts:arr(obj({name:str(1,64),copy:int(1,96),length:mm,start:positive}),1,96),offcut:positive}),1,96),
   count:int(1,96),proven:bool,lowerBound:int(1,96),kerfLoss:positive,utilization:num(0,1)}),
  {length:3000,trim:5,kerf:3,pieces:[{name:'Rails',length:1325,quantity:3},{name:'Stiles',length:800,quantity:6}]},bars),
 template('frame','Mitered picture frame','Lay out four 45° rails for a rectangular opening in mm. Pass the long-point lengths to shop.bars as bounding lengths.',
  {...dimension,rail:mm},{pieces,outerWidth:mm,outerHeight:mm},{width:320,height:220,rail:35},frame),
 template('bend','Single bend flat pattern','Unfold two virtual outside legs in mm. Angle measures change from flat in degrees. Supply a measured neutral axis K factor. Fold mark shows bend center.',
  {thickness:mm,radius:gap,angle:num(1,170),kFactor:num(0.01,1),legA:mm,legB:mm,width:mm},
  {allowance:positive,setback:positive,deduction:num(-1e8,1e8),blank:positive,center:positive},
  {thickness:2,radius:3,angle:90,kFactor:0.4,legA:60,legB:40,width:80},bend),
 template('carton','Closed carton net','Draw four panels, meeting end flaps, tapered dust flaps and a side glue tab in mm. Thin sheet, no fold allowance.',
  {...board,tab:mm},flat,{width:100,depth:45,height:120,tab:12},carton),
 template('tray','Open tray net','Lay out a base with four folded walls and four inset corner tabs. Use mm and thin stock.',
  {...board,tab:mm},flat,{width:160,depth:100,height:34,tab:18},tray),
 template('envelope','Envelope pattern','Center a pocket of the given width and height inside four overlapping flaps. Overlap in mm is each flap’s reach beyond center.',
  {...dimension,overlap:mm},flat,{width:165,height:104,overlap:12},envelope),
 template('cone','Cone and frustum development','Unroll a conical surface as an annular sector in mm. Set top radius to zero for a point. Area uses true arcs. Add your own seam.',
  {baseRadius:mm,topRadius:gap,height:mm,segments:int(8,1024)},
  {slant:positive,outer:positive,inner:positive,sweepDegrees:num(0,360),...areaShape},
  {baseRadius:55,topRadius:18,height:75,segments:96},cone),
 template('miter','Pipe wrap template','Unroll a cylinder cut at a plane tilted from square in degrees. The seam lies at the longest point. Length is measured on the pipe axis in mm.',
  {diameter:mm,length:mm,angle:num(0,85),segments:int(12,1024)},{span:positive,minimum:positive,maximum:positive},
  {diameter:65,length:110,angle:40,segments:128},miter),
 template('gores','Globe gore','Draw one approximate sinusoidal panel in mm using meridian distance and local latitude circumference. Requires flexible material. Mark is the center line.',
  {diameter:mm,count:int(4,128),segments:int(12,1024)},{length:positive,width:positive,copies:int(4,128)},
  {diameter:180,count:12,segments:100},gores),
 template('transition','Polygon reducer net','Unfold a regular polygonal transition with parallel, aligned end faces. Base and top are side lengths in mm. Height is vertical. No end caps or seam tabs.',
  {base:mm,top:mm,height:mm,sides:int(3,96)},{faceAltitude:positive,...areaShape},
  {base:80,top:45,height:65,sides:6},transition),
 template('bolts','Circular hole pattern','Lay out a circular plate and bolt centers in mm. Bore, bolt circle and hole are diameters. Phase is counterclockwise in degrees.',
  {plateDiameter:mm,bore:gap,boltCircle:mm,hole:mm,count:int(2,128),phase:num(-360,360)},
  {centers,web:positive},{plateDiameter:116,bore:45,boltCircle:86,hole:8,count:8,phase:22.5},bolts),
 template('pegboard','Pegboard layout','Fit a centered square or staggered drilling grid in mm. Edge specifies clear material beyond each hole. Open fraction uses true circles.',
  {...dimension,pitchX:mm,pitchY:mm,edge:mm,hole:mm,stagger:bool},{...circles,centers},
  {width:250,height:160,pitchX:26,pitchY:24,edge:10,hole:8,stagger:true},pegboard),
 template('honeycomb','Honeycomb vent','Fit complete point-up hexagonal openings in mm with a reserved edge and constant web measured between flats.',
  {...dimension,acrossFlats:mm,web:mm,edge:mm},circles,
  {width:220,height:140,acrossFlats:19,web:3,edge:8},honeycomb),
 template('box_joint','Box joint pair','Generate two matching panel edges in mm with complementary square fingers. Fingers counts projecting teeth on the first board. Nominal fit without tool clearance.',
  {width:mm,heightA:mm,heightB:mm,thickness:mm,fingers:int(2,128)},{pitch},
  {width:150,heightA:55,heightB:60,thickness:12,fingers:7},boxJoint),
 template('dividers','Drawer divider grid','Nest half-depth slots in two series of strips to make equal rectangular compartments. Use internal drawer dimensions in mm. Flip the second set for assembly.',
  {...board,thickness:mm,columns:int(2,32),rows:int(2,32),clearance:gap},
  {bayWidth:positive,bayDepth:positive,slot:positive},
  {width:380,depth:300,height:55,thickness:5,columns:4,rows:3,clearance:0.2},dividers),
 template('hinge','Door cup drilling pattern','Place hinge cup circles at equal intervals on a left or right edge. Bore is diameter, setback is rim clearance and end is center distance in mm. Reference only, depth depends on hardware.',
  {...dimension,edge:choice('left','right'),bore:mm,setback:mm,end:mm,count:int(2,32)},{pitch,centers},
  {width:380,height:720,edge:'left',bore:35,setback:4,end:90,count:3},hinge),
 template('fretboard','Equal temperament layout','Draw a tapered fingerboard and transverse fret marks from scale length, nut and bridge widths in mm. Divisions specifies equal steps per octave.',
  {scale:mm,nutWidth:mm,bridgeWidth:mm,frets:int(1,128),divisions:int(1,72)},{positions:arr(positive,1,128)},
  {scale:648,nutWidth:43,bridgeWidth:58,frets:22,divisions:12},fretboard),
 template('tiles','Balanced tile layout','Center equal border cuts around full tiles with a constant grout gap. All measurements in mm. Return installed pieces and joint area, excluding perimeter expansion gaps.',
  {...dimension,tileWidth:mm,tileHeight:mm,joint:gap},
  {rows:int(1,500),columns:int(1,500),edgeWidth:positive,edgeHeight:positive,jointArea:positive},
  {width:1540,height:1080,tileWidth:320,tileHeight:200,joint:5},tiles),
 tool('shop.finish','Panel finish quantities','Compute total coating for a parts list in mm. Coverage in square metres per litre. Includes coatings on the specified number of faces and optionally all four edges.',
  obj({parts,thickness:mm,faces:int(1,2),edges:bool,coats:int(1,20),coverage:num(0.1,1000),
   litersPerCan:num(0.01,1000),wastePercent:num(0,100)}),
  obj({faceArea:positive,edgeArea:positive,liters:positive,cans:int(1,1e15),surplusLiters:positive}),
  {parts:standard,thickness:18,faces:2,edges:true,coats:2,coverage:11,litersPerCan:1,wastePercent:12},finish),
 template('stitch','Punch spacing along a seam','Place evenly spaced holes along a closed guide in mm. Offset is a fraction of one pitch. Supply a centerline with its own edge allowance. Only holes are cut.',
  {profile:path,targetPitch:mm,diameter:mm,offset:num(0,0.999999)},
  {count:int(3,500),centers,pitch,perimeter:positive},
  {profile:[[0,0],[70,0],[80,10],[80,45],[70,55],[0,55]],targetPitch:5,diameter:1.5,offset:0.5},stitch),
 tool('shop.roll','Roll stock inventory','Estimate remaining length, sheet area and material mass from core and outside diameters, width and thickness in mm and grammage in g/m². Assumes uniform winding without air gaps.',
  obj({coreDiameter:mm,outerDiameter:mm,thickness:mm,width:mm,gsm:num(0.1,5000)}),
  obj({lengthMeters:positive,squareMeters:positive,materialKg:positive,layers:positive}),
  {coreDiameter:76,outerDiameter:145,thickness:0.12,width:640,gsm:100},roll),
 template('arch','Segmented decorative arch','Divide an annular sector into equal pieces with radial joints. Joint width is arc length at the inner radius in mm, split evenly at the end margins. Sweep in degrees.',
  {innerRadius:mm,outerRadius:mm,sweep:num(1,360),count:int(2,128),joint:gap},
  {pieceArea:positive,outerArc:positive,innerArc:positive},
  {innerRadius:180,outerRadius:235,sweep:180,count:13,joint:5},arch)
]


// A separate slicing-tree planner. Every split passes all the way across
// one currently available rectangle. All split decisions use integer µm.
function guillotine({sheetWidth,sheetHeight,margin,kerf,rotate,parts}){
 const w=microns(sheetWidth)-2*microns(margin),h=microns(sheetHeight)-2*microns(margin)
 const edge=microns(margin),k=microns(kerf)
 const panels=many(parts,96).map(p=>({...p,width:microns(p.width),height:microns(p.height)}))
 function packOrder(items,preference){
  const free=[],roots=[],placements=[],cuts=[]
  let serial=0
  for(const panel of items){
   let best
   const empty={x:edge,y:edge,width:w,height:h,sheet:roots.length+1}
   for(const leaf of [...free,empty]){
    if(leaf===empty&&best)break
    for(const rotated of rotate?[false,true]:[false]){
     const width=rotated?panel.height:panel.width,height=rotated?panel.width:panel.height
     const dx=leaf.width-width,dy=leaf.height-height
     if(dx<0||dy<0||dx>0&&dx<k||dy>0&&dy<k)continue
     const score=leaf.width*leaf.height-width*height
     if(!best||score<best.score)best={leaf,width,height,rotated,score,dx,dy}
    }
   }
   check(best,'Trimmed stock must fit each panel and every nonzero remainder must allow a full kerf')
   let work=best.leaf
   if(work===empty){work.id=++serial;roots.push(work.id)}
   else free.splice(free.indexOf(work),1)
   const {dx,dy,width,height,rotated}=best
   // First cut can prioritize either a long remnant or a short traversal.
   const firstX=preference===0?dx*height>dy*width:
    preference===1?work.height<work.width:preference===2
   for(const axis of firstX?['x','y']:['y','x']){
    const dim=axis==='x'?'width':'height',target=best[dim]
    if(target===work[dim])continue
    const length=(axis==='x'?work.height:work.width)/1000
    const keep={...work,id:++serial,[dim]:target}
    const remains=work[dim]-target-k
    const rest=remains?{...work,id:++serial,[axis]:work[axis]+target+k,[dim]:remains}:null
    if(rest)free.push(rest)
    cuts.push({source:work.id,axis,offset:target/1000,keep:keep.id,rest:rest?.id??0,length})
    work=keep
   }
   placements.push({name:panel.name,copy:panel.copy,sheet:work.sheet,id:work.id,
    x:work.x/1000,y:work.y/1000,width:width/1000,height:height/1000,rotated})
  }
  const remnants=free.map(b=>({...b,x:b.x/1000,y:b.y/1000,width:b.width/1000,height:b.height/1000}))
  const cutLength=sum(cuts,c=>c.length)
  return {roots,cuts,placements,remnants,cutLength,kerfArea:kerf*cutLength,sheets:roots.length}
 }
 let best
 for(const rank of [p=>p.width*p.height,p=>Math.max(p.width,p.height),p=>p.width,p=>p.height]){
  const sorted=panels.slice().sort((a,b)=>rank(b)-rank(a))
  for(let i=0;i<4;i++){
   const candidate=packOrder(sorted,i)
   if(!best||candidate.sheets<best.sheets||candidate.sheets===best.sheets&&candidate.cutLength<best.cutLength)
    best=candidate
  }
 }
 const sheetPitch=sheetHeight+Math.max(10,kerf)
 const outlines=best.placements.map(p=>rect(p.x,p.y+(p.sheet-1)*sheetPitch,p.width,p.height))
 return {...best,outlines,folds:[],sheetPitch}
}

function coupon({thickness,step,pairs,web,depth,base}){
 const widths=seq(2*pairs+1,i=>thickness+(i-pairs)*step)
 check(widths[0]>0,'Reduce step or pairs so all slots have positive widths')
 let x=web
 const slots=widths.flatMap(w=>{
  const points=[[x,0],[x,depth],[x+w,depth],[x+w,0]]
  x+=w+web
  return points
 })
 return {outlines:[[[0,0],...slots,[x,0],[x,depth+base],[0,depth+base]]],folds:[],
  widths,nominalSlot:pairs+1}
}

// Core trimmed to the requested finished dimensions. Horizontal tape goes
// on first. Full-height vertical tape covers its ends.
function bands({parts,tape,trim,left,right,top,bottom}){
 const across=Number(left)+Number(right),along=Number(top)+Number(bottom)
 check(across+along>0,'Select at least one edge')
 const cores=[],strips=[]
 for(const p of parts){
  const width=p.width-across*tape,height=p.height-along*tape
  check(width>=0.01&&height>=0.01,'Band thickness leaves no panel')
  cores.push({...p,width,height})
  if(along)strips.push({name:p.name,direction:'horizontal',length:width+2*trim,quantity:p.quantity*along})
  if(across)strips.push({name:p.name,direction:'vertical',length:p.height+2*trim,quantity:p.quantity*across})
 }
 return {parts:cores,strips,tapeLength:sum(strips,p=>p.quantity*p.length),
  trimLoss:sum(strips,p=>p.quantity)*trim*2}
}

function stack({opening,openingError,components,minGap,maxGap}){
 check(opening>openingError&&maxGap>=minGap,'Check opening uncertainty and acceptable gap range')
 check(components.every(c=>c.size>c.error),'A component interval reaches zero')
 const nominal=opening-sum(components,p=>p.size*p.quantity)
 const spread=openingError+sum(components,p=>p.error*p.quantity)
 const rss=Math.sqrt(openingError**2+sum(components,p=>p.error**2*p.quantity))
 const lower=nominal-spread,upper=nominal+spread
 // Use a scale-dependent rounding guard only for comparisons at equality.
 const eps=32*Number.EPSILON*Math.max(1,opening,Math.abs(nominal))
 const status=lower>=minGap-eps&&upper<=maxGap+eps?'within':
  lower>maxGap+eps||upper<minGap-eps?'outside':'overlap'
 return {nominal,lower,upper,rss,status}
}

// Develop a ribbon of triangles by alternating sides of the shared edge.
// Dot and cross products are measured in 3D before placement in the plane.
function unfold({strip}){
 const sub=(a,b)=>a.map((v,i)=>v-b[i])
 const norm=a=>Math.hypot(...a)
 const first=norm(sub(strip[1],strip[0]))
 check(first>1e-6,'Start with two distinct vertices')
 const flat=[[0,0],[first,0]],folds=[]
 let area=0
 for(let i=2;i<strip.length;i++){
  const [x,y,z]=sub(strip[i-1],strip[i-2]),[a,b,c]=sub(strip[i],strip[i-2])
  const l=Math.hypot(x,y,z),cross=Math.hypot(y*c-z*b,z*a-x*c,x*b-y*a)
  check(l>1e-6&&cross/l>1e-6,'Strip has a collapsed or collinear triangle')
  const along=(x*a+y*b+z*c)/l,across=(i%2?-1:1)*cross/l
  const p=flat[i-2],q=flat[i-1],[u,v]=sub(q,p),d=Math.hypot(u,v)
  flat.push([p[0]+(u*along-v*across)/d,p[1]+(v*along+u*across)/d])
  if(i>2)folds.push([p,q])
  area+=cross/2
 }
 const loop=[...flat.filter((p,i)=>i%2===0),...flat.filter((p,i)=>i%2!==0).reverse()]
 function side([x,y],[a,b],[u,v]){
  const d=(a-x)*(v-y)-(b-y)*(u-x)
  return Math.abs(d)<1e-8?0:Math.sign(d)
 }
 for(let i=0;i<loop.length;i++)for(let j=i+2;j<loop.length;j++){
  if(!i&&j===loop.length-1)continue
  const a=loop[i],b=loop[i+1],c=loop[j],d=loop[(j+1)%loop.length]
  if([0,1].some(k=>Math.max(a[k],b[k])<Math.min(c[k],d[k])||
   Math.max(c[k],d[k])<Math.min(a[k],b[k])))continue
  check(side(a,b,c)*side(a,b,d)>0||side(c,d,a)*side(c,d,b)>0,
   'The flat net overlaps itself, split the strip at a seam')
 }
 return {outlines:[loop],folds,flat,area}
}

function moulding({sides,apothem,rail}){
 const angle=Math.PI/sides,inner=apothem/Math.cos(angle),outer=(apothem+rail)/Math.cos(angle)
 const corners=i=>[polar(inner,(2*i-1)*angle),polar(outer,(2*i-1)*angle)]
 const outlines=seq(sides,i=>[...corners(i),...corners((i+1)%sides).reverse()])
 const longPoint=2*(apothem+rail)*Math.tan(angle)
 check(longPoint<=100000,'Piece lengths must fit the bar planner')
 return {outlines,folds:[],shortPoint:2*apothem*Math.tan(angle),miter:180/sides,
  pieces:[{name:'Ring',quantity:sides,length:Math.ceil(longPoint*1000-1e-7)/1000}]}
}

const leafId=int(1,512)
const allowance=num(-1e12,1e12)
shop.push(
 template('guillotine','Through-cut sheet plan','Split rectangular stock recursively. Every cut spans its current parent. Kerf lies after the offset. Roots exclude pre-trimmed margins. Supply mm to three decimals. A bounded heuristic minimizes sheets then cut length across sixteen tries.',
  panelSettings,{placements:arr(obj({id:leafId,name:str(1,64),copy:int(1,96),sheet:int(1,96),x:positive,y:positive,...dimension,rotated:bool}),1,96),
   roots:arr(leafId,1,96),cuts:arr(obj({source:leafId,axis:choice('x','y'),offset:positive,keep:leafId,rest:int(0,512),length:positive}),0,192),
   remnants:arr(obj({id:leafId,sheet:int(1,96),x:positive,y:positive,width:positive,height:positive}),0,192),
   sheets:int(1,96),kerfArea:positive,cutLength:positive,sheetPitch:positive},
  {parts:standard,sheetWidth:1220,sheetHeight:2440,kerf:3.2,margin:10,rotate:true},guillotine),
 template('coupon','Fit test comb','Draw stepped open slots around a nominal thickness. Test the actual mating material against the slots. Slot indices and widths run left to right in mm.',
  {thickness:mm,step:mm,pairs:int(1,48),web:mm,depth:mm,base:mm},
  {widths:arr(positive,3,97),nominalSlot:int(2,49)},
  {thickness:3,step:0.05,pairs:5,web:4,depth:13,base:10},coupon),
 tool('shop.bands','Edge banding schedule','Convert finished panel dimensions to core sizes and tape strips in mm. Fit horizontal edges first, vertical edges last. Trim applies to both ends of each tape strip. Pass core parts to shop.nest.',
  obj({parts,tape:mm,trim:gap,left:bool,right:bool,top:bool,bottom:bool}),
  obj({parts,strips:arr(obj({name:str(1,64),direction:choice('horizontal','vertical'),length:positive,quantity:int(1,192)}),1,192),
   tapeLength:positive,trimLoss:positive}),
  {parts:standard,tape:1,trim:8,left:true,right:true,top:true,bottom:true},bands),
 tool('shop.stack','Assembly gap range','Subtract part stacks from an opening in mm. Check worst-case gap bounds against your allowed range. RSS is a separate independent-error comparison, without a probability claim.',
  obj({opening:mm,openingError:gap,components:arr(obj({size:mm,error:gap,quantity:int(1,1000)}),1,64),
   minGap:num(-100000,100000),maxGap:num(-100000,100000)}),
  obj({nominal:allowance,lower:allowance,upper:allowance,rss:positive,status:choice('within','outside','overlap')}),
  {opening:600,openingError:0.5,components:[{size:18,error:0.1,quantity:2},{size:560,error:0.4,quantity:1}],minGap:3,maxGap:5},stack),
 template('unfold','3D strip to flat net','Supply alternating 3D vertices across a strip in mm. Every three consecutive points form a triangle. Unfold at shared edges while preserving lengths. Reject overlapping flat outlines.',
  {strip:arr(vec,3,128)},{flat:arr(point,3,128),...areaShape},
  {strip:[[0,0,0],[0,45,0],[50,0,0],[50,45,0],[80,0,40],[80,45,40],[80,0,90],[80,45,90]]},unfold),
 template('moulding','Polygon frame stock','Lay out a regular polygon ring from straight rails. Apothem measures center to inner flat in mm. Return miter angle from square in degrees and long-point stock rounded up to 0.001 mm for shop.bars.',
  {sides:int(3,96),apothem:mm,rail:mm},{shortPoint:positive,miter:positive,pieces},
  {sides:8,apothem:180,rail:32},moulding)
)
