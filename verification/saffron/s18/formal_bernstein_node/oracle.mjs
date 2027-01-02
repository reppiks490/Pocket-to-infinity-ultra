// Independent fixed formal arithmetic oracle over prevalidated synthetic inputs.
import fs from 'node:fs';
const gcd=(a,b)=>b===0n?(a<0n?-a:a):gcd(b,a%b);
function q(a,b=1n){if(b<0n){a=-a;b=-b}const g=gcd(a,b);return [a/g,b/g]}
const parse=s=>{const [a,b='1']=s.split('/');return q(BigInt(a),BigInt(b))};
const add=(a,b)=>q(a[0]*b[1]+b[0]*a[1],a[1]*b[1]),mul=(a,b)=>q(a[0]*b[0],a[1]*b[1]),pow=(a,n)=>q(a[0]**BigInt(n),a[1]**BigInt(n)),str=a=>a[1]===1n?String(a[0]):a.join('/');
const cmp=(a,b)=>a[0]*b[1]-b[0]*a[1];
function C(n,k){let x=1n;for(let i=1;i<=k;i++)x=x*BigInt(n-i+1)/BigInt(i);return x}
const sum=xs=>xs.reduce(add,q(0n));
const arr=(n,f)=>Array.from({length:n},(_,i)=>f(i));
function basis(a,n){return arr(n+1,i=>sum(arr(Math.min(i+1,a.length),j=>mul(a[j],q(C(i,j),C(n,j))))))}
function evalCase(d){
 const a=d.power.map(parse),n=d.degree,b=basis(a,n),left=basis(a.map((v,j)=>mul(v,q(1n,2n**BigInt(j)))),n);
 const right=basis(arr(a.length,j=>sum(a.slice(j).map((v,k)=>mul(v,q(C(k+j,j),2n**BigInt(k+j)))))),n);
 const bound=x=>x.reduce((p,v)=>[cmp(v,p[0])<0?v:p[0],cmp(v,p[1])>0?v:p[1]],[x[0],x[0]]);
 const bs=[bound(b),bound(left),bound(right),bound([...left,...right])];
 const floor=a=>a[0]/a[1]-(a[0]<0n&&a[0]%a[1]!==0n?1n:0n);
 const ceil=a=>-floor(q(-a[0],a[1]));
 const ends=bs.map(p=>{let scale=10n**BigInt(d.places);return [str(q(floor(mul(p[0],q(scale))),scale)),str(q(ceil(mul(p[1],q(scale))),scale))]});
 return {basis:[b,left,right].map(x=>x.map(str)),bounds:bs.map(x=>x.map(str)),queries:d.queries.map(t=>str(sum(a.map((v,j)=>mul(v,pow(parse(t),j)))))),ends}
}
const ds=JSON.parse(fs.readFileSync(0,'utf8'));console.log(JSON.stringify(ds.map(evalCase)));
