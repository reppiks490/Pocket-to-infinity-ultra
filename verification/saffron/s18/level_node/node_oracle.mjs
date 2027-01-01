// Abstract integer-grid comparison with exact doubled-coordinate probes.
import {readFileSync} from 'node:fs';
const cases=JSON.parse(readFileSync(0,'utf8'));
let checks=0,collapsed=0;
for (const {input,expected} of cases) {
 const xs=input.points.map(p=>BigInt(p.x)),ys=input.points.map(p=>BigInt(p.y));
 const parts=expected.components.map(p=>[BigInt(p.lower),BigInt(p.upper)]);
 if (xs.length===2&&Number(xs[0])===Number(xs[1]))collapsed++;
 for(let q=2n*xs[0]-1n;q<=2n*xs.at(-1)+1n;q++){
  let known=xs.some((x,i)=>2n*x===q&&ys[i]===0n);
  for(let i=0;i<xs.length-1;i++){
   const a=2n*xs[i],b=2n*xs[i+1];
   if(a<=q&&q<=b&&ys[i]*(b-q)+ys[i+1]*(q-a)===0n)known=true;
  }
  const actual=parts.some(([a,b])=>2n*a<=q&&q<=2n*b);
  if(actual!==known) throw Error('membership mismatch');
  checks++;
 }
 for(let i=0;i<parts.length;i++){
  const [a,b]=parts[i];
  if(a>b||(i&&parts[i-1][1]>=a)||expected.components[i].kind!==(a===b?'point':'interval'))throw Error('component invariant');
 }
}
console.log(JSON.stringify({cases:cases.length,checks,naive_float_collapses:collapsed,node:process.version,mismatches:0}));
