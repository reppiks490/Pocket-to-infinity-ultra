function meridianSensorCompute(route,a,need){
 const num=(x,lo,hi)=>{need(typeof x==='number'&&Number.isFinite(x)&&x>=lo&&x<=hi);return x};
 const int=(x,lo,hi)=>{need(Number.isSafeInteger(x)&&x>=lo&&x<=hi);return x};
 const seq=(v,lo,hi)=>{need(Array.isArray(v)&&v.length>=2&&v.length<=1024);return v.map(x=>num(x,lo,hi))};
 const times=v=>{const t=seq(v,-1e9,1e9);need(t.every((x,i)=>!i||x-t[i-1]>=1e-6));return t};
 const requireTimes=t=>need(t.every((v,i)=>!i||v>t[i-1]));
 const sum=a=>a.reduce((s,v)=>s+v,0);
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
function summarize({values:x}){
 const n=x.length,avg=x[0]+sum(x.map(v=>v-x[0]))/n,sorted=[...x].sort((a,b)=>a-b)
 const at=p=>{const i=(n-1)*p,j=Math.floor(i);return sorted[j]+(i-j)*(sorted[Math.ceil(i)]-sorted[j])}
 const rms=Math.sqrt(sum(x.map(v=>v*v))/n),peak=Math.max(...x.map(Math.abs))
 const acRms=Math.sqrt(sum(x.map(v=>(v-avg)**2))/n)
 return {samples:n,mean:avg,median:at(.5),p05:at(.05),p95:at(.95),min:sorted[0],max:sorted.at(-1),rms,acRms,peakToPeak:sorted.at(-1)-sorted[0],crestDefined:rms>0,crestFactor:rms?peak/rms:0}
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
 if(route==='sensor.clock')return timing(times(a.times));
 if(route==='sensor.levels')return summarize({values:seq(a.values,-1e6,1e6)});
 if(route==='sensor.energy')return power({values:seq(a.values,-1e6,1e6),times:times(a.times),maxGap:num(a.maxGap,1e-6,2e9)});
 if(route==='sensor.clipping')return clipping({values:seq(a.values,-1e6,1e6),low:num(a.low,-1e6,1e6),high:num(a.high,-1e6,1e6),minRun:int(a.minRun,1,1024)});
 need(false);
}
const FIELDS={'sensor.clock':['times'],'sensor.levels':['values'],'sensor.energy':['values','times','maxGap'],'sensor.clipping':['values','low','high','minRun']};
export function execute(route,a){
 const need=x=>{if(!x)throw Error('Invalid bounded numerical observation input')};
 need(Object.hasOwn(FIELDS,route)&&a&&typeof a==='object'&&!Array.isArray(a)&&Object.keys(a).length===FIELDS[route].length&&FIELDS[route].every(k=>Object.hasOwn(a,k)));
 return meridianSensorCompute(route,a,need);
}
