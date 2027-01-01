import fs from 'node:fs';
const gcd=(a,b)=>b?gcd(b,a%b):a<0n?-a:a;
const Q=(n,d=1n)=>{let g=gcd(n,d);return [n/g,d/g]};
const parse=s=>{let [n,d='1']=s.split('/');return Q(BigInt(n),BigInt(d))};
const add=(a,b)=>Q(a[0]*b[1]+b[0]*a[1],a[1]*b[1]);
const sub=(a,b)=>add(a,[-b[0],b[1]]);
const mul=(a,b)=>Q(a[0]*b[0],a[1]*b[1]);
const fmt=a=>a[1]===1n?String(a[0]):String(a[0])+'/'+String(a[1]);
function solve(c,s,b,n){let v=s.slice();for(let i=s.length;i<n;i++){let x=b;for(let j=0;j<c.length;j++)x=add(x,mul(c[j],v[i-j-1]));v.push(x);}return v}
let cases=JSON.parse(fs.readFileSync(0,'utf8'));
let out=cases.map(d=>{
 let c=d.c.map(parse),s=d.s.map(parse),b=parse(d.b),known=solve(c,s,b,d.n);
 let seed=s.map((x,i)=>d.mask[i]?Q(0n):x),base=solve(c,seed,b,d.n);
 let deltas=seed.map((x,j)=>{let v=seed.slice();if(d.mask[j])v[j]=Q(1n);return solve(c,v,b,d.n).map((x,i)=>sub(x,base[i]));});
 return {values:known.map(fmt),forms:base.map((x,i)=>{let w=deltas.map(v=>v[i]);return {constant:fmt(x),unknown_weights:w.map(fmt),exact:w.every(v=>v[0]===0n)?fmt(x):null}})};
});
console.log(JSON.stringify(out));
