// Independent BigInt rounding with sixteenth-unit witnesses and quarter-unit probes.
import {readFileSync} from 'node:fs';
const cases=JSON.parse(readFileSync(0,'utf8'));
function round(q,mode){
 const sign=q<0n?-1n:1n,a=q*sign,k=a/16n,rest=a%16n;
 return sign*(k+(rest>8n||rest===8n&&(mode==='half_up'||k%2n===1n)?1n:0n));
}
function grid(l){
 const n=BigInt(l.display),a=[];
 for(let d=-8n;d<=8n;d++){const q=16n*n+d;if(round(q,l.mode)===n)a.push(q);}
 return a;
}
function bound(s){const [a,b='1']=s.split('/');const n=16n*BigInt(a),d=BigInt(b);if(n%d!==0n)throw Error('not grid');return n/d;}
function member(r,q){if(r===null)return false;const a=bound(r.lower),b=bound(r.upper);return a<q&&q<b||q===a&&r.lower_closed||q===b&&r.upper_closed;}
let checks=0,collapsed=0;
for(const {input,expected} of cases){
 const [a,b]=input.labels, x=grid(a),y=grid(b), t=new Set(grid(input.total));
 const sums=new Set();for(const i of x)for(const j of y)sums.add(i+j);
 const shared=[...sums].filter(q=>t.has(q));if(expected.compatible!==(shared.length>0))throw Error('compatibility mismatch');
 const ns=[...sums,...t];let lo=ns.reduce((a,b)=>a<b?a:b),hi=ns.reduce((a,b)=>a>b?a:b);
 if(hi-lo>1000n)throw Error('unexpected range');
 for(let q=(lo/4n-2n)*4n;q<=(hi/4n+2n)*4n;q+=4n){
  if(member(expected.attainable_total,q)!==sums.has(q)||member(expected.reported_total,q)!==t.has(q)||member(expected.intersection,q)!==(sums.has(q)&&t.has(q)))throw Error('membership mismatch');
  checks+=3;
 }
 const n=BigInt(a.display);if(n>1000000000000000000000n&&Number(n)===Number(n+1n))collapsed++;
}
console.log(JSON.stringify({cases:cases.length,grid_membership_checks:checks,naive_number_collapses:collapsed,mismatches:0,node:process.version}));
