class ExecRefused extends Error {}
// Fixed local probability schemas and handlers. No user-supplied schema or external actions.
const W82_PROBABILITY=(()=>{
const specs=[
  {
    "name": "prob.poisson_binomial",
    "description": "Combine unequal independent Bernoulli probabilities into the full count distribution and a minimum-success probability.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "probabilities": {
          "type": "array",
          "items": {
            "type": "number",
            "minimum": 0,
            "maximum": 1
          },
          "minItems": 1,
          "maxItems": 320
        },
        "minimum": {
          "type": "integer",
          "minimum": 0,
          "maximum": 320
        }
      },
      "required": [
        "probabilities",
        "minimum"
      ],
      "additionalProperties": false
    },
    "outputSchema": {
      "type": "object",
      "properties": {
        "mass": {
          "type": "array",
          "items": {
            "type": "number"
          }
        },
        "at_least": {
          "type": "number"
        },
        "expected": {
          "type": "number"
        },
        "variance": {
          "type": "number"
        }
      },
      "required": [
        "mass",
        "at_least",
        "expected",
        "variance"
      ],
      "additionalProperties": false
    },
    "example": {
      "probabilities": [
        0.2,
        0.5,
        0.8
      ],
      "minimum": 2
    }
  },
  {
    "name": "prob.multinomial",
    "description": "Evaluate an exact categorical count composition and full count covariance matrix under multinomial sampling.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "counts": {
          "type": "array",
          "items": {
            "type": "integer",
            "minimum": 0,
            "maximum": 100000
          },
          "minItems": 2,
          "maxItems": 40
        },
        "probabilities": {
          "type": "array",
          "items": {
            "type": "number",
            "minimum": 0,
            "maximum": 1
          },
          "minItems": 2,
          "maxItems": 40
        }
      },
      "required": [
        "counts",
        "probabilities"
      ],
      "additionalProperties": false
    },
    "outputSchema": {
      "type": "object",
      "properties": {
        "mass": {
          "type": "number"
        },
        "log_mass": {
          "type": [
            "number",
            "null"
          ]
        },
        "expected": {
          "type": "array",
          "items": {
            "type": "number"
          }
        },
        "covariance": {
          "type": "array"
        }
      },
      "required": [
        "mass",
        "log_mass",
        "expected",
        "covariance"
      ],
      "additionalProperties": false
    },
    "example": {
      "counts": [
        1,
        1,
        2
      ],
      "probabilities": [
        0.25,
        0.25,
        0.5
      ]
    }
  },
  {
    "name": "prob.geometric_wait",
    "description": "Estimate the number of attempts to first success at a required reliability and the chance of success within a fixed number.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "success": {
          "type": "number",
          "minimum": 1e-09,
          "maximum": 1
        },
        "trials": {
          "type": "integer",
          "minimum": 1,
          "maximum": 100000000
        },
        "reliability": {
          "type": "number",
          "minimum": 1e-10,
          "maximum": 0.9999999999
        }
      },
      "required": [
        "success",
        "trials",
        "reliability"
      ],
      "additionalProperties": false
    },
    "outputSchema": {
      "type": "object",
      "properties": {
        "within": {
          "type": "number"
        },
        "attempts_needed": {
          "type": "integer"
        },
        "expected": {
          "type": "number"
        },
        "still_waiting": {
          "type": "number"
        }
      },
      "required": [
        "within",
        "attempts_needed",
        "expected",
        "still_waiting"
      ],
      "additionalProperties": false
    },
    "example": {
      "success": 0.25,
      "trials": 2,
      "reliability": 0.9
    }
  },
  {
    "name": "prob.consecutive_run",
    "description": "Calculate the chance and first-completion distribution of a run of consecutive successes within a fixed horizon.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "probability": {
          "type": "number",
          "minimum": 0,
          "maximum": 1
        },
        "run": {
          "type": "integer",
          "minimum": 1,
          "maximum": 80
        },
        "trials": {
          "type": "integer",
          "minimum": 1,
          "maximum": 600
        }
      },
      "required": [
        "probability",
        "run",
        "trials"
      ],
      "additionalProperties": false
    },
    "outputSchema": {
      "type": "object",
      "properties": {
        "reached": {
          "type": "number"
        },
        "still_waiting": {
          "type": "number"
        },
        "first_completion": {
          "type": "array",
          "items": {
            "type": "number"
          }
        }
      },
      "required": [
        "reached",
        "still_waiting",
        "first_completion"
      ],
      "additionalProperties": false
    },
    "example": {
      "probability": 0.5,
      "run": 2,
      "trials": 3
    }
  },
  {
    "name": "prob.bayes_evidence",
    "description": "Update mutually exclusive hypotheses with conditionally independent observations given a prior and likelihood vectors.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "prior": {
          "type": "array",
          "items": {
            "type": "number",
            "minimum": 0,
            "maximum": 1
          },
          "minItems": 2,
          "maxItems": 40
        },
        "likelihoods": {
          "type": "array",
          "items": {
            "type": "array",
            "items": {
              "type": "number",
              "minimum": 0,
              "maximum": 1
            },
            "minItems": 2,
            "maxItems": 40
          },
          "minItems": 1,
          "maxItems": 100
        }
      },
      "required": [
        "prior",
        "likelihoods"
      ],
      "additionalProperties": false
    },
    "outputSchema": {
      "type": "object",
      "properties": {
        "posterior": {
          "type": "array",
          "items": {
            "type": "number"
          }
        },
        "history": {
          "type": "array"
        },
        "log_evidence": {
          "type": "number"
        },
        "leading_index": {
          "type": "integer"
        }
      },
      "required": [
        "posterior",
        "history",
        "log_evidence",
        "leading_index"
      ],
      "additionalProperties": false
    },
    "example": {
      "prior": [
        0.75,
        0.25
      ],
      "likelihoods": [
        [
          0.2,
          0.6
        ],
        [
          0.4,
          0.8
        ]
      ]
    }
  },
  {
    "name": "prob.gamma_poisson",
    "description": "Update a gamma shape-rate prior with Poisson event counts and exposure. Report a credible rate interval and next-exposure predictive moments.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "events": {
          "type": "integer",
          "minimum": 0,
          "maximum": 10000
        },
        "exposure": {
          "type": "number",
          "minimum": 1e-12,
          "maximum": 1000000000000.0
        },
        "prior_shape": {
          "type": "number",
          "minimum": 0.05,
          "maximum": 10000
        },
        "prior_rate": {
          "type": "number",
          "minimum": 1e-12,
          "maximum": 1000000000000.0
        },
        "future_exposure": {
          "type": "number",
          "minimum": 0,
          "maximum": 1000000000000.0
        },
        "confidence": {
          "type": "number",
          "minimum": 0.001,
          "maximum": 0.999999
        }
      },
      "required": [
        "events",
        "exposure",
        "prior_shape",
        "prior_rate",
        "future_exposure",
        "confidence"
      ],
      "additionalProperties": false
    },
    "outputSchema": {
      "type": "object",
      "properties": {
        "shape": {
          "type": "number"
        },
        "rate": {
          "type": "number"
        },
        "posterior_mean": {
          "type": "number"
        },
        "lower": {
          "type": "number"
        },
        "upper": {
          "type": "number"
        },
        "expected_events": {
          "type": "number"
        },
        "predictive_variance": {
          "type": "number"
        }
      },
      "required": [
        "shape",
        "rate",
        "posterior_mean",
        "lower",
        "upper",
        "expected_events",
        "predictive_variance"
      ],
      "additionalProperties": false
    },
    "example": {
      "events": 8,
      "exposure": 3,
      "prior_shape": 2,
      "prior_rate": 2,
      "future_exposure": 10,
      "confidence": 0.95
    }
  },
  {
    "name": "prob.beta_superiority",
    "description": "Compute the exact finite-sum chance that one independent beta-distributed rate exceeds another, for positive integer shapes.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "a_left": {
          "type": "integer",
          "minimum": 1,
          "maximum": 3000
        },
        "b_left": {
          "type": "integer",
          "minimum": 1,
          "maximum": 3000
        },
        "a_right": {
          "type": "integer",
          "minimum": 1,
          "maximum": 3000
        },
        "b_right": {
          "type": "integer",
          "minimum": 1,
          "maximum": 3000
        }
      },
      "required": [
        "a_left",
        "b_left",
        "a_right",
        "b_right"
      ],
      "additionalProperties": false
    },
    "outputSchema": {
      "type": "object",
      "properties": {
        "left_higher": {
          "type": "number"
        },
        "right_higher": {
          "type": "number"
        },
        "expected_difference": {
          "type": "number"
        }
      },
      "required": [
        "left_higher",
        "right_higher",
        "expected_difference"
      ],
      "additionalProperties": false
    },
    "example": {
      "a_left": 2,
      "b_left": 1,
      "a_right": 1,
      "b_right": 1
    }
  },
  {
    "name": "prob.mutual_information",
    "description": "Measure dependence of two categories from their joint count table using mutual information in bits and directional conditional entropies.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "counts": {
          "type": "array",
          "items": {
            "type": "array",
            "items": {
              "type": "number",
              "minimum": 0,
              "maximum": 1000000000000.0
            },
            "minItems": 2,
            "maxItems": 50
          },
          "minItems": 2,
          "maxItems": 50
        }
      },
      "required": [
        "counts"
      ],
      "additionalProperties": false
    },
    "outputSchema": {
      "type": "object",
      "properties": {
        "bits": {
          "type": "number"
        },
        "entropy_x": {
          "type": "number"
        },
        "entropy_y": {
          "type": "number"
        },
        "x_given_y": {
          "type": "number"
        },
        "y_given_x": {
          "type": "number"
        },
        "normalized": {
          "type": [
            "number",
            "null"
          ]
        }
      },
      "required": [
        "bits",
        "entropy_x",
        "entropy_y",
        "x_given_y",
        "y_given_x",
        "normalized"
      ],
      "additionalProperties": false
    },
    "example": {
      "counts": [
        [
          10,
          0
        ],
        [
          0,
          10
        ]
      ]
    }
  },
  {
    "name": "prob.weibull_life",
    "description": "Evaluate a Weibull lifetime model, conditional survival over the next operating interval, mean life and median.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "shape": {
          "type": "number",
          "minimum": 0.1,
          "maximum": 30
        },
        "scale": {
          "type": "number",
          "minimum": 1e-12,
          "maximum": 1000000000000.0
        },
        "age": {
          "type": "number",
          "minimum": 0,
          "maximum": 1000000000000.0
        },
        "additional": {
          "type": "number",
          "minimum": 0,
          "maximum": 1000000000000.0
        }
      },
      "required": [
        "shape",
        "scale",
        "age",
        "additional"
      ],
      "additionalProperties": false
    },
    "outputSchema": {
      "type": "object",
      "properties": {
        "survival": {
          "type": "number"
        },
        "conditional_survival": {
          "type": "number"
        },
        "mean_life": {
          "type": "number"
        },
        "median_life": {
          "type": "number"
        }
      },
      "required": [
        "survival",
        "conditional_survival",
        "mean_life",
        "median_life"
      ],
      "additionalProperties": false
    },
    "example": {
      "shape": 1,
      "scale": 1000,
      "age": 1000,
      "additional": 1000
    }
  },
  {
    "name": "prob.compound_counts",
    "description": "Aggregate a Poisson number of independent nonnegative integer losses by Panjer recursion, with explicit truncated mass.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "rate": {
          "type": "number",
          "minimum": 0,
          "maximum": 100
        },
        "severity": {
          "type": "array",
          "items": {
            "type": "number",
            "minimum": 0,
            "maximum": 1
          },
          "minItems": 2,
          "maxItems": 100
        },
        "maximum": {
          "type": "integer",
          "minimum": 1,
          "maximum": 500
        }
      },
      "required": [
        "rate",
        "severity",
        "maximum"
      ],
      "additionalProperties": false
    },
    "outputSchema": {
      "type": "object",
      "properties": {
        "mass": {
          "type": "array",
          "items": {
            "type": "number"
          }
        },
        "overflow": {
          "type": "number"
        },
        "mean": {
          "type": "number"
        },
        "variance": {
          "type": "number"
        }
      },
      "required": [
        "mass",
        "overflow",
        "mean",
        "variance"
      ],
      "additionalProperties": false
    },
    "example": {
      "rate": 2,
      "severity": [
        0,
        1
      ],
      "maximum": 2
    }
  }
]
;
const manifest=Object.freeze(Object.fromEntries(specs.map(s=>[s.name,s])));
const ops=Object.create(null);
const need=(c,m)=>{if(!c)throw new ExecRefused(m||"Invalid probability arguments");};
const sum=a=>a.reduce((x,y)=>x+y,0);
function add(name,fn){need(Object.hasOwn(manifest,name)&&!Object.hasOwn(ops,name),"Unexpected probability route");ops[name]=fn;}
function check(v,s,depth=0){
 need(depth<=24,"Probability JSON nesting limit");
 const type=v===null?'null':Array.isArray(v)?'array':typeof v;
 const ts=Array.isArray(s.type)?s.type:s.type?[s.type]:null;
 let actual=type;
 if(type==='number'){need(Number.isFinite(v)&&Math.abs(v)<=1e300,"Nonfinite number");if(ts?.includes('integer')&&Number.isSafeInteger(v))actual='integer';}
 need(!ts||ts.includes(actual),"Probability JSON type mismatch");
 if(s.enum)need(s.enum.includes(v),"Unexpected enum");
 if(type==='number')need(v>=(s.minimum??-1e300)&&v<=(s.maximum??1e300),"Probability numeric bounds");
 else if(type==='string'){need(!/[\uD800-\uDFFF]/u.test(v),"Invalid Unicode");const n=[...v].length;need(n>=(s.minLength??0)&&n<=(s.maxLength??1000000),"Probability text size");}
 else if(type==='array'){need(v.length>=(s.minItems??0)&&v.length<=(s.maxItems??50000),"Probability list size");for(const x of v)check(x,s.items??{},depth+1);}
 else if(type==='object'){const props=s.properties??{},keys=Object.keys(v);need((s.required??[]).every(k=>Object.hasOwn(v,k)),"Missing probability field");for(const k of keys){need(k.length<=256&&!['__proto__','constructor','prototype'].includes(k),"Unsupported object key");need(s.additionalProperties!==false||Object.hasOwn(props,k),"Extra probability field");check(v[k],Object.hasOwn(props,k)?props[k]:{},depth+1);}}
 else need(type==='boolean'||type==='null',"Invalid JSON value");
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

function wb_regular_den(w_x){
  return ((Math.abs(w_x)>=1e-150)?w_x:((w_x>=0)?1e-150:(-1e-150)));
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

add("prob.poisson_binomial",({probabilities:w_probabilities,minimum:w_minimum})=>{
  let w_i,w_j,w_k,w_n,w_p,w_tail,w_variance,w_weights,steps=0;
  w_n=w_probabilities.length;
  need((w_minimum<=w_n),"Minimum exceeds the number of trials");
  w_weights=wb_zero_vector((w_n+(1)));
  w_weights[0]=1;
  w_variance=0;
  const stop1=w_n;for(let tick1=0;tick1<stop1;tick1++){
    w_i=tick1;need(++steps<=250000,"Iteration limit");
    w_p=w_probabilities[w_i];
    w_variance=(w_variance+((w_p*((1-(w_p))))));
    const stop2=(w_i+(1));for(let tick2=0;tick2<stop2;tick2++){
      w_j=tick2;need(++steps<=250000,"Iteration limit");
      w_k=((w_i+(1))-(w_j));
      w_weights[w_k]=((w_weights[w_k]*((1-(w_p))))+((w_weights[(w_k-(1))]*(w_p))));
    }
    w_weights[0]=(w_weights[0]*((1-(w_p))));
  }
  w_tail=0;
  const stop3=(w_n+(1));for(let tick3=w_minimum;tick3<stop3;tick3++){
    w_k=tick3;need(++steps<=250000,"Iteration limit");
    w_tail=(w_tail+(w_weights[w_k]));
  }
  return {"mass":w_weights,"at_least":Math.min(1,w_tail),"expected":sum(w_probabilities),"variance":w_variance};
});


add("prob.multinomial",({counts:w_counts,probabilities:w_probabilities})=>{
  let w_covariance,w_expected,w_i,w_j,w_log_mass,w_n,w_p,w_possible,w_row,steps=0;
  need(((w_counts.length===w_probabilities.length)&&(Math.abs((sum(w_probabilities)-(1)))<=1e-10)),"Align counts and probabilities summing to one");
  w_n=sum(w_counts);
  w_log_mass=wb_log_gamma((w_n+(1)));
  w_expected=[];
  w_covariance=[];
  w_possible=true;
  const stop1=w_counts.length;for(let tick1=0;tick1<stop1;tick1++){
    w_i=tick1;need(++steps<=250000,"Iteration limit");
    w_p=w_probabilities[w_i];
    w_expected.push((w_n*(w_p)));
    w_log_mass=(w_log_mass-(wb_log_gamma((w_counts[w_i]+(1)))));
    if(((w_counts[w_i]>0)&&(w_p===0))){
      w_possible=false;
    }
    if((w_p>0)){
      w_log_mass=(w_log_mass+((w_counts[w_i]*(Math.log(w_p)))));
    }
    w_row=[];
    const stop2=w_counts.length;for(let tick2=0;tick2<stop2;tick2++){
      w_j=tick2;need(++steps<=250000,"Iteration limit");
      w_row.push(((w_n*(w_p))*((((w_i===w_j)?1:0)-(w_probabilities[w_j])))));
    }
    w_covariance.push(w_row);
  }
  return {"mass":(w_possible?Math.min(1,Math.exp(w_log_mass)):0),"log_mass":(w_possible?w_log_mass:null),"expected":w_expected,"covariance":w_covariance};
});


add("prob.geometric_wait",({success:w_success,trials:w_trials,reliability:w_reliability})=>{
  let w_logp,w_needed;
  w_logp=((w_success<1)?Math.log1p((-w_success)):0);
  w_needed=((w_success<1)?Math.max(1,Math.ceil((Math.log1p((-w_reliability))/(w_logp)))):1);
  return {"within":((w_success<1)?(-Math.expm1((w_trials*(w_logp)))):1),"attempts_needed":w_needed,"expected":(1/(w_success)),"still_waiting":((w_success<1)?Math.exp((w_trials*(w_logp))):0)};
});


add("prob.consecutive_run",({probability:w_probability,run:w_run,trials:w_trials})=>{
  let w_hits,w_i,w_j,w_new,w_state,steps=0;
  w_state=wb_zero_vector(w_run);
  w_state[0]=1;
  w_hits=[];
  const stop1=w_trials;for(let tick1=0;tick1<stop1;tick1++){
    w_i=tick1;need(++steps<=250000,"Iteration limit");
    w_hits.push((w_state[(w_run-(1))]*(w_probability)));
    w_new=[(sum(w_state)*((1-(w_probability))))];
    const stop2=w_run;for(let tick2=1;tick2<stop2;tick2++){
      w_j=tick2;need(++steps<=250000,"Iteration limit");
      w_new.push((w_state[(w_j-(1))]*(w_probability)));
    }
    w_state=w_new;
  }
  return {"reached":Math.min(1,sum(w_hits)),"still_waiting":Math.min(1,sum(w_state)),"first_completion":w_hits};
});


add("prob.bayes_evidence",({prior:w_prior,likelihoods:w_likelihoods})=>{
  let w_best,w_history,w_j,w_logp,w_obs,w_post,w_row,w_z,steps=0;
  need((Math.abs((sum(w_prior)-(1)))<=1e-10),"Prior must sum to one");
  w_post=w_prior.slice();
  w_history=[];
  w_logp=0;
  for(w_obs of w_likelihoods){
    need(++steps<=250000,"Iteration limit");
    need((w_obs.length===w_prior.length),"Include a likelihood for every hypothesis");
    w_row=[];
    const stop1=w_post.length;for(let tick1=0;tick1<stop1;tick1++){
      w_j=tick1;need(++steps<=250000,"Iteration limit");
      w_row.push((w_post[w_j]*(w_obs[w_j])));
    }
    w_z=sum(w_row);
    need((w_z>0),"Observation has zero predictive probability");
    w_logp=(w_logp+(Math.log(w_z)));
    const stop2=w_row.length;for(let tick2=0;tick2<stop2;tick2++){
      w_j=tick2;need(++steps<=250000,"Iteration limit");
      w_row[w_j]=(w_row[w_j]/(w_z));
    }
    w_post=w_row;
    w_history.push(w_post);
  }
  w_best=0;
  const stop3=w_post.length;for(let tick3=0;tick3<stop3;tick3++){
    w_j=tick3;need(++steps<=250000,"Iteration limit");
    if((w_post[w_j]>w_post[w_best])){
      w_best=w_j;
    }
  }
  return {"posterior":w_post,"history":w_history,"log_evidence":w_logp,"leading_index":w_best};
});


add("prob.gamma_poisson",({events:w_events,exposure:w_exposure,prior_shape:w_prior_shape,prior_rate:w_prior_rate,future_exposure:w_future_exposure,confidence:w_confidence})=>{
  let w_a,w_alpha,w_b,w_expected;
  w_a=(w_events+(w_prior_shape));
  w_b=(w_exposure+(w_prior_rate));
  w_alpha=((1-(w_confidence))/(2));
  w_expected=((w_a*(w_future_exposure))/(w_b));
  return {"shape":w_a,"rate":w_b,"posterior_mean":(w_a/(w_b)),"lower":(wb_gamma_quantile(w_a,w_alpha)/(w_b)),"upper":(wb_gamma_quantile(w_a,(1-(w_alpha)))/(w_b)),"expected_events":w_expected,"predictive_variance":(w_expected*((1+((w_future_exposure/(w_b))))))};
});


add("prob.beta_superiority",({a_left:w_a_left,b_left:w_b_left,a_right:w_a_right,b_right:w_b_right})=>{
  let w_j,w_logp,w_p,steps=0;
  w_logp=(((wb_log_gamma((w_b_left+(w_b_right)))+(wb_log_gamma((w_a_right+(w_b_right)))))-(wb_log_gamma(((w_a_right+(w_b_left))+(w_b_right)))))-(wb_log_gamma(w_b_right)));
  w_p=0;
  const stop1=w_a_left;for(let tick1=0;tick1<stop1;tick1++){
    w_j=tick1;need(++steps<=250000,"Iteration limit");
    w_p=(w_p+(Math.exp(w_logp)));
    w_logp=(w_logp+(Math.log((((w_a_right+(w_j))*((w_b_left+(w_j))))/(((w_j+(1))*((((w_a_right+(w_b_left))+(w_b_right))+(w_j)))))))));
  }
  w_p=Math.min(w_p,1);
  return {"left_higher":w_p,"right_higher":(1-(w_p)),"expected_difference":((w_a_left/((w_a_left+(w_b_left))))-((w_a_right/((w_a_right+(w_b_right))))))};
});


add("prob.mutual_information",({counts:w_counts})=>{
  let w_bits,w_cols,w_d,w_hx,w_hy,w_i,w_j,w_r,w_rows,w_total,w_w,w_weight,steps=0;
  w_d=w_counts[0].length;
  w_cols=wb_zero_vector(w_d);
  w_rows=[];
  for(w_r of w_counts){
    need(++steps<=250000,"Iteration limit");
    need((w_r.length===w_d),"Use a rectangular joint table");
    w_rows.push(sum(w_r));
    const stop1=w_d;for(let tick1=0;tick1<stop1;tick1++){
      w_j=tick1;need(++steps<=250000,"Iteration limit");
      w_cols[w_j]=(w_cols[w_j]+(w_r[w_j]));
    }
  }
  w_total=sum(w_rows);
  need((w_total>0),"No probability mass");
  w_hx=0;
  w_hy=0;
  w_bits=0;
  for(w_w of w_rows){
    need(++steps<=250000,"Iteration limit");
    if((w_w>0)){
      w_hx=(w_hx-(((w_w/(w_total))*(Math.log2((w_w/(w_total)))))));
    }
  }
  for(w_w of w_cols){
    need(++steps<=250000,"Iteration limit");
    if((w_w>0)){
      w_hy=(w_hy-(((w_w/(w_total))*(Math.log2((w_w/(w_total)))))));
    }
  }
  const stop2=w_rows.length;for(let tick2=0;tick2<stop2;tick2++){
    w_i=tick2;need(++steps<=250000,"Iteration limit");
    const stop3=w_d;for(let tick3=0;tick3<stop3;tick3++){
      w_j=tick3;need(++steps<=250000,"Iteration limit");
      w_weight=w_counts[w_i][w_j];
      if((w_weight>0)){
        w_bits=(w_bits+(((w_weight/(w_total))*(Math.log2(((w_weight*(w_total))/((w_rows[w_i]*(w_cols[w_j])))))))));
      }
    }
  }
  w_bits=Math.max(0,Math.min(w_hx,w_hy,w_bits));
  return {"bits":w_bits,"entropy_x":w_hx,"entropy_y":w_hy,"x_given_y":(w_hx-(w_bits)),"y_given_x":(w_hy-(w_bits)),"normalized":(((w_hx*(w_hy))>0)?(w_bits/(Math.sqrt((w_hx*(w_hy))))):null)};
});


add("prob.weibull_life",({shape:w_shape,scale:w_scale,age:w_age,additional:w_additional})=>{
  let w_change,w_initial,w_log_age,w_q;
  w_log_age=(w_age?(w_shape*(Math.log((w_age/(w_scale))))):(-800));
  w_initial=((w_log_age<690)?Math.exp(w_log_age):1e+300);
  w_q=0;
  if((w_additional===0)){
    w_q=1;
  }else{
    if((w_age>0)){
      w_change=(w_shape*(Math.log1p((w_additional/(w_age)))));
      if(((w_change<690)&&((w_log_age+(w_change))<690))){
        w_q=Math.exp(((-w_initial)*(Math.expm1(w_change))));
      }
    }else{
      if(((w_shape*(Math.log((w_additional/(w_scale)))))<690)){
        w_q=Math.exp((-((w_additional/(w_scale))**(w_shape))));
      }
    }
  }
  return {"survival":Math.exp((-w_initial)),"conditional_survival":w_q,"mean_life":(w_scale*(Math.exp(wb_log_gamma((1+((1/(w_shape)))))))),"median_life":(w_scale*((Math.log(2)**((1/(w_shape))))))};
});


add("prob.compound_counts",({rate:w_rate,severity:w_severity,maximum:w_maximum})=>{
  let w_acc,w_first,w_i,w_j,w_mass,w_second,steps=0;
  need((Math.abs((sum(w_severity)-(1)))<1e-10),"Severity probabilities must start at zero and sum to one");
  w_mass=[Math.exp((w_rate*((w_severity[0]-(1)))))];
  w_first=0;
  w_second=0;
  const stop1=w_severity.length;for(let tick1=0;tick1<stop1;tick1++){
    w_j=tick1;need(++steps<=250000,"Iteration limit");
    w_first=(w_first+((w_j*(w_severity[w_j]))));
    w_second=(w_second+(((w_j*(w_j))*(w_severity[w_j]))));
  }
  const stop2=(w_maximum+(1));for(let tick2=1;tick2<stop2;tick2++){
    w_i=tick2;need(++steps<=250000,"Iteration limit");
    w_acc=0;
    const stop3=Math.min((w_i+(1)),w_severity.length);for(let tick3=1;tick3<stop3;tick3++){
      w_j=tick3;need(++steps<=250000,"Iteration limit");
      w_acc=(w_acc+(((w_j*(w_severity[w_j]))*(w_mass[(w_i-(w_j))]))));
    }
    w_mass.push(((w_rate*(w_acc))/(w_i)));
  }
  return {"mass":w_mass,"overflow":Math.max(0,(1-(sum(w_mass)))),"mean":(w_rate*(w_first)),"variance":(w_rate*(w_second))};
});


need(Object.keys(ops).length===specs.length,"Probability registry mismatch");
return {descriptions:Object.freeze(Object.fromEntries(specs.map(s=>[s.name,s.description]))),fields:Object.freeze(Object.fromEntries(specs.map(s=>[s.name,s.inputSchema.required]))),compute(route,args){
  need(Object.hasOwn(ops,route),"Unknown probability operation");
  check(args,manifest[route].inputSchema);
  need(new TextEncoder().encode(JSON.stringify(args)).length<=32768,"Probability input size");
  const result=ops[route](args);
  check(result,manifest[route].outputSchema);
  need(new TextEncoder().encode(JSON.stringify(result)).length<=1000000,"Probability output size");
  return result;
}};
})();
export const toolNames=Object.freeze(Object.keys(W82_PROBABILITY.descriptions));
export const computeProbability=(route,args)=>W82_PROBABILITY.compute(route,args);
