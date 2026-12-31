// Independent integer arithmetic oracle for fixed synthetic signed rounding cases.
import {readFileSync} from "node:fs";
const requests=JSON.parse(readFileSync(0,"utf8"));
function scaled(v){let neg=v.startsWith("-");if(neg)v=v.slice(1);let [a,b=""]=v.split(".");let n=BigInt(a)*100000000n+BigInt((b+"00000000").slice(0,8));return neg?-n:n;}
function solve(req){
 const den=10n**BigInt(8-req.scale), q=req.rows.map(r=>scaled(r.value));
 function nearest(n){let a=n<0n?-n:n,t=a/den,r=a%den; if(2n*r>den || (2n*r===den && (req.mode==="half_away" || t%2n===1n)))t++;return n<0n?-t:t;}
 // Independent pairwise incremental minimum cost: start at mathematical floors; choose cheapest squared-error increment.
 const f=q.map(n=>n>=0n?n/den:-((-n+den-1n)/den));
 const target=nearest(q.reduce((a,b)=>a+b,0n));const alloc=f.slice();let remaining=target-f.reduce((a,b)=>a+b,0n);
 while(remaining>0n){let winner=-1,best;for(let i=0;i<q.length;i++){if(alloc[i]!==f[i] || q[i]===f[i]*den)continue;let cost=( (f[i]+1n)*den-q[i])**2n-(f[i]*den-q[i])**2n;if(winner<0||cost<best){winner=i;best=cost;}}if(winner<0)throw Error("no feasible increment");alloc[winner]++;remaining--;}
 const ind=q.map(nearest);return {target:String(target),allocated:alloc.map(String),independent:ind.map(String),adjustment:alloc.map((a,i)=>String(a-ind[i]))}
}
process.stdout.write(JSON.stringify(requests.map(solve)));
