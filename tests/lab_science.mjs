/* End-to-end numerical, property and refusal tests. No scientific packages. */
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import "../orbit/lab/core.js";
import "../orbit/lab/numeric.js";
import "../orbit/lab/instrument.js";
import "../orbit/lab/response.js";
import "../orbit/lab/device.js";
const {run,Invalid,list}=PocketLab;
const {leastSquares,criticalT,fTail,betaCDF}=PocketNumeric;
const examples=new Map(list().map(d=>[d.name,d.example]));
const call=(name,overrides={})=>run(name,{...examples.get(name),...overrides});
const approx=(a,b,eps=1e-9)=>assert.ok(Math.abs(a-b)<=eps*Math.max(1,Math.abs(b)),a+" ≠ "+b);
const load=path=>JSON.parse(readFileSync(new URL(path,import.meta.url)));
const measurements=load("../orbit/reference/nist-measurements.json");
let refusals=0;
function refuse(fn){assert.throws(fn,Invalid);refusals++;}
assert.equal(examples.size,20);
for(const [name,value] of examples) {
  const args=structuredClone(value),out=run(name,args);
  assert.deepEqual(args,value);
  assert.deepEqual(run(name,args),out);
  refuse(()=>run(name,{...args,guess:true}));
  refuse(()=>run(name,{}));
  refuse(()=>run(name,{...args,[Object.keys(args)[0]]:null}));
}
let rng=40451;
const random=()=>((rng=(Math.imul(1664525,rng)+1013904223)>>>0)/4294967296);
for(let n=1;n<=8;n++)for(let test=0;test<15;test++) {
  const coeff=Array.from({length:n},()=>random()*4-2);
  const A=Array.from({length:3*n+1},()=>coeff.map(()=>random()-.5));
  const y=A.map(row=>row.reduce((s,v,i)=>s+v*coeff[i],0));
  const {x,factor}=leastSquares(A,y);
  x.forEach((v,i)=>approx(v,coeff[i],1e-10));
  // Verify (A' A) factor factor' equals the identity by a separate loop.
  for(let i=0;i<n;i++)for(let j=0;j<n;j++){
    let z=0;
    for(let k=0;k<n;k++){
      const G=A.reduce((s,row)=>s+row[i]*row[k],0);
      const V=factor[k].reduce((s,v,q)=>s+v*factor[j][q],0);
      z+=G*V;
    }
    approx(z,i===j?1:0,1e-9);
  }
}
refuse(()=>leastSquares([[2,4],[3,6]],[2,3]));
for(const [df,confidence,t] of [[1,.95,12.7062047361747],[10,.95,2.22813885196494],
  [30,.99,2.74999565356703],[120,.95,1.97993040505278]])approx(criticalT(confidence,df),t,1e-10);
approx(fTail(1,3,3),.5);
approx(fTail(3,2,4),.16);
for(let i=1;i<100;i++) {
  const x=i/100;
  approx(betaCDF(x,.5,.5),2*Math.asin(Math.sqrt(x))/Math.PI,1e-11);
  approx(betaCDF(x,2,3),6*x*x-8*x**3+3*x**4,1e-11);
}

const poly="instrument.", resp="response.";
let exponentialChecks=0,maximumScaledExpError=0;
for(let batch=0;batch<16;batch++){
  const levels=Array.from({length:256},(_,i)=>(batch*256+i)*748/4095);
  const rows=call(resp+"components",{family:"attenuation",parameters:[1,1,0],levels}).rows;
  for(const {level,estimate} of rows){
    const reference=Math.exp(-level);
    const scaled=Math.abs(estimate-reference)/Math.max(reference,2**-1022);
    assert.ok(scaled<8e-16);
    maximumScaledExpError=Math.max(maximumScaledExpError,scaled);
    exponentialChecks++;
  }
}
const inv=call(poly+"inverse");
assert.deepEqual(inv.readings.map(v=>v.status),["OUT_OF_RANGE","LOW_SENSITIVITY","AMBIGUOUS","AMBIGUOUS"]);
assert.deepEqual(inv.readings[2].candidates.map(c=>c.level),[-1,1]);
for(let i=1;i<=12;i++){
  const coefficients=Array(i+1).fill(0);coefficients[i]=1;
  const q=call(poly+"inverse",{model:{lo:-1,hi:1,coefficients},readings:[0]});
  const roots=q.readings[0].candidates;
  assert.equal(roots.length,i);
  roots.forEach(({level},j)=>approx(level,-Math.cos((2*j+1)*Math.PI/(2*i)),1e-10));
}
refuse(()=>call(poly+"inverse",{model:{lo:0,hi:1,coefficients:[1,0]}}));
refuse(()=>call(poly+"predict",{levels:[5.01],allow_extrapolation:false}));
refuse(()=>call(poly+"predict",{levels:[7],allow_extrapolation:true}));
refuse(()=>call(poly+"polynomial",{degree:6}));
refuse(()=>call(poly+"polynomial",{weights:[1]}));
refuse(()=>call(poly+"polynomial",{x:Array(12).fill(1)}));
refuse(()=>call(poly+"standard_addition",{x:[1,2,3,4,5,6]}));
assert.equal(call(poly+"standard_addition").set_type,"BOUNDED");
assert.ok(["DISJOINT","ALL"].includes(call(poly+"standard_addition",{y:[2,3,2,3,2,3]}).set_type));
assert.equal(call(poly+"level_validation",{y:[1,1,3,3,5,5,7,7,9,9,11,11]}).selected,1);
const selection=call(poly+"level_validation");
assert.equal(selection.selected,selection.orders.reduce((a,b)=>a.rmse<b.rmse?a:b).degree);
for(const order of selection.orders)for(const test of order.tests)
  assert.equal(test.held_rows.length,2);
