class ExecRefused extends Error {}
// Fixed local learning schemas and handlers. No user-supplied schema or external actions.
const W82_LEARNING=(()=>{
const specs=[{"name": "learn.markov", "description": "Forecast state probabilities from an event sequence", "inputSchema": {"type": "object", "properties": {"states": {"type": "array", "items": {"type": "string", "minLength": 1, "maxLength": 96}, "minItems": 2, "maxItems": 4096}, "current": {"type": "string", "minLength": 1, "maxLength": 96}, "steps": {"type": "integer", "minimum": 1, "maximum": 256}}, "required": ["states", "current", "steps"], "additionalProperties": false}, "outputSchema": {"type": "object", "properties": {"order": {"type": "array", "items": {"type": "string"}}, "transition": {"type": "array"}, "distribution": {"type": "array", "items": {"type": "number"}}}, "required": ["order", "transition", "distribution"], "additionalProperties": false}, "example": {"states": ["low", "low", "high", "low", "high"], "current": "low", "steps": 3}, "expected": {"order": ["low", "high"]}}, {"name": "learn.viterbi", "description": "Infer the most probable hidden state path", "inputSchema": {"type": "object", "properties": {"initial": {"type": "array", "items": {"type": "number", "minimum": 0, "maximum": 1}, "minItems": 1, "maxItems": 32}, "transition": {"type": "array", "items": {"type": "array", "items": {"type": "number", "minimum": 0, "maximum": 1}, "minItems": 1, "maxItems": 32}, "minItems": 1, "maxItems": 32}, "emission": {"type": "array", "items": {"type": "array", "items": {"type": "number", "minimum": 0, "maximum": 1}, "minItems": 1, "maxItems": 32}, "minItems": 1, "maxItems": 32}, "observed": {"type": "array", "items": {"type": "integer", "minimum": 0, "maximum": 31}, "minItems": 1, "maxItems": 2048}}, "required": ["initial", "transition", "emission", "observed"], "additionalProperties": false}, "outputSchema": {"type": "object", "properties": {"path": {"type": "array", "items": {"type": "integer"}}, "logProbability": {"type": "number"}}, "required": ["path", "logProbability"], "additionalProperties": false}, "example": {"initial": [0.5, 0.5], "transition": [[0.8, 0.2], [0.3, 0.7]], "emission": [[0.7, 0.3], [0.1, 0.9]], "observed": [0, 1, 1, 0]}, "expected": {"path": [0, 0, 0, 0]}}];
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
add("learn.markov",({states,current,steps})=>{
 const order=[...new Set(states)],n=order.length;
 need(n<=32&&order.includes(current),"Use an observed current state and at most 32 distinct states");
 const ix=new Map(order.map((v,i)=>[v,i])),counts=Array.from({length:n},()=>Array(n).fill(0));
 for(let i=1;i<states.length;i++)counts[ix.get(states[i-1])][ix.get(states[i])]++;
 const transition=counts.map((r,i)=>{const total=sum(r);return r.map((x,j)=>total?x/total:Number(i===j))});
 let distribution=order.map(s=>Number(s===current));
 for(let t=0;t<steps;t++)distribution=order.map((_,j)=>sum(transition.map((r,i)=>r[j]*distribution[i])));
 return {order,transition,distribution};
});
add("learn.viterbi",({initial,transition,emission,observed})=>{
 const n=initial.length,k=emission[0].length;
 need(transition.length===n&&emission.length===n&&transition.every(r=>r.length===n)&&emission.every(r=>r.length===k)&&observed.every(x=>x<k),"Check state and observation counts");
 need([initial,...transition,...emission].every(r=>Math.abs(sum(r)-1)<1e-9),"Each probability row must sum to one");
 const log=x=>x===0?-Infinity:Math.log(x),best=a=>{let j=0;for(let i=1;i<a.length;i++)if(a[i]>a[j])j=i;return j};
 const t=transition.map(r=>r.map(log)),e=emission.map(r=>r.map(log));
 let scores=initial.map((v,i)=>log(v)+e[i][observed[0]]),previous=[];
 for(const o of observed.slice(1)){
   const back=[],next=[];
   for(let i=0;i<n;i++){const paths=scores.map((s,j)=>s+t[j][i]),j=best(paths);back.push(j);next.push(paths[j]+e[i][o]);}
   previous.push(back);scores=next;
 }
 const j=best(scores),logProbability=scores[j];
 need(Number.isFinite(logProbability),"No possible path");
 const path=[j];for(let i=previous.length-1;i>=0;i--)path.push(previous[i][path[path.length-1]]);
 return {path:path.reverse(),logProbability};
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

export const compute=W82_LEARNING.compute;
