// Read-only analysis of supplied public metadata. No URL fetches or authority claims.
const RESEARCH_ROUTES={
 "research.identifiers":"Validate and canonicalize DOI, PMID, PMCID, ORCID, ISSN and ISBN-13 identifiers; checksums are not authenticity.",
 "research.bibliography_collision":"Find title collisions across distinct exact DOI identities; retain every source observation, never merge by title.",
 "research.publication_interval":"Evaluate partial publication dates as UTC intervals against an exact cutoff, preserving ambiguity.",
 "research.attestation_history":"Detect source observation conflicts and change/revert histories using exact timestamps and supplied SHA-256 digests.",
 "research.citation_coverage":"Measure resolution coverage of bibliography IDs against exact known IDs, retaining unresolved and duplicate mentions.",
 "research.citation_links":"Construct directed Europe PMC citation edges with exact source IDs and observed provenance.",
 "research.reconcile":"Reconcile Crossref and Europe PMC result envelopes by exact DOI; retain disagreements and provenance.",
 "research.query_plan":"Compose bounded literal searches for Crossref and Europe PMC without dispatching requests.",
 "research.cutoff":"Distinguish publication precision and observation-time eligibility relative to a strict UTC cutoff.",
 "research.revision_diff":"Compare normalized metadata for a single exact DOI from the same source; report changed fields."
};
Object.assign(EXEC_ROUTE_DESCRIPTIONS,RESEARCH_ROUTES);
function researchCheck(p,message="Invalid or unsupported research input"){if(!p)throw new ExecRefused(message)}
function researchText(x,n=800){researchCheck(typeof x==="string"&&[...x].length<=n&&!/[\x00-\x1f]/.test(x));return x.trim()}
function researchDOI(x){if(x==null||x==="")return null;x=researchText(x,260).toLowerCase();if(x.startsWith("https://doi.org/"))x=x.slice(16);else if(x.startsWith("doi:"))x=x.slice(4);researchCheck(/^10\.[0-9]{4,9}\/[a-z0-9._;()/:+%\-]+$/.test(x),"Invalid DOI");return x}
function researchFirst(x){researchCheck(Array.isArray(x)&&x.length<=10);return x.length?researchText(x[0]):""}
function researchNorm(x){return x.trim().toLowerCase().replace(/\s+/gu," ").replace(/\.+$/,"")}
function researchYear(x){if(x==null||x==="")return null;researchCheck(Number.isSafeInteger(x)||typeof x==="string"&&/^[0-9]{4}$/.test(x));x=Number(x);researchCheck(x>=1000&&x<=9999);return x}
function researchCount(x){if(x==null)return null;researchCheck(Number.isSafeInteger(x)&&x>=0);return x}
function researchResult(e){
 execFields(e,["source_provider","source_url","records","returned_count"]);const p=e.source_provider;
 researchCheck(p==="api.crossref.org"||p==="www.ebi.ac.uk","Unsupported source provider");
 const u=researchText(e.source_url,2000);let parsed;
 try{parsed=new URL(u)}catch{throw new ExecRefused("Invalid source URL")}
 researchCheck(u.startsWith("https://"+p+"/")&&parsed.protocol==="https:"&&parsed.host===p&&!parsed.hash&&!parsed.username&&!parsed.password);
 researchCheck(p==="api.crossref.org"?(parsed.pathname==="/works"||parsed.pathname.startsWith("/works/")):parsed.pathname.startsWith("/europepmc/webservices/rest/"));
 const rows=Array.isArray(e.records)?e.records:[e.records];
 researchCheck(rows.length<=100&&Number.isSafeInteger(e.returned_count)&&rows.length===e.returned_count);
 return rows.map((r,i)=>{
  execObject(r);let doi,title,journal,year,citations,id;
  if(p==="api.crossref.org"){
   doi=researchDOI(r.DOI);title=researchFirst(r.title??[]);journal=researchFirst(r["container-title"]??[]);
   const published=r.published??{};execObject(published);const parts=published["date-parts"]??[];researchCheck(Array.isArray(parts));const ys=parts[0]??[];researchCheck(Array.isArray(ys)&&ys.length<=3);
   year=researchYear(ys[0]);citations=researchCount(r["is-referenced-by-count"]);id=doi;
  }else{
   doi=researchDOI(r.doi);title=researchText(r.title??"");journal=researchText(r.journalTitle??"");year=researchYear(r.pubYear);citations=researchCount(r.citedByCount);
   const src=researchText(r.source??"",20),ident=researchText(r.id??"",100);id=src&&ident?src+":"+ident:null;
  }
  return {doi,title,journal,year,citation_count:citations,provider:p,source_url:u,provider_id:id,record_index:i};
 });
}
function researchExactTime(x){researchCheck(typeof x==="string"&&/^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$/.test(x),"Use exact UTC seconds");const d=new Date(x);researchCheck(+x.slice(0,4)>=1000&&Number.isFinite(d.valueOf())&&d.toISOString()===x.slice(0,-1)+".000Z","Invalid timestamp");return x}
function researchDateOrTime(x){if(typeof x==="string"&&/T/.test(x))return researchExactTime(x);researchCheck(typeof x==="string"&&/^[0-9]{4}(?:-[0-9]{2}(?:-[0-9]{2})?)?$/.test(x));researchExactTime(x+(x.length===4?"-01-01":x.length===7?"-01":"")+"T00:00:00Z");return null}
const researchExtendedNames=new Set(["research.identifiers","research.bibliography_collision","research.publication_interval","research.attestation_history","research.citation_coverage"]);
function researchIdent(obj){
 execFields(obj,["kind","value"]);const kind=obj.kind;let v=obj.value;
 researchCheck(["doi","pmid","pmcid","orcid","issn","isbn13"].includes(kind)&&typeof v==="string"&&v.length>=1&&v.length<=260&&v===v.trim());
 if(kind==="doi"){v=researchDOI(v);researchCheck(v!==null&&!/%(?![0-9a-f]{2})/.test(v))}
 else if(kind==="pmid")researchCheck(/^[1-9][0-9]{0,9}$/.test(v));
 else if(kind==="pmcid"){v=v.toUpperCase();researchCheck(/^PMC[1-9][0-9]{0,9}$/.test(v))}
 else if(kind==="orcid"){researchCheck(/^[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{3}[0-9Xx]$/.test(v));v=v.toUpperCase();const d=v.replace(/-/g,"");let total=0;for(const c of d.slice(0,15))total=(total+Number(c))*2;const c=(12-total%11)%11;researchCheck(d[15]===(c===10?"X":String(c)))}
 else if(kind==="issn"){v=v.toUpperCase();researchCheck(/^[0-9]{4}-[0-9]{3}[0-9X]$/.test(v));const d=v.replace("-","");researchCheck(([...d.slice(0,7)].reduce((s,c,i)=>s+Number(c)*(8-i),0)+(d[7]==="X"?10:Number(d[7])))%11===0)}
 else if(kind==="isbn13"){researchCheck(/^97[89][0-9]{10}$/.test(v));researchCheck([...v].reduce((s,c,i)=>s+Number(c)*(i%2?3:1),0)%10===0)}
 return kind+":"+v;
}
function researchRows(a,k,max=100,min=1){const r=a[k];researchCheck(Array.isArray(r)&&r.length>=min&&r.length<=max);return r}
function researchBounds(x){
 const exact=researchDateOrTime(x);if(exact!==null)return [exact,exact];
 const y=Number(x.slice(0,4)),m=x.length>=7?Number(x.slice(5,7)):1,d=x.length===10?Number(x.slice(8,10)):1,mm=x.length>=7?m:12,dd=x.length===10?d:new Date(Date.UTC(y,mm,0)).getUTCDate();
 const pad=x=>String(x).padStart(2,"0"),yy=String(y).padStart(4,"0");return [yy+"-"+pad(m)+"-"+pad(d)+"T00:00:00Z",yy+"-"+pad(mm)+"-"+pad(dd)+"T23:59:59Z"];
}
function researchExtended(route,a){
 if(route==="research.identifiers"){execFields(a,["identifiers"]);return {canonical_ids:researchRows(a,"identifiers").map(researchIdent),evidence_scope:"syntax_and_checksum_only"}}
 if(route==="research.bibliography_collision"){
  execFields(a,["results"]);const groups=new Map();let n=0;
  for(const e of researchRows(a,"results",10))for(const row of researchResult(e)){n++;researchCheck(n<=100);const k=researchNorm(row.title);if(k){if(!groups.has(k))groups.set(k,[]);groups.get(k).push(row)}}
  const collisions=[];for(const [normalized_title,observations] of groups){const distinct_dois=[...new Set(observations.map(r=>r.doi).filter(Boolean))];if(distinct_dois.length>1)collisions.push({normalized_title,distinct_dois,observations})}
  return {collisions,records_examined:n,identity_rule:"title_collision_is_not_identity",evidence_scope:"caller_supplied_metadata_not_authenticated"};
 }
 if(route==="research.publication_interval"){
  execFields(a,["cutoff","publications"]);const cutoff=researchExactTime(a.cutoff);const intervals=researchRows(a,"publications").map((x,index)=>{const [earliest,latest]=researchBounds(x);return {index,earliest,latest,status:latest<=cutoff?"at_or_before_cutoff":earliest>cutoff?"after_cutoff":"straddles_cutoff"}});
  return {cutoff,intervals,evidence_scope:"declared_date_precision_not_availability_proof"};
 }
 if(route==="research.attestation_history"){
  execFields(a,["observations"]);const groups=new Map();
  researchRows(a,"observations").forEach((x,index)=>{execFields(x,["identifier","source","observed_at","sha256"]);const identifier=researchIdent(x.identifier),source=researchText(x.source,100);researchCheck(/^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$/.test(source));const ts=researchExactTime(x.observed_at),sha256=x.sha256;researchCheck(typeof sha256==="string"&&/^[0-9a-f]{64}$/.test(sha256));const key=JSON.stringify([identifier,source]);if(!groups.has(key))groups.set(key,{identifier,source,times:new Map()});const times=groups.get(key).times;if(!times.has(ts))times.set(ts,[]);times.get(ts).push({sha256,index})});
  const histories=[];for(const {identifier,source,times} of groups.values()){const ticks=[],seen=new Set();let previous=null,reappearances=0,conflicts=0;
   for(const observed_at of [...times.keys()].sort()){const observations=times.get(observed_at),ds=[...new Set(observations.map(x=>x.sha256))];let status;if(ds.length>1){status="conflict";conflicts++;previous=null}else{const d=ds[0];if(previous===d)status="unchanged";else if(seen.has(d)){status="reappearance";reappearances++}else if(previous===null)status="first_or_after_conflict";else status="changed";seen.add(d);previous=d}ticks.push({observed_at,status,observations})}
   histories.push({identifier,source,ticks,conflicts,reappearances})
  }return {histories,evidence_scope:"caller_supplied_digests_and_times_not_authenticated"};
 }
 if(route==="research.citation_coverage"){
  execFields(a,["bibliography","known"]);const known=new Set(researchRows(a,"known",100,0).map(researchIdent)),mentions=researchRows(a,"bibliography").map(researchIdent),groups=new Map();
  mentions.forEach((key,i)=>{if(!groups.has(key))groups.set(key,[]);groups.get(key).push(i)});const resolved=[],unresolved=[];
  for(const [identifier,indices] of groups)(known.has(identifier)?resolved:unresolved).push({identifier,indices});
  return {resolved,unresolved,unique_total:groups.size,unique_resolved:resolved.length,mentions_total:mentions.length,mentions_resolved:resolved.reduce((s,x)=>s+x.indices.length,0),evidence_scope:"exact_identifier_match_only_no_inference"};
 }
 throw new ExecRefused("Unknown research extension");
}
const RESEARCH_V3={"research.citation_chronology":"Audit citation publication chronology using exact identifiers and partial-date intervals, without authenticity claims.","research.source_agreement":"Compare latest pre-cutoff digest observations per source label; expose conflicts without asserting source independence.","research.query_overlap":"Compare exact identifier overlap and duplicate observations in two supplied search result snapshots."};
Object.assign(RESEARCH_ROUTES,RESEARCH_V3);Object.assign(EXEC_ROUTE_DESCRIPTIONS,RESEARCH_V3);
function researchSourceLabel(x){researchCheck(typeof x==="string"&&/^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$/.test(x),"Invalid source label");return x}
function researchWave3(route,a){
 if(route==="research.citation_chronology"){
  execFields(a,["citations"]);const citations=researchRows(a,"citations").map((x,index)=>{
   execFields(x,["citing","cited","citing_published","cited_published"]);
   const citing=researchIdent(x.citing),cited=researchIdent(x.cited),ca=x.citing_published===null?null:researchBounds(x.citing_published),cb=x.cited_published===null?null:researchBounds(x.cited_published);
   const status=citing===cited?"self_citation":!ca||!cb?"missing_publication_date":cb[0]>ca[1]?"cited_declared_after_citing":cb[1]<ca[0]?"cited_declared_before_citing":"overlapping_or_equal_publication_intervals";
   return {index,citing,cited,citing_interval:ca,cited_interval:cb,status};
  });
  return {citations,evidence_scope:"declared_publication_dates_only_not_availability_or_citation_authenticity"};
 }
 if(route==="research.source_agreement"){
  execFields(a,["cutoff","observations"]);const cutoff=researchExactTime(a.cutoff),byId=new Map(),after_cutoff_indices=[];
  researchRows(a,"observations").forEach((x,index)=>{
   execFields(x,["identifier","source","observed_at","sha256"]);const key=researchIdent(x.identifier),source=researchSourceLabel(x.source),stamp=researchExactTime(x.observed_at),d=x.sha256;
   researchCheck(typeof d==="string"&&/^[0-9a-f]{64}$/.test(d));
   if(stamp>cutoff){after_cutoff_indices.push(index);return}
   if(!byId.has(key))byId.set(key,new Map());const group=byId.get(key);if(!group.has(source))group.set(source,new Map());const times=group.get(source);if(!times.has(stamp))times.set(stamp,[]);times.get(stamp).push({index,sha256:d});
  });
  const works=[];for(const identifier of [...byId.keys()].sort()){
   const group=byId.get(identifier),sources=[],digests=new Set();let conflict=false;
   for(const source of [...group.keys()].sort()){
    const times=group.get(source),latest_observed_at=[...times.keys()].sort().at(-1),obs=times.get(latest_observed_at),values=[...new Set(obs.map(o=>o.sha256))].sort();
    values.forEach(d=>digests.add(d));if(values.length>1)conflict=true;
    const earlier_observations=[...times.entries()].filter(([k])=>k<latest_observed_at).reduce((s,[k,v])=>s+v.length,0);
    sources.push({source,latest_observed_at,digests:values,indices:obs.map(o=>o.index),earlier_observations});
   }
   works.push({identifier,status:conflict||digests.size>1?"conflicting_latest_observations":sources.length>1?"matching_multiple_source_labels":"single_source_label",sources});
  }
  return {cutoff,works,after_cutoff_indices,evidence_scope:"caller_supplied_sources_digests_times_not_authenticated_or_independence_verified"};
 }
 if(route==="research.query_overlap"){
  execFields(a,["left","right"]);
  function run(x){
   execFields(x,["source","query_id","observed_at","identifiers"]);const source=researchSourceLabel(x.source),query_id=researchSourceLabel(x.query_id),observed_at=researchExactTime(x.observed_at),ids=researchRows(x,"identifiers",100,0).map(researchIdent),groups=new Map();
   ids.forEach((k,i)=>{if(!groups.has(k))groups.set(k,[]);groups.get(k).push(i)});
   return [{source,query_id,observed_at,mentions:ids.length,unique:groups.size,duplicates:[...groups.keys()].sort().filter(k=>groups.get(k).length>1).map(identifier=>({identifier,indices:groups.get(identifier)}))},new Set(ids)];
  }
  const [left,ls]=run(a.left),[right,rs]=run(a.right),intersection=[...ls].filter(k=>rs.has(k)).sort(),left_only=[...ls].filter(k=>!rs.has(k)).sort(),right_only=[...rs].filter(k=>!ls.has(k)).sort(),denominator=new Set([...ls,...rs]).size;
  return {left,right,intersection,left_only,right_only,jaccard:denominator?{numerator:intersection.length,denominator}:null,evidence_scope:"observed_supplied_identifiers_only_not_recall_completeness_or_index_coverage"};
 }
 throw new ExecRefused("Unknown research wave 3")
}

const RESEARCH_V5={
 "research.receipt_binding":"Recompute reviewed scholarly route input and result hashes, verify source identity and supplied observation cutoff; no authenticity claim.",
 "research.identity_crosswalk":"Retain observed DOI/PMID links and conflicts without merging incompatible identities.",
 "research.citation_witness":"Deduplicate citation endpoint-row witnesses and distinguish reciprocal endpoint views, not independent sources."
};
Object.assign(RESEARCH_ROUTES,RESEARCH_V5);Object.assign(EXEC_ROUTE_DESCRIPTIONS,RESEARCH_V5);
const RESEARCH_RECEIPT_ROUTES=new Set(["crossref.work","europepmc.search","europepmc.references","europepmc.citations","datacite.doi"]);
function researchPrepareBinding(a){
 execFields(a,["cutoff","observations"]);const cut=researchExactTime(a.cutoff);
 function exact(v,d=0){researchCheck(d<=24);if(v===null||typeof v==="boolean")return;if(typeof v==="string"){researchCheck(!/[\uD800-\uDBFF](?![\uDC00-\uDFFF])|(?<![\uD800-\uDBFF])[\uDC00-\uDFFF]/.test(v));return}if(typeof v==="number"){researchCheck(Number.isSafeInteger(v));return}if(Array.isArray(v)){v.forEach(x=>exact(x,d+1));return}execObject(v);for(const [k,x] of Object.entries(v)){researchCheck(/^[\x00-\x7f]*$/.test(k));exact(x,d+1)}}
 const items=researchRows(a,"observations",10).map((o,index)=>{
  execFields(o,["route","arguments","result","input_sha256","result_sha256","observed_at"]);const route=o.route;researchCheck(RESEARCH_RECEIPT_ROUTES.has(route));const args=universeRestValidate(route,o.arguments),s=UNIVERSE_REST[route],r=o.result;execFields(r,["source_url","source_provider","records","returned_count"]);
  // Only exact Python or Worker reviewed URL serialization is accepted.
  const pyQuote=x=>encodeURIComponent(String(x)).replace(/[!'()*]/g,c=>"%"+c.charCodeAt(0).toString(16).toUpperCase()),pyPlus=x=>pyQuote(x).replace(/%20/g,"+");
  let expected=new URL(s.origin+s.path.replace(/\{([a-z_]+)\}/g,(_,k)=>encodeURIComponent(args[k])));const pairs=Object.entries(s.query).map(([k,v])=>[k,v.startsWith("$")?String(args[v.slice(1)]):v]);for(const [k,v] of pairs)expected.searchParams.set(k,v);
  const py=s.origin+s.path.replace(/\{([a-z_]+)\}/g,(_,k)=>pyQuote(args[k]))+(pairs.length?"?"+pairs.map(([k,v])=>pyPlus(k)+"="+pyPlus(v)).join("&"):"");
  researchCheck(typeof r.source_url==="string"&&(r.source_url===expected.href||r.source_url===py)&&r.source_provider===expected.host);
  const rr=s.kind==="object"?[execObject(r.records)]:r.records;researchCheck(Array.isArray(rr)&&Number.isSafeInteger(r.returned_count)&&r.returned_count===rr.length&&rr.length<=(args.limit??1));
  for(const row of rr){execObject(row);researchCheck(Object.keys(row).length>0&&Object.keys(row).every(k=>s.pick.includes(k)))}
  if(["crossref.work","datacite.doi"].includes(route))researchCheck(researchIdent({kind:"doi",value:r.records[route==="crossref.work"?"DOI":"doi"]})===researchIdent({kind:"doi",value:args.doi}));
  for(const h of ["input_sha256","result_sha256"])researchCheck(typeof o[h]==="string"&&/^[0-9a-f]{64}$/.test(o[h]));
  for(const v of [args,r]){exact(v);researchCheck(new TextEncoder().encode(execCanonical(v)).byteLength<=131072)}
  const stamp=o.observed_at===null?null:researchExactTime(o.observed_at);
  return {index,route,args,r,ih:o.input_sha256,rh:o.result_sha256,time_relation:stamp===null?"unknown_observation_time":stamp<=cut?"at_or_before_cutoff":"after_cutoff"};
 });
 return {cut,items};
}
async function researchReceiptBinding(a){
 const {cut,items}=researchPrepareBinding(a),observations=[];
 for(const {index,route,args,r,ih,rh,time_relation} of items){const x=await execHash(execCanonical(args)),y=await execHash(execCanonical(r)),m=x===ih,n=y===rh;observations.push({index,route,source_url:r.source_url,returned_count:r.returned_count,computed_input_sha256:x,computed_result_sha256:y,integrity:m&&n?"both_match":!m&&!n?"both_mismatch":!m?"input_mismatch":"result_mismatch",time_relation})}
 return {cutoff:cut,observations,authenticity_verified:false,evidence_scope:"caller_supplied_hash_consistency_not_signature"};
}
function researchWave5(route,a){
 if(route==="research.receipt_binding"){researchPrepareBinding(a);return null}
 if(route==="research.identity_crosswalk"){
  execFields(a,["results"]);const links=new Map(),anchors=new Map(),ds=new Map(),ps=new Map(),unlinked=[];let total=0;
  const push=(m,k,v)=>{if(!m.has(k))m.set(k,[]);m.get(k).push(v)},add=(m,k,v)=>{if(!m.has(k))m.set(k,new Set());m.get(k).add(v)};
  for(const [n,e] of researchRows(a,"results",10).entries()){
   if(e.source_provider==="www.ebi.ac.uk")researchCheck(new URL(e.source_url).pathname==="/europepmc/webservices/rest/search");
   for(const row of researchResult(e)){researchCheck(++total<=100);const prov={envelope_index:n,record_index:row.record_index,source_url:row.source_url},doi=row.doi?researchIdent({kind:"doi",value:row.doi}):null;
    if(row.provider==="api.crossref.org"){if(doi)push(anchors,doi,prov);else unlinked.push({...prov,reason:"missing_doi"})}
    else if(doi&&row.provider_id&&/^MED:[1-9][0-9]{0,9}$/.test(row.provider_id)){const pmid=researchIdent({kind:"pmid",value:row.provider_id.slice(4)}),key=doi+"|"+pmid;push(links,key,prov);add(ds,doi,pmid);add(ps,pmid,doi)}
    else unlinked.push({...prov,reason:"missing_doi_or_medline_id"});
   }
  }
  return {links:[...links.keys()].sort().map(k=>{const [doi,pmid]=k.split("|");return {doi,pmid,conflicts:[...(ds.get(doi).size>1?["doi_to_multiple_pmids"]:[]),...(ps.get(pmid).size>1?["pmid_to_multiple_dois"]:[])],observations:links.get(k),crossref_metadata_observations:anchors.get(doi)??[]}}),crossref_only_dois:[...anchors.keys()].filter(d=>!ds.has(d)).sort(),unlinked,identity_authenticated:false};
 }
 if(route==="research.citation_witness"){
  const got=researchCompute("research.citation_links",a),edges=got.edges.map(e=>{const unique=new Map();for(const p of e.provenance)unique.set(JSON.stringify([p.source_url,p.record_index]),p);const witnesses=[...unique.values()].sort((a,b)=>a.source_url<b.source_url?-1:a.source_url>b.source_url?1:a.record_index-b.record_index),endpoint_views=[...new Set(witnesses.map(p=>new URL(p.source_url).pathname.split("/").at(-1)))].sort();return {citing:e.citing,cited:e.cited,status:endpoint_views.length===2?"both_endpoint_views":"one_endpoint_view",endpoint_views,distinct_witnesses:witnesses.length,duplicate_mentions:e.observations-witnesses.length,witnesses}});
  return {edges,self_links:got.self_links,missing_ids:got.missing_ids,source_independence_verified:false}
 }
 throw new ExecRefused("Unknown research route");
}

const RESEARCH_V6={
 "research.retrieval_coverage":"Audit expected reviewed scholarly requests against supplied hash-consistent receipts and cutoff; missing, duplicate, conflict and unknown times remain distinct.",
 "research.citation_page_diff":"Compare two hash-consistent snapshots for the exact same citation query, preserving partial-page absence, reorder and duplicate identities without inferring retractions."
};
Object.assign(RESEARCH_ROUTES,RESEARCH_V6);Object.assign(EXEC_ROUTE_DESCRIPTIONS,RESEARCH_V6);
function researchPrepareCoverage(a){
 execFields(a,["cutoff","expected","observations"]);const cut=researchExactTime(a.cutoff),seen=new Set(),ids=new Set();
 const expected=researchRows(a,"expected",10).map(item=>{execFields(item,["id","route","arguments"]);const id=researchSourceLabel(item.id),r=item.route;researchCheck(RESEARCH_RECEIPT_ROUTES.has(r)&&!ids.has(id));const args=universeRestValidate(r,item.arguments),key=execCanonical([r,args]);researchCheck(!seen.has(key),"Duplicate expected request");ids.add(id);seen.add(key);return {id,route:r,args}});
 const obs=researchRows(a,"observations",10,0);if(obs.length)researchPrepareBinding({cutoff:cut,observations:obs});return {cut,expected,obs};
}
function researchPreparePage(a){
 execFields(a,["previous","current"]);const obs=[a.previous,a.current],{items:[p,c]}=researchPrepareBinding({cutoff:"9999-12-31T23:59:59Z",observations:obs});
 researchCheck(["europepmc.references","europepmc.citations"].includes(p.route)&&p.route===c.route&&execCanonical(p.args)===execCanonical(c.args),"Exact same citation route and arguments required");
 for(const o of obs)for(const row of o.result.records){if(row.source!=null&&row.id!=null)researchCheck(typeof row.source==="string"&&/^(MED|PMC|PPR|AGR)$/.test(row.source)&&typeof row.id==="string"&&/^[A-Za-z0-9]{1,30}$/.test(row.id))}
 return obs;
}
async function researchWave6(route,a){
 if(route==="research.retrieval_coverage"){
  const {cut,expected,obs}=researchPrepareCoverage(a),bound=obs.length?(await researchReceiptBinding({cutoff:cut,observations:obs})).observations:[],index=new Map(),unexpected=[];
  for(const e of expected){e.h=await execHash(execCanonical(e.args));index.set(e.route+"|"+e.h,[])}
  for(const o of bound){const k=o.route+"|"+o.computed_input_sha256;if(index.has(k))index.get(k).push(o);else unexpected.push(o.index)}
  const requests=expected.map(e=>{const all=index.get(e.route+"|"+e.h),valid=all.filter(o=>o.integrity==="both_match"),before=valid.filter(o=>o.time_relation==="at_or_before_cutoff"),unknown=valid.filter(o=>o.time_relation==="unknown_observation_time"),after=valid.filter(o=>o.time_relation==="after_cutoff"),hashes=new Set(valid.map(o=>o.computed_result_sha256)),early=new Set(before.map(o=>o.computed_result_sha256));
   const status=early.size>1?"conflicting_before_cutoff":before.length?"matching_hash_before_cutoff":unknown.length?"matching_hash_unknown_time":after.length?"matching_hash_after_cutoff":all.length?"hash_mismatch":"missing";
   return {id:e.id,route:e.route,normalized_input_sha256:e.h,status,observation_indices:all.map(o=>o.index),hash_matching_count:valid.length,before_cutoff_count:before.length,unknown_time_count:unknown.length,after_cutoff_count:after.length,mismatch_count:all.length-valid.length,distinct_matching_result_hashes:hashes.size,duplicate_matching_observations:valid.length-hashes.size,conflicting_before_cutoff:early.size>1};
  });
  return {cutoff:cut,requests,unexpected_observation_indices:unexpected,coverage:{expected:requests.length,hash_match:requests.filter(x=>x.hash_matching_count>0).length,before_supplied_cutoff:requests.filter(x=>x.before_cutoff_count>0).length,conflicting_before_cutoff:requests.filter(x=>x.conflicting_before_cutoff).length},authenticity_verified:false,evidence_scope:"caller_supplied_hash_consistency_not_proof_of_retrieval_or_availability"};
 }
 if(route==="research.citation_page_diff"){
  const obs=researchPreparePage(a),bound=(await researchReceiptBinding({cutoff:"9999-12-31T23:59:59Z",observations:obs})).observations;researchCheck(bound.every(x=>x.integrity==="both_match"),"Receipt hash mismatch");
  async function page(o){const groups=new Map(),order=[],unidentified=[];for(const [i,row] of o.result.records.entries()){if(row.source==null||row.id==null){unidentified.push(i);continue}const k=row.source+":"+row.id;if(!groups.has(k)){groups.set(k,[]);order.push(k)}groups.get(k).push(await execHash(execCanonical(row)))}return {groups,order,unidentified}}
  const {groups:p,order:po,unidentified:pu}=await page(obs[0]),{groups:c,order:co,unidentified:cu}=await page(obs[1]),shared=new Set([...p.keys()].filter(k=>c.has(k))),[t,u]=obs.map(o=>o.observed_at),chronology=t===null||u===null?"unknown_observation_time":t<u?"ordered_supplied_observation_times":t===u?"same_supplied_observation_time":"reversed_supplied_observation_times";
  const dup=m=>[...m.values()].reduce((s,v)=>s+v.length-1,0),conf=m=>[...m.keys()].filter(k=>new Set(m.get(k)).size>1).sort();
  return {route:obs[0].route,normalized_input_sha256:bound[0].computed_input_sha256,previous_result_sha256:bound[0].computed_result_sha256,current_result_sha256:bound[1].computed_result_sha256,same_result_hash:bound[0].computed_result_sha256===bound[1].computed_result_sha256,chronology,only_previous_page:[...p.keys()].filter(k=>!c.has(k)).sort(),only_current_page:[...c.keys()].filter(k=>!p.has(k)).sort(),changed_shared_ids:[...shared].filter(k=>execCanonical([...new Set(p.get(k))].sort())!==execCanonical([...new Set(c.get(k))].sort())).sort(),shared_order_changed:execCanonical(po.filter(k=>shared.has(k)))!==execCanonical(co.filter(k=>shared.has(k))),previous_duplicate_mentions:dup(p),current_duplicate_mentions:dup(c),previous_conflicting_ids:conf(p),current_conflicting_ids:conf(c),previous_unidentified_indices:pu,current_unidentified_indices:cu,retraction_inferred:false,evidence_scope:"caller_supplied_same_query_partial_pages"};
 }
 throw new ExecRefused("Unknown research route");
}

function researchCompute(route,a){
 if(route==="research.retrieval_coverage"){researchPrepareCoverage(a);return null}
 if(route==="research.citation_page_diff"){researchPreparePage(a);return null}
 if(Object.hasOwn(RESEARCH_V5,route))return researchWave5(route,a);
 if(Object.hasOwn(RESEARCH_V3,route))return researchWave3(route,a);
 if(researchExtendedNames.has(route))return researchExtended(route,a);
 if(route==="research.citation_links"){
  execFields(a,["results"]);researchCheck(Array.isArray(a.results)&&a.results.length>=1&&a.results.length<=10);
  const edges=new Map();let self_links=0,missing_ids=0,total=0;
  for(const e of a.results){
   execFields(e,["source_provider","source_url","records","returned_count"]);researchCheck(e.source_provider==="www.ebi.ac.uk");
   const u=researchText(e.source_url,2000),m=/^https:\/\/www\.ebi\.ac\.uk\/europepmc\/webservices\/rest\/(MED|PMC|PPR|AGR)\/([A-Za-z0-9]{1,30})\/(references|citations)(?:\?[^#]*)?$/.exec(u);
   researchCheck(m,"Expected a Europe PMC references or citations result");
   const seed=m[1]+":"+m[2],rows=e.records;researchCheck(Array.isArray(rows)&&Number.isSafeInteger(e.returned_count)&&e.returned_count===rows.length);
   total+=rows.length;researchCheck(total<=100);
   rows.forEach((r,i)=>{execObject(r);const src=r.source,ident=r.id;if(src==null||ident==null){missing_ids++;return}
    researchCheck(typeof src==="string"&&/^(MED|PMC|PPR|AGR)$/.test(src)&&typeof ident==="string"&&/^[A-Za-z0-9]{1,30}$/.test(ident));
    const target=src+":"+ident;if(seed===target){self_links++;return}
    const [citing,cited]=m[3]==="references"?[seed,target]:[target,seed],k=citing+"|"+cited;
    if(!edges.has(k))edges.set(k,{citing,cited,observations:0,provenance:[]});const edge=edges.get(k);edge.observations++;edge.provenance.push({source_url:u,record_index:i});
   });
  }
  return {edges:[...edges.values()],self_links,missing_ids,evidence_scope:"caller_supplied_partial_pages_not_authenticated"};
 }
 if(route==="research.reconcile"){
  execFields(a,["results"]);researchCheck(Array.isArray(a.results)&&a.results.length>=1&&a.results.length<=10);const groups=new Map();let total=0;
  a.results.forEach((e,n)=>researchResult(e).forEach(row=>{const k=row.doi??"unlinked:"+n+":"+row.record_index;if(!groups.has(k))groups.set(k,[]);groups.get(k).push(row);total++}));researchCheck(total<=100);
  const works=[...groups.values()].map(obs=>({doi:obs[0].doi,observation_count:obs.length,observations:obs,conflicts:["title","journal","year"].filter(f=>new Set(obs.map(v=>v[f]).filter(v=>v!==""&&v!==null).map(v=>typeof v==="string"?researchNorm(v):v)).size>1),citation_counts:obs.map(v=>v.citation_count).filter(v=>v!==null)}));
  return {works,identity_rule:"exact_doi_only",citation_count_note:"provider scopes differ; never sum counts",evidence_scope:"caller_supplied_metadata_not_authenticated"};
 }
 if(route==="research.query_plan"){
  execFields(a,["terms","limit"]);const terms=a.terms,n=a.limit;
  researchCheck(Array.isArray(terms)&&terms.length>=1&&terms.length<=4&&Number.isSafeInteger(n)&&n>=1&&n<=20);
  researchCheck(terms.every(t=>typeof t==="string"&&/^[A-Za-z0-9][A-Za-z0-9 .-]{0,59}$/.test(t)&&t===t.trim()));
  const epmc=terms.map(t=>'TITLE_ABS:"'+t+'"').join(" AND ");researchCheck(epmc.length<=250);
  return {steps:[{id:"crossref",route:"crossref.search",arguments:{query:terms.join(" "),limit:n}},{id:"europepmc",route:"europepmc.search",arguments:{query:epmc,limit:n}},{id:"reconcile",route:"research.reconcile",arguments:{results:[{$ref:"crossref",path:""},{$ref:"europepmc",path:""}]}}],note:"review plan before explicit dispatch; providers use different indexes"};
 }
 if(route==="research.cutoff"){
  execFields(a,["cutoff","observations"]);const co=researchExactTime(a.cutoff);researchCheck(Array.isArray(a.observations)&&a.observations.length>=1&&a.observations.length<=100);
  const assessments=a.observations.map((o,index)=>{execFields(o,["published_at","observed_at"]);const pub=researchDateOrTime(o.published_at),seen=researchExactTime(o.observed_at),[lo,hi]=researchBounds(o.published_at);
   const status=seen<lo?"inconsistent_chronology":lo>co?"published_after_cutoff":seen>co?"not_observed_before_cutoff":pub!==null?"before_cutoff_observed":hi<=seen?"declared_interval_before_cutoff_observed":"ambiguous_publication_precision";
   return {index,status,publication_interval:[lo,hi],publication_precision:pub!==null?"exact_utc_seconds":"partial_calendar_date",observed_at:seen}});
  return {assessments,evidence_scope:"caller_supplied_timestamps_not_authenticated",cutoff:co};
 }
 if(route==="research.revision_diff"){
  execFields(a,["previous","current"]);const p=researchResult(a.previous),c=researchResult(a.current);
  researchCheck(p.length===1&&c.length===1&&p[0].doi&&p[0].doi===c[0].doi&&p[0].provider===c[0].provider,"Exact same-provider DOI and single record required");
  const old=p[0],cur=c[0];return {doi:old.doi,provider:old.provider,changed:["title","journal","year","citation_count"].filter(f=>old[f]!==cur[f]),previous:old,current:cur,note:"metadata difference only; version time and true availability unproven"};
 }
 throw new ExecRefused("Unknown research route");
}
