import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
function r(s){let [n,d='1']=s.split('/');return [BigInt(n),BigInt(d)];}
function fmt(n,p){let a=(n<0n?-n:n).toString().padStart(p+1,'0');return (n<0n?'-':'')+(p?a.slice(0,-p)+'.'+a.slice(-p):a);}
function quantize(x,p,mode){let [n,d]=r(x);const neg=n<0n;let k=(neg?-n:n)*10n**BigInt(p);let q=k/d,t=k%d;if(2n*t>d||(2n*t===d&&(mode==='half_up'||q%2n===1n)))q++;return fmt(neg?-q:q,p);}
const data=JSON.parse(readFileSync(0,'utf8'));let probes=0,ties=0,loss=0;
for(const v of data){
 for(const p of v.probes){const actual=quantize(p.value,v.places,v.mode)===v.display;if(actual!==p.inside)throw Error('membership mismatch');probes++;if(p.tie)ties++;}
 const [a,b]=v.bounds.map(r);if(Number(a[0])/Number(a[1])===Number(b[0])/Number(b[1]))loss++;
}
console.log(JSON.stringify({labels:data.length,probes,ties,naive_number_collapsed_intervals:loss,mismatches:0,receipt_sha256:createHash('sha256').update(JSON.stringify(data)).digest('hex')}));
