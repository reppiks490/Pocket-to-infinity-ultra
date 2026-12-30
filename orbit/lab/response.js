/* Fixed nonlinear experiments. No expressions, eval or caller-supplied callbacks.
 * A model returns the mean, the analytic gradient, and additive components.
 * Neither the optimizer nor the registry contains reference answers.
 */
"use strict";
(()=>{
  const {define,need,by,sum,mean,finite,schema:s,Invalid}=PocketLab;
  const {dot,sq,norm,range,zero,transpose,combine,matvec,clamp,leastSquares,criticalT,
    observations,residualStats,fields,confidence}=PocketNumeric;
  // Fixed operation order on both host engines. A difference of one ulp in
  // a trial residual can change a nonlinear optimizer's last accepted step.
  // Reduce to |r| <= log(2)/2 with a split constant, then evaluate a 16th
  // order Taylor polynomial. Round only at the normal floating point operations.
  function exp(x){
    if(x< -745.1332191019411)return 0;
    if(x>709.782712893384)return Infinity;
    const k=Math.round(x/Math.LN2);
    const r=(x-k*.6931471803691238)-k*1.9082149292705877e-10;
    let v=1;
    for(let j=16;j>=1;j--)v=1+r*v/j;
    if(k===1024)return (2*v)*2**1023;
    if(k< -1022)return v*2**(k+1022)*2**-1022;
    return v*2**k;
  }
  const models={
    saturation:{
      names:["plateau","rate"],formula:"a (1 − exp(−b x))",
      ok:(b,lo)=>b[1]>0 && lo>=0,
      row(x,[a,b]) {
        const z=-Math.expm1(-b*x),m=a*z;
        return [m,[z,a*x*exp(-b*x)],[m]];
      }
    },
    power:{
      names:["scale","exponent"],formula:"a x^b",
      ok:(b,lo)=>lo>0 && Math.abs(b[1])<=100,
      row(x,[a,b]) {
        const logX=Math.log(x),z=exp(b*logX),m=a*z;
        return [m,[z,m*logX],[m]];
      }
    },
    gaussian:{
      names:["area_scale","width","center"],formula:"(a / b) exp(−½ ((x − c) / b)²)",
      ok:b=>b[1]>1e-12,
      row(x,[a,b,c]){
        const u=(x-c)/b,w=exp(-.5*u*u)/b,m=a*w;
        return [m,[w,m*(u*u-1)/b,m*u/b],[m]];
      }
    },
    attenuation:{
      names:["rate","offset","linear"],formula:"exp(−a x) / (b + c x)",
      ok:([a,b,c],lo,hi)=>a>=0 && lo>=0 && Math.min(b+c*lo,b+c*hi)>1e-12,
      row(x,[a,b,c]){
        const d=b+c*x,m=exp(-a*x)/d;
        return [m,[-x*m,-m/d,-x*m/d],[m]];
      }
    },
    triple_decay:{
      names:["a1","rate1","a2","rate2","a3","rate3"],
      formula:"Σ aᵢ exp(−rateᵢ x), increasing rates",
      ok:(b,lo)=>lo>=0 && b[1]>0 && b[3]>b[1] && b[5]>b[3],
      row(x,b) {
        const pieces=[],g=[];
        for(let i=0;i<6;i+=2){
          const w=exp(-b[i+1]*x),v=b[i]*w;
          pieces.push(v);g.push(w,-x*v);
        }
        return [sum(pieces),g,pieces];
      }
    },
    double_peak:{
      names:["base","decay","height1","center1","width1","height2","center2","width2"],
      formula:"base exp(−decay x) + Σ heightᵢ exp(−((x − centerᵢ) / widthᵢ)²)",
      ok:(b,lo)=>lo>=0 && b[1]>0 && b[4]>1e-12 && b[7]>1e-12 && b[3]<b[6],
      row(x,b){
        const z=exp(-b[1]*x),pieces=[b[0]*z],g=[z,-x*b[0]*z];
        for(let j=2;j<8;j+=3){
          const r=b[j+2],u=(x-b[j+1])/r,w=exp(-u*u),v=b[j]*w;
          g.push(w,2*u*v/r,2*u*u*v/r);
          pieces.push(v);
        }
        return [sum(pieces),g,pieces];
      }
    },
    rational_cubic:{
      names:["p0","p1","p2","p3","q1","q2","q3"],
      formula:"(p₀ + p₁ x + p₂ x² + p₃ x³) / (1 + q₁ x + q₂ x² + q₃ x³)",
      ok:(b,lo,hi)=>{
        const A=3*b[6],B=2*b[5],C=b[4],d=B*B-4*A*C;
        let roots=[];
        if(A!==0 && d>=0){
          const z=-.5*(B+(B>=0?1:-1)*Math.sqrt(d));
          roots=[z/A,z?C/z:-B/(2*A)];
        } else if(!A && B)roots=[-C/B];
        const values=[lo,hi,...roots.filter(x=>lo<x && x<hi)].map(x=>1+x*(b[4]+x*(b[5]+x*b[6])));
        return values.every(v=>v>1e-9) || values.every(v=>v< -1e-9);
      },
      row(x,b){
        const k=1/(1+x*(b[4]+x*(b[5]+x*b[6])));
        const m=k*(b[0]+x*(b[1]+x*(b[2]+x*b[3])));
        const u=k*x,v=u*x,w=v*x;
        return [m,[k,u,v,w,-m*u,-m*v,-m*w],[m]];
      }
    },
    logistic:{
      names:["low","high","midpoint","width"],formula:"low + (high − low) / (1 + exp(−(x − midpoint) / width))",
      ok:b=>b[3]>1e-12,
      row(x,[a,b,c,d]){
        const t=(x-c)/d,z=t<0?exp(t)/(1+exp(t)):1/(1+exp(-t));
        const m=a+(b-a)*z,h=-(b-a)*z*(1-z)/d;
        return [m,[1-z,z,h,h*t],[m]];
      }
    }
  };
  const family=s.choose(...Object.keys(models));
  const parameters=s.array(s.num(-1e12,1e12),2,8);
  parameters.description="Parameters in the fixed family order. "+Object.entries(models).map(([k,v])=>k+" ("+v.names.join(", ")+")").join(". ")+".";
  const levels=s.array(s.num(-1e8,1e8),1,600), max_iterations=s.int(1,400);
  const spec={...fields,family,initial:parameters,max_iterations};
  const checking={...fields,family,parameters};
  const data={family:"saturation",x:[0,.25,.5,1,1.5,2,3,4,5,7],y:[.02,1.66,3.23,5.44,6.9,8.01,9.13,9.57,9.76,9.91],weights:[]};
  const trial={...data,initial:[9,.5],max_iterations:120};
  function valid(m,b,lo,hi) {
    return b.length===m.names.length && b.every(t=>finite(t,-1e12,1e12)) && m.ok(b,lo,hi);
  }
  function evaluate(m,b,x,y,w,columns) {
    const jac=[],fit=[],res=[];
    for(let i=0;i<x.length;i++){
      const [v,g]=m.row(x[i],b);
      if(!finite(v,-1e30,1e30) || !g.every(z=>finite(z,-1e40,1e40)))return null;
      const scale=Math.sqrt(w[i]);
      jac.push(columns.map(k=>scale*g[k]));
      res.push((y[i]-v)*scale);
      fit.push(v);
    }
    const cols=transpose(jac),norms=cols.map(norm),rss=sq(res);
    const projection=norms.map((v,k)=>v?Math.abs(dot(cols[k],res))/v:0);
    const orthogonality=rss?Math.max(...projection)/Math.sqrt(rss):0;
    return {jac,fit,res,norms,rss,orthogonality};
  }
  function input(a,b) {
    const {x,y}=a,m=models[a.family],lo=Math.min(...x),hi=Math.max(...x);
    need(valid(m,b,lo,hi),"Check family, parameter order, widths, level range and model domain.");
    const w=observations(x,y,a.weights,b.length+1);
    need(x.length<=600 && new Set(x).size>=b.length,"Use up to 600 observations and one distinct level per parameter.");
    return {m,lo,hi,w};
  }
  // Trust-region steps from the augmented problem [J; sqrt(lambda) D].
  // Never form J'J. Reject domain failures before taking a new step.
  function fit(a,fixed=-1) {
    let b=a.initial.slice();
    const {x,y}=a,{m,lo,hi,w}=input(a,b);
    const cols=range(b.length).filter(k=>k!==fixed),p=cols.length;
    let state=evaluate(m,b,x,y,w,cols);
    need(state,"Response or derivative overflows the model budget.");
    const initial_sse=state.rss;
    let initialization="SUPPLIED";
    // For separable curves, solve the scalar amplitude exactly at a candidate
    // shape. A Gaussian's absolute moments also recover a start far off peak.
    function tryShape(shape,label) {
      if(!valid(m,shape,lo,hi))return;
      const u=x.map((v,i)=>m.row(v,shape)[1][0]*Math.sqrt(w[i]));
      const size=sq(u);
      if(!(size>1e-50) || !Number.isFinite(size))return;
      const test=shape.slice();
      test[0]=dot(u,y.map((v,i)=>v*Math.sqrt(w[i])))/size;
      if(!valid(m,test,lo,hi))return;
      const alt=evaluate(m,test,x,y,w,cols);
      if(alt && alt.rss<state.rss*(1-1e-10) && alt.norms.every(n=>n>1e-32)){
        state=alt;b=test;initialization=label;
      }
    }
    if(fixed<0 && ["saturation","power","gaussian"].includes(a.family)){
      tryShape(b,"AMPLITUDE_PROJECTION");
      if(a.family==="gaussian"){
        const masses=y.map(Math.abs),mass=sum(masses);
        if(mass>0) {
          const center=dot(masses,x)/mass;
          const width=Math.sqrt(sum(x.map((v,i)=>masses[i]*(v-center)**2))/mass);
          tryShape([1,width,center],"SIGNAL_MOMENTS");
        }
      }
    }
    let lambda=1e-3,boost=2,iterations=0,accepted=0,converged=false,reason="ITERATION_LIMIT";
    const scale=Math.max(norm(y.map((v,i)=>v*Math.sqrt(w[i]))),1e-100);
    const progress=[{iteration:0,sse:state.rss}];
    function finished(state) {
      return state.orthogonality<2e-9 || Math.sqrt(state.rss)<scale*2e-15;
    }
    for(let k=0;k<a.max_iterations;k++) {
      if(finished(state)){converged=true;reason="STATIONARY";break;}
      need(state.norms.every(v=>v>1e-32),"A model parameter has negligible sensitivity. Change the initial values.");
      const matrix=state.jac.slice();
      for(let j=0;j<p;j++) {
        const row=zero(p);
        row[j]=Math.sqrt(lambda)*state.norms[j];
        matrix.push(row);
      }
      const {x:delta}=leastSquares(matrix,state.res.concat(zero(p)),{refine:false,factor:false});
      const candidate=b.slice();
      cols.forEach((j,i)=>{candidate[j]+=delta[i];});
      const newState=valid(m,candidate,lo,hi)?evaluate(m,candidate,x,y,w,cols):null;
      const change=matvec(state.jac,delta);
      const predicted=2*dot(change,state.res)-sq(change);
      const reduction=newState?sum(state.res.map((v,i)=>(v-newState.res[i])*(v+newState.res[i]))):-1;
      const ratio=predicted>0?reduction/predicted:-1;
      iterations++;
      const small=norm(change)<=4e-14*scale;
      if(newState && reduction>0 && ratio>1e-5) {
        state=newState;b=candidate;accepted++;
        lambda=clamp(lambda*Math.max(1/3,1-(2*ratio-1)**3),1e-15,1e15);
        boost=2;
        if(accepted<=4 || !(accepted%10))progress.push({iteration:iterations,sse:state.rss});
      } else {
        lambda*=boost;boost=Math.min(1e6,boost*2);
      }
      if(finished(state)){converged=true;reason="STATIONARY";break;}
      if(small && (state.orthogonality<=5e-7 ||
          state.orthogonality*Math.sqrt(state.rss)<=5e-14*scale)) {
        converged=true;reason="NUMERICAL_RESOLUTION";break;
      }
      if(lambda>1e14){reason="NO_IMPROVEMENT";break;}
    }
    if(progress.at(-1).iteration!==iterations)progress.push({iteration:iterations,sse:state.rss});
    const qr=leastSquares(state.jac,state.res);
    const stats=residualStats(y,state.fit,w,p);
    return {m,b,w,state,qr,stats,iterations,accepted,converged,reason,progress,initialization,initial_sse};
  }
  function report(out) {
    const {m,b,state,stats,qr,iterations,accepted,converged,reason,progress}=out;
    const {sse,df,sigma,r_squared,rmse,residuals}=stats;
    return {parameters:b,names:m.names,formula:m.formula,fitted:state.fit,residuals,
      standard_errors:converged?qr.factor.map(v=>sigma*norm(v)):null,
      sse,df,sigma,r_squared,rmse,orthogonality:state.orthogonality,pivot_ratio:qr.pivot_ratio,
      iterations,accepted,converged,reason,progress,initialization:out.initialization,initial_sse:out.initial_sse};
  }
  define("response.fit","Fit a nonlinear response with a damped, scaled QR solver and analytic Jacobian. Reports convergence, uncertainty, residuals and accepted steps.",
    spec,{parameters:"array",names:"array",formula:"string",fitted:"array",residuals:"array",
      standard_errors:["array","null"],sse:"number",df:"integer",sigma:"number",r_squared:["number","null"],
      rmse:"number",orthogonality:"number",pivot_ratio:"number",iterations:"integer",accepted:"integer",
      converged:"boolean",reason:"string",progress:"array",initialization:"string",initial_sse:"number"},trial,a=>report(fit(a)));

  define("response.components","Evaluate a model, separate its constituent signals and compute local sensitivities to each parameter at the supplied levels.",
    {family,parameters,levels},{names:"array",formula:"string",rows:"array"},
    {family:"double_peak",parameters:[10,.05,20,5,2,15,10,3],levels:[0,2,4,6,8,10,12]},
    ({family,parameters:b,levels})=>{
      const m=models[family];
      need(valid(m,b,Math.min(...levels),Math.max(...levels)),"Model parameters or domain invalid.");
      const rows=levels.map(x=>{
        const [estimate,gradient,components]=m.row(x,b);
        need(finite(estimate,-1e30,1e30),"Rescale inputs or change parameters.");
        return {level:x,estimate,gradient,components};
      });
      return {names:m.names,formula:m.formula,rows};
    });

  // A separate finite-difference normal-equation check does not rely on the
  // optimizer's analytic Jacobian, its success flag or its iteration history.
  function inspect(a) {
    const b=a.parameters,{m,lo,hi,w}=input(a,b),{x,y}=a;
    const fitted=x.map(v=>m.row(v,b)[0]);
    need(fitted.every(v=>finite(v,-1e30,1e30)),"Response exceeds the supported range.");
    const weighted=y.map((v,i)=>(v-fitted[i])*Math.sqrt(w[i]));
    const size=norm(y.map((v,i)=>v*Math.sqrt(w[i]))),err=norm(weighted);
    const columns=b.map((value,k)=>{
      let h=5e-6*Math.max(1e-4,Math.abs(value));
      for(let j=0;j<16;j++){
        const plus=b.slice(),minus=b.slice();
        plus[k]+=h;minus[k]-=h;
        if(valid(m,plus,lo,hi) && valid(m,minus,lo,hi)){
          const col=x.map((v,i)=>(m.row(v,plus)[0]-m.row(v,minus)[0])*Math.sqrt(w[i])/(2*h));
          if(col.every(Number.isFinite) && norm(col)>0)return col;
        }
        h*=.25;
      }
      need(false,"No stable two-sided parameter perturbation. Check the boundary and scales.");
    });
    const discrepancy=Math.max(...columns.map(col=>Math.abs(dot(col,weighted))/norm(col)));
    const relative_gradient=discrepancy/Math.max(err,1e-7*size,1e-100);
    const qr=leastSquares(transpose(columns),weighted,{refine:false,factor:false});
    const sse=sum(y.map((v,i)=>w[i]*(v-fitted[i])**2));
    let runs=0,last=0;
    for(const r of weighted)if(r!==0){
      if(Math.sign(r)!==last)runs++;
      last=Math.sign(r);
    }
    const dw=sse?sum(weighted.slice(1).map((v,i)=>(v-weighted[i])**2))/sse:null;
    return {stationary:relative_gradient<=2e-5,relative_gradient,numerical_pivot_ratio:qr.pivot_ratio,
      sse,sign_runs:runs,durbin_watson:dw,count:x.length};
  }
  const measured=fit(trial).b,audited={...data,parameters:measured};
  define("response.audit","Independently recompute nonlinear residuals and test stationarity with central differences. Inspect sign runs and serial correlation in input order.",
    checking,{stationary:"boolean",relative_gradient:"number",numerical_pivot_ratio:"number",
      sse:"number",sign_runs:"integer",durbin_watson:["number","null"],count:"integer"},audited,inspect);
  function local(a) {
    const {m,w,lo,hi}=input(a,a.parameters);
    need(inspect(a).stationary,"Fit and check the model before computing local uncertainty.");
    const state=evaluate(m,a.parameters,a.x,a.y,w,range(m.names.length));
    need(state,"Model exceeds numerical limits.");
    const qr=leastSquares(state.jac,state.res);
    const df=a.x.length-m.names.length;
    const sigma=Math.sqrt(state.rss/df);
    return {m,w,lo,hi,state,qr,df,sigma};
  }
  define("response.band","Estimate local linearized mean and observation intervals for a checked nonlinear fit, with parameter correlations and an instability warning.",
    {...checking,levels,confidence},{rows:"array",correlation:"array",critical_t:"number",df:"integer",
      linearized:"boolean",high_correlation:"boolean"},
    {...audited,confidence:.95,levels:[.25,1,2,4]},a=>{
      const {m,lo,hi,qr,df,sigma}=local(a);
      const critical_t=criticalT(a.confidence,df);
      const rows=a.levels.map(level=>{
        need(level>=lo && level<=hi,"Only interpolate within the experiment.");
        const [estimate,gradient]=m.row(level,a.parameters);
        const u=norm(combine(gradient,qr.factor));
        const half=critical_t*sigma*u,prediction=critical_t*sigma*Math.hypot(1,u);
        return {level,estimate,mean_se:sigma*u,mean_interval:[estimate-half,estimate+half],
          observation_interval:[estimate-prediction,estimate+prediction]};
      });
      const correlation=qr.factor.map((u,i)=>qr.factor.map((v,j)=>i===j?1:clamp(dot(u,v)/(norm(u)*norm(v)),-1,1)));
      return {rows,critical_t,df,correlation,linearized:true,
        high_correlation:correlation.some((r,i)=>r.some((v,j)=>i!==j && Math.abs(v)>.98))};
    });
  define("response.next_levels","Choose distinct follow-up readings by sequential local D-optimal design. Account for information gained at each selection before choosing another.",
    {...checking,candidates:levels,count:s.int(1,32)},
    {selected:"array",log_determinant_gain:"number",volume_ratio:"number",conditional:"boolean"},
    {...audited,candidates:[.05,.2,.4,.6,.9,1.2,2,3,5,7,9],count:3},a=>{
      const {m,qr,lo,hi}=local(a);
      need(a.count<=a.candidates.length && new Set(a.candidates).size===a.candidates.length,
        "Supply at least the requested number of distinct candidate levels.");
      const lower=Math.min(...a.candidates,lo),upper=Math.max(...a.candidates,hi);
      need(lower>=lo-(hi-lo)*.5 && upper<=hi+(hi-lo)*.5 && valid(m,a.parameters,lower,upper),
        "Candidate levels exceed the local design range or the model has a singularity.");
      const candidates=a.candidates.map(level=>{
        const [estimate,gradient]=m.row(level,a.parameters);
        const vector=combine(gradient,qr.factor);
        need(vector.every(v=>finite(v,-1e5,1e5)),"Candidate is too far from the identifiable region.");
        return {level,estimate,vector};
      });
      // Work in the whitened parameter space. A rank-one square-root update
      // applies (I + vv')^(-1/2) to every remaining candidate.
      const selected=[];
      let log_determinant_gain=0;
      for(let i=0;i<a.count;i++){
        const winner=candidates.reduce((u,v)=>sq(u.vector)>=sq(v.vector)?u:v);
        const {level,estimate,vector}=winner;
        const h=sq(vector),gain=Math.log1p(h);
        need(h>1e-18,"Remaining candidates add negligible information.");
        selected.push({level,estimate,log_gain:gain,extrapolated:level<lo || level>hi});
        log_determinant_gain+=gain;
        candidates.splice(candidates.indexOf(winner),1);
        const t=Math.sqrt(1+h);
        for(const u of candidates) {
          const k=dot(u.vector,vector)/(t*(t+1));
          u.vector=u.vector.map((v,j)=>v-k*vector[j]);
        }
      }
      return {selected,log_determinant_gain,volume_ratio:exp(-log_determinant_gain/2),conditional:true};
    });

  define("response.profile","Refit nuisance parameters while fixing one parameter on a grid. Trace the residual cost surface and flag points inside the approximate F threshold.",
    {...checking,parameter:s.int(0,7),values:s.array(s.num(-1e12,1e12),2,32),confidence},
    {parameter:"string",reference_sse:"number",threshold:"number",points:"array",unresolved:"integer"},
    {...audited,parameter:1,values:[.65,.75,.8,.85,.95],confidence:.95},a=>{
      const {m,df,state}=local(a),k=a.parameter;
      need(k<a.parameters.length && new Set(a.values).size===a.values.length && a.values.length*a.x.length<=6000,
        "Choose a parameter and a distinct grid with at most 6,000 level-by-grid cells.");
      const threshold=state.rss*(1+criticalT(a.confidence,df)**2/df);
      const points=a.values.slice().sort((x,y)=>x-y).map(value=>{
        const initial=a.parameters.slice();
        initial[k]=value;
        try{
          const r=fit({...a,initial,max_iterations:100},k);
          if(r.converged)return {value,status:"ESTIMATED",sse:r.stats.sse,inside:r.stats.sse<=threshold,parameters:r.b};
        } catch(e) {if(!(e instanceof Invalid))throw e;}
        return {value,status:"UNRESOLVED",sse:null,inside:null,parameters:null};
      });
      return {parameter:m.names[k],reference_sse:state.rss,threshold,points,
        unresolved:points.filter(p=>p.inside===null).length};
    });

  const seeds=s.array(s.object({family,initial:parameters}),2,10);
  define("response.compare","Compare independently converged model families on identical observations by corrected Akaike information, including noise scale in the parameter count.",
    {...fields,candidates:seeds},{ranking:"array",rejected:"array",preferred:["string","null"],complete:"boolean"},
    {x:data.x.slice(1),y:data.y.slice(1),weights:[],candidates:[{family:"saturation",initial:[9,.4]},
      {family:"power",initial:[4,.6]},{family:"logistic",initial:[1,10,1,.8]}]},a=>{
      need(new Set(a.candidates.map(c=>c.family)).size===a.candidates.length && a.candidates.length*a.x.length<=2000,
        "Choose distinct families with up to 2,000 family-by-level cells.");
      const ranking=[],rejected=[];
      observations(a.x,a.y,a.weights);
      for(const c of a.candidates) {
        const n=a.x.length,k=models[c.family].names.length+1;
        if(n<=k+1){rejected.push({family:c.family,reason:"INSUFFICIENT_DF"});continue;}
        try{
          const r=fit({...a,...c,max_iterations:200});
          if(!r.converged || !inspect({...a,...c,parameters:r.b}).stationary){
            rejected.push({family:c.family,reason:"UNCONFIRMED_FIT"});continue;
          }
          const sse=r.stats.sse;
          if(sse<=1e-25*sum(a.y.map((v,i)=>v*v*r.w[i]))){
            rejected.push({family:c.family,reason:"UNRESOLVED_NOISE"});continue;
          }
          const aicc=n*Math.log(sse/n)+2*k+2*k*(k+1)/(n-k-1);
          ranking.push({family:c.family,sse,parameters:r.b,aicc});
        } catch(e) {
          if(!(e instanceof Invalid))throw e;
          rejected.push({family:c.family,reason:"INVALID_OR_UNIDENTIFIABLE"});
        }
      }
      ranking.sort((a,b)=>a.aicc-b.aicc || by(a.family,b.family));
      const total=sum(ranking.map(r=>exp((ranking[0].aicc-r.aicc)/2)));
      for(const r of ranking){
        r.delta=r.aicc-ranking[0].aicc;
        r.weight=exp(-r.delta/2)/total;
      }
      return {ranking,rejected,preferred:ranking.length>=2?ranking[0].family:null,complete:!rejected.length};
    });
})();
