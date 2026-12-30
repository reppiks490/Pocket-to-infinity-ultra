class ExecRefused extends Error {}
// Fixed local inference schemas and handlers. No user-supplied schema or external actions.
const W82_INFERENCE=(()=>{
const specs=[{"name":"infer.mean_interval","description":"Estimate a normal population mean from an independent sample with a Student t confidence interval and one-sample test.","inputSchema":{"type":"object","properties":{"values":{"type":"array","items":{"type":"number","minimum":-1000000000.0,"maximum":1000000000.0},"minItems":2,"maxItems":512},"null_mean":{"type":"number","minimum":-1000000000000.0,"maximum":1000000000000.0},"confidence":{"type":"number","minimum":0.001,"maximum":0.999999}},"required":["values","null_mean","confidence"],"additionalProperties":false},"outputSchema":{"type":"object","properties":{"mean":{"type":"number"},"standard_error":{"type":"number"},"df":{"type":"integer"},"t":{"type":"number"},"p_value":{"type":"number"},"lower":{"type":"number"},"upper":{"type":"number"}},"required":["mean","standard_error","df","t","p_value","lower","upper"],"additionalProperties":false},"example":{"values":[8,9,10,11,12],"null_mean":10,"confidence":0.95}},{"name":"infer.pooled_proportions","description":"Test equality of two independent proportions with a pooled normal score and low-expected-count warning.","inputSchema":{"type":"object","properties":{"count_a":{"type":"integer","minimum":0,"maximum":10000000},"size_a":{"type":"integer","minimum":1,"maximum":10000000},"count_b":{"type":"integer","minimum":0,"maximum":10000000},"size_b":{"type":"integer","minimum":1,"maximum":10000000}},"required":["count_a","size_a","count_b","size_b"],"additionalProperties":false},"outputSchema":{"type":"object","properties":{"rate_a":{"type":"number"},"rate_b":{"type":"number"},"difference":{"type":"number"},"pooled":{"type":"number"},"z":{"type":"number"},"p_value":{"type":"number"},"small_counts":{"type":"boolean"}},"required":["rate_a","rate_b","difference","pooled","z","p_value","small_counts"],"additionalProperties":false},"example":{"count_a":20,"size_a":100,"count_b":30,"size_b":100}},{"name":"infer.binomial_exact","description":"Perform an exact two-sided binomial test by summing outcomes no more probable than the observed count under a fixed null.","inputSchema":{"type":"object","properties":{"trials":{"type":"integer","minimum":1,"maximum":5000},"successes":{"type":"integer","minimum":0,"maximum":5000},"null_probability":{"type":"number","minimum":1e-09,"maximum":0.999999999}},"required":["trials","successes","null_probability"],"additionalProperties":false},"outputSchema":{"type":"object","properties":{"p_value":{"type":"number"},"null_mass":{"type":"number"},"included_outcomes":{"type":"integer"},"observed_rate":{"type":"number"}},"required":["p_value","null_mass","included_outcomes","observed_rate"],"additionalProperties":false},"example":{"trials":10,"successes":2,"null_probability":0.5}},{"name":"infer.poisson_rate","description":"Estimate a constant event rate per exposure with equal-tail exact Garwood confidence limits, including zero observed events.","inputSchema":{"type":"object","properties":{"events":{"type":"integer","minimum":0,"maximum":24000},"exposure":{"type":"number","minimum":1e-12,"maximum":1000000000000.0},"confidence":{"type":"number","minimum":0.001,"maximum":0.999999}},"required":["events","exposure","confidence"],"additionalProperties":false},"outputSchema":{"type":"object","properties":{"estimate":{"type":"number"},"lower":{"type":"number"},"upper":{"type":"number"}},"required":["estimate","lower","upper"],"additionalProperties":false},"example":{"events":0,"exposure":20,"confidence":0.95}},{"name":"infer.goodness_of_fit","description":"Compare observed category counts with a specified multinomial distribution, allowing degrees of freedom for fitted parameters.","inputSchema":{"type":"object","properties":{"counts":{"type":"array","items":{"type":"integer","minimum":0,"maximum":10000000},"minItems":2,"maxItems":100},"expected_proportions":{"type":"array","items":{"type":"number","minimum":1e-12,"maximum":1},"minItems":2,"maxItems":100},"fitted_parameters":{"type":"integer","minimum":0,"maximum":98}},"required":["counts","expected_proportions","fitted_parameters"],"additionalProperties":false},"outputSchema":{"type":"object","properties":{"statistic":{"type":"number"},"df":{"type":"integer"},"p_value":{"type":"number"},"expected":{"type":"array","items":{"type":"number"}},"contributions":{"type":"array","items":{"type":"number"}},"small_expected":{"type":"integer"}},"required":["statistic","df","p_value","expected","contributions","small_expected"],"additionalProperties":false},"example":{"counts":[15,25,20],"expected_proportions":[0.3333333333333333,0.3333333333333333,0.3333333333333333],"fitted_parameters":0}},{"name":"infer.independence","description":"Test association in a contingency table with Pearson chi-square, adjusted standardized residuals and a sparse-cell warning.","inputSchema":{"type":"object","properties":{"table":{"type":"array","items":{"type":"array","items":{"type":"integer","minimum":0,"maximum":10000000},"minItems":2,"maxItems":40},"minItems":2,"maxItems":40}},"required":["table"],"additionalProperties":false},"outputSchema":{"type":"object","properties":{"statistic":{"type":"number"},"df":{"type":"integer"},"p_value":{"type":"number"},"expected":{"type":"array"},"adjusted_residuals":{"type":"array"},"sparse":{"type":"boolean"},"total":{"type":"integer"}},"required":["statistic","df","p_value","expected","adjusted_residuals","sparse","total"],"additionalProperties":false},"example":{"table":[[10,20],[20,10]]}},{"name":"infer.jarque_bera","description":"Check sample skew and excess kurtosis for departure from normality with an asymptotic Jarque\u2013Bera test and small-sample caution.","inputSchema":{"type":"object","properties":{"values":{"type":"array","items":{"type":"number","minimum":-1000000000000.0,"maximum":1000000000000.0},"minItems":4,"maxItems":3000}},"required":["values"],"additionalProperties":false},"outputSchema":{"type":"object","properties":{"skew":{"type":"number"},"excess_kurtosis":{"type":"number"},"statistic":{"type":"number"},"asymptotic_p":{"type":"number"},"small_sample":{"type":"boolean"}},"required":["skew","excess_kurtosis","statistic","asymptotic_p","small_sample"],"additionalProperties":false},"example":{"values":[-1,-1,1,1]}},{"name":"infer.durbin_watson","description":"Measure lag-one structure in an ordered residual series using the Durbin\u2013Watson ratio. No distribution-free significance claim.","inputSchema":{"type":"object","properties":{"residuals":{"type":"array","items":{"type":"number","minimum":-1000000000.0,"maximum":1000000000.0},"minItems":2,"maxItems":512}},"required":["residuals"],"additionalProperties":false},"outputSchema":{"type":"object","properties":{"statistic":{"type":"number"},"numerator":{"type":"number"},"denominator":{"type":"number"}},"required":["statistic","numerator","denominator"],"additionalProperties":false},"example":{"residuals":[1,-1,1,-1]}},{"name":"infer.order_interval","description":"Construct a distribution-free median interval from order statistics and exact binomial coverage for independent continuous observations.","inputSchema":{"type":"object","properties":{"values":{"type":"array","items":{"type":"number","minimum":-1000000000.0,"maximum":1000000000.0},"minItems":2,"maxItems":512},"confidence":{"type":"number","minimum":0.001,"maximum":0.999999}},"required":["values","confidence"],"additionalProperties":false},"outputSchema":{"type":"object","properties":{"lower":{"type":"number"},"upper":{"type":"number"},"coverage":{"type":"number"},"lower_rank":{"type":"integer"},"upper_rank":{"type":"integer"}},"required":["lower","upper","coverage","lower_rank","upper_rank"],"additionalProperties":false},"example":{"values":[1,2,3,4,5,6,7,8,9,10],"confidence":0.95}}];
const manifest=Object.freeze(Object.fromEntries(specs.map(s=>[s.name,s])));
const ops=Object.create(null);
const need=(c,m)=>{if(!c)throw new ExecRefused(m||"Invalid inference arguments");};
const sum=a=>a.reduce((x,y)=>x+y,0);
const asc=(a,b)=>a-b;
function add(name,fn){need(Object.hasOwn(manifest,name)&&!Object.hasOwn(ops,name),"Unexpected inference route");ops[name]=fn;}
function check(v,s,depth=0){
 need(depth<=24,"Inference JSON nesting limit");
 const type=v===null?'null':Array.isArray(v)?'array':typeof v;
 const ts=Array.isArray(s.type)?s.type:s.type?[s.type]:null;
 let actual=type;
 if(type==='number'){need(Number.isFinite(v)&&Math.abs(v)<=1e300,"Nonfinite number");if(ts?.includes('integer')&&Number.isSafeInteger(v))actual='integer';}
 need(!ts||ts.includes(actual),"Inference JSON type mismatch");
 if(s.enum)need(s.enum.includes(v),"Unexpected enum");
 if(type==='number')need(v>=(s.minimum??-1e300)&&v<=(s.maximum??1e300),"Inference numeric bounds");
 else if(type==='string'){need(!/[\uD800-\uDFFF]/u.test(v),"Invalid Unicode");const n=[...v].length;need(n>=(s.minLength??0)&&n<=(s.maxLength??1000000),"Inference text size");}
 else if(type==='array'){need(v.length>=(s.minItems??0)&&v.length<=(s.maxItems??50000),"Inference list size");for(const x of v)check(x,s.items??{},depth+1);}
 else if(type==='object'){const props=s.properties??{},keys=Object.keys(v);need((s.required??[]).every(k=>Object.hasOwn(v,k)),"Missing inference field");for(const k of keys){need(k.length<=256&&!['__proto__','constructor','prototype'].includes(k),"Unsupported object key");need(s.additionalProperties!==false||Object.hasOwn(props,k),"Extra inference field");check(v[k],Object.hasOwn(props,k)?props[k]:{},depth+1);}}
 else need(type==='boolean'||type==='null',"Invalid JSON value");
}
function wb_log_choose(w_n,w_k){
  let w_j,w_m,w_v,steps=0;
  w_m=Math.min(w_k,(w_n-(w_k)));
  if((w_m<=40)){
    w_v=0;
    const stop1=(w_m+(1));for(let tick1=1;tick1<stop1;tick1++){
      w_j=tick1;need(++steps<=250000,"Iteration limit");
      w_v=(w_v+(Math.log((((w_n+(1))-(w_j))/(w_j)))));
    }
    return w_v;
  }
  return ((wb_log_gamma((w_n+(1)))-(wb_log_gamma((w_k+(1)))))-(wb_log_gamma(((w_n-(w_k))+(1)))));
}
function wb_log_gamma(w_a){
  let w_corr,w_j,w_q,w_value,w_x,steps=0;
  need((w_a>0),"Gamma parameter must be positive");
  w_value=0;
  w_x=w_a;
  const stop1=12;for(let tick1=0;tick1<stop1;tick1++){
    w_j=tick1;need(++steps<=250000,"Iteration limit");
    if((w_x>=12)){
      break;
    }
    w_value=(w_value-(Math.log(w_x)));
    w_x=(w_x+(1));
  }
  w_q=(1/((w_x*(w_x))));
  w_corr=(((1/(12))+((w_q*((((-1)/(360))+((w_q*(((1/(1260))+((w_q*((((-1)/(1680))+((w_q*(((1/(1188))-(((691*(w_q))/(360360))))))))))))))))))))/(w_x));
  return ((((w_value+(((w_x-(0.5))*(Math.log(w_x)))))-(w_x))+(0.9189385332046727))+(w_corr));
}
function wb_gamma_tails(w_a,w_x){
  let w_b,w_c,w_d,w_front,w_h,w_k,w_p,w_q,w_term,w_total,w_update,w_v,steps=0;
  if((w_x<=0)){
    return [0,1];
  }
  w_front=Math.exp((((w_a*(Math.log(w_x)))-(w_x))-(wb_log_gamma(w_a))));
  if((w_x<(w_a+(1)))){
    w_term=(1/(w_a));
    w_total=w_term;
    const stop1=4097;for(let tick1=1;tick1<stop1;tick1++){
      w_k=tick1;need(++steps<=250000,"Iteration limit");
      w_term=(w_term*((w_x/((w_a+(w_k))))));
      w_total=(w_total+(w_term));
      if((w_term<=(w_total*(1e-15)))){
        w_p=Math.max(0,Math.min(1,(w_total*(w_front))));
        return [w_p,(1-(w_p))];
      }
    }
  }else{
    w_b=((w_x+(1))-(w_a));
    w_c=1e+150;
    w_d=(1/(w_b));
    w_h=w_d;
    const stop2=4097;for(let tick2=1;tick2<stop2;tick2++){
      w_k=tick2;need(++steps<=250000,"Iteration limit");
      w_v=(w_k*((w_a-(w_k))));
      w_b=(w_b+(2));
      w_c=wb_regular_den((w_b+((w_v/(w_c)))));
      w_d=(1/(wb_regular_den((w_b+((w_v*(w_d)))))));
      w_update=(w_c*(w_d));
      w_h=(w_h*(w_update));
      if((Math.abs((w_update-(1)))<1e-14)){
        w_q=Math.max(0,Math.min(1,(w_front*(w_h))));
        return [(1-(w_q)),w_q];
      }
    }
  }
  need(false,"Incomplete gamma did not converge");
}
function wb_regular_den(w_x){
  return ((Math.abs(w_x)>=1e-150)?w_x:((w_x>=0)?1e-150:(-1e-150)));
}
function wb_zero_vector(w_n){
  let w_i,w_out,steps=0;
  w_out=[];
  const stop1=w_n;for(let tick1=0;tick1<stop1;tick1++){
    w_i=tick1;need(++steps<=250000,"Iteration limit");
    w_out.push(0);
  }
  return w_out;
}
function wb_sample_moments(w_x){
  let w_delta,w_i,w_m,w_ss,steps=0;
  w_m=0;
  w_ss=0;
  const stop1=w_x.length;for(let tick1=0;tick1<stop1;tick1++){
    w_i=tick1;need(++steps<=250000,"Iteration limit");
    w_delta=(w_x[w_i]-(w_m));
    w_m=(w_m+((w_delta/((w_i+(1))))));
    w_ss=(w_ss+((w_delta*((w_x[w_i]-(w_m))))));
  }
  return [w_m,Math.max(0,(w_ss/((w_x.length-(1)))))];
}
function wb_student_quantile(w_p,w_df){
  let w_high,w_j,w_low,w_mid,w_q,steps=0;
  if((w_p===0.5)){
    return 0;
  }
  w_q=Math.min(w_p,(1-(w_p)));
  w_high=1;
  w_low=0;
  const stop1=42;for(let tick1=0;tick1<stop1;tick1++){
    w_j=tick1;need(++steps<=250000,"Iteration limit");
    if((wb_student_tails(w_high,w_df)[1]<=w_q)){
      break;
    }
    w_high=(w_high*(2));
  }
  need((w_high<(2**(42))),"t quantile outside supported range");
  const stop2=65;for(let tick2=0;tick2<stop2;tick2++){
    w_j=tick2;need(++steps<=250000,"Iteration limit");
    w_mid=((w_low+(w_high))*(0.5));
    if((wb_student_tails(w_mid,w_df)[1]>w_q)){
      w_low=w_mid;
    }else{
      w_high=w_mid;
    }
  }
  return ((w_p>0.5)?w_mid:(-w_mid));
}
function wb_student_tails(w_t,w_df){
  let w_middle,w_tail;
  if((Math.abs(w_t)<1)){
    w_middle=(0.5*(wb_beta_tails(0.5,(w_df/(2)),((w_t*(w_t))/((w_df+((w_t*(w_t)))))))[0]));
    return ((w_t>=0)?[(0.5+(w_middle)),(0.5-(w_middle))]:[(0.5-(w_middle)),(0.5+(w_middle))]);
  }
  w_tail=(0.5*(wb_beta_tails((w_df/(2)),0.5,(w_df/((w_df+((w_t*(w_t)))))))[0]));
  return ((w_t>0)?[(1-(w_tail)),w_tail]:[w_tail,(1-(w_tail))]);
}
function wb_beta_tails(w_a,w_b,w_x){
  let w_leading,w_p,w_q;
  if((w_x<=0)){
    return [0,1];
  }
  if((w_x>=1)){
    return [1,0];
  }
  w_leading=Math.exp(((((wb_log_gamma((w_a+(w_b)))-(wb_log_gamma(w_a)))-(wb_log_gamma(w_b)))+((w_a*(Math.log(w_x)))))+((w_b*(Math.log1p((-w_x)))))));
  if((w_x<((w_a+(1))/(((w_a+(w_b))+(2)))))){
    w_p=Math.max(0,Math.min(1,((w_leading*(wb_beta_fraction(w_a,w_b,w_x)))/(w_a))));
    return [w_p,(1-(w_p))];
  }
  w_q=Math.max(0,Math.min(1,((w_leading*(wb_beta_fraction(w_b,w_a,(1-(w_x)))))/(w_b))));
  return [(1-(w_q)),w_q];
}
function wb_beta_fraction(w_a,w_b,w_x){
  let w_c,w_coef,w_d,w_h,w_j,w_u,w_update,w_y,steps=0;
  w_y=(w_a+(w_b));
  w_c=1;
  w_d=(1/(wb_regular_den((1-(((w_y*(w_x))/((w_a+(1)))))))));
  w_h=w_d;
  const stop1=1025;for(let tick1=1;tick1<stop1;tick1++){
    w_j=tick1;need(++steps<=250000,"Iteration limit");
    w_u=(w_a+((2*(w_j))));
    w_coef=(((w_j*((w_b-(w_j))))*(w_x))/(((w_u-(1))*(w_u))));
    w_d=(1/(wb_regular_den((1+((w_coef*(w_d)))))));
    w_c=wb_regular_den((1+((w_coef/(w_c)))));
    w_h=(w_h*((w_c*(w_d))));
    w_coef=((((-(w_a+(w_j)))*((w_y+(w_j))))*(w_x))/((w_u*((w_u+(1))))));
    w_d=(1/(wb_regular_den((1+((w_coef*(w_d)))))));
    w_c=wb_regular_den((1+((w_coef/(w_c)))));
    w_update=(w_d*(w_c));
    w_h=(w_h*(w_update));
    if((Math.abs((w_update-(1)))<3e-14)){
      return w_h;
    }
  }
  need(false,"Incomplete beta did not converge");
}
function wb_gamma_quantile(w_a,w_p){
  let w_high,w_k,w_low,w_mid,w_smaller,w_tails,w_x,steps=0;
  w_low=(-700);
  w_high=Math.log(((w_a+((100*(Math.sqrt(w_a)))))+(1000)));
  const stop1=75;for(let tick1=0;tick1<stop1;tick1++){
    w_k=tick1;need(++steps<=250000,"Iteration limit");
    w_mid=((w_low+(w_high))/(2));
    w_x=Math.exp(w_mid);
    w_tails=wb_gamma_tails(w_a,w_x);
    w_smaller=((w_p<0.5)?(w_tails[0]<w_p):(w_tails[1]>(1-(w_p))));
    if(w_smaller){
      w_low=w_mid;
    }else{
      w_high=w_mid;
    }
  }
  return w_x;
}
function wb_normal_tails(w_z){
  let w_v;
  w_v=(0.5*(wb_gamma_tails(0.5,((w_z*(w_z))/(2)))[1]));
  return ((w_z>=0)?[(1-(w_v)),w_v]:[w_v,(1-(w_v))]);
}
add("infer.binomial_exact",({trials:w_trials,successes:w_successes,null_probability:w_null_probability})=>{
  let w_i,w_included,w_logp,w_mass,w_n,w_p,w_part,w_target,w_total,steps=0;
  need((w_successes<=w_trials),"Successes exceed trials");
  w_n=w_trials;
  w_p=w_null_probability;
  w_target=((wb_log_choose(w_n,w_successes)+((w_successes*(Math.log(w_p)))))+(((w_n-(w_successes))*(Math.log1p((-w_p))))));
  w_total=0;
  w_part=0;
  w_included=0;
  const stop1=(w_n+(1));for(let tick1=0;tick1<stop1;tick1++){
    w_i=tick1;need(++steps<=250000,"Iteration limit");
    w_logp=((wb_log_choose(w_n,w_i)+((w_i*(Math.log(w_p)))))+(((w_n-(w_i))*(Math.log1p((-w_p))))));
    w_mass=Math.exp(w_logp);
    w_total=(w_total+(w_mass));
    if((w_logp<=(w_target+(1e-09)))){
      w_part=(w_part+(w_mass));
      w_included=(w_included+(1));
    }
  }
  return {"p_value":Math.min(1,(w_part/(w_total))),"null_mass":Math.exp(w_target),"included_outcomes":w_included,"observed_rate":(w_successes/(w_n))};
});
add("infer.durbin_watson",({residuals:w_residuals})=>{
  let w_denom,w_i,w_numerator,steps=0;
  w_numerator=0;
  w_denom=0;
  const stop1=w_residuals.length;for(let tick1=0;tick1<stop1;tick1++){
    w_i=tick1;need(++steps<=250000,"Iteration limit");
    w_denom=(w_denom+((w_residuals[w_i]**(2))));
    if((w_i>0)){
      w_numerator=(w_numerator+(((w_residuals[w_i]-(w_residuals[(w_i-(1))]))**(2))));
    }
  }
  need((w_denom>0),"Residuals are all zero");
  return {"statistic":(w_numerator/(w_denom)),"numerator":w_numerator,"denominator":w_denom};
});
add("infer.goodness_of_fit",({counts:w_counts,expected_proportions:w_expected_proportions,fitted_parameters:w_fitted_parameters})=>{
  let w_chi,w_df,w_e,w_expected,w_i,w_small,w_terms,w_total,steps=0;
  need(((w_counts.length===w_expected_proportions.length)&&(Math.abs((sum(w_expected_proportions)-(1)))<1e-10)),"Align expected probabilities and ensure a sum of one");
  w_df=((w_counts.length-(1))-(w_fitted_parameters));
  w_total=sum(w_counts);
  need(((w_df>0)&&(w_total>0)),"Need a positive total and residual degrees of freedom");
  w_expected=[];
  w_terms=[];
  w_small=0;
  const stop1=w_counts.length;for(let tick1=0;tick1<stop1;tick1++){
    w_i=tick1;need(++steps<=250000,"Iteration limit");
    w_e=(w_expected_proportions[w_i]*(w_total));
    w_terms.push((((w_counts[w_i]-(w_e))**(2))/(w_e)));
    w_expected.push(w_e);
    if((w_e<5)){
      w_small=(w_small+(1));
    }
  }
  w_chi=sum(w_terms);
  return {"statistic":w_chi,"df":w_df,"p_value":wb_gamma_tails((w_df/(2)),(w_chi/(2)))[1],"expected":w_expected,"contributions":w_terms,"small_expected":w_small};
});
add("infer.independence",({table:w_table})=>{
  let w_adj,w_cols,w_d,w_delta,w_df,w_e,w_ex,w_expected,w_i,w_j,w_r,w_residuals,w_rows,w_small,w_statistic,w_total,w_under_one,steps=0;
  w_d=w_table[0].length;
  w_cols=wb_zero_vector(w_d);
  w_rows=[];
  for(w_r of w_table){
    need(++steps<=250000,"Iteration limit");
    need((w_r.length===w_d),"Use a rectangular table");
    w_rows.push(sum(w_r));
    const stop1=w_d;for(let tick1=0;tick1<stop1;tick1++){
      w_j=tick1;need(++steps<=250000,"Iteration limit");
      w_cols[w_j]=(w_cols[w_j]+(w_r[w_j]));
    }
  }
  need(((Math.min(...w_rows)>0)&&(Math.min(...w_cols)>0)),"Remove empty categories");
  w_total=sum(w_rows);
  w_df=((w_d-(1))*((w_table.length-(1))));
  w_statistic=0;
  w_expected=[];
  w_residuals=[];
  w_small=0;
  w_under_one=false;
  const stop2=w_table.length;for(let tick2=0;tick2<stop2;tick2++){
    w_i=tick2;need(++steps<=250000,"Iteration limit");
    w_ex=[];
    w_adj=[];
    const stop3=w_d;for(let tick3=0;tick3<stop3;tick3++){
      w_j=tick3;need(++steps<=250000,"Iteration limit");
      w_e=((w_rows[w_i]*(w_cols[w_j]))/(w_total));
      w_ex.push(w_e);
      w_delta=(w_table[w_i][w_j]-(w_e));
      w_adj.push((w_delta/(Math.sqrt(((w_e*((1-((w_rows[w_i]/(w_total))))))*((1-((w_cols[w_j]/(w_total))))))))));
      w_statistic=(w_statistic+(((w_delta**(2))/(w_e))));
      if((w_e<5)){
        w_small=(w_small+(1));
      }
      if((w_e<1)){
        w_under_one=true;
      }
    }
    w_expected.push(w_ex);
    w_residuals.push(w_adj);
  }
  return {"statistic":w_statistic,"df":w_df,"p_value":wb_gamma_tails((w_df/(2)),(w_statistic/(2)))[1],"expected":w_expected,"adjusted_residuals":w_residuals,"sparse":(w_under_one||(w_small>((0.2*(w_d))*(w_table.length)))),"total":w_total};
});
add("infer.jarque_bera",({values:w_values})=>{
  let w_avg,w_four,w_kurt,w_n,w_skew,w_stat,w_three,w_two,w_v,w_z,steps=0;
  w_n=w_values.length;
  w_avg=(sum(w_values)/(w_n));
  w_two=0;
  w_three=0;
  w_four=0;
  for(w_v of w_values){
    need(++steps<=250000,"Iteration limit");
    w_z=(w_v-(w_avg));
    w_two=(w_two+(((w_z*(w_z))/(w_n))));
    w_three=(w_three+(((w_z**(3))/(w_n))));
    w_four=(w_four+(((w_z**(4))/(w_n))));
  }
  need((w_two>1e-28),"No detectable variation");
  w_skew=(w_three/((w_two**(1.5))));
  w_kurt=((w_four/((w_two**(2))))-(3));
  w_stat=((w_n*(((w_skew**(2))+(((w_kurt**(2))/(4))))))/(6));
  return {"skew":w_skew,"excess_kurtosis":w_kurt,"statistic":w_stat,"asymptotic_p":Math.exp(((-w_stat)/(2))),"small_sample":(w_n<2000)};
});
add("infer.mean_interval",({values:w_values,null_mean:w_null_mean,confidence:w_confidence})=>{
  let w_m,w_n,w_se,w_t,w_w;
  w_m=wb_sample_moments(w_values);
  w_n=w_values.length;
  w_se=Math.sqrt((w_m[1]/(w_n)));
  need((w_se>0),"The sample has zero variance");
  w_t=((w_m[0]-(w_null_mean))/(w_se));
  w_w=(w_se*(wb_student_quantile(((1+(w_confidence))/(2)),(w_n-(1)))));
  return {"mean":w_m[0],"standard_error":w_se,"df":(w_n-(1)),"t":w_t,"p_value":(2*(Math.min(...wb_student_tails(w_t,(w_n-(1)))))),"lower":(w_m[0]-(w_w)),"upper":(w_m[0]+(w_w))};
});
add("infer.order_interval",({values:w_values,confidence:w_confidence})=>{
  let w_i,w_mass,w_n,w_rank,w_tail,w_x,steps=0;
  w_x=w_values.slice().sort(asc);
  w_n=w_x.length;
  w_mass=(0.5**(w_n));
  w_tail=0;
  w_rank=0;
  const stop1=Math.floor(w_n/(2));for(let tick1=0;tick1<stop1;tick1++){
    w_i=tick1;need(++steps<=250000,"Iteration limit");
    if(((1-((2*((w_tail+(w_mass))))))<w_confidence)){
      break;
    }
    w_rank=(w_i+(1));
    w_tail=(w_tail+(w_mass));
    w_mass=(w_mass*(((w_n-(w_i))/((w_i+(1))))));
  }
  need((w_rank>0),"Sample too small to provide a finite interval at this confidence");
  return {"lower":w_x[(w_rank-(1))],"upper":w_x[(w_n-(w_rank))],"coverage":(1-((2*(w_tail)))),"lower_rank":w_rank,"upper_rank":((w_n-(w_rank))+(1))};
});
add("infer.poisson_rate",({events:w_events,exposure:w_exposure,confidence:w_confidence})=>{
  let w_tail;
  w_tail=((1-(w_confidence))/(2));
  return {"estimate":(w_events/(w_exposure)),"lower":((w_events>0)?(wb_gamma_quantile(w_events,w_tail)/(w_exposure)):0),"upper":(wb_gamma_quantile((w_events+(1)),(1-(w_tail)))/(w_exposure))};
});
add("infer.pooled_proportions",({count_a:w_count_a,size_a:w_size_a,count_b:w_count_b,size_b:w_size_b})=>{
  let w_a,w_b,w_pooled,w_se,w_z;
  need(((w_count_a<=w_size_a)&&(w_count_b<=w_size_b)),"Positive outcomes exceed the group size");
  w_pooled=((w_count_a+(w_count_b))/((w_size_a+(w_size_b))));
  need((0<w_pooled&&w_pooled<1),"Pooled variance is zero");
  w_a=(w_count_a/(w_size_a));
  w_b=(w_count_b/(w_size_b));
  w_se=Math.sqrt(((w_pooled*((1-(w_pooled))))*(((1/(w_size_a))+((1/(w_size_b)))))));
  w_z=((w_a-(w_b))/(w_se));
  return {"rate_a":w_a,"rate_b":w_b,"difference":(w_a-(w_b)),"pooled":w_pooled,"z":w_z,"p_value":(2*(Math.min(...wb_normal_tails(w_z)))),"small_counts":((Math.min(w_size_a,w_size_b)*(Math.min(w_pooled,(1-(w_pooled)))))<5)};
});
need(Object.keys(ops).length===specs.length,"Inference registry mismatch");
return {descriptions:Object.freeze(Object.fromEntries(specs.map(s=>[s.name,s.description]))),fields:Object.freeze(Object.fromEntries(specs.map(s=>[s.name,s.inputSchema.required]))),compute(route,args){
  need(Object.hasOwn(ops,route),"Unknown inference operation");
  check(args,manifest[route].inputSchema);
  need(new TextEncoder().encode(JSON.stringify(args)).length<=32768,"Inference input size");
  const result=ops[route](args);
  check(result,manifest[route].outputSchema);
  need(new TextEncoder().encode(JSON.stringify(result)).length<=1000000,"Inference output size");
  return result;
}};
})();

export const toolNames=Object.freeze(Object.keys(W82_INFERENCE.descriptions));
export const computeInference=(name,args)=>W82_INFERENCE.compute(name,args);
