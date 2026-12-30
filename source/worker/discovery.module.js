// All values supplied by the caller. No I/O. Zero-based positions.
const DISCOVERY=__DISCOVERY__;
for(const [k,[desc]] of Object.entries(DISCOVERY))EXEC_ROUTE_DESCRIPTIONS[k]=desc;
function discoveryCompute(name,a){
 const check=ok=>{if(!ok)throw new ExecRefused("Check the example fields, numeric ranges and array dimensions")};
 const num=v=>Number.isFinite(v)&&Math.abs(v)<=1e12;
 const series=v=>Array.isArray(v)&&v.length>0&&v.length<=4096&&v.every(num);
 const sample=DISCOVERY[name][1];
 execFields(a,Object.keys(sample));
 for(const [k,v]of Object.entries(sample)){
  const arg=a[k];
  if(k==='costs'){check(Array.isArray(arg)&&arg.length>0&&arg.length<=1024&&arg.every(r=>series(r)&&r.length===arg[0].length&&r.length<=32));check(arg.length*arg.length*arg[0].length<=4000000);}
  else check(Array.isArray(v)?series(arg):num(arg));
 }
 const x=a.values||a.x||[],n=x.length;
 const sum=xs=>{let s=0,c=0;for(const v of xs){const t=s+v;c+=Math.abs(s)>=Math.abs(v)?(s-t)+v:(v-t)+s;s=t}return s+c},asc=(a,b)=>a-b;
 const median=xs=>{xs.sort(asc);return (xs[Math.floor(xs.length/2)]+xs[Math.floor((xs.length-1)/2)])/2};
 switch(name){
 case 'signal.hampel':{
  const w=a.radius;check(Number.isInteger(w)&&w>0&&w<n&&w<=100&&a.threshold>0);
  const indices=[],values=x.slice();
  x.forEach((v,i)=>{
   const part=x.slice(Math.max(0,i-w),i+w+1),m=median(part),mad=median(part.map(t=>Math.abs(t-m)));
   if(Math.abs(v-m)>a.threshold*1.4826*mad){indices.push(i);values[i]=m}
  });return {values,indices}
 }
 case 'signal.kalman_scalar':{
  const q=a.process_variance,r=a.measurement_variance;check(q>=0&&r>0);
  let p=r,state=x[0];const values=[state],variance=[p];
  for(let i=1;i<n;i++){p+=q;const gain=p/(p+r);state+=gain*(x[i]-state);p=r*gain;values.push(state);variance.push(p)}
  return {values,variance}
 }
 case 'signal.envelope_rms':case 'signal.phase_fold':{
  const w=a.period??a.window;check(Number.isInteger(w)&&w>0&&w<=n);
  if(name==='signal.envelope_rms')check((n-w+1)*w<=4000000);
  if(a.period){const phases=Array.from({length:w},()=>[]);x.forEach((v,i)=>phases[i%w].push(v));return {values:phases.map(v=>sum(v)/v.length)}}
  const values=[];for(let i=w;i<=n;i++){let s=0;for(let j=i-w;j<i;j++)s+=x[j]*x[j];values.push(Math.sqrt(s/w))}
  return {values}
 }
 case 'signal.dtw':{
  const y=a.y;check(n*y.length<=4000000);let d=[0,...y.map(()=>Infinity)];
  for(const v of x){const prior=d;d=[Infinity];for(let j=0;j<y.length;j++)d.push(Math.abs(v-y[j])+Math.min(prior[j],prior[j+1],d[j]))}
  return {distance:d.at(-1)}
 }
 case 'signal.change_points':{
  const p=a.penalty;check(p>0&&n<=1800);
  const dp=[0],before=[-1];
  for(let i=1;i<=n;i++){
   let best=Infinity,start=0,m=0,s=0;const anchor=x[i-1];
   for(let j=i-1;j>=0;j--){
    const v=x[j]-anchor,delta=v-m;m+=delta/(i-j);s+=delta*(v-m);
    const score=dp[j]+(j?p:0)+Math.max(0,s);
    if(score<best){best=score;start=j}
   }
   dp.push(best);before.push(start)
  }
  const indices=[],means=[],errors=[];
  for(let i=n;i>0;i=before[i]){const j=before[i],anchor=x[i-1],shifted=x.slice(j,i).map(v=>v-anchor),mean=sum(shifted)/(i-j);if(j)indices.unshift(j);means.unshift(anchor+mean);errors.unshift(sum(shifted.map(v=>(v-mean)**2)))}
  return {indices,means,cost:sum(errors)+p*indices.length}
 }
 case 'forecast.croston':{
  const alpha=a.alpha;check(alpha>0&&alpha<=1&&x.every(v=>v>=0)&&x.some(v=>v>0));
  let last=-1,size,interval;
  x.forEach((v,i)=>{if(!v)return;if(last<0){size=v;interval=i+1}else{size+=alpha*(v-size);interval+=alpha*(i-last-interval)}last=i});
  return {rate:size/interval,event_size:size,interval}
 }
 case 'stats.isotonic':{
  const b=[],mean=v=>sum(v.slice(0,2))/v[2];
  const combine=(left,right)=>{let s=0,c=0;for(const v of [...left.slice(0,2),...right.slice(0,2)]){const t=s+v;c+=Math.abs(s)>=Math.abs(v)?(s-t)+v:(v-t)+s;s=t}return [s,c,left[2]+right[2]]};
  for(const v of x){b.push([v,0,1]);while(b.length>1){const left=b.at(-2),right=b.at(-1);if(mean(left)<=mean(right))break;b.splice(-2,2,combine(left,right))}}
  return {values:b.flatMap(v=>Array(v[2]).fill(mean(v)))}
 }
 case 'stats.gini':{check(x.every(v=>v>=0)&&x.some(v=>v>0));const v=x.slice().sort(asc);return {gini:sum(v.slice(1).map((t,j)=>(j+1)*(n-j-1)*(t-v[j])))/(n*sum(v))}}
 case 'stats.empirical_cdf':{
  const v=x.slice().sort(asc);return {values:a.queries.map(t=>{let l=0,h=n;while(l<h){const m=(l+h)>>>1;if(v[m]<=t)l=m+1;else h=m}return l/n})}
 }
 case 'optimize.pareto_front':return {indices:a.costs.flatMap((r,i)=>a.costs.some(p=>p.every((t,j)=>t<=r[j])&&p.some((t,j)=>t<r[j]))?[]:[i])};
 case 'data.gap_runs':{
  check(x.every((v,i)=>Number.isInteger(v)&&(!i||v>x[i-1])));
  const gaps=[];let missing=0;
  for(let j=1;j<n;j++)if(x[j]>x[j-1]+1){gaps.push([x[j-1]+1,x[j]-1]);missing+=x[j]-x[j-1]-1}
  return {gaps,missing}
 }
 }
 throw new ExecRefused('Unbound computation')
}
