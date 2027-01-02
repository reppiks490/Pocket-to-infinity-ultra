// Fixed reviewed abstract arithmetic only, common scale exact aggregates.
import fs from 'node:fs';
function gcd(a,b){a=a<0n?-a:a;b=b<0n?-b:b;while(b){let t=a%b;a=b;b=t}return a}
function q(a,b=1n){if(b<0n){a=-a;b=-b}let g=gcd(a,b);return [a/g,b/g]}
const parse=s=>{let [a,b='1']=s.split('/');if(a.includes('.')){const [x,y]=a.split('.');return q(BigInt(x+y),10n**BigInt(y.length))}return q(BigInt(a),BigInt(b))};
const str=a=>a[1]===1n?String(a[0]):a.join('/');
const abs=a=>a<0n?-a:a,sum=a=>a.reduce((x,y)=>x+y,0n),cmp=(a,b)=>a<b?-1:a>b?1:0;
const middle=b=>{const s=[...b].sort(cmp),n=s.length;return s[Math.floor((n-1)/2)]+s[Math.floor(n/2)]};
function calc(a){const D=a.reduce((d,v)=>d/gcd(d,v[1])*v[1],1n),n=BigInt(a.length),b=a.map(v=>v[0]*(D/v[1])),s=sum(b),m=middle(b),u=b.map(v=>abs(n*v-s)),v=b.map(x=>abs(2n*x-m)),z=[...b].sort(cmp);return [q(s,n*D),q(m,2n*D),q(sum(u),n*n*D),q(sum(v),2n*n*D),q(middle(v),4n*D),q(z.at(-1)-z[0],D)]}
function round(a,p,m){const sc=10n**BigInt(p),t=abs(a[0])*sc,b=a[1];let k=t/b,r=t%b;if(2n*r>b||2n*r===b&&(m==='half_up'||k%2n===1n))k++;return q(a[0]<0n?-k:k,sc)}
const sub=(a,b)=>q(a[0]*b[1]-b[0]*a[1],a[1]*b[1]);
function run(d){const a=d.values.map(parse),r=calc(a),disp=r.map(v=>round(v,d.places,d.mode)),cf=calc(a.map(v=>round(v,d.places,d.mode)));return [r,disp,cf,cf.map((v,i)=>sub(v,r[i]))].map(x=>x.map(str))}
console.log(JSON.stringify(JSON.parse(fs.readFileSync(0,'utf8')).map(run)));
