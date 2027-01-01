// Independent integer endpoint/grid oracle, only bounded synthetic cases.
import fs from 'node:fs';
const cases=JSON.parse(fs.readFileSync(0,'utf8'));
function oracle(boxes){
 const bounds=boxes.map(([a,b])=>[2n*BigInt(a),2n*BigInt(b)]);
 const ends=[...new Set(bounds.flat())].sort((a,b)=>a<b?-1:a>b?1:0);
 const points=[...ends];for(let i=1;i<ends.length;i++)points.push((ends[i]+ends[i-1])/2n);
 const choices=bounds.map(([a,b])=>points.filter(x=>x>=a&&x<=b));
 const n=boxes.length,min=Array(n).fill(n),max=Array(n).fill(1);
 const poss=Array.from({length:n},()=>new Set()),certain=Array.from({length:n},(_,i)=>new Set(Array.from({length:n},(_,j)=>j).filter(j=>j!==i)));
 let assignments=0;
 function visit(v){
  if(v.length<n){for(const x of choices[v.length])visit([...v,x]);return;}
  assignments++;const sorted=[...v].sort((a,b)=>a<b?-1:a>b?1:0);
  for(let i=0;i<n;i++){const rank=1+sorted.indexOf(v[i]);min[i]=Math.min(min[i],rank);max[i]=Math.max(max[i],rank);for(let j=0;j<n;j++)if(i!==j){if(v[i]===v[j])poss[i].add(j);else certain[i].delete(j);}}
 }
 visit([]);return {bounds:min.map((x,i)=>[x,max[i],poss[i].size,certain[i].size]),assignments};
}
console.log(JSON.stringify(cases.map(oracle)));
