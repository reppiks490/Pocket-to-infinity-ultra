class ExecRefused extends Error {}
// Fixed local learning schemas and handlers. No user-supplied schema or external actions.
const W82_LEARNING=(()=>{
const specs=[
  {
    "name": "learn.prepare",
    "description": "Fit median imputation and interquartile scaling only on training features, then apply the same transform to held-out rows.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "train": {
          "type": "array",
          "items": {
            "type": "array",
            "items": {
              "type": [
                "number",
                "null"
              ],
              "minimum": -1000000.0,
              "maximum": 1000000.0
            },
            "minItems": 1,
            "maxItems": 16
          },
          "minItems": 2,
          "maxItems": 140
        },
        "predict": {
          "type": "array",
          "items": {
            "type": "array",
            "items": {
              "type": [
                "number",
                "null"
              ],
              "minimum": -1000000.0,
              "maximum": 1000000.0
            },
            "minItems": 1,
            "maxItems": 16
          },
          "minItems": 1,
          "maxItems": 100
        }
      },
      "required": [
        "train",
        "predict"
      ],
      "additionalProperties": false
    },
    "outputSchema": {
      "type": "object",
      "properties": {
        "train": {
          "type": "array"
        },
        "predict": {
          "type": "array"
        },
        "medians": {
          "type": "array",
          "items": {
            "type": "number"
          }
        },
        "scales": {
          "type": "array",
          "items": {
            "type": "number"
          }
        },
        "imputed": {
          "type": "integer"
        },
        "constant_iqr": {
          "type": "array",
          "items": {
            "type": "integer"
          }
        }
      },
      "required": [
        "train",
        "predict",
        "medians",
        "scales",
        "imputed",
        "constant_iqr"
      ],
      "additionalProperties": false
    },
    "example": {
      "train": [
        [
          1,
          2
        ],
        [
          3,
          null
        ],
        [
          5,
          2
        ]
      ],
      "predict": [
        [
          null,
          8
        ],
        [
          7,
          2
        ]
      ]
    }
  },
  {
    "name": "learn.ridge",
    "description": "Fit a multivariate ridge regression with an unpenalized intercept, predict new rows and report in-sample residuals.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "train": {
          "type": "array",
          "items": {
            "type": "array",
            "items": {
              "type": "number",
              "minimum": -1000000.0,
              "maximum": 1000000.0
            },
            "minItems": 1,
            "maxItems": 16
          },
          "minItems": 2,
          "maxItems": 140
        },
        "target": {
          "type": "array",
          "items": {
            "type": "number",
            "minimum": -1000000.0,
            "maximum": 1000000.0
          },
          "minItems": 2,
          "maxItems": 140
        },
        "predict": {
          "type": "array",
          "items": {
            "type": "array",
            "items": {
              "type": "number",
              "minimum": -1000000.0,
              "maximum": 1000000.0
            },
            "minItems": 1,
            "maxItems": 16
          },
          "minItems": 1,
          "maxItems": 100
        },
        "penalty": {
          "type": "number",
          "minimum": 1e-08,
          "maximum": 100000000.0
        }
      },
      "required": [
        "train",
        "target",
        "predict",
        "penalty"
      ],
      "additionalProperties": false
    },
    "outputSchema": {
      "type": "object",
      "properties": {
        "coefficients": {
          "type": "array",
          "items": {
            "type": "number"
          }
        },
        "intercept": {
          "type": "number"
        },
        "predictions": {
          "type": "array",
          "items": {
            "type": "number"
          }
        },
        "fitted": {
          "type": "array",
          "items": {
            "type": "number"
          }
        },
        "residuals": {
          "type": "array",
          "items": {
            "type": "number"
          }
        },
        "train_rmse": {
          "type": "number"
        }
      },
      "required": [
        "coefficients",
        "intercept",
        "predictions",
        "fitted",
        "residuals",
        "train_rmse"
      ],
      "additionalProperties": false
    },
    "example": {
      "train": [
        [
          0
        ],
        [
          1
        ],
        [
          2
        ],
        [
          3
        ]
      ],
      "target": [
        1,
        3,
        5,
        7
      ],
      "predict": [
        [
          1.5
        ],
        [
          4
        ]
      ],
      "penalty": 5
    }
  },
  {
    "name": "learn.lasso",
    "description": "Fit sparse linear regression by coordinate descent, minimizing half mean squared error plus an L1 penalty. Reports convergence.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "train": {
          "type": "array",
          "items": {
            "type": "array",
            "items": {
              "type": "number",
              "minimum": -1000000.0,
              "maximum": 1000000.0
            },
            "minItems": 1,
            "maxItems": 16
          },
          "minItems": 2,
          "maxItems": 140
        },
        "target": {
          "type": "array",
          "items": {
            "type": "number",
            "minimum": -1000000.0,
            "maximum": 1000000.0
          },
          "minItems": 2,
          "maxItems": 140
        },
        "predict": {
          "type": "array",
          "items": {
            "type": "array",
            "items": {
              "type": "number",
              "minimum": -1000000.0,
              "maximum": 1000000.0
            },
            "minItems": 1,
            "maxItems": 16
          },
          "minItems": 1,
          "maxItems": 100
        },
        "alpha": {
          "type": "number",
          "minimum": 1e-09,
          "maximum": 100000000.0
        },
        "sweeps": {
          "type": "integer",
          "minimum": 1,
          "maximum": 200
        }
      },
      "required": [
        "train",
        "target",
        "predict",
        "alpha",
        "sweeps"
      ],
      "additionalProperties": false
    },
    "outputSchema": {
      "type": "object",
      "properties": {
        "coefficients": {
          "type": "array",
          "items": {
            "type": "number"
          }
        },
        "intercept": {
          "type": "number"
        },
        "active": {
          "type": "array",
          "items": {
            "type": "integer"
          }
        },
        "predictions": {
          "type": "array",
          "items": {
            "type": "number"
          }
        },
        "iterations": {
          "type": "integer"
        },
        "converged": {
          "type": "boolean"
        }
      },
      "required": [
        "coefficients",
        "intercept",
        "active",
        "predictions",
        "iterations",
        "converged"
      ],
      "additionalProperties": false
    },
    "example": {
      "train": [
        [
          0
        ],
        [
          1
        ],
        [
          2
        ],
        [
          3
        ]
      ],
      "target": [
        1,
        3,
        5,
        7
      ],
      "predict": [
        [
          1.5
        ],
        [
          4
        ]
      ],
      "alpha": 1.25,
      "sweeps": 30
    }
  }
];
const manifest=Object.freeze(Object.fromEntries(specs.map(s=>[s.name,s])));
const ops=Object.create(null);
const need=(c,m)=>{if(!c)throw new ExecRefused(m||"Invalid learning arguments");};
const sum=a=>a.reduce((x,y)=>x+y,0);
const asc=(a,b)=>a-b;
function add(name,fn){need(Object.hasOwn(manifest,name)&&!Object.hasOwn(ops,name),"Unexpected learning route");ops[name]=fn;}
function check(v,s,depth=0){
 need(depth<=24,"Learning JSON nesting limit");
 const type=v===null?'null':Array.isArray(v)?'array':typeof v;
 const ts=Array.isArray(s.type)?s.type:s.type?[s.type]:null;
 let actual=type;
 if(type==='number'){need(Number.isFinite(v)&&Math.abs(v)<=1e300,"Nonfinite number");if(ts?.includes('integer')&&Number.isSafeInteger(v))actual='integer';}
 need(!ts||ts.includes(actual),"Learning JSON type mismatch");
 if(s.enum)need(s.enum.includes(v),"Unexpected enum");
 if(type==='number')need(v>=(s.minimum??-1e300)&&v<=(s.maximum??1e300),"Learning numeric bounds");
 else if(type==='string'){need(!/[\uD800-\uDFFF]/u.test(v),"Invalid Unicode");const n=[...v].length;need(n>=(s.minLength??0)&&n<=(s.maxLength??1000000),"Learning text size");}
 else if(type==='array'){need(v.length>=(s.minItems??0)&&v.length<=(s.maxItems??50000),"Learning list size");for(const x of v)check(x,s.items??{},depth+1);}
 else if(type==='object'){const props=s.properties??{},keys=Object.keys(v);need((s.required??[]).every(k=>Object.hasOwn(v,k)),"Missing learning field");for(const k of keys){need(k.length<=256&&!['__proto__','constructor','prototype'].includes(k),"Unsupported object key");need(s.additionalProperties!==false||Object.hasOwn(props,k),"Extra learning field");check(v[k],Object.hasOwn(props,k)?props[k]:{},depth+1);}}
 else need(type==='boolean'||type==='null',"Invalid JSON value");
}
function wb_column_count(w_train,w_predict){
  let w_d,w_r,steps=0;
  w_d=w_train[0].length;
  for(w_r of w_train){
    need(++steps<=250000,"Iteration limit");
    need((w_r.length===w_d),"Training matrix must be rectangular");
  }
  for(w_r of w_predict){
    need(++steps<=250000,"Iteration limit");
    need((w_r.length===w_d),"Prediction features differ from the training data");
  }
  return w_d;
}
function wb_lasso_sweep(w_features,w_center,w_coef,w_residual,w_alpha){
  let w_change,w_delta,w_error,w_i,w_inner,w_j,w_next_value,w_norm,w_t,w_weights,steps=0;
  w_weights=w_coef.slice();
  w_error=w_residual.slice();
  w_change=0;
  const stop1=w_center.length;for(let tick1=0;tick1<stop1;tick1++){
    w_j=tick1;need(++steps<=250000,"Iteration limit");
    w_inner=0;
    w_norm=0;
    const stop2=w_features.length;for(let tick2=0;tick2<stop2;tick2++){
      w_i=tick2;need(++steps<=250000,"Iteration limit");
      w_t=(w_features[w_i][w_j]-(w_center[w_j]));
      w_norm=(w_norm+((w_t*(w_t))));
      w_inner=(w_inner+((w_t*((w_error[w_i]+((w_t*(w_weights[w_j]))))))));
    }
    w_next_value=0;
    if((w_norm>1e-16)){
      if((w_inner>w_alpha)){
        w_next_value=((w_inner-(w_alpha))/(w_norm));
      }else{
        if((w_inner<(-w_alpha))){
          w_next_value=((w_inner+(w_alpha))/(w_norm));
        }
      }
    }
    w_delta=(w_next_value-(w_weights[w_j]));
    w_weights[w_j]=w_next_value;
    w_change=Math.max(w_change,Math.abs(w_delta));
    const stop3=w_features.length;for(let tick3=0;tick3<stop3;tick3++){
      w_i=tick3;need(++steps<=250000,"Iteration limit");
      w_error[w_i]=(w_error[w_i]-(((w_features[w_i][w_j]-(w_center[w_j]))*(w_delta))));
    }
  }
  return {"beta":w_weights,"residual":w_error,"change":w_change};
}
function wb_product(w_a,w_b){
  let w_i,w_total,steps=0;
  w_total=0;
  const stop1=w_a.length;for(let tick1=0;tick1<stop1;tick1++){
    w_i=tick1;need(++steps<=250000,"Iteration limit");
    w_total=(w_total+((w_a[w_i]*(w_b[w_i]))));
  }
  return w_total;
}
function wb_quantile_sorted(w_v,w_p){
  let w_i,w_u;
  w_u=((w_v.length-(1))*(w_p));
  w_i=Math.floor(w_u);
  return (w_v[w_i]+(((w_v[Math.ceil(w_u)]-(w_v[w_i]))*((w_u-(w_i))))));
}
function wb_spd_solve(w_gram,w_rhs){
  let w_L,w_acc,w_answer,w_forward,w_i,w_j,w_k,w_n,w_rev,w_x,steps=0;
  w_n=w_rhs.length;
  w_L=wb_zero_matrix(w_n,w_n);
  w_forward=wb_zero_vector(w_n);
  w_answer=wb_zero_vector(w_n);
  const stop1=w_n;for(let tick1=0;tick1<stop1;tick1++){
    w_i=tick1;need(++steps<=250000,"Iteration limit");
    const stop2=(w_i+(1));for(let tick2=0;tick2<stop2;tick2++){
      w_j=tick2;need(++steps<=250000,"Iteration limit");
      w_acc=w_gram[w_i][w_j];
      const stop3=w_j;for(let tick3=0;tick3<stop3;tick3++){
        w_k=tick3;need(++steps<=250000,"Iteration limit");
        w_acc=(w_acc-((w_L[w_i][w_k]*(w_L[w_j][w_k]))));
      }
      if((w_i===w_j)){
        need((w_acc>1e-18),"Poorly conditioned matrix. Rescale features or increase regularization");
        w_L[w_i][w_i]=Math.sqrt(w_acc);
      }else{
        w_L[w_i][w_j]=(w_acc/(w_L[w_j][w_j]));
      }
    }
    w_x=w_rhs[w_i];
    const stop4=w_i;for(let tick4=0;tick4<stop4;tick4++){
      w_j=tick4;need(++steps<=250000,"Iteration limit");
      w_x=(w_x-((w_L[w_i][w_j]*(w_forward[w_j]))));
    }
    w_forward[w_i]=(w_x/(w_L[w_i][w_i]));
  }
  const stop5=w_n;for(let tick5=0;tick5<stop5;tick5++){
    w_rev=tick5;need(++steps<=250000,"Iteration limit");
    w_i=((w_n-(1))-(w_rev));
    w_x=w_forward[w_i];
    const stop6=w_n;for(let tick6=(w_i+(1));tick6<stop6;tick6++){
      w_j=tick6;need(++steps<=250000,"Iteration limit");
      w_x=(w_x-((w_L[w_j][w_i]*(w_answer[w_j]))));
    }
    w_answer[w_i]=(w_x/(w_L[w_i][w_i]));
  }
  return w_answer;
}
function wb_zero_matrix(w_n,w_d){
  let w_i,w_out,steps=0;
  w_out=[];
  const stop1=w_n;for(let tick1=0;tick1<stop1;tick1++){
    w_i=tick1;need(++steps<=250000,"Iteration limit");
    w_out.push(wb_zero_vector(w_d));
  }
  return w_out;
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
add("learn.lasso",({train:w_train,target:w_target,predict:w_predict,alpha:w_alpha,sweeps:w_sweeps})=>{
  let w_active,w_avg,w_beta,w_center,w_d,w_done,w_err,w_forecasts,w_i,w_intercept,w_j,w_n,w_row,w_t,w_update,steps=0;
  w_d=wb_column_count(w_train,w_predict);
  w_n=w_train.length;
  need((w_n===w_target.length),"Supply one target per training row");
  w_center=wb_zero_vector(w_d);
  w_beta=wb_zero_vector(w_d);
  w_avg=(sum(w_target)/(w_n));
  w_err=[];
  const stop1=w_n;for(let tick1=0;tick1<stop1;tick1++){
    w_i=tick1;need(++steps<=250000,"Iteration limit");
    w_err.push((w_target[w_i]-(w_avg)));
    const stop2=w_d;for(let tick2=0;tick2<stop2;tick2++){
      w_j=tick2;need(++steps<=250000,"Iteration limit");
      w_center[w_j]=(w_center[w_j]+((w_train[w_i][w_j]/(w_n))));
    }
  }
  const stop3=w_sweeps;for(let tick3=0;tick3<stop3;tick3++){
    w_t=tick3;need(++steps<=250000,"Iteration limit");
    w_update=wb_lasso_sweep(w_train,w_center,w_beta,w_err,(w_alpha*(w_n)));
    w_err=w_update["residual"];
    w_beta=w_update["beta"];
    w_done=(w_update["change"]<1e-09);
    if(w_done){
      break;
    }
  }
  w_intercept=(w_avg-(wb_product(w_center,w_beta)));
  w_active=[];
  const stop4=w_d;for(let tick4=0;tick4<stop4;tick4++){
    w_j=tick4;need(++steps<=250000,"Iteration limit");
    if((w_beta[w_j]!==0)){
      w_active.push(w_j);
    }
  }
  w_forecasts=[];
  for(w_row of w_predict){
    need(++steps<=250000,"Iteration limit");
    w_forecasts.push((w_intercept+(wb_product(w_row,w_beta))));
  }
  return {"coefficients":w_beta,"intercept":w_intercept,"active":w_active,"predictions":w_forecasts,"iterations":(w_t+(1)),"converged":w_done};
});
add("learn.prepare",({train:w_train,predict:w_predict})=>{
  let w_center,w_constant,w_d,w_fitted,w_i,w_j,w_line,w_medians,w_missing,w_row,w_s,w_scales,w_transformed,w_values,w_width,steps=0;
  w_d=wb_column_count(w_train,w_predict);
  w_medians=[];
  w_scales=[];
  w_constant=[];
  const stop1=w_d;for(let tick1=0;tick1<stop1;tick1++){
    w_j=tick1;need(++steps<=250000,"Iteration limit");
    w_values=[];
    for(w_row of w_train){
      need(++steps<=250000,"Iteration limit");
      if((w_row[w_j]!==null)){
        w_values.push(w_row[w_j]);
      }
    }
    need((w_values.length>0),"Every training column must have an observed value");
    w_s=w_values.slice().sort(asc);
    w_center=wb_quantile_sorted(w_s,0.5);
    w_width=(wb_quantile_sorted(w_s,0.75)-(wb_quantile_sorted(w_s,0.25)));
    if((w_width<1e-12)){
      w_width=1;
      w_constant.push(w_j);
    }
    w_medians.push(w_center);
    w_scales.push(w_width);
  }
  w_fitted=[];
  w_transformed=[];
  w_missing=0;
  const stop2=(w_train.length+(w_predict.length));for(let tick2=0;tick2<stop2;tick2++){
    w_i=tick2;need(++steps<=250000,"Iteration limit");
    w_row=((w_i<w_train.length)?w_train[w_i]:w_predict[(w_i-(w_train.length))]);
    w_line=[];
    const stop3=w_d;for(let tick3=0;tick3<stop3;tick3++){
      w_j=tick3;need(++steps<=250000,"Iteration limit");
      if((w_row[w_j]===null)){
        w_line.push(0);
        w_missing=(w_missing+(1));
      }else{
        w_line.push(((w_row[w_j]-(w_medians[w_j]))/(w_scales[w_j])));
      }
    }
    if((w_i<w_train.length)){
      w_fitted.push(w_line);
    }else{
      w_transformed.push(w_line);
    }
  }
  return {"train":w_fitted,"predict":w_transformed,"medians":w_medians,"scales":w_scales,"imputed":w_missing,"constant_iqr":w_constant};
});
add("learn.ridge",({train:w_train,target:w_target,predict:w_predict,penalty:w_penalty})=>{
  let w_avg,w_beta,w_d,w_err,w_estimates,w_fitted,w_gram,w_i,w_intercept,w_j,w_k,w_means,w_n,w_r,w_rhs,w_ss,w_x,steps=0;
  w_d=wb_column_count(w_train,w_predict);
  w_n=w_train.length;
  need((w_n===w_target.length),"Match the number of targets to the number of rows");
  w_means=wb_zero_vector(w_d);
  w_avg=(sum(w_target)/(w_n));
  for(w_r of w_train){
    need(++steps<=250000,"Iteration limit");
    const stop1=w_d;for(let tick1=0;tick1<stop1;tick1++){
      w_j=tick1;need(++steps<=250000,"Iteration limit");
      w_means[w_j]=(w_means[w_j]+((w_r[w_j]/(w_n))));
    }
  }
  w_gram=wb_zero_matrix(w_d,w_d);
  w_rhs=wb_zero_vector(w_d);
  const stop2=w_n;for(let tick2=0;tick2<stop2;tick2++){
    w_i=tick2;need(++steps<=250000,"Iteration limit");
    const stop3=w_d;for(let tick3=0;tick3<stop3;tick3++){
      w_j=tick3;need(++steps<=250000,"Iteration limit");
      w_x=(w_train[w_i][w_j]-(w_means[w_j]));
      w_rhs[w_j]=(w_rhs[w_j]+((w_x*((w_target[w_i]-(w_avg))))));
      const stop4=w_d;for(let tick4=0;tick4<stop4;tick4++){
        w_k=tick4;need(++steps<=250000,"Iteration limit");
        w_gram[w_j][w_k]=(w_gram[w_j][w_k]+((w_x*((w_train[w_i][w_k]-(w_means[w_k]))))));
      }
    }
  }
  const stop5=w_d;for(let tick5=0;tick5<stop5;tick5++){
    w_j=tick5;need(++steps<=250000,"Iteration limit");
    w_gram[w_j][w_j]=(w_gram[w_j][w_j]+(w_penalty));
  }
  w_beta=wb_spd_solve(w_gram,w_rhs);
  w_intercept=(w_avg-(wb_product(w_means,w_beta)));
  w_estimates=[];
  for(w_r of w_predict){
    need(++steps<=250000,"Iteration limit");
    w_estimates.push((w_intercept+(wb_product(w_r,w_beta))));
  }
  w_fitted=[];
  w_err=[];
  w_ss=0;
  const stop6=w_n;for(let tick6=0;tick6<stop6;tick6++){
    w_i=tick6;need(++steps<=250000,"Iteration limit");
    w_fitted.push((w_intercept+(wb_product(w_train[w_i],w_beta))));
    w_err.push((w_target[w_i]-(w_fitted[w_i])));
    w_ss=(w_ss+((w_err[w_i]**(2))));
  }
  return {"coefficients":w_beta,"intercept":w_intercept,"predictions":w_estimates,"fitted":w_fitted,"residuals":w_err,"train_rmse":Math.sqrt((w_ss/(w_n)))};
});
need(Object.keys(ops).length===specs.length,"Learning registry mismatch");
return {descriptions:Object.freeze(Object.fromEntries(specs.map(s=>[s.name,s.description]))),fields:Object.freeze(Object.fromEntries(specs.map(s=>[s.name,s.inputSchema.required]))),compute(route,args){
  need(Object.hasOwn(ops,route),"Unknown learning operation");
  check(args,manifest[route].inputSchema);
  need(new TextEncoder().encode(JSON.stringify(args)).length<=32768,"Learning input size");
  const result=ops[route](args);
  check(result,manifest[route].outputSchema);
  need(new TextEncoder().encode(JSON.stringify(result)).length<=1000000,"Learning output size");
  return result;
}};
})();

export const toolNames=Object.freeze(Object.keys(W82_LEARNING.descriptions));
export const computeLearning=(name,args)=>W82_LEARNING.compute(name,args);
