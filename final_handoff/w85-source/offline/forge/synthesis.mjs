// Statistical kernels for independent effect estimates on a common additive scale.
import {requireInput as need,sum} from './schema.mjs'
export const square=x=>x*x
export const Z=1.959963984540054
export const interval=(center,se,cut=Z)=>[center-cut*se,center+cut*se]
export const dot=(a,b)=>sum(a.map((x,i)=>x*b[i]))
// All shapes are half-integers, so the gamma recurrence suffices.
function lg(a){
 let y=0
 while(a>1){a-=1;y+=Math.log(a)}
 return a===.5?y+Math.log(Math.PI)/2:y
}
const clamp=p=>Math.min(1,Math.max(0,p))
const guard=x=>Math.abs(x)>1e-240?x:1e-240
// Upper incomplete gamma by series near 0 and Lentz fraction in the tail.
export function chi(q,df){
 const x=q/2,a=df/2
 if(x===0)return 1
 const scale=Math.exp(a*Math.log(x)-x-lg(a))
 if(x<a+1){
  let t=1/a,s=t
  for(let k=1;k<=512;k++){
   t*=x/(a+k);s+=t
   if(t<2e-15*s)return clamp(1-s*scale)
  }
 }else{
  let b=x+1-a,c=1e240,d=1/b,h=d
  for(let k=1;k<=512;k++){
   const v=k*(a-k)
   b+=2;c=guard(b+v/c);d=1/guard(b+v*d)
   h*=c*d
   if(Math.abs(c*d-1)<2e-15)return clamp(h*scale)
  }
 }
 need(false,'Chi-square tail did not converge')
}
// Regularized incomplete beta for two-sided Student t tails.
function beta(x,a,b){
 if(x===0||x===1)return x
 if(x>(a+1)/(a+b+2))return clamp(1-betaFraction(1-x,b,a))
 return betaFraction(x,a,b)
}
function betaFraction(x,a,b){
 const s=Math.exp(lg(a+b)-lg(a)-lg(b)+a*Math.log(x)+b*Math.log1p(-x))/a
 let c=1,d=1/guard(1-(a+b)*x/(a+1)),h=d
 for(let k=1;k<=512;k++){
  const r=a+2*k
  const first=k*(b-k)*x/((r-1)*r),second=-(a+k)*(a+b+k)*x/(r*(r+1))
  c=guard(1+first/c);d=1/guard(1+first*d);h*=d*c
  c=guard(1+second/c);d=1/guard(1+second*d);h*=d*c
  if(Math.abs(c*d-1)<2e-15)return clamp(s*h)
 }
 need(false,'Student tail did not converge')
}
export const student=(t,df)=>Math.abs(t)<1 ?
  clamp(1-beta(square(t)/(df+square(t)),.5,df/2)):beta(df/(df+square(t)),df/2,.5)
export const normalTail=z=>.5*chi(square(z),1)
// Invert a positive decreasing statistic within a known bracket.
export function solve(f,target,hi){
 if(f(0)<=target)return 0
 need(f(hi)<=target,'Could not bracket estimate')
 let lo=0
 for(let i=0;i<112;i++){
  const mid=(lo+hi)/2
  if(f(mid)>target)lo=mid
  else hi=mid
 }
 return (lo+hi)/2
}
export const tCut=df=>solve(x=>student(x,df),.05,14)
export function weighted(rows,tau2=0){
 const w=rows.map(r=>1/(square(r.se)+tau2)),total=sum(w)
 // Center at the most precise observation so a low-weight outlier cannot
 // dominate the rounding error of a group of precise near-zero estimates.
 const pivot=rows[w.indexOf(Math.max(...w))].effect
 const value=pivot+sum(rows.map((r,i)=>w[i]*(r.effect-pivot)))/total
 const q=sum(rows.map((r,i)=>w[i]*square(r.effect-value)))
 return {value,se:1/Math.sqrt(total),q,weights:w.map(a=>a/total)}
}
export function varianceRoot(rows,target){
 const ss=sum(rows.map(r=>square(r.effect-rows[0].effect)))
 return solve(t=>weighted(rows,t).q,target,2*ss/target)
}
export function fit(x,y,w){
 const n=x.length,df=n-2,total=sum(w)
 const center=dot(x,w)/total,mean=dot(y,w)/total
 const dx=x.map(a=>a-center),sxx=dot(w,dx.map(square))
 need(sxx>1e-24*total*Math.max(1,...x.map(square)),'Moderator or precision must vary across studies')
 const slope=dot(w,dx.map((v,i)=>v*(y[i]-mean)))/sxx
 const intercept=mean-center*slope
 const q=dot(w,dx.map((v,i)=>square(y[i]-mean-slope*v)))
 return {q,df,intercept,slope,slopeVar:1/sxx,interceptVar:1/total+square(center)/sxx}
}
// Positive definite systems only. Refuse nearly singular designs and disconnected networks.
export function factor(A){
 const n=A.length,L=A.map(r=>r.map(()=>0)),max=Math.max(...A.map((r,i)=>r[i]))
 for(let i=0;i<n;i++)for(let j=0;j<=i;j++){
  let v=A[i][j]
  for(let k=0;k<j;k++)v-=L[i][k]*L[j][k]
  if(i===j){
   need(v>1e-11*max,'Disconnected comparison network or ill-conditioned positive definite matrix')
   L[i][i]=Math.sqrt(v)
  }else L[i][j]=v/L[j][j]
 }
 return b=>{
  const x=b.slice()
  for(let i=0;i<n;i++){
   for(let j=0;j<i;j++)x[i]-=L[i][j]*x[j]
   x[i]/=L[i][i]
  }
  for(let i=n-1;i>=0;i--){
   for(let j=i+1;j<n;j++)x[i]-=L[j][i]*x[j]
   x[i]/=L[i][i]
  }
  const error=Math.max(...A.map((r,i)=>Math.abs(dot(r,x)-b[i])))
  need(error<=1e-6*Math.max(1,...b.map(Math.abs)),'Linear system residual too large')
  return x
 }
}
// Comparison effect is always the value at 'to' minus the value at 'from'.
export function network(rows,reference){
 const nodes=[...new Set(rows.flatMap(r=>[r.from,r.to]))]
 need(nodes.length<=20&&nodes.includes(reference),'Expected a named reference in a connected network of up to 20 options')
 const other=nodes.filter(x=>x!==reference)
 const design=(from,to)=>other.map(v=>Number(v===to)-Number(v===from))
 const X=rows.map(r=>design(r.from,r.to)),w=rows.map(r=>1/square(r.se))
 const XT=other.map((_,j)=>X.map((r,i)=>w[i]*r[j]))
 const solveNormal=factor(XT.map(row=>other.map((_,j)=>dot(row,X.map(x=>x[j])))))
 const estimates=solveNormal(XT.map(row=>dot(row,rows.map(r=>r.effect))))
 const q=dot(w,X.map((row,i)=>square(rows[i].effect-dot(row,estimates))))
 const names=[reference,...other],df=rows.length-other.length,comparisons=[]
 for(let i=0;i<names.length;i++)for(let j=i+1;j<names.length;j++){
  const from=names[i],to=names[j],x=design(from,to)
  const effect=dot(x,estimates),se=Math.sqrt(dot(x,solveNormal(x)))
  comparisons.push({from,to,effect,se,ci95:interval(effect,se)})
 }
 return {comparisons,q,df,p:df?chi(q,df):null}
}
