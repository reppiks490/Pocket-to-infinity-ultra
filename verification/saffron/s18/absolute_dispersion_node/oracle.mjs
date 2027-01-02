// Fixed synthetic exact arithmetic comparison; no arbitrary input or registry.
import fs from 'node:fs';
const gcd=(a,b)=>b===0n?(a<0n?-a:a):gcd(b,a%b);
function q(a,b=1n){if(b<0n){a=-a;b=-b}const g=gcd(a,b);return [a/g,b/g]}
const parse=s=>{let [a,b='1']=s.split('/');if(a.includes('.')){const [x,y]=a.split('.');return q(BigInt(x+y),10n**BigInt(y.length))}return q(BigInt(a),BigInt(b))};
const add=(a,b)=>q(a[0]*b[1]+b[0]*a[1],a[1]*b[1]),sub=(a,b)=>add(a,q(-b[0],b[1])),div=(a,n)=>q(a[0],a[1]*BigInt(n)),abs=a=>q(a[0]<0n?-a[0]:a[0],a[1]);
const cmp=(a,b)=>{const z=a[0]*b[1]-b[0]*a[1];return z<0n?-1:z>0n?1:0};
const str=a=>a[1]===1n?String(a[0]):a.join('/');
const sum=a=>a.reduce(add,q(0n));
function med(a){const b=[...a].sort(cmp),n=b.length;return div(add(b[Math.floor((n-1)/2)],b[Math.floor(n/2)]),2)}
function calc(a){const x=sum(a),n=a.length,mu=div(x,n),m=med(a),u=a.map(v=>abs(sub(v,mu))),v=a.map(t=>abs(sub(t,m))),s=[...a].sort(cmp);return [mu,m,div(sum(u),n),div(sum(v),n),med(v),sub(s.at(-1),s[0])]}
function round(a,p,m){const sc=10n**BigInt(p),t=abs(a)[0]*sc,b=a[1];let k=t/b,r=t%b;if(2n*r>b||2n*r===b&&(m==='half_up'||k%2n===1n))k++;return q(a[0]<0n?-k:k,sc)}
function run(d){const a=d.values.map(parse),r=calc(a),disp=r.map(v=>round(v,d.places,d.mode)),cf=calc(a.map(v=>round(v,d.places,d.mode)));return [r,disp,cf,cf.map((v,i)=>sub(v,r[i]))].map(x=>x.map(str))}
console.log(JSON.stringify(JSON.parse(fs.readFileSync(0,'utf8')).map(run)));
