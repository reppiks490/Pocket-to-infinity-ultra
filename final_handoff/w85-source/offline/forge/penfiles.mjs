// Generate files for independent inspection. No serial, network or hardware commands are sent.
import {file,utf8,requireInput as need} from './schema.mjs'
import {distance,extent,parseCurve} from './curve.mjs'
export function hpgl({paths,millimeters}){
 need(paths.reduce((s,p)=>s+p.length,0)<=20000,'Reduce total plot size')
 const [x,y,u,v]=extent(paths.flat())
 const width=millimeters*(u-x),height=millimeters*(v-y)
 need(width<=800&&height<=800,'Plot must fit within 800 mm per side')
 const scaled=([a,b])=>[Math.round((a-x)*millimeters*40),Math.round((v-b)*millimeters*40)]
 let cmd='IN;PA;SP1;\r\n',penDown=0,travel=0,last
 for(const line of paths){
  let p=scaled(line[0])
  cmd+='PU'+p.join(',')+';'
  if(last)travel+=distance(last,p)/40
  for(let i=1;i<line.length;i++){
   const q=scaled(line[i])
   need(distance(p,q)>0,'A segment disappears at 40 units per mm')
   cmd+='PD'+q.join(',')+';'
   penDown+=distance(p,q)/40;p=q
  }
  last=p;cmd+='PU;\r\n'
 }
 return {file:file('linework.plt','application/vnd.hp-hpgl',cmd+'SP0;\r\n'),paths:paths.length,width,height,penDown,travel}
}
// Each DST axis uses balanced ternary displacements in 0.1 mm steps.
function move(dx,dy,out){
 const bytes=[0,0,3]
 for(const [value,axis] of [[dx,0],[dy,1]]){
  let n=value
  for(const [index,x,y] of [[0,0,7],[1,0,7],[0,2,5],[1,2,5],[2,2,5]]){
   const digit=((n%3+4)%3)-1
   if(digit)bytes[index]|=1<<(axis?y-(digit<0?1:0):x+(digit<0?1:0))
   n=(n-digit)/3
  }
  need(n===0,'Displacement exceeds the DST range')
 }
 out.push(...bytes)
}
export function dst({curve,millimeters,stitch}){
 const drawing=parseCurve(curve)
 const mult=10*millimeters,limit=10*stitch
 need(drawing.length*mult/limit<=18000,'Use fewer than 18000 stitches')
 const [x0,y0]=drawing.at(0)
 const plan=[],bytes=[]
 let prev=[0,0]
 function add({x,y}){
  const q=[Math.round((x-x0)*mult),Math.round((y0-y)*mult)]
  if(distance(q,prev)===0)return
  need(distance(q,prev)<=limit+2,'Tight curve exceeds stitch tolerance. Reduce stitch length')
  move(q[0]-prev[0],q[1]-prev[1],bytes)
  prev=q;plan.push(q)
 }
 for(const part of drawing.shape.spans){
  const n=Math.ceil(part.length*mult/limit)
  for(let i=1;i<=n;i++)add(part.point(i*part.length/n))
 }
 need(plan.length>=2&&plan.length<=20000,'Provide at least two distinct stitches and at most 20000')
 const [x,y,u,v]=extent([[0,0],...plan])
 const width=(u-x)/10,height=(v-y)/10
 need(width<=200&&height<=200,'Use a design within 200 mm on each side')
 const pad=(n,len)=>String(n).padStart(len,' ')
 const sign=n=>(n<0?'-':'+')+pad(Math.abs(n),5)
 const header=utf8(['LA:POCKET          ','ST:'+pad(plan.length,7),'CO:  0',
  '+X:'+pad(u,5),'-X:'+pad(-x,5),'+Y:'+pad(v,5),'-Y:'+pad(-y,5),
  'AX:'+sign(prev[0]),'AY:'+sign(prev[1]),'MX:+    0','MY:+    0','PD:******','\x1a'].join('\r'))
 const data=new Uint8Array(512+bytes.length+3)
 data.fill(32,0,512);data.set(header);data.set(bytes,512);data.set([0,0,243],512+bytes.length)
 return {file:file('running-stitch.dst','application/octet-stream',data),width,height,stitches:plan.length}
}
