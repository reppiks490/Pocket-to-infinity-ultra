// Exact common-denominator reference for original synthetic abstract masses.
import fs from 'node:fs';
const cases=JSON.parse(fs.readFileSync(0,'utf8'));
function gcd(a,b){if(a<0n)a=-a;while(b!==0n){let t=a%b;a=b;b=t;}return a;}
function frac(n,d){let g=gcd(n,d);n/=g;d/=g;return d===1n?String(n):n+"/"+d;}
function oracle(x){
 const v=x.map(row=>row.map(s=>{let [a,b='1']=s.split('/');return[BigInt(a),BigInt(b)];}));
 const scale=v.flat().reduce((s,[,d])=>s/gcd(s,d)*d,1n);
 const a=v.map(row=>row.map(([n,d])=>n*(scale/d)));
 const rows=a.map(r=>r.reduce((s,x)=>s+x,0n)),cols=a[0].map((_,j)=>a.reduce((s,r)=>s+r[j],0n)),total=rows.reduce((s,x)=>s+x,0n);
 let l1=0n;
 const cells=a.flatMap((row,i)=>row.map((x,j)=>{
  if(total===0n)return [null,null];
  const expected=rows[i]*cols[j],delta=x*total-expected;l1+=delta<0n?-delta:delta;
  return [frac(expected,scale*total),frac(delta,scale*total)];
 }));
 return {reference_defined:total!==0n,total:frac(total,scale),cells,normalized_half_l1:total===0n?null:frac(l1,2n*total*total)};
}
console.log(JSON.stringify(cases.map(oracle)));
