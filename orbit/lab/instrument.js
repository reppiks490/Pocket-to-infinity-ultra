/* Measurement and calibration. Only finite, fixed families are accepted. */
"use strict";
(()=>{
  const {define,need,group,sum,mean,quantile,finite,integer,label,schema:s}=PocketLab;
  const {dot,sq,norm,range,zero,combine,matvec,leastSquares,criticalT,fTail,
    observations,residualStats,fields,sample,confidence}=PocketNumeric;
  const modelSchema=s.object({lo:s.num(-1e8,1e8),hi:s.num(-1e8,1e8),
    coefficients:s.array(s.num(-1e30,1e30),2,13)});
  modelSchema.description="Chebyshev coefficients from instrument.polynomial, ordered from degree zero, on the range [lo, hi].";
  const example={...sample,degree:2}, args={...fields,degree:s.int(1,12)};
  const grid=s.array(s.num(-1e8,1e8),1,500);
  const natural={lo:0,hi:5,coefficients:[6,5]};
  function span(lo,hi){
    need(hi>lo && hi-lo>1e-12*Math.max(1,Math.abs(hi),Math.abs(lo)),
      "Use a wider range or rescale the measurement axis.");
    return (hi-lo)/2;
  }
  const coord=(x,lo,hi)=>(x-lo)/((hi-lo)/2)-1;
  function basis(t,n) {
    const row=[1,t];
    for(let j=2;j<n;j++)row.push(2*t*row[j-1]-row[j-2]);
    return row.slice(0,n);
  }
  // Clenshaw recurrence on a normalized domain.
  function evaluate(a,t) {
    let b1=0,b2=0;
    for(let k=a.length-1;k>0;k--){
      const u=a[k]+2*t*b1-b2;
      b2=b1;b1=u;
    }
    return a[0]+t*b1-b2;
  }
  function derivative(a) {
    if(a.length<2) return [0];
    const d=zero(a.length-1);
    for(let k=d.length-1;k>=0;k--)d[k]=(d[k+2]??0)+2*(k+1)*a[k+1];
    d[0]/=2;
    return d;
  }
  function fit({x,y,weights,degree}) {
    const p=degree+1,w=observations(x,y,weights,p+1);
    const lo=Math.min(...x),hi=Math.max(...x);
    span(lo,hi);
    need(new Set(x).size>=p,"Use at least degree + 1 distinct levels.");
    const design=x.map(v=>basis(coord(v,lo,hi),p));
    const scaled=design.map((r,i)=>r.map(v=>v*Math.sqrt(w[i])));
    const qr=leastSquares(scaled,y.map((v,i)=>v*Math.sqrt(w[i])));
    const fitted=x.map(v=>evaluate(qr.x,coord(v,lo,hi)));
    const stats=residualStats(y,fitted,w,p);
    return {model:{lo,hi,coefficients:qr.x},degree,p,fitted,design,w,...stats,
      factor:qr.factor,pivot_ratio:qr.pivot_ratio};
  }
  // Expand Chebyshev polynomials in x only for coefficient reports.
  // Prediction, inversion and diagnostics retain the scaled basis.
  function conversion(lo,hi,p) {
    const scale=span(lo,hi),u=-(hi+lo)/(2*scale),v=1/scale;
    const polynomials=[zero(p),zero(p)];
    polynomials[0][0]=1;
    polynomials[1][0]=u;
    polynomials[1][1]=v;
    for(let k=2;k<p;k++){
      const prev=polynomials[k-1];
      polynomials.push(range(p).map(i=>2*(u*prev[i]+(i?v*prev[i-1]:0))-polynomials[k-2][i]));
    }
    return PocketNumeric.transpose(polynomials);
  }
  const modelTypes={model:"object",coefficients:"array",standard_errors:"array",degree:"integer",
    fitted:"array",residuals:"array",df:"integer",sse:"number",sigma:"number",rmse:"number",
    r_squared:["number","null"],pivot_ratio:"number",warnings:"array"};
  function report(f) {
    const {model,degree,fitted,residuals,df,sse,sigma,rmse,r_squared,pivot_ratio}=f;
    const rows=conversion(model.lo,model.hi,f.p);
    const coefficients=matvec(rows,model.coefficients);
    const standard_errors=rows.map(row=>sigma*norm(combine(row,f.factor)));
    const warnings=[];
    if(pivot_ratio>1e6)warnings.push("The scaled design is close to rank deficient.");
    if(degree>=6 || Math.abs((model.hi+model.lo)/(model.hi-model.lo))>8)
      warnings.push("Use the scaled model for prediction. Power coefficients may lose precision when evaluated together.");
    if(sigma<=100*Number.EPSILON*Math.max(...fitted.map(Math.abs),1))
      warnings.push("The residual scale is near numerical resolution. Do not infer zero uncertainty.");
    return {model,degree,coefficients,standard_errors,fitted,residuals,df,sse,sigma,rmse,r_squared,pivot_ratio,warnings};
  }
  define("instrument.polynomial","Fit a weighted polynomial calibration by scaled, pivoted QR. Return a stable model, power coefficients, standard errors and residuals.",
    args,modelTypes,example,a=>report(fit(a)));

  define("instrument.predict","Evaluate a scaled calibration, its local sensitivity and curvature at new levels. Mark and limit extrapolation.",
    {model:modelSchema,levels:grid,allow_extrapolation:s.bool},{rows:"array",extrapolated:"integer"},
    {model:natural,levels:[.2,1.5,3.8,5.2],allow_extrapolation:true},({model,levels,allow_extrapolation})=>{
      const {lo,hi,coefficients:a}=model,scale=span(lo,hi),d=derivative(a),dd=derivative(d);
      const rows=levels.map(level=>{
        const t=coord(level,lo,hi),outside=level<lo || level>hi;
        need(!outside || allow_extrapolation && Math.abs(t)<=1.5,
          "Keep predictions inside the fitted range, or explicitly permit up to 25% extrapolation.");
        return {level,response:evaluate(a,t),slope:evaluate(d,t)/scale,
          curvature:evaluate(dd,t)/(scale*scale),outside};
      });
      return {rows,extrapolated:rows.filter(r=>r.outside).length};
    });
  define("instrument.band","Estimate pointwise Student t intervals for a mean response and a single new reading with unit precision weight.",
    {...args,levels:grid,confidence},{rows:"array",critical_t:"number",df:"integer",confidence:"number",pointwise:"boolean"},
    {...example,levels:[.25,2.5,4.75],confidence:.95},a=>{
      const f=fit(a),{lo,hi,coefficients}=f.model,t=criticalT(a.confidence,f.df);
      const rows=a.levels.map(level=>{
        need(level>=lo && level<=hi,"Intervals are limited to the measured range.");
        const z=coord(level,lo,hi),estimate=evaluate(coefficients,z);
        const scale=norm(combine(basis(z,f.p),f.factor));
        const half=t*f.sigma*scale,forecast=t*f.sigma*Math.hypot(1,scale);
        return {level,estimate,mean_interval:[estimate-half,estimate+half],
          observation_interval:[estimate-forecast,estimate+forecast],mean_se:f.sigma*scale};
      });
      return {rows,critical_t:t,df:f.df,confidence:a.confidence,pointwise:true};
    });

  // Isolate roots by recursively partitioning at all derivative roots.
  // Endpoints and tangencies are evaluated explicitly before sign bisection.
  function roots(a) {
    const scale=Math.max(...a.map(Math.abs));
    if(!scale) return [];
    const eps=scale*2e-12;
    let n=a.length;
    while(n>1 && Math.abs(a[n-1])<=scale*1e-14)n--;
    if(n===1)return [];
    const poly=a.slice(0,n);
    const xs=[-1,...roots(derivative(poly)).filter(t=>t>-1 && t<1),1];
    const out=[];
    function push(x){if(!out.length || x-out.at(-1)>1e-10)out.push(x);}
    for(let i=0;i<xs.length;i++){
      let left=xs[i],right=xs[i+1],fl=evaluate(poly,left);
      if(Math.abs(fl)<=eps)push(left);
      if(i+1===xs.length)break;
      const fr=evaluate(poly,right);
      if(Math.abs(fl)<=eps || Math.abs(fr)<=eps || (fl<0)===(fr<0))continue;
      for(let k=0;k<64;k++) {
        const mid=(left+right)/2,val=evaluate(poly,mid);
        if(mid===left || mid===right)break;
        if(val===0){left=right=mid;break;}
        if((val<0)===(fl<0)){left=mid;fl=val;}
        else right=mid;
      }
      push((left+right)/2);
    }
    return out;
  }
  define("instrument.inverse","Recover input levels for measured responses across every monotone branch. Report ambiguity, tangent roots and out-of-range readings.",
    {model:modelSchema,readings:s.array(s.num(-1e10,1e10),1,256)},
    {readings:"array",turning_levels:"array",response_range:"array",ambiguous:"integer"},
    {model:{lo:-2,hi:2,coefficients:[2,0,2]},readings:[-1,0,1,4]},({model,readings})=>{
      const {lo,hi,coefficients:a}=model,scale=span(lo,hi),d=derivative(a);
      const level=z=>lo+(z+1)*scale;
      const critical=roots(d).filter(z=>z>-1 && z<1);
      const points=[-1,...critical,1].map(z=>evaluate(a,z));
      const response_range=[Math.min(...points),Math.max(...points)];
      need(response_range[1]-response_range[0]>1e-12*Math.max(...points.map(Math.abs),1e-30),
        "The calibration is flat within numerical precision.");
      const rows=readings.map(reading=>{
        const shifted=a.slice();
        shifted[0]-=reading;
        const candidates=roots(shifted).map(z=>{
          const slope=evaluate(d,z)/scale;
          const unstable=Math.abs(slope)*scale<=1e-7*(response_range[1]-response_range[0]);
          return {level:level(z),slope,unstable,absolute_error:Math.abs(evaluate(a,z)-reading)};
        });
        const status=candidates.length>1?"AMBIGUOUS":!candidates.length?"OUT_OF_RANGE":
          candidates[0].unstable?"LOW_SENSITIVITY":"UNIQUE";
        return {reading,status,candidates};
      });
      return {readings:rows,turning_levels:critical.map(level),response_range,
              ambiguous:rows.filter(r=>r.candidates.length>1).length};
    });

  define("instrument.audit","Independently check a proposed calibration against its source measurements. Test scaled normal equations and reproduce weighted error.",
    {...fields,model:modelSchema},{stationary:"boolean",level_span_matches:"boolean",
      relative_gradient:"number",sse:"number",count:"integer"},
    {...sample,model:natural},({x,y,weights,model})=>{
      const {lo,hi,coefficients:b}=model,w=observations(x,y,weights,b.length+1);
      span(lo,hi);
      need(x.every(v=>v>=lo && v<=hi),"All audit levels must lie in the model domain.");
      const design=x.map(v=>basis(coord(v,lo,hi),b.length));
      const errors=design.map((r,i)=>y[i]-dot(r,b));
      const sse=sum(errors.map((v,i)=>w[i]*v*v));
      const size=Math.max(norm(y.map((v,i)=>Math.sqrt(w[i])*v)),Math.sqrt(sse),Number.MIN_VALUE);
      const gradients=b.map((_,j)=>{
        const column=design.map((r,i)=>r[j]*Math.sqrt(w[i]));
        const mag=norm(column);
        need(mag>0,"The measurement design has a zero column.");
        return Math.abs(dot(column,errors.map((v,i)=>v*Math.sqrt(w[i]))))/mag/size;
      });
      const relative_gradient=Math.max(...gradients),level_span_matches=lo===Math.min(...x) && hi===Math.max(...x);
      return {stationary:relative_gradient<=1e-8 && level_span_matches && new Set(x).size>=b.length,
        relative_gradient,level_span_matches,sse,count:x.length};
    });

  define("instrument.influence","Inspect leverage, deleted residuals, externally studentized residuals, Cook distance and predicted residual error for each row.",
    args,{rows:"array",press:["number","null"],leverage_sum:"number",parameters:"integer",
      undefined_deletions:"array",influential_rows:"array"},example,a=>{
      const f=fit(a),n=a.x.length,bad=[],influential=[];
      const precise=f.sigma>1e-13*Math.max(...a.y.map(Math.abs),1e-30);
      const rows=f.design.map((row,i)=>{
        const h=sq(combine(row,f.factor))*f.w[i];
        need(h>=0 && h<=1+1e-7,"Leverage outside numerical bounds.");
        if(1-h<=1e-10) {
          bad.push(i);
          return {row:i,leverage:1,deleted_residual:null,external_t:null,cook:null};
        }
        const e=f.residuals[i],u=Math.sqrt(f.w[i])*e,rem=f.sse-u*u/(1-h);
        const cook=precise?u*u*h/(f.p*f.sigma*f.sigma*(1-h)**2):null;
        if(cook!==null && cook>4/n)influential.push(i);
        return {row:i,leverage:h,deleted_residual:e/(1-h),
          external_t:precise && f.df>1 && rem>1e-12*f.sse?u/Math.sqrt(rem/(f.df-1)*(1-h)):null,cook};
      });
      const leverage_sum=sum(rows.map(x=>x.leverage));
      need(Math.abs(leverage_sum-f.p)<=1e-6,"Leverage sum check failed.");
      return {rows,leverage_sum,parameters:f.p,undefined_deletions:bad,influential_rows:influential,
        press:bad.length?null:sum(rows.map((r,i)=>r.deleted_residual**2*f.w[i]))};
    });

  define("instrument.lack_of_fit","Separate replicate measurement noise from systematic lack of fit at repeated reference levels. Test against pure error when estimable.",
    args,{pure_error:"number",lack_of_fit:"number",pure_df:"integer",lack_df:"integer",
      f:["number","null"],p_upper:["number","null"],levels:"array",status:"string"},example,a=>{
      const {x,y}=a,f=fit(a);
      const levels=[...group(range(x.length),i=>x[i])].map(([level,indices])=>{
        const total=sum(indices.map(i=>f.w[i]));
        const avg=sum(indices.map(i=>y[i]*f.w[i]))/total;
        const noise=sum(indices.map(i=>f.w[i]*(y[i]-avg)**2));
        return {level,n:indices.length,average:avg,pure_error:noise,
          lack_of_fit:total*(avg-f.fitted[indices[0]])**2};
      }).sort((a,b)=>a.level-b.level);
      const pure_error=sum(levels.map(r=>r.pure_error)),lack_of_fit=sum(levels.map(r=>r.lack_of_fit));
      const pure_df=x.length-levels.length,lack_df=levels.length-f.p;
      need(Math.abs(pure_error+lack_of_fit-f.sse)<1e-8*Math.max(f.sse,1e-18*sum(y.map((v,i)=>v*v*f.w[i])),1e-100),
        "Residual decomposition lost precision. Center the readings first.");
      const status=!pure_df?"NO_REPLICATES":!lack_df?"SATURATED":
        pure_error<=1e-25*sum(y.map((v,i)=>v*v*f.w[i]))?"ZERO_PURE_ERROR":"ESTIMATED";
      const F=status==="ESTIMATED"?lack_of_fit/lack_df/(pure_error/pure_df):null;
      return {status,pure_error,lack_of_fit,pure_df,lack_df,f:F,p_upper:F===null?null:fTail(F,lack_df,pure_df),levels};
    });

  define("instrument.level_validation","Select polynomial order by leaving out entire reference levels, preventing repeated readings leaking into validation. Include edge extrapolation errors.",
    {...fields,max_degree:s.int(1,8)},
    {orders:"array",selected:"integer",held_levels:"integer",cases:"integer"}, {...sample,max_degree:3},a=>{
      const {x,y,max_degree}=a,w=observations(x,y,a.weights),all=range(x.length);
      const folds=[...group(all,i=>x[i])].sort(([x],[y])=>x-y);
      need(folds.length>=max_degree+2 && folds.length<=48 && x.length<=512,
        "Use degree + 2 through 48 distinct levels and at most 512 readings.");
      const orders=[];
      for(let degree=1;degree<=max_degree;degree++) {
        const tests=[];
        for(const [level,held] of folds){
          const train=all.filter(i=>x[i]!==level);
          need(train.length>degree+1,"Each held-out fold needs residual degrees of freedom.");
          const f=fit({x:train.map(i=>x[i]),y:train.map(i=>y[i]),weights:train.map(i=>w[i]),degree});
          const {lo,hi,coefficients:b}=f.model,z=coord(level,lo,hi);
          need(Math.abs(z)<=6,"A held level is too far outside its training range.");
          const estimate=evaluate(b,z),weight=sum(held.map(i=>w[i]));
          const sse=sum(held.map(i=>w[i]*(y[i]-estimate)**2));
          tests.push({level,estimate,held_rows:held,sse,rmse:Math.sqrt(sse/weight),outside:Math.abs(z)>1});
        }
        const rmse=Math.sqrt(sum(tests.map(t=>t.sse))/sum(w));
        orders.push({degree,rmse,max_level_rmse:Math.max(...tests.map(t=>t.rmse)),tests});
      }
      const floor=1e-11*Math.max(...y.map(Math.abs),1e-30);
      const selected=orders.reduce((a,b)=>a.rmse<=b.rmse+floor?a:b).degree;
      return {orders,selected,held_levels:folds.length,cases:x.length};
    });

  define("instrument.robust","Fit a Huber calibration with repeated MAD scale estimates and report downweighting of anomalous readings. No rows are discarded.",
    {...args,cutoff:s.num(.5,5)},{model:"object",iterations:"integer",converged:"boolean",
      factors:"array",residuals:"array",downweighted:"array",scale:"number"},
    {...example,y:sample.y.map((v,i)=>i===5?v+8:v),cutoff:1.345},a=>{
      const base=observations(a.x,a.y,a.weights),root=base.map(Math.sqrt);
      need(a.x.length<=512 && a.degree<=6 && a.x.length>=2*(a.degree+1)+1,
        "Use 2 × parameters + 1 through 512 rows and at most degree six.");
      let f=fit(a),factors,scale,converged=false,iterations=0;
      const smallest=1e-12*Math.max(...a.y.map(Math.abs),1e-30);
      for(let k=0;k<60;k++){
        const z=f.residuals.map((v,i)=>v*root[i]),center=quantile(z,.5);
        scale=Math.max(smallest,1.4826022185*quantile(z.map(v=>Math.abs(v-center)),.5));
        factors=z.map(v=>Math.abs(v)<=a.cutoff*scale?1:a.cutoff*scale/Math.abs(v));
        const next=fit({...a,weights:base.map((v,i)=>v*factors[i])});
        const diff=Math.max(...f.fitted.map((v,i)=>Math.abs(v-next.fitted[i])));
        f=next;
        iterations=k+1;
        if(diff<=Math.max(smallest,scale*1e-8)){converged=true;break;}
      }
      return {model:f.model,iterations,converged,factors,residuals:f.residuals,
        downweighted:range(factors.length).filter(i=>factors[i]<.999999),scale};
    });

  define("instrument.deming","Fit a line when both axes have measurement error. Reconstruct latent levels and corrections using the response-to-level error variance ratio.",
    {x:fields.x,y:fields.y,variance_ratio:s.num(1e-10,1e10)},
    {slope:"number",intercept:"number",latent_x:"array",latent_y:"array",weighted_distance:"number"},
    {x:[1.1,1.9,3.1,4.3,4.8],y:[2,3.95,6.2,8.1,9.85],variance_ratio:4},({x,y,variance_ratio:q})=>{
      observations(x,y);
      const mx=mean(x),my=mean(y),u=x.map(v=>v-mx),v=y.map(v=>v-my);
      const xx=sq(u),yy=sq(v),xy=dot(u,v);
      need(xx>0 && yy>0 && Math.abs(xy)>1e-12*Math.sqrt(xx*yy),
        "A finite, unique line requires variation and non-negligible covariance.");
      const diff=yy-q*xx,h=Math.hypot(diff,2*Math.sqrt(q)*xy);
      const slope=diff>=0?(diff+h)/(2*xy):(2*q*xy)/(h-diff);
      const intercept=my-slope*mx;
      const latent_x=x.map((value,i)=>value+slope*(v[i]-slope*u[i])/(q+slope*slope));
      const latent_y=latent_x.map(value=>intercept+slope*value);
      const weighted_distance=sum(x.map((value,i)=>(value-latent_x[i])**2+(y[i]-latent_y[i])**2/q));
      return {slope,intercept,latent_x,latent_y,weighted_distance};
    });

  define("instrument.standard_addition","Estimate a native amount by linear standard addition with a Fieller confidence set. Distinguish disjoint and unbounded uncertainty.",
    {...fields,confidence},{estimate:["number","null"],slope:"number",intercept:"number",confidence:"number",
      set_type:"string",intervals:"array",negative_possible:"boolean"},
    {x:[0,1,2,3,4,5],y:[4.05,5.88,8.14,9.99,11.95,14.03],weights:[],confidence:.95},a=>{
      need(a.x.includes(0) && a.x.every(v=>v>=0),"Include a zero spike and nonnegative added levels.");
      const f=fit({...a,degree:1}),C=conversion(f.model.lo,f.model.hi,2);
      const [intercept,slope]=matvec(C,f.model.coefficients);
      const [u,v]=C.map(r=>combine(r,f.factor)),q=(criticalT(a.confidence,f.df)*f.sigma)**2;
      // (intercept - theta*slope)^2 <= q * Var0(intercept - theta*slope)
      let A=slope*slope-q*sq(v),B=-2*(intercept*slope-q*dot(u,v)),D=intercept*intercept-q*sq(u);
      const scale=Math.max(Math.abs(A),Math.abs(B),Math.abs(D),1e-300);
      A/=scale;B/=scale;D/=scale;
      let set_type,intervals;
      if(Math.abs(A)<1e-15){
        if(Math.abs(B)<1e-15) {
          set_type=D<=0?"ALL":"EMPTY";
          intervals=D<=0?[[null,null]]:[];
        } else {
          set_type="HALF_LINE";
          intervals=B>0?[[null,-D/B]]:[[-D/B,null]];
        }
      } else {
        const disc=B*B-4*A*D;
        if(disc< -1e-14){
          set_type=A<0?"ALL":"EMPTY";
          intervals=A<0?[[null,null]]:[];
        } else {
          const h=-.5*(B+(B>=0?1:-1)*Math.sqrt(Math.max(0,disc)));
          const roots=[h/A,h===0?-B/(2*A):D/h].sort((a,b)=>a-b);
          if(A>0) {set_type="BOUNDED";intervals=[roots];}
          else if(disc<=0){set_type="ALL";intervals=[[null,null]];}
          else {set_type="DISJOINT";intervals=[[null,roots[0]],[roots[1],null]];}
        }
      }
      const estimate=Math.abs(slope)*(f.model.hi-f.model.lo)<=1e-13*Math.max(...a.y.map(Math.abs))?null:intercept/slope;
      return {slope,intercept,estimate,confidence:a.confidence,set_type,intervals,
        negative_possible:intervals.some(([l])=>l===null || l<0)};
    });

  define("instrument.gage_rr","Separate repeatability, operator, operator-by-part and part variance in a balanced crossed measurement study. Show raw and zero-truncated estimates.",
    {measurements:s.array(s.object({part:s.text(),operator:s.text(),value:s.num(-1e9,1e9)}),8,1500)},
    {parts:"integer",operators:"integer",repeats:"integer",anova:"array",components:"array",
      gage_share:["number","null"],distinct_categories:["integer","null"],truncated:"array"},
    {measurements:["A","B","C"].flatMap((part,i)=>["Ada","Em"].flatMap((operator,j)=>
      [-.03,.03].map(d=>({part,operator,value:1+1.5*i+.1*j+.01*i*j+d}))))},({measurements:m})=>{
      need(m.every(x=>label(x.part) && label(x.operator)),"Use clear part and operator labels.");
      const parts=group(m,x=>x.part),ops=group(m,x=>x.operator);
      const cells=group(m,x=>JSON.stringify([x.part,x.operator]));
      const p=parts.size,o=ops.size,r=m.length/(p*o);
      need(p>=2 && o>=2 && cells.size===p*o && integer(r,2,100) && [...cells.values()].every(v=>v.length===r),
        "Use every part with every operator, with the same 2–100 repeats per pair.");
      const avg=rows=>mean(rows.map(x=>x.value)),grand=avg(m);
      const means=g=>new Map([...g].map(([k,v])=>[k,avg(v)]));
      const pm=means(parts),om=means(ops);
      const ssPart=o*r*sum([...pm.values()].map(v=>(v-grand)**2));
      const ssOp=p*r*sum([...om.values()].map(v=>(v-grand)**2));
      let ssInt=0,ssError=0;
      for(const rows of cells.values()){
        const mu=avg(rows);
        ssInt+=r*(mu-pm.get(rows[0].part)-om.get(rows[0].operator)+grand)**2;
        ssError+=sum(rows.map(x=>(x.value-mu)**2));
      }
      const total=sum(m.map(x=>(x.value-grand)**2));
      need(Math.abs(total-ssPart-ssOp-ssInt-ssError)<=1e-7*Math.max(total,1e-100),
        "Rescale the readings for a stable variance decomposition.");
      const anova=[["part",p-1,ssPart],["operator",o-1,ssOp],["interaction",(p-1)*(o-1),ssInt],
        ["repeatability",p*o*(r-1),ssError]].map(([source,df,ss])=>({source,df,ss,ms:ss/df}));
      const [a,b,c,d]=anova.map(x=>x.ms);
      const raw=[(a-c)/(o*r),(b-c)/(p*r),(c-d)/r,d];
      const components=raw.map((value,i)=>({source:anova[i].source,raw:value,variance:Math.max(0,value)}));
      const gage=sum(components.slice(1).map(x=>x.variance)),part=components[0].variance;
      const count=gage>0?Math.max(1,Math.floor(1.41*Math.sqrt(part/gage))):null;
      return {parts:p,operators:o,repeats:r,anova,components,
        gage_share:gage+part?gage/(gage+part):null,distinct_categories:Number.isSafeInteger(count)?count:null,
        truncated:components.filter(x=>x.raw<0).map(x=>x.source)};
    });

  define("instrument.bracket","Correct drifting gain and offset by interpolating pairs of reference checks in time. Withhold samples outside the verified span or across a long gap.",
    {references:s.array(s.object({time:s.num(-1e10,1e10),zero:s.num(-1e9,1e9),span:s.num(-1e9,1e9)}),2,500),
     span_level:s.num(1e-9,1e9),samples:s.array(s.object({time:s.num(-1e10,1e10),reading:s.num(-1e9,1e9)}),1,1500),
     max_gap:s.num(1e-9,1e10)},{samples:"array",corrected:"integer",withheld:"integer",gain_range:"array"},
    {references:[{time:0,zero:.1,span:10.1},{time:60,zero:.2,span:11.2},{time:180,zero:.3,span:12.3}],
     span_level:5,samples:[{time:30,reading:5.4},{time:90,reading:8},{time:181,reading:12}],max_gap:75},
    ({references:r,span_level,samples,max_gap})=>{
      need(r.every((v,i)=>(!i || v.time>r[i-1].time) && v.span-v.zero>1e-12*Math.max(1,Math.abs(v.zero),Math.abs(v.span))),
        "Order references by time with a positive, resolvable response span.");
      const gains=r.map(v=>(v.span-v.zero)/span_level);
      const out=samples.map(({time,reading},row)=>{
        const j=r.findIndex(ref=>ref.time>=time);
        if(j===-1 || time<r[0].time)return {row,status:"UNBRACKETED",value:null};
        const i=r[j].time===time?j:j-1,gap=r[j].time-r[i].time;
        if(gap>max_gap)return {row,status:"GAP_TOO_LONG",value:null,reference_rows:[i,j]};
        const u=gap?(time-r[i].time)/gap:0;
        const zero=r[i].zero*(1-u)+r[j].zero*u,gain=gains[i]*(1-u)+gains[j]*u;
        return {row,status:"CORRECTED",value:(reading-zero)/gain,zero,gain,reference_rows:[i,j]};
      });
      const corrected=out.filter(x=>x.status==="CORRECTED").length;
      return {samples:out,corrected,withheld:out.length-corrected,gain_range:[Math.min(...gains),Math.max(...gains)]};
    });
})();
