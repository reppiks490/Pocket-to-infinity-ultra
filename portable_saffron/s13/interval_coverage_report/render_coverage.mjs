export function renderCoverage(r){
  const fail=()=>{throw new Error("Invalid supplied coverage receipt")};
  const esc=v=>String(v).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#39;");
  const ident=v=>typeof v==="string"&&/^[A-Za-z][A-Za-z0-9_-]{0,47}$/.test(v);
  const fraction=v=>typeof v==="string"&&/^(?:0|[1-9][0-9]{0,31})(?:\/[1-9][0-9]{0,31})?$/.test(v);
  const num=v=>Number.isInteger(v)&&v>=0&&v<=31536000;
  const gcd=(a,b)=>{while(b){let t=a%b;a=b;b=t}return a};
  const ratio=(a,b)=>{const g=gcd(a,b);return b/g===1?String(a/g):`${a/g}/${b/g}`};
  const L=r?.ledger, S=r?.segments;
  if(!L||!Array.isArray(L.window)||L.window.length!==2||!ident(L.series)||!Array.isArray(S)||S.length>2049||!Array.isArray(L.intervals)||L.intervals.length>1024)fail();
  const [lo,hi]=L.window;
  if(!num(lo)||!num(hi)||lo>=hi)fail();
  const rows=new Map();
  for(const x of L.intervals){
    if(!ident(x.id)||rows.has(x.id)||x.series!==L.series||!num(x.start)||!num(x.end)||x.start>=x.end||!["mm","in"].includes(x.unit))fail();
    if(x.depth===null?x.depth_mm!==null:!(typeof x.depth==="string"&&/^(?:0|[1-9][0-9]{0,8})(?:\.[0-9]{1,6})?$/.test(x.depth)&&fraction(x.depth_mm)))fail();
    rows.set(x.id,x);
  }
  const labels={unsampled_gap:"Unsampled gap",reported_null:"Reported null",observed_zero:"Observed zero",observed_positive:"Observed positive"},counts={unsampled_gap:0,reported_null:0,observed_zero:0,observed_positive:0};
  let cursor=lo,seen=new Set(),body=[];
  for(const s of S){
    if(!num(s.start)||!num(s.end)||s.start!==cursor||s.end<=s.start||s.end>hi||!Object.hasOwn(labels,s.status))fail();
    cursor=s.end; counts[s.status]+=s.end-s.start;
    let x=null;
    if(s.interval_id===null){if(s.status!=="unsampled_gap")fail()}
    else{
      x=rows.get(s.interval_id);if(!x||seen.has(x.id)||x.start!==s.start||x.end!==s.end)fail();seen.add(x.id);
      const expected=x.depth_mm===null?"reported_null":x.depth_mm==="0"?"observed_zero":"observed_positive";
      if(expected!==s.status)fail();
    }
    const cells=[s.start,s.end,s.end-s.start,labels[s.status],x?.id??"—",x?.unit??"—",x?.depth??"—",x?.depth_mm??"—"];
    body.push(`<tr class="${s.status}">${cells.map(v=>`<td>${esc(v)}</td>`).join("")}</tr>`);
  }
  if(cursor!==hi||seen.size!==rows.size)fail();
  const observed=counts.observed_zero+counts.observed_positive;
  const expected={observed:ratio(observed,hi-lo),reported_null:ratio(counts.reported_null,hi-lo),unsampled_gap:ratio(counts.unsampled_gap,hi-lo)};
  if(Object.keys(counts).some(k=>counts[k]!==r.seconds?.[k])||Object.keys(expected).some(k=>expected[k]!==r.coverage?.[k])||observed!==L.observed_seconds||counts.reported_null!==L.null_seconds||counts.unsampled_gap!==L.gap_seconds||L.complete!==(observed===hi-lo)||!(observed===0?L.known_depth_mm===null:fraction(L.known_depth_mm)))fail();
  const cards=Object.entries(labels).map(([k,v])=>`<article><h2>${v}</h2><strong>${counts[k]} s</strong></article>`).join("");
  return `<!doctype html>\n<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Interval coverage worksheet</title><style>body{margin:0;background:#f4f6f9;color:#172537;font:16px/1.5 system-ui,sans-serif}main{max-width:72rem;margin:auto;padding:1.2rem}h1{font-size:1.8rem}header,article,section{background:white;border:1px solid #bdc7d5;border-radius:.5rem;padding:1rem;margin-bottom:1rem}h2{font-size:1rem;margin:0}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,12rem),1fr));gap:.6rem}.cards article{margin:0}strong{font-size:1.2rem}.scroll{overflow:auto}table{border-collapse:collapse;min-width:42rem;width:100%}th,td{text-align:left;padding:.5rem;border-bottom:1px solid #cdd6df}th{background:#e4eaf1}.unsampled_gap td:nth-child(4),.reported_null td:nth-child(4){font-weight:bold;color:#855313}.observed_zero td:nth-child(4),.observed_positive td:nth-child(4){font-weight:bold;color:#125c3d}code{overflow-wrap:anywhere}</style><main><header><h1>Interval coverage worksheet</h1><p>Series <strong>${esc(L.series)}</strong> · relative seconds [${lo}, ${hi})</p><p>Known depth: <strong>${L.known_depth_mm===null?"No observations":esc(L.known_depth_mm)+" mm"}</strong> · ${L.complete?"Complete":"Incomplete"} observed duration.</p><p>Supplied measurements only. This is not environmental observation validation or a forecast.</p></header><div class="cards">${cards}</div><section><h2>Exact duration coverage</h2><p>Observed: <strong>${expected.observed}</strong> · reported null: <strong>${expected.reported_null}</strong> · unsampled gap: <strong>${expected.unsampled_gap}</strong>.</p><p>Denominator: ${hi-lo} relative seconds, never number of rows. Zero is not missing.</p></section><section><h2>Chronological segments</h2><div class="scroll"><table><thead><tr>${["Start (s)","End (s)","Duration (s)","Status","Interval","Unit","Source depth","Exact mm"].map(v=>`<th scope="col">${v}</th>`).join("")}</tr></thead><tbody>${body.join("")}</tbody></table></div></section><p>Receipt source: Saffron interval coverage worksheet #565; relative seconds only, no timezone assumption. Exact source JSON remains authoritative; this is a static view.</p></main></html>\n`;
}
