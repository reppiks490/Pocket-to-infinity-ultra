import {kit,record,integer,number,real,count,text,string,list,boolean,fileSchema,mean,sum,unique,round,requireInput as need} from '../schema.mjs'
import {ink,sub,paper,faint,white,num,fmt,txt,rect,circ,line,path,tip,shift,plate,bounds,range,color,light,mix,polar,points,tau} from '../vector.mjs'
const val=number(-1e10,1e10),pos=number(1e-6,1e10),vec=list(val,2,500)
const title=text(54),label=text(35),few=list(real,1,128)
const opt=(s,n=12)=>list(s,2,n)
const groups=list(record({label,values:list(val,3,1000)}),1,10)
const dataShape={columns:list(label,2,16),rows:list(record({label,values:vec}),1,24)}
const pairs=opt(record({label,before:val,after:val}),9)
const pieces=opt(record({label,value:pos}),12)
const hierarchyIn=opt(record({group:label,label,value:pos}),64)
const groupSample={title:'Delivery time in minutes',groups:[
 {label:'North',values:[16,18,19,19,22,23,25,26,27,28,32,35,49]},
 {label:'South',values:[20,21,22,22,24,25,31,32,33,34,35,41,43]},
 {label:'East',values:[13,16,18,19,20,22,23,24,24,29,32,33,36]},
 {label:'West',values:[24,26,26,28,28,35,35,37,38,41,47,49,51]}
]}
const matrixSample={title:'Site assessment',columns:['Access','Shade','Quiet','Space','Transit'],rows:[
 {label:'River',values:[5,4,4,3,1]},{label:'Park',values:[3,5,3,5,4]},{label:'Square',values:[4,1,2,3,5]}]}
const partsSample={title:'Field budget',items:['Equipment','Travel','Guides','Printing','Insurance','Other'].map((label,i)=>({label,value:[240,200,135,45,30,25][i]}))}
const nested={title:'Studio time by project',items:[
 {group:'Design',label:'Illustration',value:21},{group:'Design',label:'Type',value:11},{group:'Design',label:'Layout',value:14},
 {group:'Research',label:'Interviews',value:18},{group:'Research',label:'Site visit',value:13},{group:'Research',label:'Analysis',value:8},
 {group:'Production',label:'Proofs',value:9},{group:'Production',label:'Delivery',value:6}]}
