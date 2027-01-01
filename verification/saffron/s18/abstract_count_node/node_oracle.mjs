import {readFileSync} from 'node:fs';
const cases=JSON.parse(readFileSync(0,'utf8'));
function round(k,n,p,mode){
 const v=k*100n*10n**BigInt(p),q=v/n,r=v%n;
 return q+(2n*r>n||2n*r===n&&(mode==='half_up'||q%2n===1n)?1n:0n);
}
let checks=0,witnesses=0,naive=0;
for(const {input,expected} of cases){
 const n=BigInt(input.denominator),labels=input.categories.map(x=>x.label);
 const all=labels.map(l=>{let a=[];const v=BigInt(l.display.replace('.',''));for(let k=0n;k<=n;k++)if(round(k,n,l.places,l.mode)===v)a.push(Number(k));return a;});
 const combos=[];
 function extend(i,left,vs){if(i===all.length){if(left===0)combos.push(vs);return;}for(const k of all[i])if(k<=left)extend(i+1,left-k,[...vs,k]);}
 extend(0,Number(n),[]);witnesses+=combos.length;
 if(expected.compatible!==(combos.length>0))throw Error('partition mismatch');checks++;
 for(let i=0;i<all.length;i++){
  const r=expected.categories[i],v=all[i],p=combos.map(c=>c[i]);
  if(r.minimum!==(v.length?Math.min(...v):null)||r.maximum!==(v.length?Math.max(...v):null)||r.possible_count_values!==v.length||r.partition_minimum!==(p.length?Math.min(...p):null)||r.partition_maximum!==(p.length?Math.max(...p):null))throw Error('range mismatch');
  checks+=5;
 }
 if(labels.every(l=>l.places===0)&&((labels.reduce((s,l)=>s+Number(l.display),0)===100)!==expected.compatible))naive++;
}
console.log(JSON.stringify({cases:cases.length,exact_checks:checks,enumerated_witnesses:witnesses,naive_sum_disagreements:naive,mismatches:0,node:process.version}));
