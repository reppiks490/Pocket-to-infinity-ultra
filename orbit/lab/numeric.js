/* Numerical routines for small experimental models. No external math library.
 * Dense designs are bounded to a few dozen columns by their callers.
 */
"use strict";
globalThis.PocketNumeric=(()=>{
  const {sum,mean,need}=PocketLab;
  const dot=(a,b)=>sum(a.map((v,i)=>v*b[i]));
  const sq=a=>dot(a,a);
  const norm=a=>Math.hypot(...a);
  const range=n=>Array.from({length:n},(_,i)=>i);
  const zero=n=>Array(n).fill(0);
  const transpose=a=>a[0].map((_,i)=>a.map(row=>row[i]));
  const combine=(row,B)=>B[0].map((_,j)=>sum(row.map((v,i)=>v*B[i][j])));
  const matvec=(a,x)=>a.map(row=>dot(row,x));
  const clamp=(x,lo,hi)=>Math.max(lo,Math.min(hi,x));

  /* Column-equilibrated Householder QR with pivoting and a residual refinement.
   * factor*factor' is the unscaled covariance, in the caller's column order.
   * Compute a linear contrast's standard error via norm(contrast*factor).
   */
  function leastSquares(a,b,{refine=true,factor=true}={}) {
    const n=a.length,p=a[0].length;
    need(n>=p && p>0 && p<=48 && n<=5000 && b.length===n && a.every(r=>r.length===p),
      "Check the dimensions of the measurement design.");
    const columns=transpose(a),scales=columns.map(norm);
    need(scales.every(x=>x>0 && Number.isFinite(x)),"A model parameter is not identifiable.");
    for(let j=0;j<p;j++) for(let i=0;i<n;i++) columns[j][i]/=scales[j];
    const order=range(p),reflectors=[];
    function reflect(v,k,u) {
      let t=0,c=0;
      for(let i=k;i<n;i++) {
        const delta=v[i]*u[i-k]-c,next=t+delta;
        c=(next-t)-delta;
        t=next;
      }
      for(let i=k;i<n;i++) v[i]-=2*t*u[i-k];
    }
    for(let k=0;k<p;k++) {
      let j=k,big=-1;
      for(let t=k;t<p;t++){
        let score=0;
        for(let i=k;i<n;i++) score+=columns[t][i]**2;
        if(score>big){j=t;big=score;}
      }
      [columns[k],columns[j]]=[columns[j],columns[k]];
      [order[k],order[j]]=[order[j],order[k]];
      const u=columns[k].slice(k),signed=norm(u)*(u[0]>=0?1:-1);
      need(Math.abs(signed)>64*Number.EPSILON*Math.max(n,p),
        "The measurements cannot distinguish these parameters. Vary the inputs or reduce the model.");
      u[0]+=signed;
      const scale=norm(u);
      for(let i=0;i<u.length;i++) u[i]/=scale;
      reflectors.push(u);
      columns[k][k]=-signed;
      for(let t=k+1;t<p;t++) reflect(columns[t],k,u);
    }
    function back(y) {
      const z=zero(p),x=zero(p);
      for(let i=p-1;i>=0;i--) {
        const terms=[y[i]];
        for(let j=i+1;j<p;j++) terms.push(-columns[j][i]*z[j]);
        z[i]=sum(terms)/columns[i][i];
        x[order[i]]=z[i]/scales[order[i]];
      }
      return x;
    }
    function solve(y) {
      const v=y.slice();
      for(let k=0;k<p;k++) reflect(v,k,reflectors[k]);
      return back(v);
    }
    const x=solve(b);
    if(refine) {
      const d=solve(a.map((r,i)=>sum([b[i],...r.map((v,j)=>-v*x[j])])));
      for(let i=0;i<p;i++) x[i]+=d[i];
    }
    need(x.every(Number.isFinite),"Ill-conditioned solution.");
    const out={x,pivot_ratio:Math.max(...range(p).map(j=>1/Math.abs(columns[j][j])))};
    if(factor) out.factor=transpose(range(p).map(k=>{
      const col=zero(p);
      col[k]=1;
      return back(col);
    }));
    return out;
  }

  // Positive arguments only. Recurrence, then Stirling's expansion at x>=12.
  function logGamma(x) {
    need(x>0 && Number.isFinite(x));
    let extra=0;
    while(x<12){extra-=Math.log(x);x++;}
    const u=1/(x*x);
    return extra+(x-.5)*Math.log(x)-x+.5*Math.log(2*Math.PI)+
      (1/12+u*(-1/360+u*(1/1260+u*(-1/1680+u*(1/1188-u*691/360360)))))/x;
  }
  // Modified Lentz continued fraction, choosing the shorter tail.
  function betaCDF(x,a,b) {
    need(a>0 && b>0 && x>=0 && x<=1);
    if(x===0 || x===1) return x;
    const small=v=>Math.abs(v)<1e-290?(v<0?-1:1)*1e-290:v;
    const swap=x>(a+1)/(a+b+2);
    if(swap){[a,b]=[b,a];x=1-x;}
    const front=Math.exp(logGamma(a+b)-logGamma(a)-logGamma(b)+a*Math.log(x)+b*Math.log1p(-x))/a;
    let c=1,d=1/small(1-(a+b)*x/(a+1)),h=d;
    for(let i=1;i<=512;i++){
      const twice=2*i;
      let delta;
      for(const ratio of [i*(b-i)*x/((a+twice-1)*(a+twice)),
        -(a+i)*(a+b+i)*x/((a+twice)*(a+twice+1))]) {
        d=1/small(1+ratio*d);
        c=small(1+ratio/c);
        delta=d*c;
        h*=delta;
      }
      if(Math.abs(delta-1)<2e-14) return clamp(swap?1-front*h:front*h,0,1);
    }
    need(false,"The probability calculation did not converge.");
  }
  function criticalT(confidence,df) {
    need(confidence>=.5 && confidence<=.9999 && df>=1 && df<=50000);
    let lo=0,hi=1;
    const tail=t=>betaCDF(df/(df+t*t),df/2,.5);
    while(tail(hi)>1-confidence) hi*=2;
    for(let i=0;i<56;i++){
      const mid=(lo+hi)/2;
      if(tail(mid)>1-confidence)lo=mid;
      else hi=mid;
    }
    return (lo+hi)/2;
  }
  const fTail=(f,df1,df2)=>betaCDF(df2/(df2+df1*f),df2/2,df1/2);
  function observations(x,y,weights=[],min=3) {
    need(x.length===y.length && x.length>=min,"Pair every reading with one input and provide enough rows.");
    need(!weights.length || weights.length===x.length,"Provide one precision weight per row or an empty list.");
    return weights.length?weights:x.map(()=>1);
  }
  function residualStats(y,fit,w,p) {
    const n=y.length,df=n-p,residuals=y.map((v,i)=>v-fit[i]);
    const average=dot(w,y)/sum(w),total=sum(w.map((v,i)=>v*(y[i]-average)**2));
    const sse=sum(residuals.map((v,i)=>w[i]*v*v));
    const sigma=Math.sqrt(sse/df);
    return {df,sse,sigma,r_squared:total>0?1-sse/total:null,
      rmse:Math.sqrt(sse/sum(w)),residuals};
  }
  const s=PocketLab.schema, xs=s.array(s.num(-1e8,1e8),3,1500),
        ys=s.array(s.num(-1e10,1e10),3,1500),ws=s.array(s.num(1e-6,1e6),0,1500);
  ws.description="Positive relative precision weights, or an empty array for equal weighting.";
  const sample={x:[0,0,1,1,2,2,3,3,4,4,5,5],
    y:[1.02,.96,2.91,3.08,5.12,4.94,6.96,7.14,8.95,9.08,10.89,10.97],weights:[]};
  const fields={x:xs,y:ys,weights:ws},confidence=s.num(.5,.9999);
  return Object.freeze({dot,sq,norm,range,zero,transpose,combine,matvec,clamp,leastSquares,
    logGamma,betaCDF,criticalT,fTail,observations,residualStats,fields,sample,confidence});
})();