const distinct=(names,msg='Use unique categories')=>need(unique(names).length===names.length&&names.every(n=>n.trim()),msg)
const validate=a=>{
 distinct(a.columns);distinct(a.rows.map(r=>r.label))
 need(a.rows.every(r=>r.values.length===a.columns.length),'Match the number of values to each axis')
}
function quant(v,p){
 const i=(v.length-1)*p
 return v[Math.floor(i)]*(1-i%1)+v[Math.ceil(i)]*(i%1)
}
function grid(domain,x0,x1,y0,y1,vertical=false,n=5){
 let body=''
 const [a,b]=domain
 for(let i=0;i<=n;i++){
  const v=a+(b-a)*i/n,x=x0+(x1-x0)*i/n,y=y1-(y1-y0)*i/n
  body+=vertical?line(x,y0,x,y1)+txt(x,y1+26,fmt(v),14,sub,'middle'):line(x0,y,x1,y)+txt(x0-14,y+5,fmt(v),14,sub,'end')
 }
 return body
}
const legend=(x,y,i,label,value,width=320)=>rect(x,y-12,14,14,color(i),3)+txt(x+24,y,label,16,ink,'start',600,Math.floor((width-90)/9))+txt(x+width,y,value,16,ink,'end',500)
function spread(list,min,max,space){
 const items=list.map((y,i)=>({y,i})).sort((a,b)=>a.y-b.y)
 let last=min-space
 for(const t of items){t.y=last=Math.max(t.y,last+space)}
 last=max+space
 for(const t of [...items].reverse()){t.y=last=Math.min(t.y,last-space)}
 return items.sort((a,b)=>a.i-b.i).map(t=>t.y)
}
export function register(add){
 const bind=kit(add,'plot','Pocket Charts · D3')
 const op=(id,name,shape,extra,sample,fn)=>bind(id,name,{title,...shape},{file:fileSchema,marks:count,...extra},sample,a=>{
  need(a.title.trim(),'Name the graphic')
  return fn(a)
 },{tags:['svg','visualize','plot','chart'],verify:r=>r.file.mime==='image/svg+xml'&&r.marks>0})
 const interval=record({label,estimate:val,low:val,high:val})
 op('forest','Plot estimates and uncertainty intervals against a reference',
  {items:list(interval,1,14),reference:val},{crossing:count},
  {title:'Effect estimates',reference:0,items:[{label:'Study A',estimate:-.1,low:-.2,high:.3},{label:'Study B',estimate:.5,low:.25,high:.8},{label:'Study C',estimate:.1,low:.03,high:.23}]},a=>{
   distinct(a.items.map(t=>t.label))
   const domain=bounds([a.reference,...a.items.flatMap(r=>[r.low,r.high])],.06),x=range(...domain,260,904)
   const zero=x(a.reference)
   let body=grid(domain,260,904,184,590,true,4)+line(zero,163,zero,590,sub,2,'6 6'),crossing=0
   for(const [i,t] of a.items.entries()){
    need(t.low<=t.estimate&&t.estimate<=t.high,'Each estimate must be inside its interval')
    const y=184+(i+.5)*392/a.items.length,cross=t.low<=a.reference&&t.high>=a.reference
    const c=cross?color(1):color(0)
    if(cross)crossing++
    body+=txt(52,y+6,t.label,17,ink,'start',600,19)+line(x(t.low),y,x(t.high),y,c,3)+rect(x(t.estimate)-7,y-7,14,14,c,2)+txt(1023,y+5,fmt(t.estimate),17,ink,'end',600)
    for(const v of [t.low,t.high])body+=line(x(v),y-7,x(v),y+7,c,2)
   }
   return plate('forest',a.title,'Interval plot',crossing+' of '+a.items.length+' intervals include the reference value of '+fmt(a.reference)+'.',body,a.items.length,{crossing})
  })
 op('regression','Plot paired observations, regression line and residual distances',
  {x:vec,y:vec},{slope:real,intercept:real,rSquared:real},
  {title:'Practice and progress',x:[2,4,4,5,6,7,10],y:[48,56,42,61,77,70,85]},a=>{
   need(a.x.length===a.y.length,'Pair every X and Y observation')
   const u=mean(a.x),v=mean(a.y),xx=sum(a.x.map(x=>(x-u)**2)),yy=sum(a.y.map(y=>(y-v)**2)),xy=sum(a.x.map((x,i)=>(x-u)*(a.y[i]-v)))
   need(xx&&yy,'Both variables must vary')
   const slope=xy/xx,intercept=v-slope*u,rSquared=Math.min(1,xy**2/(xx*yy)),predict=x=>v+slope*(x-u)
   const p=Math.min(...a.x),q=Math.max(...a.x)
   const dx=bounds(a.x,.06),dy=bounds([...a.y,predict(p),predict(q)],.1)
   const x=range(...dx,138,994),y=range(...dy,577,169)
   let body=grid(dx,138,994,169,577,true)+grid(dy,138,994,169,577)
   for(const [i,k] of a.x.entries())body+=line(x(k),y(a.y[i]),x(k),y(predict(k)),light(1),2)
   body+=line(x(p),y(predict(p)),x(q),y(predict(q)),color(1),3)
   for(const [i,k] of a.x.entries())body+=tip(fmt(k)+', '+fmt(a.y[i]),circ(x(k),y(a.y[i]),6,color(0),' stroke="white" stroke-width="1.5"'))
   return plate('fit',a.title,'Least squares','Slope '+fmt(slope)+'     ·     intercept '+fmt(intercept)+'     ·     R² '+fmt(rSquared)+'     ·     '+a.x.length+' observations',body,a.x.length,{slope,intercept,rSquared})
  })

 op('slope','Compare paired category changes with a slope graph',{from:label,to:label,items:pairs},{changes:few},
  {title:'Membership by club',from:'January',to:'June',items:[{label:'Birding',before:45,after:72},{label:'Hiking',before:60,after:42},{label:'Photography',before:31,after:59},{label:'Gardening',before:24,after:17}]},a=>{
   distinct(a.items.map(x=>x.label))
   const y=range(...bounds(a.items.flatMap(v=>[v.before,v.after])),600,218)
   const L=spread(a.items.map(t=>y(t.before)),213,603,32),R=spread(a.items.map(t=>y(t.after)),213,603,32)
   let body=txt(266,178,a.from,19,ink,'middle',700)+txt(814,178,a.to,19,ink,'middle',700)+line(268,201,268,615)+line(812,201,812,615)
   for(const [i,t] of a.items.entries()){
    const c=color(i),p=y(t.before),q=y(t.after)
    body+=line(268,p,812,q,c,2.8)+line(247,L[i],268,p,c)+line(812,q,833,R[i],c)+circ(268,p,5,c)+circ(812,q,5,c)
    body+=txt(54,L[i]+5,t.label,15,ink,'start',500,13)+txt(238,L[i]+5,fmt(t.before),15,c,'end',700)+txt(842,R[i]+5,fmt(t.after),15,c,'start',700)+txt(1026,R[i]+5,t.label,15,ink,'end',500,13)
   }
   return plate('slope',a.title,'Paired change','Line endpoints share the same vertical scale. Displaced labels have short leader lines.',body,a.items.length,{changes:a.items.map(t=>t.after-t.before)})
  })
 op('waterfall','Reconcile a starting total and sequential positive or negative contributions',
  {start:val,items:list(record({label,value:val}),1,11)},{total:real},
  {title:'Monthly balance',start:400,items:[{label:'Sales',value:770},{label:'Rent',value:-310},{label:'Supplies',value:-120},{label:'Returns',value:-45}]},a=>{
   let total=a.start
   const steps=[{label:'Start',start:0,value:a.start,end:a.start}]
   for(const t of a.items){const start=total;total+=t.value;steps.push({...t,start,end:total})}
   steps.push({label:'End',start:0,value:total,end:total})
   const domain=bounds([0,...steps.map(t=>t.end)],.12),y=range(...domain,575,164),w=872/steps.length
   let body=grid(domain,126,998,164,575)+line(126,y(0),998,y(0),sub)
   for(const [i,t] of steps.entries()){
    const x=126+w*(i+.5),top=y(Math.max(t.start,t.end)),bottom=y(Math.min(t.start,t.end))
    const end=i===0||i===steps.length-1,c=end?ink:t.value<0?color(1):color(0)
    body+=rect(x-w*.34,top,w*.68,Math.max(1,bottom-top),c,3)
    if(i<steps.length-1)body+=line(x+w*.34,y(t.end),x+w*.66,y(t.end),sub,1.5,'4 3')
    body+=txt(x,t.value<0?bottom+21:top-11,(t.value>0&&!end?'+':'')+fmt(t.value),15,c,'middle',700)+txt(x,613,t.label,15,ink,'middle',500,Math.floor(w/9))
   }
   return plate('waterfall',a.title,'Waterfall','Net change '+fmt(total-a.start)+'     ·     closing value '+fmt(total),body,steps.length,{total})
  })
 op('pareto','Rank contributors and locate the cumulative 80 percent threshold',{items:pieces},{to80:count,order:list(string)},partsSample,a=>{
   distinct(a.items.map(x=>x.label))
   const sorted=[...a.items].sort((a,b)=>b.value-a.value)
   const total=sum(sorted.map(t=>t.value)),w=846/sorted.length,y=range(0,sorted[0].value,575,178)
   const curve=[]
   let cumulative=0,to80=0,body=grid([0,sorted[0].value],117,963,178,575,false,4)
   const pct=range(0,1,575,178)
   for(const [i,t] of sorted.entries()){
    const x=117+(i+.5)*w
    if(cumulative<total*.8)to80++
    cumulative+=t.value
    curve.push([x,pct(cumulative/total)])
    body+=rect(x-.36*w,y(t.value),.72*w,575-y(t.value),i<to80?color(0):light(0),3)+txt(x,608,t.label,15,ink,'middle',500,Math.floor(w/9))
   }
   for(const k of [0,.25,.5,.8,1])body+=txt(978,pct(k)+5,Math.round(k*100)+'%',14,color(1),'start',600)
   body+=line(117,pct(.8),963,pct(.8),color(1),1.6,'4 5')+path(points(curve),'none',color(1),3)+curve.map(([x,y])=>circ(x,y,5,color(1),' stroke="white"')).join('')
   return plate('pareto',a.title,'Pareto analysis','The first '+to80+' categories account for at least 80% of '+fmt(total)+'.',body,sorted.length,{to80,order:sorted.map(t=>t.label)})
  })
 const iso=d=>new Date(d).toISOString().slice(0,10)
 op('calendar','Draw a day-by-day heat map for a year',
  {year:integer(1900,2199),days:list(record({date:text(10),value:val}),1,366)},
  {daysInYear:count,total:real},
  {title:'Daily field counts',year:2026,days:Array.from({length:365},(_,i)=>({date:iso(Date.UTC(2026,0,1+i)),value:Math.round(16+9*Math.sin(i*.17)+5*Math.cos(i*.097)+6*Math.sin(3*i))}))},a=>{
   const step=86400000,start=Date.UTC(a.year,0,1),daysInYear=(Date.UTC(a.year+1,0,1)-start)/step
   const days=new Map(a.days.map(t=>[t.date,t.value]))
   need(days.size===a.days.length,'Provide one measurement per day')
   const vals=[...days.values()],min=Math.min(...vals),max=Math.max(...vals),scale=range(min,max,0,1)
   let body=''
   const names=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
   for(let m=0;m<12;m++){
    const x=64+m%4*246,y=158+Math.floor(m/4)*162
    body+=txt(x,y+16,names[m],18,ink,'start',700)
    const first=Date.UTC(a.year,m,1),offset=(new Date(first).getUTCDay()+6)%7
    for(let i=0;i<7;i++)body+=txt(x+i*30+13,y+38,'MTWTFSS'[i],12,sub,'middle')
    for(let j=0;j<(Date.UTC(a.year,m+1,1)-first)/step;j++){
     const pos=offset+j,key=iso(first+j*step),value=days.get(key),fill=value===undefined?'#e2e7df':mix('#d5ede2','#105348',scale(value))
     body+=tip(key+' · '+(value===undefined?'Missing':fmt(value)),rect(x+pos%7*30,y+44+Math.floor(pos/7)*17,26,14,fill,2))
     days.delete(key)
    }
   }
   need(days.size===0,'Check year and calendar dates')
   return plate('calendar',a.title,'Daily heat map · '+a.year,fmt(min)+' to '+fmt(max)+'     ·     '+vals.length+' days reported     ·     gray indicates missing data',body,vals.length,{daysInYear,total:sum(vals)})
  })
 op('radar','Compare profiles on shared radial axes',{...dataShape,maximum:pos},{profiles:few},{...matrixSample,maximum:5},a=>{
   validate(a);const n=a.columns.length
   need(n>=3&&n<=10&&a.rows.length<=6&&a.rows.every(r=>r.values.every(v=>v>=0&&v<=a.maximum)),'Use 3 to 10 axes and up to 6 profiles within the maximum')
   const pt=(i,r)=>polar(345,389,r,tau*i/n)
   let body=''
   for(let j=1;j<=5;j++)body+=path(points(a.columns.map((_,i)=>pt(i,35*j)))+'Z','none',faint,1.2)
   a.columns.forEach((k,i)=>{
    body+=line(345,389,...pt(i,175))
    const [x,y]=pt(i,210)
    body+=txt(x,y+5,k,16,ink,'middle',600,14)
   })
   a.rows.forEach((r,i)=>{
    const v=r.values.map((k,j)=>pt(j,175*k/a.maximum))
    body+=path(points(v)+'Z',color(i),color(i),2.6,' fill-opacity=".1"')+v.map(p=>circ(...p,4,color(i))).join('')
    body+=legend(685,253+i*53,i,r.label,fmt(mean(r.values)),310)
   })
   body+=txt(686,201,'Profile',15,sub)+txt(995,201,'Average',15,sub,'end')
   return plate('radar',a.title,'Radar chart','Each axis runs from zero to '+fmt(a.maximum)+'.',body,a.rows.length,{profiles:a.rows.map(r=>mean(r.values))})
  })
 op('parallel','Trace profiles across axes with different units and ranges',dataShape,
  {minima:few,maxima:few},matrixSample,a=>{
   validate(a)
   need(a.rows.length<=12&&a.columns.length<=10,'Use at most 12 profiles and 10 dimensions')
   const minima=[],maxima=[],series=a.rows.map(()=>[])
   let body=''
   for(const [i,name] of a.columns.entries()){
    const x=136+818*i/(a.columns.length-1),v=a.rows.map(t=>t.values[i]),lo=Math.min(...v),hi=Math.max(...v)
    minima.push(lo);maxima.push(hi)
    body+=line(x,215,x,515,sub,1.4)+txt(x,171,name,17,ink,'middle',600,10)+txt(x,203,fmt(hi),14,sub,'middle')+txt(x,540,fmt(lo),14,sub,'middle')
    v.forEach((k,j)=>series[j].push([x,range(lo,hi,515,215)(k)]))
   }
   series.forEach((v,i)=>{
    const x=67+i%6*164,y=586+Math.floor(i/6)*34
    body+=tip(a.rows[i].label,path(points(v),'none',color(i),2.6,' stroke-opacity=".85"')+v.map(p=>circ(...p,4,color(i))).join(''))+rect(x,y-11,11,11,color(i),2)+txt(x+19,y,a.rows[i].label,14,ink,'start',500,15)
   })
   return plate('parallel',a.title,'Parallel coordinates','Each axis spans its observed range. Constant columns are centered.',body,a.rows.length,{minima,maxima})
  })

}
