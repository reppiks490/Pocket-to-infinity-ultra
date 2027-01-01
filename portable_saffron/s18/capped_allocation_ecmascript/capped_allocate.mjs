// Pure fixed ordinary exact allocation; parsed safe integers only.
function need(ok,msg){if(!ok)throw new RangeError(msg)}
const keys=(x,k)=>x!==null&&typeof x==='object'&&!Array.isArray(x)&&Object.keys(x).sort().join(',')===k;
const integer=(x,l,h)=>Number.isSafeInteger(x)&&x>=l&&x<=h;
const sum=a=>a.reduce((v,x)=>v+x,0n);
function gcd(a,b){while(b)[a,b]=[b,a%b];return a}
function text(n,d){const g=gcd(n,d);return d===g?String(n/g):n/g+'/'+d/g}
export function allocate(a){
 need(keys(a,'rows,total')&&integer(a.total,0,1e12)&&Array.isArray(a.rows)&&a.rows.length<=500,'schema/bounds');
 const seen=new Set();
 for(const r of a.rows){need(keys(r,'id,maximum,minimum,weight')&&typeof r.id==='string'&&r.id.trim()===r.id&&/^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$/.test(r.id)&&!seen.has(r.id),'identity');seen.add(r.id);need(integer(r.weight,1,1e9)&&integer(r.minimum,0,1e12)&&integer(r.maximum,r.minimum,1e12),'bounds')}
 const rows=[...a.rows].sort((a,b)=>a.id<b.id?-1:a.id>b.id?1:0),lo=rows.map(r=>BigInt(r.minimum)),hi=rows.map(r=>BigInt(r.maximum)),w=rows.map(r=>BigInt(r.weight)),caps=hi.map((h,i)=>h-lo[i]),total=BigInt(a.total),minimum=sum(lo),maximum=sum(hi);
 need(minimum<=total&&total<=maximum,'infeasible total');
 let remaining=total-minimum;const active=new Set(caps.map((c,i)=>c?i:-1).filter(i=>i>=0)),extra=rows.map(()=>[0n,1n]),saturated=[];
 while(active.size&&remaining){
  const d=sum([...active].map(i=>w[i])),clips=[...active].filter(i=>remaining*w[i]>=caps[i]*d).sort((a,b)=>a-b);
  if(!clips.length){for(const i of active)extra[i]=[remaining*w[i],d];remaining=0n}
  else for(const i of clips){extra[i]=[caps[i],1n];remaining-=caps[i];active.delete(i);saturated.push(rows[i].id)}
 }
 need(remaining===0n,'invariant');
 const ideals=extra.map(([n,d],i)=>[n+lo[i]*d,d]),floors=ideals.map(([n,d])=>n/d),rest=ideals.map(([n,d])=>[n%d,d]),rem=Number(total-sum(floors));
 const order=rows.map((_,i)=>i).filter(i=>rest[i][0]>0n).sort((i,j)=>{const x=rest[i][0]*rest[j][1]-rest[j][0]*rest[i][1];return x>0n?-1:x<0n?1:i-j});
 need(rem>=0&&rem<=order.length,'remainder');const winners=new Set(order.slice(0,rem));
 const out=rows.map((r,i)=>({...r,ideal_exact:text(...ideals[i]),allocated:Number(floors[i]+BigInt(winners.has(i))),remainder_award:winners.has(i)}));
 need(out.every(x=>x.minimum<=x.allocated&&x.allocated<=x.maximum)&&out.reduce((s,x)=>s+x.allocated,0)===a.total,'conservation');
 return {total:a.total,allocated_total:a.total,minimum_total:Number(minimum),maximum_total:Number(maximum),policy:'reserve minima; redistribute weighted residual at caps; largest remainder, ASCII id tie',saturated,remainder_awards:order.slice(0,rem).map(i=>rows[i].id),rows:out}
}
