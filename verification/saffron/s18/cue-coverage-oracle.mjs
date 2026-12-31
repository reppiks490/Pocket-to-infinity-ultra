// Independent exhaustive discrete per-frame cue reference, no media or host calls.
const frames=5,rate=3,spans=[];
for(let s=0;s<frames;s++)for(let e=s+1;e<=frames;e++)spans.push([s,e]);
const sets=[[],...spans.map(s=>[s]),...spans.flatMap(a=>spans.map(b=>[a,b]))];
const gcd=(a,b)=>b?gcd(b,a%b):a;
function rational(x){const g=gcd(x,rate);return rate/g===1?String(x/g):String(x/g)+"/"+String(rate/g)}
const rows=sets.map((set,id)=>{
  const cues=set.map(([s,e],i)=>({id:String(i),start_frame:s,end_frame:e}));
  const counts=Array.from({length:frames},(_,f)=>cues.filter(c=>c.start_frame<=f&&f<c.end_frame).length);
  const covered=counts.filter(c=>c>0).length,overlap=counts.filter(c=>c>1).length,gaps=[];
  for(let i=0;i<frames;){if(counts[i]!==0){i++;continue}let j=i+1;while(j<frames&&counts[j]===0)j++;
    gaps.push({start_frame:i,end_frame:j,start_seconds:rational(i),end_seconds:rational(j)});i=j;}
  return {id,input:{frames,sample_rate:rate,cues},expected:{covered_frames:covered,overlap_frames:overlap,uncovered_frames:frames-covered,
      covered_seconds:rational(covered),overlap_seconds:rational(overlap),uncovered_seconds:rational(frames-covered),gaps}};
});
console.log(JSON.stringify(rows));
