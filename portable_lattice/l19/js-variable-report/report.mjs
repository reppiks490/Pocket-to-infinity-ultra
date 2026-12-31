/** Fixed read-only comparative display from exact reviewed JS component modules. */
import {audit as grid} from '../../l03/js-coverage/grid.mjs';
import {audit as capacity,canonical,hashBytes} from '../../l09/js-variable-capacity/variable.mjs';
const enc=new TextEncoder();
const h=s=>hashBytes(enc.encode(s));
const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;').replace(/'/g,'&#39;');
const frac=(n,d)=>d?{numerator:n,denominator:d}:null;
const ft=(f,unit)=>f?f.numerator+' / '+f.denominator:'Unavailable (zero '+unit+')';
const table=(caption,headers,rows)=>({caption,headers,rows:rows.map(r=>r.map(String))});
function htmlTable(t){
 return '<table><caption>'+esc(t.caption)+'</caption><thead><tr>'+t.headers.map(v=>'<th scope="col">'+esc(v)+'</th>').join('')+'</tr></thead><tbody>'+
 t.rows.map(r=>'<tr><th scope="row">'+esc(r[0])+'</th>'+r.slice(1).map(v=>'<td>'+esc(v)+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
}
function textTable(t){return [t.caption,t.headers.join('\t'),...t.rows.map(r=>r.join('\t'))].join('\n');}
export async function report(req){
 if(!req||typeof req!=='object'||Array.isArray(req)||Object.keys(req).sort().join(',')!=='capacity,grid'||enc.encode(canonical(req)).length>1048576)throw Error('INVALID_INPUT');
 const g=grid(req.grid),c=await capacity(req.capacity),gc=g.counts,d=c.durations,u=c.unit_time;
 const checks={grid_partition:gc.union+gc.uncovered===gc.expected,grid_common_bound:0<=gc.common&&gc.common<=gc.union,capacity_checks:Object.values(c.conservation).every(Boolean)};
 if(!Object.values(checks).every(Boolean))throw Error('INVARIANT');
 const sources=g.sources.map(s=>({source_id:s.source_id,observed:s.receipt.observed_buckets,missing:s.receipt.missing_buckets,duplicate:s.receipt.duplicate_on_grid_observations,off_grid:s.receipt.off_grid_observations,outside:s.receipt.out_of_window_observations}));
 const machine={grid:{grid:g.grid,counts:gc,union_fraction:g.union_fraction,common_fraction:g.common_fraction,sources,pairwise:g.pairwise,all_source_gaps:g.all_source_gaps},
 capacity:{window:c.window,durations:d,unit_time:u,peak_load:c.peak_load,known_fraction:frac(d.known,d.window),segments:c.segments},
 checks,observation_only:true,source_completeness_verified:false,combined_score:null,request_sha256:await h(canonical(req))};
 const intro='Supplied observations and declared capacity only. Source completeness unverified. No combined score. UTC buckets and caller integer durations are separate domains.';
 const note='Unknown capacity is not zero. Unknown demand cannot be classified as overload or unused. Idle and empty do not imply known capacity. Zero denominators are unavailable.';
 const gt=[table('UTC grid bucket counts and fractions',['Metric','Value'],[['Start UTC',g.grid.start],['End UTC (exclusive)',g.grid.end],['Step seconds',g.grid.step_seconds],['Expected grid buckets',gc.expected],['Union observed buckets',gc.union],['Common observed buckets',gc.common],['Uncovered buckets',gc.uncovered],['Union fraction',ft(g.union_fraction,'expected buckets')],['Common fraction',ft(g.common_fraction,'expected buckets')]]),
 table('Per-source UTC grid counts',['Source ID (JSON literal)','Observed','Missing','Duplicate','Off grid','Outside'],sources.map(s=>[canonical(s.source_id),s.observed,s.missing,s.duplicate,s.off_grid,s.outside])),
 table('Pairwise observed intersections',['Source pair','UTC bucket count'],g.pairwise.map(p=>[canonical(p.left)+' / '+canonical(p.right),p.intersection])),
 table('All-source coverage gaps',['Start UTC','End UTC (exclusive)','Buckets'],g.all_source_gaps.map(x=>[x.start,x.end,x.buckets]))];
 const ct=[table('Duration and demand-unit-time accounting',['Metric','Value'],[['Window start',c.window[0]],['Window end (exclusive)',c.window[1]],['Window duration',d.window],['Known capacity duration',d.known],['Unknown capacity duration',d.unknown],['Known coverage fraction',ft(machine.capacity.known_fraction,'duration')],['Known overload duration',d.over],['Known at-capacity duration',d.at],['Known under-capacity duration',d.under],['Idle duration (orthogonal)',d.idle],['Empty duration (orthogonal)',d.empty],['Zero-weight-only duration',d.zero_weight_only],['Known demand-unit-time',u.known_demand],['Unknown demand-unit-time',u.unknown_demand],['Known capacity-unit-time',u.capacity],['Known overload-unit-time',u.overload],['Known unused capacity-unit-time',u.unused],['Outside demand-unit-time',u.demand_outside],['Peak supplied load',c.peak_load]]),
 table('Declared capacity slices (caller integer units)',['Half-open slice','Capacity','Status','Load','Demand-unit-time','Overload-unit-time','Unused-unit-time'],c.segments.map(s=>['['+s.start+', '+s.end+')',s.capacity===null?'Unknown':s.capacity,s.status,s.load,s.demand_unit_time,s.overload_unit_time===null?'Unavailable':s.overload_unit_time,s.unused_capacity_unit_time===null?'Unavailable':s.unused_capacity_unit_time]))];
 const title='Coverage and declared capacity',head1='UTC grid observations',head2='Declared capacity (caller integer units)';
 const html='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+title+'</title><style>body{font:1rem/1.6 system-ui,sans-serif;color:#102039;background:white;margin:auto;max-width:80rem;padding:1rem}table{border-collapse:collapse;width:100%;margin:1rem 0}caption{text-align:left;font-weight:bold}th,td{padding:.5rem;border:1px solid #53667b;text-align:left;overflow-wrap:anywhere}thead{background:#183c75;color:white}section{overflow:auto}</style></head><body><main><h1>'+title+'</h1><p>'+esc(intro)+'</p><section><h2>'+head1+'</h2>'+gt.map(htmlTable).join('')+'</section><section><h2>'+head2+'</h2>'+ct.map(htmlTable).join('')+'<p>'+esc(note)+'</p></section></main></body></html>';
 const text=[title,intro,head1,...gt.map(textTable),head2,...ct.map(textTable),note,''].join('\n');
 return {schema:'pocket.lattice.l19.js_variable_report.v1',machine,html,text,tables:[...gt,...ct],hashes:{html:await h(html),text:await h(text),machine:await h(canonical(machine))}};
}
