import {readFileSync} from 'node:fs';
const cases=JSON.parse(readFileSync(0,'utf8'));
function frac(s){const [a,b='1']=s.split('/');return [BigInt(a),BigInt(b)];}
function cmp(a,b){const x=a[0]*b[1]-b[0]*a[1];return x<0n?-1:x>0n?1:0;}
let corners=0,checks=0,collapse=0;
for(const {input,expected} of cases){
 const rows=input.rows.map(r=>[BigInt(r.value_low),BigInt(r.value_high),BigInt(r.weight_low),BigInt(r.weight_high)]);
 let min=null,max=null;
 for(let mask=0;mask<2**rows.length;mask++){
  let w=0n,lo=0n,hi=0n;
  for(let i=0;i<rows.length;i++){
   const [a,b,c,d]=rows[i],v=mask&(1<<i)?d:c;w+=v;lo+=a*v;hi+=b*v;
  }
  if(!w)continue;const l=[lo,w],h=[hi,w];corners+=2;
  if(min===null||cmp(l,min)<0)min=l;if(max===null||cmp(h,max)>0)max=h;
 }
 if((min===null)!==(expected.minimum===null)||(max===null)!==(expected.maximum===null))throw Error('undefined mismatch');
 if(min!==null&&(cmp(min,frac(expected.minimum))||cmp(max,frac(expected.maximum))))throw Error('bound mismatch');
 if(expected.zero_total_possible!==rows.every(r=>r[2]===0n)||expected.positive_total_possible!==rows.some(r=>r[3]>0n))throw Error('weight possibility mismatch');
 checks+=4;
 if(rows[0][0]>10n**18n&&Number(rows[0][0])===Number(rows[0][1]))collapse++;
}
console.log(JSON.stringify({cases:cases.length,enumerated_corners:corners,exact_checks:checks,naive_number_collapses:collapse,mismatches:0,node:process.version}));
