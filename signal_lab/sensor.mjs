// Explicit units. Every operation accepts supplied data only, with no filesystem access.
const real={type:'number'}, num=(minimum,maximum)=>({type:'number',minimum,maximum})
const int=(minimum,maximum)=>({type:'integer',minimum,maximum}), flag={type:'boolean'}
const arr=(items,minItems=1,maxItems=8192)=>({type:'array',items,minItems,maxItems})
const obj=(properties,optional=[])=>({type:'object',properties,required:Object.keys(properties).filter(k=>!optional.includes(k)),additionalProperties:false})
const choice=(...values)=>({type:'string',enum:values})
const values=arr(num(-1e9,1e9),2), rate=num(1e-6,1e8), times=arr(num(-1e12,1e12),2)
const need=(ok,msg)=>{if(!ok)throw Error(msg)}
const sum=a=>a.reduce((s,v)=>s+v,0)
const index=int(0,8192), col=int(0,31)
const requireTimes=t=>need(t.every((v,i)=>!i||v>t[i-1]),'Times must be strictly increasing seconds.')
function timing(t){
 requireTimes(t)
 const d=t.slice(1).map((v,i)=>v-t[i]),dt=(t.at(-1)-t[0])/d.length
 const sorted=[...d].sort((x,y)=>x-y)
 const median=(sorted[Math.floor(d.length/2)]+sorted[Math.floor((d.length-1)/2)])/2
 const jitter=d.map(v=>Math.abs(v/dt-1))
 return {sampleRate:1/dt,medianStep:median,span:t.at(-1)-t[0],maxRelativeJitter:Math.max(...jitter),
  rmsRelativeJitter:Math.sqrt(sum(jitter.map(x=>x*x))/d.length),uniform:jitter.every(e=>e<=.001),
  gapAfter:d.map((v,i)=>v>1.5*median?i:-1).filter(i=>i>=0)}
}
const timeOutput={sampleRate:real,medianStep:real,span:real,maxRelativeJitter:real,rmsRelativeJitter:real,uniform:flag,gapAfter:arr(index,0)}
function readTable(text,separator){
 const rows=[]
 let row=[],s='',quoted=false,after=false
 function field(){
  row.push(s.trim());s='';after=false
  need(row.length<=32,'Maximum 32 columns.')
 }
 function end(){
  field()
  need(row.length>1||row[0],'Empty row in recording.')
  {
   need(!rows.length||row.length===rows[0].length,'Inconsistent column count at data record '+(rows.length+1)+'.')
   rows.push(row)
   need(rows.length<=8193,'Use a recording with at most 8,192 samples.')
  }
  row=[]
 }
 const input=text.replace(/^\uFEFF/,'').replace(/\r\n?/g,'\n')
 for(let i=0;i<input.length;i++){
  const ch=input[i]
  if(quoted){
   if(ch==='"'){
    if(input[i+1]==='"'){s+='"';i++}else{quoted=false;after=true}
   }else s+=ch
  }else if(ch===separator)field()
  else if(ch==='\n')end()
  else if(ch==='"'&&!s&&!after)quoted=true
  else{
   need(ch!=='"'&&!after,'Unexpected character in quoted table.')
   s+=ch
  }
  need(s.length<=256,'A table cell exceeds 256 characters.')
 }
 need(!quoted,'Unclosed quoted field.')
 if(s||row.length||after)end()
 return rows
}
function parse({csv,separator,header,channel,timeColumn,sampleRate}){
 const rows=readTable(csv,{comma:',',tab:'\t',semicolon:';'}[separator])
 const names=header?rows.shift():null
 need(rows.length>=2&&rows.length<=8192,'Provide two to 8,192 samples.')
 need(channel<rows[0].length,'Select an existing signal column.')
 need((timeColumn===undefined)!==(sampleRate===undefined),'Supply either a column of times in seconds or a sampling rate in Hz.')
 need(timeColumn===undefined||timeColumn!==channel&&timeColumn<rows[0].length,'Signal and time columns must be different and present.')
 const read=(k,i)=>{
  const cell=rows[i][k]
  need(/^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$/.test(cell)&&Number.isFinite(Number(cell)),
   'Invalid or missing number at data row '+(i+1)+', column '+(k+1)+'.')
  return Number(cell)
 }
 const y=rows.map((_,i)=>read(channel,i))
 const t=rows.map((_,i)=>timeColumn===undefined?i/sampleRate:read(timeColumn,i))
 need(y.every(v=>Math.abs(v)<=1e9)&&t.every(v=>Math.abs(v)<=1e12),'Measurement or time outside supported range.')
 const clock=timing(t)
 if(sampleRate!==undefined)clock.sampleRate=sampleRate
 for(const boundary of [1e-6,1e8]){
  if(Math.abs(clock.sampleRate/boundary-1)<=8*Number.EPSILON)clock.sampleRate=boundary
 }
 need(clock.sampleRate>=1e-6&&clock.sampleRate<=1e8,'Sample rate outside supported range.')
 return {values:y,times:t,columns:names||rows[0].map((_,i)=>'Column '+(i+1)),...clock}
}
function summarize({values:x}){
 const n=x.length,avg=x[0]+sum(x.map(v=>v-x[0]))/n,sorted=[...x].sort((a,b)=>a-b)
 const at=p=>{const i=(n-1)*p,j=Math.floor(i);return sorted[j]+(i-j)*(sorted[Math.ceil(i)]-sorted[j])}
 const rms=Math.sqrt(sum(x.map(v=>v*v))/n),peak=Math.max(...x.map(Math.abs))
 const acRms=Math.sqrt(sum(x.map(v=>(v-avg)**2))/n)
 return {samples:n,mean:avg,median:at(.5),p05:at(.05),p95:at(.95),min:sorted[0],max:sorted.at(-1),rms,acRms,peakToPeak:sorted.at(-1)-sorted[0],crestDefined:rms>0,crestFactor:rms?peak/rms:0}
}
function allan({values:x,sampleRate}){
 const prefix=[0],result=[]
 for(const v of x)prefix.push(prefix.at(-1)+(v-x[0]))
 for(let m=1;2*m<=x.length;m*=2){
  const pairs=x.length-2*m+1
  let s=0
  for(let i=0;i<pairs;i++)s+=((prefix[i+2*m]-2*prefix[i+m]+prefix[i])/m)**2
  result.push({blockSamples:m,tauSeconds:m/sampleRate,pairs,deviation:Math.sqrt(s/(2*pairs))})
 }
 return {levels:result}
}
function rainflow({values:x}){
 const turns=[],stack=[],cycles=[]
 let previous
 for(const v of x){
  if(v===previous)continue
  const n=turns.length
  if(n>=2&&(v-previous)*(previous-turns[n-2])>0)turns.pop()
  turns.push(v);previous=v
 }
 const cycle=(a,b,count)=>cycles.push({range:Math.abs(a-b),mean:(a+b)/2,count})
 for(const v of turns){
  stack.push(v)
  while(stack.length>=3){
   const [a,b,c]=stack.slice(-3)
   if(Math.abs(c-b)<Math.abs(b-a))break
   if(stack.length===3){cycle(a,b,.5);stack.shift()}
   else{cycle(a,b,1);stack.splice(-3,2)}
  }
 }
 for(let i=1;i<stack.length;i++)cycle(stack[i-1],stack[i],.5)
 return {turns:turns.length,cycles,total:sum(cycles.map(c=>c.count))}
}
function power({values:x,times:t,maxGap}){
 requireTimes(t);need(t.length===x.length,'Use one time per power value.')
 let delivered=0,returned=0,covered=0,excluded=0
 for(let i=1;i<t.length;i++){
  const dt=t[i]-t[i-1],a=x[i-1],b=x[i]
  const tolerance=Math.min(1e-4*maxGap,2*Number.EPSILON*Math.max(Math.abs(t[i]),Math.abs(t[i-1]),maxGap))
  if(dt>maxGap+tolerance){excluded+=dt;continue}
  covered+=dt
  if(a>=0&&b>=0)delivered+=(a+b)*dt/2
  else if(a<=0&&b<=0)returned-=(a+b)*dt/2
  else{
   const scale=dt/(2*Math.abs(b-a))
   delivered+=Math.max(a,b)**2*scale
   returned+=Math.min(a,b)**2*scale
  }
 }
 need(covered>0,'No interval within maxGap.')
 return {deliveredWh:delivered/3600,returnedWh:returned/3600,netWh:(delivered-returned)/3600,coveredSeconds:covered,excludedSeconds:excluded}
}
function axes({x,y,z}){
 need(x.length===y.length&&y.length===z.length,'Align all three axes first.')
 const v=x.map((a,i)=>Math.hypot(a,y[i],z[i])),peak=Math.max(...v)
 const means=[x,y,z].map(c=>c[0]+sum(c.map(v=>v-c[0]))/c.length)
 return {values:v,peak,peakIndex:v.indexOf(peak),vectorRms:Math.sqrt(sum(v.map(a=>a*a))/v.length),
  dynamicRms:Math.sqrt(sum([x,y,z].map((a,j)=>sum(a.map(b=>(b-means[j])**2))))/v.length),axisMeans:means}
}
function clipping({values:x,low,high,minRun}){
 need(high>low,'Upper rail must exceed lower rail.')
 const runs=[]
 let count=0
 for(let i=0;i<x.length;){
  const rail=x[i]<=low?'low':x[i]>=high?'high':null
  if(!rail){i++;continue}
  const start=i
  while(i<x.length&&(rail==='low'?x[i]<=low:x[i]>=high))i++
  if(i-start>=minRun){count+=i-start;runs.push({rail,start,endExclusive:i})}
 }
 return {runs,affected:count,fraction:count/x.length}
}
function monitor({values:x,baseline,scale,allowance,limit}){
 let high=0,low=0
 const crossings=[]
 x.forEach((v,i)=>{
  const z=(v-baseline)/scale
  high=Math.max(0,high+z-allowance);low=Math.min(0,low+z+allowance)
  if(high>=limit||low<=-limit){
   crossings.push({index:i,direction:high>=limit?'up':'down',score:high>=limit?high:low})
   high=low=0
  }
 })
 return {crossings,remainingHigh:high,remainingLow:low}
}
const entry=(name,title,description,input,output,example,run)=>({id:'sensor.'+name,title,description,input,output:obj(output),example,run})
export const sensor=[
 entry('read','Read sensor CSV','Parse quoted delimited data, select zero-based columns and diagnose the sample clock. Supply timeColumn in seconds or a sampleRate in Hz. Only selected columns must be numeric.',
 obj({csv:{type:'string',minLength:1,maxLength:1000000},separator:choice('comma','tab','semicolon'),header:flag,channel:col,timeColumn:col,sampleRate:rate},['timeColumn','sampleRate']),
 {values,times,columns:arr({type:'string',maxLength:256},1,32),...timeOutput},
 {csv:'time,force\n0,12\n0.25,16\n0.5,9',separator:'comma',header:true,channel:1,timeColumn:0},parse),
 entry('clock','Check sample timing','Seconds, strictly increasing. Uniform requires every step within 0.1% of the average. Gaps exceed 1.5 times the median interval.',obj({times}),timeOutput,{times:[0,.2,.4,.8,1]},({times})=>timing(times)),
 entry('levels','Measure vibration and signal levels','Population statistics with linearly interpolated percentiles. AC RMS removes the mean. Zero-energy crest factor uses 0 with crestDefined false.',obj({values}),
 {samples:index,mean:real,median:real,p05:real,p95:real,min:real,max:real,rms:real,acRms:real,peakToPeak:real,crestDefined:flag,crestFactor:real},{values:[1,2,5,4,3]},summarize),
 entry('allan','Measure stability over averaging times','Overlapping Allan deviation of uniformly sampled rate measurements for powers-of-two block sizes. Adjacent block averages are compared at every start.',obj({values,sampleRate:rate}),{levels:arr(obj({blockSamples:index,tauSeconds:real,pairs:index,deviation:real}))},{values:[1,3,2,4,1,3,2,4],sampleRate:4},allan),
 entry('rainflow','Count load cycles','Rainflow range and mean counts for a finite non-repeating load record. Open residual ranges count as half cycles. No fatigue life assumption.',obj({values}),{turns:index,cycles:arr(obj({range:real,mean:real,count:real}),0),total:real},{values:[0,4,2,3,0]},rainflow),
 entry('energy','Integrate signed power','Integrate linearly interpolated watts over seconds. Separate positive and negative areas at exact zero crossings and exclude intervals longer than maxGap.',obj({values,times,maxGap:num(1e-9,1e12)}),{deliveredWh:real,returnedWh:real,netWh:real,coveredSeconds:real,excludedSeconds:real},{values:[6,0,-4,7],times:[0,900,1800,7200],maxGap:1800},power),
 entry('triaxial','Combine three synchronized axes','Calculate resultant magnitude, peak and dynamic RMS after removing each axis mean. Axes must share units, rates and alignment.',obj({x:values,y:values,z:values}),{values:arr(real),peak:real,peakIndex:index,vectorRms:real,dynamicRms:real,axisMeans:arr(real,3,3)},{x:[0,3,1],y:[0,4,0],z:[1,0,1]},axes),
 entry('clipping','Find saturation runs','Find runs at or beyond either known instrument rail. Run indexes are zero-based and end-exclusive.',obj({values,low:num(-1e9,1e9),high:num(-1e9,1e9),minRun:int(1,8192)}),{runs:arr(obj({rail:choice('low','high'),start:index,endExclusive:index}),0),affected:index,fraction:real},{values:[0,3,3,1,-3,-3,-3],low:-3,high:3,minRun:2},clipping),
 entry('cusum','Detect persistent shifts','Two-sided tabular CUSUM. Supply a reference baseline and positive scale from stable data. Allowance and alarm limit are standardized. Both sums reset after an alarm.',obj({values,baseline:num(-1e9,1e9),scale:num(1e-9,1e9),allowance:num(0,100),limit:num(.01,1e6)}),{crossings:arr(obj({index,direction:choice('up','down'),score:real}),0),remainingHigh:real,remainingLow:real},{values:[0,1,2,3,4,3,0],baseline:0,scale:1,allowance:.5,limit:5},monitor)
]
