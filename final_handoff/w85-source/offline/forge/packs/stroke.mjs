import {kit,integer,number,real,text,list,boolean,count,fileSchema,requireInput as need} from '../schema.mjs'
import {xy,curve,wave,parseCurve,serialize,segments,split,validStroke,reduceStroke,smoothStroke,distance,extent,exactBounds} from '../curve.mjs'
import {path,points,circ,num,svgFile,shift,ink,paper,tau} from '../vector.mjs'
import {hpgl,dst} from '../penfiles.mjs'
const trace=[[20,176],[107,191],[140,93],[202,38],[316,174],[405,86],[489,107],[585,219],[678,145]]
const stroke=list(xy,2,2400),millimeters=number(.001,100),hex=text(7,7)
const pair=list(real,2,2),outLine=list(pair,2,5000)
const leaf='M10 8 Q120 -94 216 0 Q132 162 60 22'
const color=s=>{need(/^#[A-Fa-f0-9]{6}$/.test(s),'Use a six-digit RGB hex color');return s.toLowerCase()}
function art(name,caption,body,ps,margin=25){
 const [x,y,u,v]=extent(ps),w=u-x+2*margin,h=v-y+2*margin
 const scale=Math.min(1080/w,820/h)
 const g='<g transform="scale('+scale+')">'+shift(margin-x,margin-y,body)+'</g>'
 return svgFile(name,caption,'Pocket stroke lab',g,Math.ceil(w*scale),Math.ceil(h*scale))
}
function pressure({points:ps,diameter,pressure,color:c}){
 validStroke(ps);color(c)
 need(ps.length===pressure.length,'Specify one pressure per sample')
 const left=[],right=[]
 for(let i=0;i<ps.length;i++){
  const [x,y]=ps[i],a=ps[i-1]||ps[i],b=ps[i+1]||ps[i]
  const length=distance(a,b)
  need(length>.001,'Separate samples around each turn')
  const k=diameter*pressure[i]/(2*length)
  const dx=(a[1]-b[1])*k,dy=(b[0]-a[0])*k
  left.push([x+dx,y+dy]);right.push([x-dx,y-dy])
 }
 const envelope=left.concat(right.reverse())
 const shape=path(points(envelope)+'Z',c)+[0,ps.length-1].map(i=>circ(...ps[i],diameter*pressure[i]/2,c)).join('')
 return {file:art('brush','Pressure stroke',shape,envelope,diameter/2+10),envelope}
}
function hatch({boundary,spacing,angle}){
 const r=angle*Math.PI/180,s=Math.sin(r),c=Math.cos(r)
 const rotate=([x,y])=>[x*c+y*s,-x*s+y*c],restore=(x,y)=>[x*c-y*s,x*s+y*c]
 const poly=boundary.map(rotate)
 const [,bottom,,top]=extent(poly)
 need(top-bottom>=spacing&&Math.floor((top-bottom)/spacing)<=2000,'Choose a spacing producing 1–2000 scans')
 const lines=[]
 let total=0
 for(let i=0;i<2000;i++){
  const y=bottom+(i+.5)*spacing
  if(y>=top)break
  const cuts=[]
  for(let j=0;j<poly.length;j++){
   const [a,b]=poly[j],[u,v]=poly[(j+1)%poly.length]
   if((b<=y&&v>y)||(v<=y&&b>y))cuts.push(a+(y-b)*(u-a)/(v-b))
  }
  cuts.sort((a,b)=>a-b)
  need(cuts.length%2===0,'Unpaired intersections')
  for(let k=1;k<cuts.length;k+=2){
   const left=cuts[k-1],right=cuts[k]
   if(right-left<.001)continue
   total+=right-left
   const path=[restore(left,y),restore(right,y)]
   lines.push(i%2?path.reverse():path)
   need(lines.length<=3200,'Use fewer hatch lines')
  }
 }
 need(lines.length,'No interior hatch lines. Check the boundary and spacing')
 const body=path(points(boundary)+'Z','none','#e4a36e',spacing*.08)+lines.map(p=>path(points(p),'none',ink,spacing*.18)).join('')
 return {file:art('hatch','Section hatching',body,boundary,spacing),lines,distance:total}
}
function weave({curve,turns,radius,weight,colors}){
 const {length,pose}=parseCurve(curve),cs=colors.map(color)
 need(cs[0]!==cs[1]&&weight<radius&&length/turns>weight*4,'Choose distinct strand colors with sufficient clearance')
 const count=turns*32,tracks=[[],[]]
 for(let i=0;i<=count;i++){
  const {x,y,angle}=pose(i*length/count)
  const t=angle*Math.PI/180
  const offset=radius*Math.cos(i*tau/32)
  for(let k=0;k<2;k++){
   const a=k?offset:-offset
   tracks[k].push([x-a*Math.sin(t),y+a*Math.cos(t)])
  }
 }
 let body=''
 for(let j=0;j<turns*2;j++){
  for(const k of [j%2,1-j%2]){
   const d=points(tracks[k].slice(j*16,j*16+17))
   body+=path(d,'none',paper,weight*1.6)+path(d,'none',cs[k],weight)
  }
 }
 return {file:art('weave','Interwoven ribbon',body,tracks.flat(),radius),crossings:turns*2}
}
export function register(add){
 const op=kit(add,'stroke','Pocket • Adaptive Bézier geometry')
 op('inspect','Measure SVG stroke length and exact Bézier extrema',
  {curve},{length:real,closed:boolean,segments:count,bounds:list(real,4,4)},
  {curve:wave},a=>{
   const p=parseCurve(a.curve),s=segments(p)
   return {length:p.length,closed:p.closed,segments:s.length,bounds:exactBounds(s)}
  },{description:'Supply a single M L H V Q C Z path in absolute or relative coordinates. Values are rounded to 0.001 drawing units. Numerical arc length and analytical axis-aligned bounds.'})
 op('sample','Resample an SVG stroke at equal arc-length intervals',
  {curve,intervals:integer(1,2000)},{points:outLine,step:real},{curve:wave,intervals:8},a=>{
   const {length,at}=parseCurve(a.curve)
   return {points:Array.from({length:a.intervals+1},(_,i)=>at(i*length/a.intervals)),step:length/a.intervals}
  })
 op('reverse','Reverse drawing direction without flattening curved segments',
  {curve},{curve:text(32000)},{curve:leaf},a=>{
   const p=parseCurve(a.curve),rows=segments(p)
   if(p.closed)rows.pop()
   return {curve:serialize(rows.reverse().map(nodes=>nodes.reverse()),p.closed)}
  })
 op('split','Split a path into editable strokes by de Casteljau subdivision',
  {curve,segment:integer(1,256),t:number(.0001,.9999)},{left:text(32000),right:text(32000),at:pair},
  {curve:wave,segment:1,t:.3},a=>{
   const rows=segments(parseCurve(a.curve)),index=a.segment-1
   need(index<rows.length,'Segment index starts at 1 and must be present')
   const {left,right,at}=split(rows[index],a.t)
   return {left:serialize([...rows.slice(0,index),left]),right:serialize([right,...rows.slice(index+1)]),at}
  },{description:'Choose a one-based segment number and local parameter t. Output coordinates have three fractional digits.'})
 op('smooth','Draw a smooth cubic path through ordered freehand samples',
  {points:list(xy,3,230),tension:number(0,1)},{file:fileSchema,curve:text(32000),segments:count},
  {points:trace,tension:.92},a=>{
   const s=smoothStroke(validStroke(a.points),a.tension)
   const curve=serialize(s),ps=s.flat()
   need(ps.flat().every(n=>Math.abs(n)<=100000)&&curve.length<=18000,'Move control points within drawing limits')
   const body=path(curve,'none',ink,5)+a.points.map(p=>circ(...p,5,'#c65737')).join('')
   return {file:art('smooth','Cardinal spline',body,ps),curve,segments:s.length}
  })
 op('simplify','Reduce freehand samples within a maximum segment deviation',
  {points:stroke,tolerance:number(0,5000)},{points:stroke,removed:count,error:real},
  {points:trace,tolerance:50},a=>reduceStroke(validStroke(a.points),a.tolerance),{verify:(r,a)=>r.error<=a.tolerance&&r.points.length+r.removed===a.points.length})
 op('pressure','Make a filled variable-width brush stroke from pressure samples',
  {points:stroke,pressure:list(number(.01,1),2,2400),diameter:number(.01,800),color:hex},
  {file:fileSchema,envelope:outLine},{points:trace,pressure:[.05,.5,.8,.4,.6,.82,1,.45,.12],diameter:80,color:'#af4824'},pressure)
 op('hatch','Hatch a closed outline into alternating plotter scan lines',
  {boundary:list(xy,3,500),spacing:number(.01,10000),angle:number(-180,180)},
  {file:fileSchema,lines:list(list(pair,2,2),1,3200),distance:real},
  {boundary:[[0,0],[300,0],[300,200],[190,100],[80,200],[0,100]],spacing:9,angle:35},hatch)
 op('hpgl','Create a millimeter-scaled HP-GL pen plot from polylines',
  {paths:list(stroke,1,3200),millimeters},{file:fileSchema,paths:count,penDown:real,travel:real,width:real,height:real},
  {paths:[trace,[[20,260],[678,260]]],millimeters:.25},hpgl,
  {description:'File only. Millimeters per input unit, 40 plotter units/mm, normalized origin, Y flipped. Travel excludes positioning before the first path. Review device compatibility and limits independently.'})
 op('dst','Export an embroidery running stitch from a continuous SVG path',
  {curve,millimeters,stitch:number(.4,8)},{file:fileSchema,width:real,height:real,stitches:count},
  {curve:leaf,millimeters:.35,stitch:2.4},dst,
  {description:'File only. Millimeters per unit and approximate maximum stitch in mm. One thread, relative to the start, at most 200 mm per side. Inspect and simulate for your hoop and machine before use.'})
 op('weave','Illustrate interwoven colored strands along a custom centerline',
  {curve,turns:integer(1,40),radius:number(.5,1000),weight:number(.1,500),colors:list(hex,2,2)},
  {file:fileSchema,crossings:count},{curve:wave,turns:10,radius:22,weight:11,colors:['#206b62','#db582a']},weave)
 op('radial','Create rotational artwork with optional reflection from one stroke',
  {curve,repeats:integer(2,72),radius:number(0,2000),mirror:boolean,color:hex},
  {file:fileSchema,copies:count},{curve:leaf,repeats:13,radius:64,mirror:true,color:'#164f4c'},a=>{
   const p=parseCurve(a.curve),r=Math.max(...p.bounds.map(([x,y])=>Math.hypot(x+a.radius,y)))
   let body=''
   need(p.d.length*a.repeats*(1+Number(a.mirror))<=2400000,'Reduce the number of copies or simplify the motif')
   const motif=shift(a.radius,0,path(p.d,'none',color(a.color),.007*r))
   for(let i=0;i<a.repeats;i++){
    body+='<g transform="rotate('+num(i*360/a.repeats)+')">'+motif+(a.mirror?'<g transform="scale(1 -1)">'+motif+'</g>':'')+'</g>'
   }
   return {file:art('radial','Radial artwork',body,[[-r,-r],[r,r]],.035*r),copies:a.repeats*(a.mirror?2:1)}
  })
}
