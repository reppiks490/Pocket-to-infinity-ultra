(function(root){
"use strict";
const MAX_BYTES=262144,MAX_DIM=16,MAX_COST=1000000000;
function fail(){throw new Error("invalid_request");}
function pop(mask){let result=0;for(;mask;mask&=mask-1)result++;return result;}
function solve(req){
  if(req===null||typeof req!=="object"||Array.isArray(req)||Object.keys(req).length!==1||!Object.hasOwn(req,"costs"))fail();
  const a=req.costs;
  if(!Array.isArray(a)||a.length<1||a.length>MAX_DIM||!Array.isArray(a[0])||a[0].length<1||a[0].length>MAX_DIM)fail();
  const n=a.length,m=a[0].length,allowed=[];
  for(const row of a){
    if(!Array.isArray(row)||row.length!==m)fail();
    let mask=0;
    for(let j=0;j<m;j++){
      const v=row[j];
      if(v!==null){
        if(!Number.isSafeInteger(v)||Math.abs(v)>MAX_COST)fail();
        mask|=1<<j;
      }
    }
    allowed.push(mask);
  }
  const memo=new Array(1<<m);
  function best(mask){
    if(memo[mask]!==undefined)return memo[mask];
    const i=pop(mask);
    if(i===n)return 0;
    let ans=null, options=allowed[i]&~mask;
    while(options){
      const bit=options&-options;options^=bit;
      const j=31-Math.clz32(bit),tail=best(mask|bit);
      if(tail!==null){const val=a[i][j]+tail;if(ans===null||val<ans)ans=val;}
    }
    memo[mask]=ans;return ans;
  }
  const optimum=best(0);
  if(optimum===null){
    const unions=new Uint32Array(1<<n);
    for(let s=1;s<(1<<n);s++){
      const bit=s&-s,neighbors=unions[s^bit]|allowed[31-Math.clz32(bit)];
      unions[s]=neighbors;
      if(pop(neighbors)<pop(s)){
        const rows=[],cols=[];
        for(let i=0;i<n;i++)if((s&(1<<i))!==0)rows.push(i);
        for(let j=0;j<m;j++)if((neighbors&(1<<j))!==0)cols.push(j);
        return {status:"infeasible",witness:{rows,neighbor_columns:cols,deficiency:pop(s)-pop(neighbors)}};
      }
    }
    throw new Error("internal_missing_witness");
  }
  const chosen=[];let mask=0;
  for(let i=0;i<n;i++){
    for(let j=0;j<m;j++){
      const bit=1<<j;
      if((mask&bit)||a[i][j]===null)continue;
      const tail=best(mask|bit);
      if(tail!==null&&a[i][j]+tail===best(mask)){chosen.push(j);mask|=bit;break;}
    }
    if(chosen.length!==i+1)throw new Error("internal_reconstruction_failed");
  }
  return {status:"optimal",cost:optimum===0?0:optimum,columns:chosen};
}
// Strict JSON subset parser: object with exactly one string key costs, 2-D array,
// tokens limited to null and lexical integers. JSON.parse alone loses 1 vs 1.0.
function parse(raw){
  if(typeof raw!=="string"||new TextEncoder().encode(raw).length>MAX_BYTES)fail();
  let i=0;
  function ws(){while(i<raw.length&&/[ \t\r\n]/.test(raw[i]))i++;}
  function tok(c){ws();if(raw[i]!==c)fail();i++;}
  function key(){
    ws();if(raw[i]!=='"')fail();
    const start=i++;
    while(i<raw.length){
      if(raw[i]==="\\"){i+=2;continue;}
      if(raw[i++]==='"'){let s;try{s=JSON.parse(raw.slice(start,i));}catch{fail();}return s;}
    }
    fail();
  }
  function value(){
    ws();
    if(raw.slice(i,i+4)==="null"){i+=4;return null;}
    const m=/-?(?:0|[1-9][0-9]*)/y;m.lastIndex=i;
    const found=m.exec(raw);if(!found)fail();
    i=m.lastIndex;const v=Number(found[0]);
    if(!Number.isSafeInteger(v)||Math.abs(v)>MAX_COST)fail();
    return v===0?0:v;
  }
  function list(read){
    tok("[");ws();const out=[];
    if(raw[i]==="]"){i++;return out;}
    while(true){
      if(out.length>=MAX_DIM)fail();
      out.push(read());ws();
      if(raw[i]==="]"){i++;return out;}
      tok(",");
    }
  }
  tok("{");if(key()!=="costs")fail();tok(":");
  const costs=list(()=>list(value));tok("}");ws();if(i!==raw.length)fail();
  return {costs};
}
function solveJSON(raw){return solve(parse(raw));}
const api={solve,solveJSON,MAX_BYTES};
if(typeof module==="object"&&module.exports)module.exports=api;
else root.AssignmentRuntime=api;
})(typeof globalThis!=="undefined"?globalThis:this);