const robust=call(poly+"robust");
assert.equal(robust.converged,true);
assert.ok(robust.factors[5]<.05);
const bracket=call(poly+"bracket");
approx(bracket.samples[0].value,2.5);
assert.deepEqual(bracket.samples.map(i=>i.status),["CORRECTED","GAP_TOO_LONG","UNBRACKETED"]);
const gage=call(poly+"gage_rr");
approx(gage.components.at(-1).variance,.0018);
assert.equal(gage.anova.reduce((s,r)=>s+r.df,0),11);
refuse(()=>call(poly+"gage_rr",{measurements:examples.get(poly+"gage_rr").measurements.slice(1)}));
const deming=call(poly+"deming"),a=examples.get(poly+"deming");
const reverse=call(poly+"deming",{x:a.y,y:a.x,variance_ratio:1/a.variance_ratio});
approx(reverse.slope*deming.slope,1);
approx(reverse.intercept+deming.intercept*reverse.slope,0);
const simulated=call(poly+"polynomial");
assert.ok(call(poly+"audit",{model:simulated.model}).stationary);
const tampered=structuredClone(simulated.model);
tampered.coefficients[1]+=.1;
assert.equal(call(poly+"audit",{model:tampered}).stationary,false);
let influenceTests=0;
for(let test=0;test<15;test++) {
  const x=Array.from({length:10},(_,i)=>i);
  const y=x.map(v=>v*v+.5*random()),weights=x.map(()=>.1+random()*4);
  const summary=call(poly+"influence",{x,y,weights});
  const without=(xs,i)=>xs.filter((_,j)=>j!==i);
  for(let i=0;i<x.length;i++){
    const f=call(poly+"polynomial",{x:without(x,i),y:without(y,i),weights:without(weights,i)});
    const estimate=f.coefficients.reduce((s,c,j)=>s+c*x[i]**j,0);
    approx(summary.rows[i].deleted_residual,y[i]-estimate,1e-8);
    influenceTests++;
  }
  assert.equal(call(poly+"lack_of_fit",{x,y,weights}).status,"NO_REPLICATES");
}
const high=call(poly+"influence",{x:[0,0,0,1,1,2],y:[0,1,0,1,2,3]});
assert.deepEqual(high.undefined_deletions,[5]);
assert.equal(high.press,null);
assert.equal(call(resp+"fit",{max_iterations:1}).converged,false);
assert.equal(call(resp+"audit",{parameters:[8,.5]}).stationary,false);
refuse(()=>call(resp+"fit",{initial:[1,-1]}));
refuse(()=>call(resp+"band",{parameters:[8,.5]}));
refuse(()=>call(resp+"components",{family:"rational_cubic",parameters:[1,2,3,4,-2,0,0],levels:[0,1]}));
refuse(()=>call(resp+"components",{family:"triple_decay",parameters:[1,1,2,1,3,3]}));
const profile=call(resp+"profile");
assert.ok(profile.points.some(p=>p.inside===false));
assert.ok(profile.points.some(p=>p.inside===true));
assert.equal(profile.unresolved,0);
const next=call(resp+"next_levels");
assert.equal(new Set(next.selected.map(v=>v.level)).size,3);
assert.ok(next.volume_ratio>0 && next.volume_ratio<1);
assert.equal(call(resp+"compare").preferred,"saturation");
const candidate=examples.get(resp+"next_levels");
let gram=[0,0,0];
const gradient=x=>[1-Math.exp(-x*candidate.parameters[1]),
  x*candidate.parameters[0]*Math.exp(-x*candidate.parameters[1])];
