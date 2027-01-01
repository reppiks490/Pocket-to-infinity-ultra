import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
function gcd(a,b){a=a<0n?-a:a;while(b){const c=a%b;a=b;b=c;}return a<0n?-a:a;}
function rat(n,d=1n){if(d===0n)throw Error('zero denominator');if(d<0n){n=-n;d=-d;}const g=gcd(n,d);return [n/g,d/g];}
function parse(s){if(!/^-?\d+(\/\d+)?$/.test(s))throw Error('bad rational');const [a,b='1']=s.split('/');return rat(BigInt(a),BigInt(b));}
const plus=(a,b)=>rat(a[0]*b[1]+b[0]*a[1],a[1]*b[1]);
const times=(a,b)=>rat(a[0]*b[0],a[1]*b[1]);
const str=([n,d])=>d===1n?String(n):n+'/'+d;
const data=JSON.parse(readFileSync(0,'utf8'));
let checked=0,naive=0;
for(const {input,output} of data){
 const m=input.matrix.map(r=>r.map(parse));const p=input.points.map(q=>q.map(parse));
 for(let k=0;k<p.length;k++){
  for(let j=0;j<2;j++){
   const out=str(plus(plus(times(m[j][0],p[k][0]),times(m[j][1],p[k][1])),m[j][2]));
   if(out!==output.transformed[k][j])throw Error('mismatch');
   checked++;
  }
 }
 if(input.matrix[0].join(',')==='1,-1,0'){
  for(let i=0;i<input.points.length;i++)if(Number(input.points[i][0])-Number(input.points[i][1])===0&&output.transformed[i][0]!=='0')naive++;
 }
}
console.log(JSON.stringify({cases:data.length,coordinate_checks:checked,naive_number_cancellation:naive,mismatches:0,source_receipt_sha256:createHash('sha256').update(JSON.stringify(data)).digest('hex')}));
