import fs from 'node:fs';
function gcd(a,b){a=a<0n?-a:a;while(b){[a,b]=[b,a%b]}return a}
function frac(a,b){let g=gcd(a,b);return [a/g,b/g]}
function add(x,y){return frac(x[0]*y[1]+y[0]*x[1],x[1]*y[1])}
function show([a,b]){return b===1n?a.toString():a+'/'+b}
function round(n,d,p,m){let s=10n**BigInt(p),v=n*s,q=v/d,lo=v-q*d,hi=d-lo;if(hi<lo||(hi===lo&&(m==='half_up'||q%2n===1n)))q++;let text=q.toString().padStart(p+1,'0');return p?text.slice(0,-p)+'.'+text.slice(-p):text}
function calc(raw){
 let a=raw.map(row=>row.map(BigInt)),rs=a.map(row=>row.reduce((x,y)=>x+y,0n)),cs=a[0].map((_,j)=>a.reduce((x,row)=>x+row[j],0n)),n=rs.reduce((x,y)=>x+y,0n),metric=[0n,1n],zero=0,cells=[];
 for(let i=0;i<a.length;i++)for(let j=0;j<cs.length;j++){
  let q=rs[i]*cs[j],delta=a[i][j]*n-q;
  if(!n){cells.push({expected:null,residual:null,contribution:null,displays:Array(8).fill(null)});continue}
  let c=q?frac(delta*delta,n*q):null;if(c)metric=add(metric,c);else zero++;
  cells.push({expected:show(frac(q,n)),residual:show(frac(delta,n)),contribution:c?show(c):null,displays:[0,2,12,40].flatMap(p=>['half_even','half_up'].map(m=>round(q,n,p,m)))})
 }
 return {total:n.toString(),metric:n?show(metric):null,zero:n?zero:null,cells}
}
const cases=JSON.parse(fs.readFileSync(0,'utf8'));console.log(JSON.stringify(cases.map(calc)))
