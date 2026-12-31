import assert from 'node:assert/strict';
import {OPERATIONS as ops} from './transform_ops.mjs';
const u=Number.MIN_VALUE,n=2**-1022;
const vectors=[
 ['sum',[u,u,-u],[u,2*u,u]],
 ['sum',[1,u,-1],[1,1,u]],
 ['sum',[-1,-u,1],[-1,-1,-u]],
 ['sum',[u,-u],[u,0]],
 ['sum',[n,-u],[n,n-u]],
 ['sum',[n,u],[n,n+u]],
 ['sum',[-n,u],[-n,-n+u]],
 ['mean',[u,u,u],[u,u,u]],
 ['mean',[u,0],[u,0]],
 ['mean',[3*u,0],[3*u,2*u]],
 ['mean',[-3*u,0],[-3*u,-2*u]],
 ['mean',[-u,0],[-u,0]]
];
const cases=[];
for(let i=0;i<vectors.length;i++){
 const [mode,values,expected]=vectors[i],common={table:{headers:['g','x'],rows:values.map(x=>['A',x])},group_by:['g'],measure:'x',output:'out',missing:'skip'};
 const route=mode==='sum'?'table.group_running_sum':'table.group_rolling_summary',args=mode==='sum'?common:{...common,window:2,min_periods:1,statistic:'mean'};
 const actual=ops[route](args).table.rows.map(r=>r.at(-1));cases.push({caseId:'S02-subnormal-'+i,route,inputs:values,expected,actual,result:actual.every((x,j)=>x===expected[j])&&actual.length===expected.length?'PASS':'FAIL'});
}
assert.equal([1,u,-1].reduce((a,b)=>a+b,0),0);
assert.notEqual(vectors[1][2][2],0);
console.log(JSON.stringify({base:'daefae5d82e2f06337748607a132e0c2f0482b16',target:'c82e38d9b5b976b38fca0665f783cb708780a651',blob:'4864fb288f6e99c8bd9609c85c42ba9108af8c00',node:process.version,caseCount:cases.length,pass:cases.filter(c=>c.result==='PASS').length,fail:cases.filter(c=>c.result==='FAIL').length,naiveLossDetected:true,zeroPolicy:'numeric zero equivalence; no signed-zero serialization claim',cases},null,2));if(cases.some(c=>c.result==='FAIL'))process.exitCode=1;