function add(g,x) {
  const [a,b]=gradient(x);
  return [g[0]+a*a,g[1]+a*b,g[2]+b*b];
}
const det=g=>g[0]*g[2]-g[1]*g[1];
for(const x of candidate.x)gram=add(gram,x);
let levels=candidate.candidates.slice();
for(const step of next.selected){
  const best=levels.reduce((a,b)=>det(add(gram,a))>=det(add(gram,b))?a:b);
  assert.equal(step.level,best);
  const updated=add(gram,best);
  approx(step.log_gain,Math.log(det(updated)/det(gram)));
  gram=updated;
  levels=levels.filter(x=>x!==best);
}
const reports=[];
let derivatives=0;
for(const data of measurements) {
  const {x,y,certified:c,id,degree,family}=data,weights=[];
  for(const [index,initial] of (data.starts??[null]).entries()){
    const out=degree?run(poly+"polynomial",{x,y,degree,weights}):
      run(resp+"fit",{x,y,family,initial,weights,max_iterations:400});
    const b=out.parameters??out.coefficients;
    const audit=degree?run(poly+"audit",{x,y,weights,model:out.model}):
      run(resp+"audit",{x,y,weights,family,parameters:b});
    assert.equal(audit.stationary,true,id);
    if(!degree) {
      assert.ok(out.converged,id);
      assert.ok(out.progress.every(({sse},i,a)=>!i || sse<=a[i-1].sse*(1+1e-13)),id);
      const levels=[...x].sort((a,b)=>a-b).filter((_,i)=>i%Math.max(1,Math.floor(x.length/6))===0);
      const values=parameters=>run(resp+"components",{family,parameters,levels}).rows;
      const target=values(b);
      for(let k=0;k<b.length;k++){
        const u=b.slice(),v=b.slice(),h=1e-6*Math.max(1e-6,Math.abs(b[k]));
        u[k]+=h;v[k]-=h;
        const plus=values(u),minus=values(v);
        target.forEach(({gradient},j)=>{
          approx((plus[j].estimate-minus[j].estimate)/(2*h),gradient[k],1e-5);
          derivatives++;
        });
      }
    }
    const maxRel=(a,b)=>Math.max(...a.map((v,i)=>Math.abs(v/b[i]-1)));
    const delta=maxRel(b,c.parameters);
    assert.ok(delta<1e-6,id+" parameter comparison "+delta);
    const residualRatio=c.sse?Math.abs(out.sse/c.sse-1):null;
    const errors=c.sse?maxRel(out.standard_errors,c.standard_errors):null;
    if(c.sse){
      const nearZero=c.sse<1e-22;
      assert.ok(residualRatio<(nearZero?.005:1e-6),id);
      assert.ok(errors<(nearZero?.003:1e-5),id+" SE "+errors);
    } else {
      assert.ok(out.sse<1e-14 && Math.max(...out.standard_errors)<1e-8);
    }
    reports.push({id,start:initial?index+1:null,method:out.initialization??"PIVOTED_QR",
      parameters:b,max_parameter_relative_error:delta,sse:out.sse,sse_relative_error:residualRatio,
      max_standard_error_relative_error:errors,independently_stationary:audit.stationary,
      iterations:out.iterations??null});
  }
}
assert.equal(reports.length,30);
for(const name of ["calibration-curve","calibration-unknown","nonlinear-response"]) {
  const flow=load("../examples/orbit-"+name+".json");
  const result=PocketDevice.execute(flow);
  assert.equal(result.status,"EXECUTED");
  assert.equal(result.result.audit.stationary,true);
  if(flow.inputs.max_iterations){
    flow.inputs.max_iterations=1;
    refuse(()=>PocketDevice.execute(flow));
  }
}
console.log(JSON.stringify({routes:examples.size,refusals,weighted_deletion_oracles:influenceTests,
  qr_covariance_oracles:120,derivative_comparisons:derivatives,seed:40451,nist_datasets:measurements.length,
  exponential_checks:exponentialChecks,maximum_scaled_exp_error:maximumScaledExpError,
  nist_observations:measurements.reduce((s,r)=>s+r.x.length,0),fit_checks:reports.length,
  max_parameter_relative_error:Math.max(...reports.map(r=>r.max_parameter_relative_error)),reports},null,2));
