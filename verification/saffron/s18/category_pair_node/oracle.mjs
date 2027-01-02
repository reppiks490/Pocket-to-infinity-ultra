// Fixed synthetic counts only; cross-runtime arithmetic, no host registry.
import fs from 'node:fs';
const gcd=(a,b)=>b===0n?a:gcd(b,a%b);
const frac=(a,b)=>{if(!b)return null;let g=gcd(a,b);a/=g;b/=g;return b===1n?String(a):a+'/'+b};
function pct(a,b,p,m){if(!b)return null;const s=10n**BigInt(p);const t=a*100n*s;let v=t/b,r=t%b;if(2n*r>b||2n*r===b&&(m==='half_up'||v%2n===1n))v++;const d=String(v).padStart(p+1,'0');return p?d.slice(0,-p)+'.'+d.slice(-p):d}
function evaluate(d){
 const a=d.categories.map(x=>BigInt(x.count)),n=a.reduce((x,y)=>x+y,0n),sq=a.reduce((x,y)=>x+y*y,0n),t=n*(n-1n),z=sq-n;
 const pairs=[[sq,n*n],[n*n-sq,n*n],[z,t],[t-z,t]];
 return {exact:pairs.map(([u,v])=>frac(u,v)),display:pairs.map(([u,v])=>pct(u,v,d.places,d.mode)),effective:frac(n*n,sq),rows:a.map(k=>[[k,n],[k*k,n*n],[k*(k-1n),t]].flatMap(([u,v])=>[frac(u,v),pct(u,v,d.places,d.mode)]))};
}
console.log(JSON.stringify(JSON.parse(fs.readFileSync(0,'utf8')).map(evaluate)));
