// Independent exact BigInt rational formal polynomial multiplication.
import fs from 'node:fs';
function gcd(a,b){a=a<0n?-a:a;while(b!==0n){const t=a%b;a=b;b=t;}return a;}
function rat(n,d=1n){const g=gcd(n,d);return [n/g,d/g];}
function parse(s){const a=s.split('/');if(a.length===2)return rat(BigInt(a[0]),BigInt(a[1]));return rat(BigInt(s));}
function add(a,b){return rat(a[0]*b[1]+b[0]*a[1],a[1]*b[1]);}
function mul(a,b){return rat(a[0]*b[0],a[1]*b[1]);}
function str(a){return a[1]===1n?String(a[0]):a[0]+"/"+a[1];}
function product([left,right]){
 const a=left.map(parse),b=right.map(parse);
 return Array.from({length:a.length+b.length-1},(_,k)=>{
  const pairs=a.map((x,i)=>[x,b[k-i]]).filter(([x,y])=>y!==undefined);
  return str(pairs.reduce((s,[x,y])=>add(s,mul(x,y)),rat(0n)));
 });
}
console.log(JSON.stringify(JSON.parse(fs.readFileSync(0,'utf8')).map(product)));
