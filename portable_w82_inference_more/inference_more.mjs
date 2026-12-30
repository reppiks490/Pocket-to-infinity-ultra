class ExecRefused extends Error {}
// Fixed local inference schemas and handlers. No user-supplied schema or external actions.
const W82_INFERENCE_MORE=(()=>{
const specs=[{"name":"infer.difference_interval","description":"Estimate mean difference X minus Y, Welch confidence limits and a two-one-sided equivalence test against a chosen symmetric margin.","inputSchema":{"type":"object","properties":{"x":{"type":"array","items":{"type":"number","minimum":-1000000000.0,"maximum":1000000000.0},"minItems":2,"maxItems":512},"y":{"type":"array","items":{"type":"number","minimum":-1000000000.0,"maximum":1000000000.0},"minItems":2,"maxItems":512},"confidence":{"type":"number","minimum":0.001,"maximum":0.999999},"margin":{"type":"number","minimum":1e-12,"maximum":1000000000000.0}},"required":["x","y","confidence","margin"],"additionalProperties":false},"outputSchema":{"type":"object","properties":{"difference":{"type":"number"},"df":{"type":"number"},"standard_error":{"type":"number"},"lower":{"type":"number"},"upper":{"type":"number"},"equivalence_p":{"type":"number"},"equivalent":{"type":"boolean"},"estimates":{"type":"array","items":{"type":"object"}}},"required":["difference","df","standard_error","lower","upper","equivalence_p","equivalent","estimates"],"additionalProperties":false},"example":{"x":[1,2,3],"y":[0,1,2],"confidence":0.95,"margin":4}},{"name":"infer.variance_interval","description":"Compute a chi-square confidence interval for variance and standard deviation under independent normal sampling.","inputSchema":{"type":"object","properties":{"values":{"type":"array","items":{"type":"number","minimum":-1000000000.0,"maximum":1000000000.0},"minItems":2,"maxItems":512},"confidence":{"type":"number","minimum":0.001,"maximum":0.999999}},"required":["values","confidence"],"additionalProperties":false},"outputSchema":{"type":"object","properties":{"variance":{"type":"number"},"lower":{"type":"number"},"upper":{"type":"number"},"sd":{"type":"number"},"sd_lower":{"type":"number"},"sd_upper":{"type":"number"}},"required":["variance","lower","upper","sd","sd_lower","sd_upper"],"additionalProperties":false},"example":{"values":[1,2,3],"confidence":0.95}},{"name":"infer.variance_ratio","description":"Compare variances of two independent normal samples with a two-sided F test and an interval for variance X over variance Y.","inputSchema":{"type":"object","properties":{"x":{"type":"array","items":{"type":"number","minimum":-1000000000.0,"maximum":1000000000.0},"minItems":2,"maxItems":512},"y":{"type":"array","items":{"type":"number","minimum":-1000000000.0,"maximum":1000000000.0},"minItems":2,"maxItems":512},"confidence":{"type":"number","minimum":0.001,"maximum":0.999999}},"required":["x","y","confidence"],"additionalProperties":false},"outputSchema":{"type":"object","properties":{"ratio":{"type":"number"},"lower":{"type":"number"},"upper":{"type":"number"},"p_value":{"type":"number"}},"required":["ratio","lower","upper","p_value"],"additionalProperties":false},"example":{"x":[2,4,6],"y":[1,2,3],"confidence":0.95}},{"name":"infer.pearson_interval","description":"Compute a Fisher transform confidence interval and two-sided zero-correlation test for paired, approximately bivariate normal data.","inputSchema":{"type":"object","properties":{"x":{"type":"array","items":{"type":"number","minimum":-1000000000000.0,"maximum":1000000000000.0},"minItems":4,"maxItems":512},"y":{"type":"array","items":{"type":"number","minimum":-1000000000000.0,"maximum":1000000000000.0},"minItems":4,"maxItems":512},"confidence":{"type":"number","minimum":0.001,"maximum":0.999999}},"required":["x","y","confidence"],"additionalProperties":false},"outputSchema":{"type":"object","properties":{"r":{"type":"number"},"lower":{"type":"number"},"upper":{"type":"number"},"p_value":{"type":"number"},"n":{"type":"integer"}},"required":["r","lower","upper","p_value","n"],"additionalProperties":false},"example":{"x":[1,2,3,4],"y":[2,1,4,3],"confidence":0.95}},{"name":"infer.regression_bands","description":"Estimate mean-response confidence bands and wider individual prediction intervals for a simple homoscedastic Gaussian regression.","inputSchema":{"type":"object","properties":{"x":{"type":"array","items":{"type":"number","minimum":-1000000000000.0,"maximum":1000000000000.0},"minItems":3,"maxItems":512},"y":{"type":"array","items":{"type":"number","minimum":-1000000000000.0,"maximum":1000000000000.0},"minItems":3,"maxItems":512},"at":{"type":"array","items":{"type":"number","minimum":-1000000000000.0,"maximum":1000000000000.0},"minItems":1,"maxItems":150},"confidence":{"type":"number","minimum":0.001,"maximum":0.999999}},"required":["x","y","at","confidence"],"additionalProperties":false},"outputSchema":{"type":"object","properties":{"slope":{"type":"number"},"intercept":{"type":"number"},"sigma":{"type":"number"},"fitted":{"type":"array","items":{"type":"number"}},"predictions":{"type":"array","items":{"type":"number"}},"mean_intervals":{"type":"array"},"prediction_intervals":{"type":"array"},"extrapolated":{"type":"array","items":{"type":"integer"}}},"required":["slope","intercept","sigma","fitted","predictions","mean_intervals","prediction_intervals","extrapolated"],"additionalProperties":false},"example":{"x":[1,2,3,4],"y":[3,4,6,7],"at":[0,2.5],"confidence":0.95}},{"name":"infer.mean_power","description":"Plan balanced two-arm mean comparison sample sizes from a desired standardized effect using normal approximation and expected attrition.","inputSchema":{"type":"object","properties":{"difference":{"type":"number","minimum":1e-12,"maximum":1000000000000.0},"sd":{"type":"number","minimum":1e-12,"maximum":1000000000000.0},"alpha":{"type":"number","minimum":0.0001,"maximum":0.3},"power":{"type":"number","minimum":0.51,"maximum":0.99999},"attrition":{"type":"number","minimum":0,"maximum":0.95}},"required":["difference","sd","alpha","power","attrition"],"additionalProperties":false},"outputSchema":{"type":"object","properties":{"standardized_effect":{"type":"number"},"analyzed_per_group":{"type":"integer"},"enroll_per_group":{"type":"integer"},"achieved_power":{"type":"number"}},"required":["standardized_effect","analyzed_per_group","enroll_per_group","achieved_power"],"additionalProperties":false},"example":{"difference":5,"sd":10,"alpha":0.05,"power":0.8,"attrition":0.1}},{"name":"infer.experiment_size","description":"Plan a two-sided independent conversion-rate comparison at a specified baseline, alternative and allocation ratio.","inputSchema":{"type":"object","properties":{"control_rate":{"type":"number","minimum":1e-05,"maximum":0.99999},"treatment_rate":{"type":"number","minimum":1e-05,"maximum":0.99999},"ratio":{"type":"number","minimum":0.05,"maximum":20},"alpha":{"type":"number","minimum":0.0001,"maximum":0.3},"power":{"type":"number","minimum":0.51,"maximum":0.9999}},"required":["control_rate","treatment_rate","ratio","alpha","power"],"additionalProperties":false},"outputSchema":{"type":"object","properties":{"control_n":{"type":"integer"},"treatment_n":{"type":"integer"},"total":{"type":"integer"},"absolute_change":{"type":"number"},"relative_change":{"type":"number"}},"required":["control_n","treatment_n","total","absolute_change","relative_change"],"additionalProperties":false},"example":{"control_rate":0.2,"treatment_rate":0.3,"ratio":1,"alpha":0.05,"power":0.8}},{"name":"infer.study_influence","description":"Assess leave-one-study-out sensitivity of an inverse-variance pooled estimate with a fixed supplied between-study variance.","inputSchema":{"type":"object","properties":{"effects":{"type":"array","items":{"type":"number","minimum":-1000000000.0,"maximum":1000000000.0},"minItems":2,"maxItems":512},"standard_errors":{"type":"array","items":{"type":"number","minimum":1e-08,"maximum":100000000.0},"minItems":2,"maxItems":512},"tau_squared":{"type":"number","minimum":0,"maximum":1000000000000.0}},"required":["effects","standard_errors","tau_squared"],"additionalProperties":false},"outputSchema":{"type":"object","properties":{"pooled":{"type":"number"},"omitted":{"type":"array","items":{"type":"number"}},"shifts":{"type":"array","items":{"type":"number"}},"most_influential":{"type":"integer"}},"required":["pooled","omitted","shifts","most_influential"],"additionalProperties":false},"example":{"effects":[1,1,4],"standard_errors":[0.5,0.5,0.5],"tau_squared":0}},{"name":"infer.study_intervals","description":"Generate labeled normal-approximation intervals for independent effect estimates with a pooled row for forest plotting.","inputSchema":{"type":"object","properties":{"labels":{"type":"array","items":{"type":"string","minLength":1,"maxLength":32},"minItems":2,"maxItems":24},"effects":{"type":"array","items":{"type":"number","minimum":-1000000000000.0,"maximum":1000000000000.0},"minItems":2,"maxItems":24},"standard_errors":{"type":"array","items":{"type":"number","minimum":1e-12,"maximum":1000000000000.0},"minItems":2,"maxItems":24},"pooled":{"type":"number","minimum":-1000000000000.0,"maximum":1000000000000.0},"pooled_se":{"type":"number","minimum":1e-12,"maximum":1000000000000.0},"confidence":{"type":"number","minimum":0.001,"maximum":0.999999}},"required":["labels","effects","standard_errors","pooled","pooled_se","confidence"],"additionalProperties":false},"outputSchema":{"type":"object","properties":{"estimates":{"type":"array","items":{"type":"object"}},"count":{"type":"integer"}},"required":["estimates","count"],"additionalProperties":false},"example":{"labels":["Site A","Site B"],"effects":[1,2],"standard_errors":[0.5,0.5],"pooled":1.5,"pooled_se":0.4,"confidence":0.95}}];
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
function wb_regular_den(w_x){
  return ((Math.abs(w_x)>=1e-150)?w_x:((w_x>=0)?1e-150:(-1e-150)));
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
function wb_normal_quantile(w_p){
  let w_high,w_i,w_low,w_q,w_z,steps=0;
  need((0<w_p&&w_p<1),"Choose a probability strictly between zero and one");
  if((w_p===0.5)){
    return 0;
  }
  w_low=0;
  w_high=40;
  w_q=Math.min(w_p,(1-(w_p)));
  const stop1=70;for(let tick1=0;tick1<stop1;tick1++){
    w_i=tick1;need(++steps<=250000,"Iteration limit");
    w_z=((w_low+(w_high))/(2));
    if((wb_normal_tails(w_z)[1]>w_q)){
      w_low=w_z;
    }else{
      w_high=w_z;
    }
  }
  return ((w_p>0.5)?w_z:(-w_z));
}
function wb_normal_tails(w_z){
  let w_v;
  w_v=(0.5*(wb_gamma_tails(0.5,((w_z*(w_z))/(2)))[1]));
  return ((w_z>=0)?[(1-(w_v)),w_v]:[w_v,(1-(w_v))]);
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
function wb_beta_quantile(w_a,w_b,w_p){
  let w_high,w_k,w_low,w_smaller,w_t,w_tails,w_x,w_z,steps=0;
  w_low=(-700);
  w_high=700;
  const stop1=75;for(let tick1=0;tick1<stop1;tick1++){
    w_k=tick1;need(++steps<=250000,"Iteration limit");
    w_t=((w_low+(w_high))/(2));
    if((w_t<0)){
      w_z=Math.exp(w_t);
      w_x=(w_z/((1+(w_z))));
    }else{
      w_x=(1/((1+(Math.exp((-w_t))))));
    }
    w_tails=wb_beta_tails(w_a,w_b,w_x);
    w_smaller=((w_p<0.5)?(w_tails[0]<w_p):(w_tails[1]>(1-(w_p))));
    if(w_smaller){
      w_low=w_t;
    }else{
      w_high=w_t;
    }
  }
  return w_x;
}
function wb_f_tails(w_f,w_numerator,w_denominator){
  let w_pair,w_z;
  w_z=(w_f*(w_numerator));
  if((w_z<w_denominator)){
    return wb_beta_tails((w_numerator/(2)),(w_denominator/(2)),(w_z/((w_denominator+(w_z)))));
  }
  w_pair=wb_beta_tails((w_denominator/(2)),(w_numerator/(2)),(w_denominator/((w_denominator+(w_z)))));
  return [w_pair[1],w_pair[0]];
}
add("infer.difference_interval",({x:w_x,y:w_y,confidence:w_confidence,margin:w_margin})=>{
  let w_a,w_b,w_delta,w_df,w_half,w_hi,w_lo,w_p,w_se,w_v,w_w;
  w_a=wb_sample_moments(w_x);
  w_b=wb_sample_moments(w_y);
  w_v=(w_a[1]/(w_x.length));
  w_w=(w_b[1]/(w_y.length));
  need(((w_v+(w_w))>0),"At least one sample must vary");
  w_df=(((w_v+(w_w))**(2))/((((w_v*(w_v))/((w_x.length-(1))))+(((w_w*(w_w))/((w_y.length-(1))))))));
  w_se=Math.sqrt((w_v+(w_w)));
  w_delta=(w_a[0]-(w_b[0]));
  w_half=(w_se*(wb_student_quantile(((1+(w_confidence))/(2)),w_df)));
  w_lo=(w_delta-(w_half));
  w_hi=(w_delta+(w_half));
  w_p=Math.max(wb_student_tails(((w_delta+(w_margin))/(w_se)),w_df)[1],wb_student_tails(((w_delta-(w_margin))/(w_se)),w_df)[0]);
  return {"difference":w_delta,"df":w_df,"standard_error":w_se,"lower":w_lo,"upper":w_hi,"equivalence_p":w_p,"equivalent":(w_p<(1-(w_confidence))),"estimates":[{"label":"X minus Y","low":w_lo,"estimate":w_delta,"high":w_hi}]};
});
add("infer.experiment_size",({control_rate:w_control_rate,treatment_rate:w_treatment_rate,ratio:w_ratio,alpha:w_alpha,power:w_power})=>{
  let w_alt,w_delta,w_m,w_n,w_null,w_p,w_pooled,w_q;
  w_p=w_control_rate;
  w_q=w_treatment_rate;
  w_delta=(w_q-(w_p));
  need((Math.abs(w_delta)>1e-08),"Choose a distinct target conversion rate");
  w_pooled=((w_p+((w_q*(w_ratio))))/((1+(w_ratio))));
  w_null=Math.sqrt(((w_pooled*((1-(w_pooled))))*((1+((1/(w_ratio)))))));
  w_alt=Math.sqrt(((w_p*((1-(w_p))))+(((w_q*((1-(w_q))))/(w_ratio)))));
  w_n=Math.ceil(((((wb_normal_quantile((1-((w_alpha/(2)))))*(w_null))+((wb_normal_quantile(w_power)*(w_alt))))/(w_delta))**(2)));
  need((w_n<1000000000000.0),"Sample requirement outside supported range");
  w_m=Math.ceil((w_n*(w_ratio)));
  return {"control_n":w_n,"treatment_n":w_m,"total":(w_n+(w_m)),"absolute_change":w_delta,"relative_change":(w_delta/(w_p))};
});
add("infer.mean_power",({difference:w_difference,sd:w_sd,alpha:w_alpha,power:w_power,attrition:w_attrition})=>{
  let w_actual,w_d,w_n,w_q,w_shift;
  w_d=(w_difference/(w_sd));
  w_q=wb_normal_quantile((1-((w_alpha/(2)))));
  w_n=Math.max(2,Math.ceil((2*((((w_q+(wb_normal_quantile(w_power)))/(w_d))**(2))))));
  need((w_n<1000000000000.0),"Required sample size exceeds the planning range");
  w_shift=(w_d*(Math.sqrt((w_n/(2)))));
  w_actual=(wb_normal_tails((w_q-(w_shift)))[1]+(wb_normal_tails(((-w_q)-(w_shift)))[0]));
  return {"standardized_effect":w_d,"analyzed_per_group":w_n,"enroll_per_group":Math.ceil((w_n/((1-(w_attrition))))),"achieved_power":w_actual};
});
add("infer.pearson_interval",({x:w_x,y:w_y,confidence:w_confidence})=>{
  let w_a,w_b,w_half,w_i,w_n,w_r,w_s,w_t,w_z,steps=0;
  w_n=w_x.length;
  need((w_y.length===w_n),"Match pair counts");
  w_a=wb_sample_moments(w_x);
  w_b=wb_sample_moments(w_y);
  need(((w_a[1]>0)&&(w_b[1]>0)),"Both variables must vary");
  w_s=0;
  const stop1=w_n;for(let tick1=0;tick1<stop1;tick1++){
    w_i=tick1;need(++steps<=250000,"Iteration limit");
    w_s=(w_s+(((w_x[w_i]-(w_a[0]))*((w_y[w_i]-(w_b[0]))))));
  }
  w_r=(w_s/(((w_n-(1))*(Math.sqrt((w_a[1]*(w_b[1])))))));
  need((Math.abs(w_r)<(1-(1e-14))),"Fisher interval undefined at perfect correlation");
  w_z=Math.atanh(w_r);
  w_half=(wb_normal_quantile((0.5+((w_confidence/(2)))))/(Math.sqrt((w_n-(3)))));
  w_t=(w_r*(Math.sqrt(((w_n-(2))/((1-((w_r*(w_r)))))))));
  return {"r":w_r,"lower":Math.tanh((w_z-(w_half))),"upper":Math.tanh((w_z+(w_half))),"p_value":(2*(Math.min(...wb_student_tails(w_t,(w_n-(2)))))),"n":w_n};
});
add("infer.regression_bands",({x:w_x,y:w_y,at:w_at,confidence:w_confidence})=>{
  let w_estimate,w_fitted,w_h,w_half,w_hi,w_i,w_intercept,w_intervals,w_j,w_lo,w_mean_intervals,w_mx,w_my,w_n,w_outside,w_point,w_pred,w_predicted,w_sigma,w_slope,w_ss,w_v,w_w,w_xx,w_xy,steps=0;
  w_n=w_x.length;
  need((w_y.length===w_n),"Provide matched x and y values");
  w_mx=(sum(w_x)/(w_n));
  w_my=(sum(w_y)/(w_n));
  w_xx=0;
  w_xy=0;
  const stop1=w_n;for(let tick1=0;tick1<stop1;tick1++){
    w_i=tick1;need(++steps<=250000,"Iteration limit");
    w_xx=(w_xx+(((w_x[w_i]-(w_mx))**(2))));
    w_xy=(w_xy+(((w_x[w_i]-(w_mx))*((w_y[w_i]-(w_my))))));
  }
  need((w_xx>0),"Predictor must vary");
  w_slope=(w_xy/(w_xx));
  w_intercept=(w_my-((w_mx*(w_slope))));
  w_ss=0;
  w_fitted=[];
  const stop2=w_n;for(let tick2=0;tick2<stop2;tick2++){
    w_i=tick2;need(++steps<=250000,"Iteration limit");
    w_v=(w_my+((w_slope*((w_x[w_i]-(w_mx))))));
    w_fitted.push(w_v);
    w_ss=(w_ss+(((w_v-(w_y[w_i]))**(2))));
  }
  w_sigma=Math.sqrt((w_ss/((w_n-(2)))));
  w_half=(w_sigma*(wb_student_quantile(((1+(w_confidence))/(2)),(w_n-(2)))));
  w_predicted=[];
  w_mean_intervals=[];
  w_intervals=[];
  w_outside=[];
  w_lo=Math.min(...w_x);
  w_hi=Math.max(...w_x);
  const stop3=w_at.length;for(let tick3=0;tick3<stop3;tick3++){
    w_j=tick3;need(++steps<=250000,"Iteration limit");
    w_point=w_at[w_j];
    w_estimate=(w_my+((w_slope*((w_point-(w_mx))))));
    w_h=((1/(w_n))+((((w_point-(w_mx))**(2))/(w_xx))));
    w_w=(w_half*(Math.sqrt(w_h)));
    w_pred=(w_half*(Math.sqrt((1+(w_h)))));
    w_predicted.push(w_estimate);
    w_mean_intervals.push([(w_estimate-(w_w)),(w_estimate+(w_w))]);
    w_intervals.push([(w_estimate-(w_pred)),(w_estimate+(w_pred))]);
    if(((w_point<w_lo)||(w_point>w_hi))){
      w_outside.push(w_j);
    }
  }
  return {"slope":w_slope,"intercept":w_intercept,"sigma":w_sigma,"fitted":w_fitted,"predictions":w_predicted,"mean_intervals":w_mean_intervals,"prediction_intervals":w_intervals,"extrapolated":w_outside};
});
add("infer.study_influence",({effects:w_effects,standard_errors:w_standard_errors,tau_squared:w_tau_squared})=>{
  let w_estimate,w_i,w_index,w_mean,w_omitted,w_shifts,w_total,w_w,w_weight,w_weights,steps=0;
  need((w_effects.length===w_standard_errors.length),"Supply an error for every study");
  w_weights=[];
  w_total=0;
  const stop1=w_effects.length;for(let tick1=0;tick1<stop1;tick1++){
    w_i=tick1;need(++steps<=250000,"Iteration limit");
    w_w=(1/(((w_standard_errors[w_i]**(2))+(w_tau_squared))));
    w_total=(w_total+((w_w*(w_effects[w_i]))));
    w_weights.push(w_w);
  }
  w_weight=sum(w_weights);
  w_mean=(w_total/(w_weight));
  w_omitted=[];
  w_shifts=[];
  w_index=0;
  const stop2=w_weights.length;for(let tick2=0;tick2<stop2;tick2++){
    w_i=tick2;need(++steps<=250000,"Iteration limit");
    need(((w_weight-(w_weights[w_i]))>(w_weight*(1e-12))),"One study dominates the precision, rescale or review it");
    w_estimate=((w_total-((w_effects[w_i]*(w_weights[w_i]))))/((w_weight-(w_weights[w_i]))));
    w_omitted.push(w_estimate);
    w_shifts.push((w_estimate-(w_mean)));
    if((Math.abs(w_shifts[w_i])>Math.abs(w_shifts[w_index]))){
      w_index=w_i;
    }
  }
  return {"pooled":w_mean,"omitted":w_omitted,"shifts":w_shifts,"most_influential":w_index};
});
add("infer.study_intervals",({labels:w_labels,effects:w_effects,standard_errors:w_standard_errors,pooled:w_pooled,pooled_se:w_pooled_se,confidence:w_confidence})=>{
  let w_half,w_i,w_q,w_rows,steps=0;
  need((w_labels.length===w_effects.length&&w_effects.length===w_standard_errors.length),"Provide one label, effect and standard error per study");
  w_q=wb_normal_quantile(((1+(w_confidence))/(2)));
  w_rows=[];
  const stop1=w_effects.length;for(let tick1=0;tick1<stop1;tick1++){
    w_i=tick1;need(++steps<=250000,"Iteration limit");
    w_half=(w_q*(w_standard_errors[w_i]));
    w_rows.push({"label":w_labels[w_i],"estimate":w_effects[w_i],"low":(w_effects[w_i]-(w_half)),"high":(w_effects[w_i]+(w_half))});
  }
  w_rows.push({"label":"Pooled","estimate":w_pooled,"low":(w_pooled-((w_q*(w_pooled_se)))),"high":(w_pooled+((w_q*(w_pooled_se))))});
  return {"estimates":w_rows,"count":w_rows.length};
});
add("infer.variance_interval",({values:w_values,confidence:w_confidence})=>{
  let w_alpha,w_df,w_lower,w_upper,w_var;
  w_var=wb_sample_moments(w_values)[1];
  need((w_var>0),"Zero sample variation");
  w_df=(w_values.length-(1));
  w_alpha=((1-(w_confidence))/(2));
  w_lower=((w_df*(w_var))/((2*(wb_gamma_quantile((w_df/(2)),(1-(w_alpha)))))));
  w_upper=((w_df*(w_var))/((2*(wb_gamma_quantile((w_df/(2)),w_alpha)))));
  return {"variance":w_var,"lower":w_lower,"upper":w_upper,"sd":Math.sqrt(w_var),"sd_lower":Math.sqrt(w_lower),"sd_upper":Math.sqrt(w_upper)};
});
add("infer.variance_ratio",({x:w_x,y:w_y,confidence:w_confidence})=>{
  let w_a,w_alpha,w_b,w_h,w_l,w_m,w_n,w_ratio;
  w_a=wb_sample_moments(w_x)[1];
  w_b=wb_sample_moments(w_y)[1];
  need(((w_a>0)&&(w_b>0)),"Both samples must vary");
  w_ratio=(w_a/(w_b));
  w_m=(w_x.length-(1));
  w_n=(w_y.length-(1));
  w_alpha=((1-(w_confidence))/(2));
  w_l=wb_beta_quantile((w_m/(2)),(w_n/(2)),w_alpha);
  w_h=wb_beta_quantile((w_n/(2)),(w_m/(2)),w_alpha);
  return {"ratio":w_ratio,"lower":(((w_ratio*(w_m))*(w_h))/((w_n*((1-(w_h)))))),"upper":(((w_ratio*(w_m))*((1-(w_l))))/((w_n*(w_l)))),"p_value":(2*(Math.min(...wb_f_tails(w_ratio,w_m,w_n))))};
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

export const toolNames=Object.freeze(Object.keys(W82_INFERENCE_MORE.descriptions));
export const computeInferenceMore=(name,args)=>W82_INFERENCE_MORE.compute(name,args);
