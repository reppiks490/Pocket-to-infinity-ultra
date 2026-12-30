// Local evaluation of ordered observations. No data acquisition, advice or actions.
import {kit,record,number,integer,list,choice,nullable,real,count,requireInput as need,sum,mean} from '../schema.mjs'
const value=number(-1e9,1e9), seq=(n=1,max=10000)=>list(value,n,max)
const prob=number(0,1), positive=number(.000001,1), range=n=>Array.from({length:n},(_,i)=>i)
const ys=[20,23,19,22,25,28,24,27,31,30,29,34]
const pair={actual:seq(),predicted:seq()}
const sample={actual:[12,17,19,20],predicted:[10,19,19,19]}
function aligned(...cols){need(cols.every(c=>c.length===cols[0].length),'Use equal-length, chronologically aligned columns')}
const deltas=(actual,predicted)=>actual.map((v,i)=>v-predicted[i])
const sq=x=>x*x
const flatten=xs=>xs.flatMap(x=>x)
export function register(add){
 const tool=kit(add,'validation','Pocket ULTRA • offline evaluation')
 tool('rolling','Backtest forecasts at rolling origins with a gap and fixed horizon',
  {values:seq(4),initial:integer(2,9999),horizon:integer(1,200),gap:integer(0,1000),stride:integer(1,1000),
   model:choice('last','drift','mean','seasonal'),'period?':integer(1,9999)},
  {origins:list(count),targets:list(count),actual:seq(),predicted:list(real)},
  {values:ys,initial:5,horizon:2,gap:1,stride:2,model:'drift'},
  ({values:x,initial,horizon,gap,stride,model,period})=>{
   const origins=[],targets=[],actual=[],predicted=[]
   const prefix=[0]
   for(const v of x)prefix.push(prefix.at(-1)+v)
   for(let t=initial;t+gap+horizon<=x.length;t+=stride){
    for(let h=gap+1;h<=gap+horizon;h++){
     const p=model==='mean'?prefix[t]/t:model==='last'?x[t-1]:
      model==='drift'?x[t-1]+(x[t-1]-x[0])*h/(t-1):x[t-period+(h-1)%period]
     origins.push(t-1);targets.push(t+h-1);actual.push(x[t+h-1]);predicted.push(p)
    }
   }
   return {origins,targets,actual,predicted}
  },{validate({values,initial,gap,horizon,stride,model,period}){
   const n=1+Math.floor((values.length-initial-horizon-gap)/stride)
   need(n>0&&n*horizon<=4096,'Require 1–4096 forecast pairs')
   need(model==='seasonal'?period<=initial:period===undefined,'Only seasonal forecasts require a period within the first training window')
  },description:'Index 0 is the first observation. Every forecast uses only values through its origin. Repeated targets at different origins count separately.'})
 tool('point','Measure point forecast accuracy, bias and absolute percentage of total volume',
  pair,{mae:real,rmse:real,bias:real,wape:nullable(real),errors:list(real,1,10000)},sample,
  ({actual,predicted})=>{
   const errors=deltas(actual,predicted),total=sum(actual.map(Math.abs)),abs=errors.map(Math.abs)
   return {errors,mae:mean(abs),rmse:Math.sqrt(mean(errors.map(sq))),bias:mean(errors),wape:total?sum(abs)/total:null}
  },{validate:({actual,predicted})=>aligned(actual,predicted),description:'Errors are actual minus prediction. WAPE is a fraction, undefined for all-zero actuals.'})
 tool('paired','Compare paired forecast losses with a Bartlett HAC standard error',
  {actual:seq(3),a:seq(3),b:seq(3),lags:integer(0,200),loss:choice('absolute','squared')},
  {meanDifference:real,standardError:real,normal95:list(real,2,2),n:count},
  {actual:sample.actual,a:sample.predicted,b:[13,15,20,18],lags:1,loss:'absolute'},
  ({actual,a,b,lags,loss})=>{
   const f=loss==='absolute'?Math.abs:sq
   const d=actual.map((v,i)=>f(v-a[i])-f(v-b[i])),n=d.length,m=mean(d),u=d.map(v=>v-m)
   let variance=sum(u.map(sq))
   for(let k=1;k<=lags;k++){
    let s=0
    for(let i=k;i<n;i++)s+=u[i]*u[i-k]
    variance+=2*(1-k/(lags+1))*s
   }
   const se=Math.sqrt(Math.max(0,variance))/n
   return {meanDifference:m,standardError:se,normal95:[m-1.959963985*se,m+1.959963985*se],n}
  },{validate:({actual,a,b,lags})=>{aligned(actual,a,b);need(lags<actual.length,'Too many lags')},
   description:'Negative A-minus-B loss favors A. Large-sample normal interval assumes a stationary paired loss series and an appropriate lag bandwidth.'})
 tool('conformal','Calibrate symmetric prediction bands using held-out absolute residuals',
  {errors:seq(),future:seq(),coverage:number(.01,.9999)},
  {rank:count,radius:real,lower:list(real,1,10000),upper:list(real,1,10000)},
  {errors:[-1,2,-1,1,0,2,-3,4,-2],future:[23,25],coverage:.8},
  ({errors,future,coverage})=>{
   const rank=Math.ceil((errors.length+1)*coverage)
   const radius=errors.map(Math.abs).sort((a,b)=>a-b)[rank-1]
   return {rank,radius,lower:future.map(v=>v-radius),upper:future.map(v=>v+radius)}
  },{validate:({errors,coverage})=>need(Math.ceil((errors.length+1)*coverage)<=errors.length,'Need more calibration residuals at this coverage'),
    description:'Split conformal order statistic, finite only with enough separate held-out residuals. Exchangeability is required for nominal marginal coverage. Temporal dependence can violate it.'})
 tool('interval','Score prediction intervals for misses, empirical coverage and sharpness',
  {actual:seq(),lower:seq(),upper:seq(),coverage:number(.01,.9999)},
  {coverage:real,meanWidth:real,meanIntervalScore:real,below:count,above:count},
  {actual:[2,4,6],lower:[1,3,2],upper:[3,5,5],coverage:.8},
  ({actual,lower,upper,coverage})=>{
   const widths=upper.map((v,i)=>v-lower[i]),e=actual.map((x,i)=>Math.max(lower[i]-x,0,x-upper[i]))
   const above=actual.filter((x,i)=>x>upper[i]).length,below=actual.filter((x,i)=>x<lower[i]).length
   return {coverage:1-(above+below)/actual.length,meanWidth:mean(widths),meanIntervalScore:mean(widths)+2*mean(e)/(1-coverage),above,below}
  },{validate:({actual,lower,upper})=>{aligned(actual,lower,upper);need(lower.every((x,i)=>x<=upper[i]),'Reversed interval')}})
 tool('reliability','Bin event probabilities and compare observed frequencies with the Brier score',
  {events:list(integer(0,1),1,10000),probabilities:list(prob,1,10000),bins:integer(2,50)},
  {brier:real,absoluteCalibrationError:real,bins:list(record({bin:count,n:count,predicted:real,observed:real}))},
  {events:[0,1,1,1],probabilities:[.1,.5,.8,1],bins:4},
  ({events,probabilities,bins})=>{
   const groups=range(bins).map(bin=>({bin,n:0,predicted:0,observed:0}))
   probabilities.forEach((p,i)=>{const g=groups[Math.min(bins-1,Math.floor(p*bins))];g.n++;g.predicted+=p;g.observed+=events[i]})
   const error=sum(groups.map(g=>Math.abs(g.predicted-g.observed)))/events.length
   return {brier:mean(deltas(events,probabilities).map(sq)),absoluteCalibrationError:error,
    bins:groups.filter(g=>g.n).map(g=>({...g,predicted:g.predicted/g.n,observed:g.observed/g.n}))}
  },{validate:({events,probabilities})=>aligned(events,probabilities)})
 tool('purge','Construct forward-only training folds without overlapping event windows',
  {windows:list(list(integer(0,1e12),2,2),3,2000),first:integer(1,1999),width:integer(1,2000),gap:integer(0,1e10)},
  {folds:list(record({train:list(count),excluded:list(count,0),test:list(count)}),1,64)},
  {windows:[[0,1],[1,5],[3,4],[5,7],[7,9],[9,12]],first:3,width:2,gap:0},
  ({windows,first,width,gap})=>{
   const folds=[]
   for(let start=first;start<windows.length;start+=width){
    const train=[],excluded=[]
    for(let j=0;j<start;j++)(windows[j][1]+gap<windows[start][0]?train:excluded).push(j)
    need(train.length,'A test fold has no eligible earlier training data')
    folds.push({train,excluded,test:range(Math.min(width,windows.length-start)).map(i=>start+i)})
   }
   return {folds}
  },{validate:({windows:w,first,width})=>{
   need(first<w.length&&Math.ceil((w.length-first)/width)<=64,'Use 1–64 test folds')
   need(w.every(([a,b],i)=>a<=b&&(!i||w[i-1][0]<=a)),'Sort closed intervals by start')
  },description:'Each [start,end] event includes both endpoints. Earlier training labels must end strictly before test start minus gap. Times and gap use the same integer units.'})
 tool('segments','Find exact least-squares change points subject to a minimum run length',
  {values:seq(2,1200),minLength:integer(1,600),penalty:number(0,1e18)},
  {loss:real,changes:list(count,0),runs:list(record({start:count,endExclusive:count,level:real,sse:real}))},
  {values:[2,2,3,3,9,8,9,9],minLength:2,penalty:4},
  ({values:x,minLength,penalty})=>{
   // Incremental Welford updates avoid subtracting squared large prefix sums.
   const n=x.length,cost=Array(n+1).fill(Infinity),last=[]
   cost[0]=0
   for(let end=minLength;end<=n;end++){
    let avg=0,sse=0
    for(let j=end-1;j>=0;j--){
     const d=x[j]-avg;avg+=d/(end-j);sse+=d*(x[j]-avg)
     if(end-j<minLength)continue
     const q=cost[j]+sse+(j?penalty:0)
     if(q<cost[end]){cost[end]=q;last[end]={start:j,endExclusive:end,level:avg,sse}}
    }
   }
   const runs=[]
   for(let i=n;i>0;i=last[i].start)runs.push(last[i])
   runs.reverse()
   return {loss:cost[n],changes:runs.slice(1).map(r=>r.start),runs}
  },{validate:({values,minLength})=>need(minLength<=values.length,'No valid segment'),
    description:'Minimize within-segment squared errors plus penalty per change. Retrospective segmentation uses the full sample and must not be used as a forward signal.'})
 tool('intermittent','Estimate sparse demand with the Syntetos–Boylan correction to Croston smoothing',
  {units:list(integer(0,1e9),2,10000),alpha:positive},
  {forecast:real,smoothedSize:real,smoothedGap:real,arrivals:count},
  {units:[0,4,0,0,6,0,3],alpha:.2},
  ({units,alpha})=>{
   let last=-1,size=0,gap=0,arrivals=0
   units.forEach((x,i)=>{if(x){
    size=arrivals?size+alpha*(x-size):x
    gap=arrivals?gap+alpha*(i-last-gap):i+1
    last=i;arrivals++
   }})
   return {forecast:(1-alpha/2)*size/gap,smoothedSize:size,smoothedGap:gap,arrivals}
  },{validate:({units})=>need(units.some(x=>x>0),'Require at least one nonzero arrival')})
 tool('quantiles','Evaluate quantile forecasts for pinball loss and quantile crossing',
  {actual:seq(1,1000),levels:list(number(.0001,.9999),1,40),forecasts:list(seq(1,40),1,1000)},
  {meanLoss:real,byLevel:list(real),crossingRows:list(count,0)},
  {actual:[12,14],levels:[.1,.5,.9],forecasts:[[10,12,14],[12,13,17]]},
  ({actual,levels,forecasts})=>{
   const byLevel=levels.map((p,k)=>mean(actual.map((x,i)=>{const r=x-forecasts[i][k];return r>=0?p*r:(p-1)*r})))
   return {meanLoss:mean(byLevel),byLevel,crossingRows:flatten(forecasts.map((row,i)=>row.some((v,j)=>j&&v<row[j-1])?[i]:[]))}
  },{validate:({actual,levels,forecasts})=>{
   aligned(actual,forecasts);need(levels.every((x,i)=>!i||x>levels[i-1])&&forecasts.every(r=>r.length===levels.length),'Use one ordered forecast column per unique increasing probability')
  }})
}
