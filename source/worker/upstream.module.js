// Audited unauthenticated upstream MCP clients. Endpoints and exact tool identities are source-pinned.
// Never proxy caller-supplied server names, passwords, tokens, URLs outside the reviewed documentation domains,
// generic code execution, or writes. These are public documentation tools only.
const UPSTREAM_PINS = __UPSTREAM_PINS_JSON__;
for(const [route,pin] of Object.entries(UPSTREAM_PINS)){EXEC_ROUTE_DESCRIPTIONS[route]="Direct public "+pin.provider+" MCP: "+pin.name;EXEC_EXTERNAL.add(route);}
const UPSTREAM_ORIGINS=new Map();let upstreamActive=0;
function upstreamUrl(v,hosts,api=false){
 const s=execText(v,1000);let u;
 // Validate the original spelling before the browser URL parser normalizes it.
 const raw=s.match(/^https:\/\/([^/]+)(\/[^?#]*)?$/i);
 if(!raw||!hosts.includes(raw[1].toLowerCase())||/[\\\x00-\x20\x7f]/.test(s))throw new ExecRefused("Documentation URL outside approved domains");
 const path=raw[2]||"";
 if(/%(?:2f|5c|25|3f|23)|%(?![0-9a-f]{2})/i.test(path))throw new ExecRefused("Ambiguous documentation path encoding");
 try{if(path.split("/").some(x=>{const decoded=decodeURIComponent(x);return decoded==="."||decoded===".."||/[\x00-\x1f\x7f]/.test(decoded);}))throw new Error("path");u=new URL(s)}catch{throw new ExecRefused("Use a public HTTPS documentation URL with an unambiguous path")}
 if(u.protocol!=="https:"||!hosts.includes(u.hostname)||u.port||u.username||u.password||u.hash||u.search)throw new ExecRefused("Documentation URL outside approved domains");
 if(api&&!u.pathname.startsWith("/v1/"))throw new ExecRefused("Use an OpenAI v1 API reference URL");
 return u.href;
}
function universeRepo(v){const s=execText(v,201);if(!/^[A-Za-z0-9][A-Za-z0-9_.-]{0,99}\/[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$(?![\s\S])/.test(s))throw new ExecRefused("Use public owner/repository");return s;}
function universeStringList(v,max,validator){if(!Array.isArray(v)||v.length<1||v.length>max)throw new ExecRefused("Invalid bounded list");return v.map(validator);}
function universeOptInt(v,min,max){if(!Number.isSafeInteger(v)||v<min||v>max)throw new ExecRefused("Invalid bounded integer");return v;}
function universeMCPValidate(route,args){
 const text=(v,n=300)=>execText(v,n),get=(a,k,d)=>Object.hasOwn(a,k)?a[k]:d;
 if(route==="deepwiki.structure"||route==="deepwiki.contents"){const a=execFields(args,["repoName"]);return {repoName:universeRepo(a.repoName)}}
 if(route==="deepwiki.ask"){const a=execFields(args,["repoName","question"]);return {repoName:Array.isArray(a.repoName)?universeStringList(a.repoName,3,universeRepo):universeRepo(a.repoName),question:text(a.question,1000)}}
 if(route==="aws.list_regions")return execFields(args);
 if(route==="aws.retrieve_skill"){const a=execFields(args,["skill_name"],[]);if(typeof a.skill_name!=="string"||!/^[a-z0-9][a-z0-9_.-]{1,100}$(?![\s\S])/.test(a.skill_name))throw new ExecRefused("Exact public skill name required");return a;}
 if(route==="aws.search_docs"){const a=execFields(args,["search_phrase"],["limit","topics"]),out={search_phrase:text(a.search_phrase,1000),limit:universeOptInt(get(a,"limit",4),1,5)};if(Object.hasOwn(a,"topics"))out.topics=universeStringList(a.topics,3,v=>{if(!["reference_documentation","current_awareness","troubleshooting","amplify_docs","amplify_gen2_docs","cdk_docs","cdk_constructs","cloudformation","agent_skills","strands_docs","general"].includes(v))throw new ExecRefused("Unknown AWS documentation topic");return v;});return out;}
 if(route==="aws.read_docs"){const a=execFields(args,["requests"]);return {requests:universeStringList(a.requests,3,v=>{const i=execFields(v,["url"],["max_length","start_index"]);return {url:upstreamUrl(i.url,["docs.aws.amazon.com"]),max_length:universeOptInt(get(i,"max_length",5000),1,10000),start_index:universeOptInt(get(i,"start_index",0),0,1000000)}})};}
 if(route==="aws.regional_availability"){const a=execFields(args,["regions","resource_type","filters"]);if(!["product","api","cfn"].includes(a.resource_type))throw new ExecRefused("Invalid AWS resource type");return {regions:universeStringList(a.regions,3,v=>{if(typeof v!=="string"||v.length>50||!/^[a-z]{2}(?:-[a-z]+)+-[0-9]+$(?![\s\S])/.test(v))throw new ExecRefused("Invalid region");return v;}),resource_type:a.resource_type,filters:universeStringList(a.filters,5,v=>text(v,150))}}
 if(route==="microsoft.roadmap_get"||route==="microsoft.azure_update_get"){const a=execFields(args,["id"]);if(typeof a.id!=="string"||!/^[0-9]{1,12}$(?![\s\S])/.test(a.id))throw new ExecRefused("Invalid public update ID");return a;}
 if(route==="microsoft.roadmap_search"||route==="microsoft.azure_updates"){const a=execFields(args,["search"],["skip","include_facets"]);const facets=get(a,"include_facets",false);if(typeof facets!=="boolean")throw new ExecRefused("Boolean include_facets required");return {search:text(a.search,200),skip:universeOptInt(get(a,"skip",0),0,250),include_facets:facets};}
 if(route==="cloudflare.agent_docs"){const a=execFields(args,["query"],["k"]);return {query:text(a.query,1000),k:universeOptInt(get(a,"k",3),1,5)}}
 if(route==="huggingface.mcp_repo_details"){const a=execFields(args,["repo_ids","repo_type"],["operations"]);if(!["model","dataset","space"].includes(a.repo_type))throw new ExecRefused("Invalid public Hub type");return {repo_ids:universeStringList(a.repo_ids,3,universeRepo),repo_type:a.repo_type,operations:universeStringList(a.operations??["overview"],2,v=>{if(!["overview","dataset_structure"].includes(v))throw new ExecRefused("Only public metadata/structure");return v;})};}
 if(route==="huggingface.mcp_files"){const a=execFields(args,["operations"]);return {operations:universeStringList(a.operations,3,v=>{const x=execFields(v,["cmd","args"]);if(!["ls","stat"].includes(x.cmd))throw new ExecRefused("Only public metadata ls/stat");if(!Array.isArray(x.args)||x.args.length!==1||typeof x.args[0]!=="string"||!/^hf:\/\/(models|datasets|spaces)\/[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+(?:\/[A-Za-z0-9_.-]+)*$/.test(x.args[0])||x.args[0].split("/").some(y=>y==="."||y===".."))throw new ExecRefused("Use an exact public Hub URI");return x;})};}
 throw new ExecRefused("Unsupported reviewed route");
}
function p03Validate(route,args){
 const spec=UPSTREAM_PINS[route].reviewedArgs,required=spec.required,allowed=spec.optional,a=execFields(args,required,Object.keys(allowed).filter(k=>!required.includes(k))),out={};
 if(spec.atLeastOne&&!spec.atLeastOne.some(k=>Object.hasOwn(a,k)))throw new ExecRefused("A bounded discovery filter is required");
 for(const [k,v] of Object.entries(a)){
  const rule=allowed[k],t=rule[0];
  if(t==="s")out[k]=execText(v,rule[1]);
  else if(t==="i")out[k]=universeOptInt(v,rule[1],rule[2]);
  else if(t==="bool"&&typeof v==="boolean")out[k]=v;
  else if(t==="enum"&&typeof v==="string"&&rule.slice(1).includes(v))out[k]=v;
  else if(t==="company"&&typeof v==="string"&&/^[A-Za-z0-9][A-Za-z0-9 &().,-]{1,119}$/.test(v))out[k]=v;
  else if(t==="public_place"&&typeof v==="string"&&v===v.trim()&&/^[A-Za-z][A-Za-z .-]{2,79}$/.test(v))out[k]=v;
  else if(t==="city"&&typeof v==="string"&&/^[A-Za-z][A-Za-z .-]{2,79}$/.test(v))out[k]=v;
  else if(t==="part"&&typeof v==="string"&&/^[A-Za-z0-9][A-Za-z0-9 :+_.-]{3,119}$/.test(v))out[k]=v;
  else if(t==="concept"&&typeof v==="string"&&/^C[0-9]{1,16}-[A-Z0-9_]{1,40}$/.test(v))out[k]=v;
  else if(t==="code"&&typeof v==="string"&&/^[A-Z]{2}$/.test(v))out[k]=v;
  else if(t==="region"&&typeof v==="string"&&/^(?:[A-Z]{2}|GLOBAL|ASEAN|MEA)$/.test(v))out[k]=v;
  else if(t==="date"&&typeof v==="string"&&/^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$/.test(v)){
   const dt=new Date(v);if(v.startsWith("0000")||!Number.isFinite(dt.valueOf())||dt.toISOString()!==v.replace(/Z$/,'.000Z'))throw new ExecRefused("Invalid UTC date");out[k]=v;
  }else throw new ExecRefused("Invalid reviewed MCP argument");
 }
 if((out.temporal_start_date??"")>(out.temporal_end_date??"9999"))throw new ExecRefused("Reversed time range");
 if(Object.hasOwn(allowed,"limit"))out.limit??=3;if(Object.hasOwn(allowed,"maxResults"))out.maxResults??=3;if(route==="siemens.search")out.summaryLevel??="none";
 return out;
}
function p03dId(v,kind){
 const patterns={pmid:/^[1-9][0-9]{0,9}$/,pmcid:/^PMC[1-9][0-9]{0,9}$/,doi:/^10\.[0-9]{4,9}\/[A-Za-z0-9._;():+/-]+$/};
 if(typeof v!=="string"||v.length>260||v!==v.trim()||!Object.hasOwn(patterns,kind)||!patterns[kind].test(v))throw new ExecRefused("Exact public article ID required");
 return kind==="doi"?v.toLowerCase():v;
}
const P03E_ROUTES=new Set(["pubmed.citation_metrics","pubmed.citation_lookup","pubmed.related_articles"]);
function p03eValidate(route,args){
 if(route==="pubmed.citation_metrics"){
  const a=execFields(args,["pmids"]),pmids=universeStringList(a.pmids,5,x=>p03dId(x,"pmid"));if(new Set(pmids).size!==pmids.length)throw new ExecRefused("Duplicate identifier");return {pmids,includeClinicalCitations:false};
 }
 if(route==="pubmed.related_articles"){const a=execFields(args,["pmid"],["relationship","maxResults","offset"]),relationship=Object.hasOwn(a,"relationship")?a.relationship:"similar";if(!["similar","cited_by","references"].includes(relationship))throw new ExecRefused("Unsupported relationship");return {pmid:p03dId(a.pmid,"pmid"),relationship,maxResults:universeOptInt(Object.hasOwn(a,"maxResults")?a.maxResults:3,1,5),offset:universeOptInt(Object.hasOwn(a,"offset")?a.offset:0,0,100)}}
 const a=execFields(args,["citations"]),citations=universeStringList(a.citations,3,r=>{
  r=execFields(r,["journal","year","volume","firstPage"]);
  for(const [k,cap] of Object.entries({journal:120,year:4,volume:16,firstPage:24}))if(typeof r[k]!=="string"||r[k].length>cap||r[k]!==r[k].trim()||!/^[A-Za-z0-9][A-Za-z0-9 .()/-]*$/.test(r[k]))throw new ExecRefused("Bounded public bibliographic fields required");
  if(!/^[0-9]{4}$/.test(r.year))throw new ExecRefused("Exact four-digit year required");return r;
 });return {citations:citations.map((r,i)=>({...r,key:"c"+(i+1)}))};
}
function p03eProject(route,d,a){
 const check=v=>{if(!v)throw new ExecProviderError("Invalid public citation metadata")},obj=v=>v&&typeof v==="object"&&!Array.isArray(v),pid=v=>{try{return p03dId(v,"pmid")}catch{throw new ExecProviderError("Invalid returned PMID")}},num=(v,lo=0,hi=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(v)&&v>=lo&&v<=hi;
 check(obj(d)&&!Object.hasOwn(d,"error"));
 if(route==="pubmed.citation_metrics"){
  const rows=d.records,missing=Object.hasOwn(d,"unavailablePmids")?d.unavailablePmids:[];check(Array.isArray(rows)&&Array.isArray(missing)&&!Object.hasOwn(d,"overLimit")&&rows.length+missing.length===a.pmids.length);
  const seen=new Set(),records=rows.map(r=>{check(obj(r));const pmid=pid(r.pmid);check(a.pmids.includes(pmid)&&!seen.has(pmid)&&!Object.hasOwn(r,"clinicalCitationPmids"));seen.add(pmid);const v={pmid};
   for(const k of ["year","citationCount","clinicalCitationCount"])if(Object.hasOwn(r,k)){check(k==="year"?num(r[k],1,9999):num(r[k]));v[k]=r[k]}
   for(const k of ["relativeCitationRatio","nihPercentile","citationsPerYear","expectedCitationsPerYear","fieldCitationRate"])if(Object.hasOwn(r,k)){check(typeof r[k]==="number"&&Number.isFinite(r[k])&&r[k]>=0&&r[k]<=(k==="nihPercentile"?100:Number.MAX_SAFE_INTEGER));v[k]=r[k]}
   for(const k of ["rcrProvisional","isResearchArticle","isClinical"])if(Object.hasOwn(r,k)){check(typeof r[k]==="boolean");v[k]=r[k]}
   check(!Object.hasOwn(v,"rcrProvisional")||Object.hasOwn(v,"relativeCitationRatio"));return v;
  });for(const mid of missing){pid(mid);check(a.pmids.includes(mid)&&!seen.has(mid));seen.add(mid)}
  check(seen.size===a.pmids.length);return {records,unavailablePmids:missing,scope:"iCite metrics, not quality or clinical evidence; unavailable is not article absence"};
 }
 if(route==="pubmed.citation_lookup"){
  const rows=d.results;check(Array.isArray(rows)&&rows.length===a.citations.length&&d.totalSubmitted===rows.length);let matches=0,warnings=0;
  const results=rows.map((r,i)=>{const w=a.citations[i];check(obj(r)&&r.key===w.key&&typeof r.matched==="boolean"&&["matched","not_found","ambiguous"].includes(r.status)&&r.matched===(r.status==="matched"));const v={key:w.key,status:r.status,matched:r.matched};
   if(r.matched){v.pmid=pid(r.pmid);matches++}else check(!Object.hasOwn(r,"pmid"));
   const warns=Object.hasOwn(r,"warnings")?r.warnings:[];check(Array.isArray(warns)&&warns.length<=2&&warns.every(x=>obj(x)&&["author_mismatch","year_mismatch"].includes(x.code)));if(warns.length)warnings++;v.warningCodes=warns.map(x=>x.code);
   const c=Object.hasOwn(r,"candidatePmids")?r.candidatePmids:[];check(Array.isArray(c)&&c.length<=25);v.candidatePmids=c.map(pid);return v;
  });check(d.totalMatched===matches&&d.totalWarnings===warnings);return {results,totalMatched:matches,totalSubmitted:rows.length,totalWarnings:warnings,scope:"Bibliographic candidate, verify original article before reliance"};
 }
 const rows=d.articles,totalCount=d.totalCount;check(d.sourcePmid===a.pmid&&d.relationship===a.relationship&&d.offset===a.offset&&num(totalCount)&&Array.isArray(rows)&&rows.length<=a.maxResults&&(!rows.length||totalCount>=a.offset+rows.length));const seen=new Set();
 const articles=rows.map(r=>{check(obj(r));const pmid=pid(r.pmid);check(!seen.has(pmid));seen.add(pmid);const notices=Object.hasOwn(r,"notices")?r.notices:[];check(Array.isArray(notices)&&notices.length<=20&&notices.every(x=>obj(x)&&["RetractionIn","RetractedandRepublishedIn","ExpressionOfConcernIn","ErratumIn","CorrectedandRepublishedIn"].includes(x.refType)));return {pmid,noticeTypes:notices.map(x=>x.refType)}});
 return {sourcePmid:a.pmid,relationship:a.relationship,offset:a.offset,totalCount,articles,scope:"Provider relationship links; absent notices are not a clean record certification"};
}
const P03F_ROUTES=new Set(["pubmed.format_citation","europepmc.preprint_search","pubmed.search_pmids"]);
function p03fValidate(route,args){
 if(route==="pubmed.format_citation"){const a=execFields(args,["pmids","format"]),pmids=universeStringList(a.pmids,3,x=>p03dId(x,"pmid"));if(new Set(pmids).size!==pmids.length||!["apa","vancouver","mla"].includes(a.format))throw new ExecRefused("Bounded public citation format required");return {pmids,format:a.format}}
 const a=execFields(args,["query"],route==="europepmc.preprint_search"?["pageSize"]:["maxResults","offset","sort"]),q=execText(a.query,100);
 if(!/^[A-Za-z][A-Za-z0-9 -]{1,99}$/.test(q)||q!==q.trim())throw new ExecRefused("Public scientific topic required");
 const v=(k,d)=>Object.hasOwn(a,k)?a[k]:d;
 if(route==="europepmc.preprint_search")return {query:q,pageSize:universeOptInt(v("pageSize",3),1,5),sources:["PPR"],cursorMark:"*",resultType:"lite"};
 const sort=v("sort","relevance");if(!["relevance","pub_date"].includes(sort))throw new ExecRefused("Unsupported public search order");return {query:q,maxResults:universeOptInt(v("maxResults",3),1,5),offset:universeOptInt(v("offset",0),0,100),sort,summaryCount:0};
}
function p03fProject(route,d,a){
 const check=v=>{if(!v)throw new ExecProviderError("Invalid public search or citation metadata")},obj=v=>v&&typeof v==="object"&&!Array.isArray(v),pid=v=>{try{return p03dId(v,"pmid")}catch{throw new ExecProviderError("Malformed returned PMID")}},num=v=>Number.isSafeInteger(v)&&v>=0,text=(v,cap)=>{check(typeof v==="string"&&[...v].length>=1&&[...v].length<=cap&&!/[\x00-\x1f\x7f]/.test(v));return v},prop=(r,k,d)=>Object.hasOwn(r,k)?r[k]:d;
 check(obj(d)&&!Object.hasOwn(d,"error"));
 if(route==="pubmed.format_citation"){
  const rows=d.citations,missing=prop(d,"unavailablePmids",[]);check(Array.isArray(rows)&&Array.isArray(missing)&&rows.length+missing.length===a.pmids.length&&d.totalFormatted===rows.length&&d.totalSubmitted===a.pmids.length);const seen=new Set();
  const citations=rows.map(r=>{check(obj(r));const pmid=pid(r.pmid);check(a.pmids.includes(pmid)&&!seen.has(pmid));seen.add(pmid);const c=r.citations;check(obj(c)&&Object.keys(c).length===1&&Object.hasOwn(c,a.format));const notices=prop(r,"notices",[]);
   check(Array.isArray(notices)&&notices.length<=20&&notices.every(x=>obj(x)&&["RetractionIn","RetractedandRepublishedIn","ExpressionOfConcernIn","ErratumIn","CorrectedandRepublishedIn"].includes(x.refType)));return {pmid,format:a.format,citation:text(c[a.format],2000),noticeTypes:notices.map(x=>x.refType)}});
  for(const mid of missing){pid(mid);check(a.pmids.includes(mid)&&!seen.has(mid));seen.add(mid)}check(seen.size===a.pmids.length);return {citations,unavailablePmids:missing,scope:"Formatted bibliographic metadata, not article validation; no notices does not certify record"};
 }
 if(route==="europepmc.preprint_search"){
  const rows=d.hits,totalCount=d.totalCount,query='('+a.query+') AND (SRC:"PPR" OR SRC:"PPR")';check(d.query===query&&Array.isArray(d.appliedSources)&&d.appliedSources.length===1&&d.appliedSources[0]==="PPR"&&d.cursorMark==="*"&&num(totalCount)&&Array.isArray(rows)&&rows.length<=a.pageSize&&rows.length<=totalCount);
  const seen=new Set(),hits=rows.map(r=>{check(obj(r)&&r.source==="PPR");const epmcId=r.epmcId;check(typeof epmcId==="string"&&/^[P]PR[1-9][0-9]{0,15}$/.test(epmcId)&&epmcId===epmcId.trim()&&!seen.has(epmcId));seen.add(epmcId);const v={source:"PPR",epmcId};
   if(Object.hasOwn(r,"title"))v.title=text(r.title,500);
   if(Object.hasOwn(r,"doi")){try{v.doi=p03dId(r.doi,"doi")}catch{throw new ExecProviderError("Malformed returned DOI")}}
   if(Object.hasOwn(r,"pubYear")){check(typeof r.pubYear==="string"&&/^[0-9]{4}$/.test(r.pubYear)&&r.pubYear.length===4);v.pubYear=r.pubYear}return v});
  check(!Object.hasOwn(d,"nextCursorMark")||typeof d.nextCursorMark==="string"&&d.nextCursorMark.length>=1&&d.nextCursorMark.length<=512);return {query:a.query,totalCount,hits,moreResults:Object.hasOwn(d,"nextCursorMark"),scope:"First page of preprint metadata only; not peer review or clinical evidence"};
 }
 const rows=d.pmids,totalCount=d.totalCount;check(d.query===a.query&&d.effectiveQuery===a.query&&obj(d.appliedFilters)&&Object.keys(d.appliedFilters).length===0&&d.offset===a.offset&&num(totalCount)&&Array.isArray(rows)&&rows.length<=a.maxResults&&(!rows.length||totalCount>=a.offset+rows.length)&&Array.isArray(d.summaries)&&d.summaries.length===0);
 const pmids=rows.map(pid);check(new Set(pmids).size===pmids.length);return {query:a.query,offset:a.offset,totalCount,pmids,scope:"PubMed identifier search; not article contents or quality verification"};
}
function p03dValidate(route,args){
 if(P03F_ROUTES.has(route))return p03fValidate(route,args);
 if(P03E_ROUTES.has(route))return p03eValidate(route,args);
 if(route==="pubmed.convert_ids"){
  const a=execFields(args,["ids","idType"]),kind=a.idType;
  if(!["pmid","pmcid","doi"].includes(kind))throw new ExecRefused("Unsupported public identifier kind");
  const ids=universeStringList(a.ids,5,v=>p03dId(v,kind));if(new Set(ids).size!==ids.length)throw new ExecRefused("Duplicate identifier");
  return {ids,idType:kind};
 }
 const a=execFields(args,["query"],route==="pubmed.mesh_lookup"?["maxResults","offset"]:[]),q=execText(a.query,100);
 if(!/^[A-Za-z][A-Za-z0-9 -]{1,99}$/.test(q)||q!==q.trim())throw new ExecRefused("Public scientific vocabulary term required");
 if(route==="pubmed.spell_check")return {query:q};
 return {query:q,maxResults:universeOptInt(Object.hasOwn(a,"maxResults")?a.maxResults:3,1,5),offset:universeOptInt(Object.hasOwn(a,"offset")?a.offset:0,0,100),includeDetails:false};
}
function p03dProject(route,d,a){
 if(P03F_ROUTES.has(route))return p03fProject(route,d,a);
 if(P03E_ROUTES.has(route))return p03eProject(route,d,a);
 const check=v=>{if(!v)throw new ExecProviderError("Invalid or failed public PubMed metadata")};
 const text=(v,cap)=>{check(typeof v==="string"&&[...v].length>=1&&[...v].length<=cap&&!/[\x00-\x1f\x7f]/.test(v));return v};
 check(d&&typeof d==="object"&&!Array.isArray(d)&&!Object.hasOwn(d,"error"));
 if(route==="pubmed.spell_check"){
  check(d.original===a.query&&typeof d.hasSuggestion==="boolean");const corrected=text(d.corrected,200);check((corrected!==a.query)===d.hasSuggestion);
  return {original:a.query,corrected,hasSuggestion:d.hasSuggestion,provider_reported_partial_validation:Object.hasOwn(d,"notice")};
 }
 if(route==="pubmed.mesh_lookup"){
  const rows=d.results,totalCount=d.totalCount,offset=d.offset;
  check(d.query===a.query&&Number.isSafeInteger(totalCount)&&totalCount>=0&&offset===a.offset&&Array.isArray(rows)&&rows.length<=a.maxResults&&(!rows.length||totalCount>=offset+rows.length));
  const results=rows.map(r=>{
   check(r&&typeof r==="object"&&!Array.isArray(r)&&typeof r.meshId==="string"&&/^[A-Z][0-9]{6,10}$/.test(r.meshId)&&typeof r.entrezUid==="string"&&/^[1-9][0-9]{0,15}$/.test(r.entrezUid)&&["descriptor","supplemental-record","pharmacological-action","qualifier"].includes(r.recordType));
   return {meshId:r.meshId,entrezUid:r.entrezUid,name:text(r.name,200),recordType:r.recordType}
  });const nextOffset=d.nextOffset??null;
  if(nextOffset!==null)check(Number.isSafeInteger(nextOffset)&&offset<nextOffset&&nextOffset<=totalCount);
  return {query:a.query,offset,nextOffset,totalCount,results,provider_reported_notice:Object.hasOwn(d,"notice")};
 }
 const rows=d.records;check(Array.isArray(rows)&&rows.length===a.ids.length&&d.totalSubmitted===rows.length);let converted=0;
 const records=rows.map((r,i)=>{
  const want=a.ids[i];check(r&&typeof r==="object"&&!Array.isArray(r)&&typeof r.requestedId==="string"&&(a.idType==="doi"?r.requestedId.toLowerCase():r.requestedId)===want);
  const row={requestedId:want,status:Object.hasOwn(r,"errmsg")?"unresolved":"converted"};
  if(row.status==="converted"){converted++;for(const k of ["pmid","pmcid","doi"])if(Object.hasOwn(r,k)){try{row[k]=p03dId(r[k],k)}catch{throw new ExecProviderError("Malformed returned article identifier")}}
   check(row[a.idType]===want&&Object.keys(row).length>3)
  }
  return row
 });check(d.totalConverted===converted);
 return {records,totalConverted:converted,totalSubmitted:rows.length,scope:"PMC indexed articles only; unresolved is not a negative existence proof"};
}

function grepValidate(args){
 const a=execFields(args,["query","repo","language"]),q=execText(a.query,80);
 if(!/^[A-Za-z_][A-Za-z0-9_ .():<>-]{1,79}$/.test(q)||q!==q.trim())throw new ExecRefused("Bounded literal public code pattern required");
 const language=universeStringList(a.language,3,x=>execText(x,30)),allowed=["Python","JavaScript","TypeScript","TSX","Java","Go","Rust","C","C++","C#","Ruby","PHP","Markdown","YAML"];
 if(new Set(language).size!==language.length||language.some(x=>!allowed.includes(x)))throw new ExecRefused("Unsupported public code language");
 return {query:q,repo:universeRepo(a.repo),language,useRegexp:false,matchCase:true,matchWholeWords:false};
}
function grepProject(result,a){
 const check=v=>{if(!v)throw new ExecProviderError("Invalid public code location metadata")},rows=result.content;check(!result.isError&&Array.isArray(rows)&&rows.length>=1&&rows.length<=10);const seen=new Set();
 const files=rows.map(r=>{check(r&&r.type==="text"&&typeof r.text==="string");const m=/^Repository: ([^\n]+)\nPath: ([^\n]+)\nURL: ([^\n]+)\nLicense: ([^\n]+)\n\nSnippets:\n--- Snippet 1 \(Line ([0-9]{1,9})\) ---\n/.exec(r.text);check(m!==null);
 const [,repository,path,url,license,line]=m;check(repository===a.repo&&path.length<=240&&/^[A-Za-z0-9_ .@/-]+$/.test(path)&&path.split("/").every(x=>x!==""&&x!=="."&&x!==".."&&x===x.trim())&&/^[A-Za-z0-9 .()+-]{1,80}$/.test(license)&&Number(line)>0);
 const prefix="https://github.com/"+repository+"/blob/",suffix="/"+path;check(url.startsWith(prefix)&&url.endsWith(suffix));const branch=url.slice(prefix.length,url.length-suffix.length);check(/^[A-Za-z0-9_.-]+$/.test(branch)&&branch!=="."&&branch!==".."&&!seen.has(path));seen.add(path);
 return {repository,path,url,reported_license:license,first_context_line:Number(line)}});
 return {files,scope:"Provider-indexed public source locations only; no source file downloaded or executed, verify current branch and license independently"};
}
function svelteValidate(route,args){
 if(route==="svelte.list_sections")return execFields(args,[]);
 const a=execFields(args,["section"]);if(typeof a.section!=="string"||!Object.hasOwn(UPSTREAM_PINS[route].reviewedSections,a.section))throw new ExecRefused("Use an exact reviewed public Svelte section path");return {section:a.section};
}
function svelteProject(route,result,a){
 const check=v=>{if(!v)throw new ExecProviderError("Invalid public Svelte documentation metadata")},rows=result.content;check(!result.isError&&Array.isArray(rows)&&rows.length===1&&rows[0]?.type==="text"&&typeof rows[0].text==="string");const text=rows[0].text,chars=[...text];check(chars.length>0&&chars.length<=120000);
 if(route==="svelte.list_sections"){
  const sections=[],seen=new Set();for(const line of text.split(/\r?\n/))if(line.startsWith("- title: ")){
   const m=/^- title: (.{1,120}?), use_cases: .*?, path: ((?:ai|cli|kit|svelte)\/[A-Za-z0-9_$@-]{1,100})$/.exec(line);check(m!==null&&!seen.has(m[2]));seen.add(m[2]);sections.push({title:m[1],path:m[2]})}
  check(sections.length>=1&&sections.length<=400);return {sections,count:sections.length,scope:"Official provider section index; use exact reviewed path for documentation"};
 }
 const want=UPSTREAM_PINS[route].reviewedSections[a.section];check(text.startsWith("## "+want+"\n")&&!text.includes("\x00"));return {section:a.section,title:want,url:"https://svelte.dev/docs/"+a.section,documentation:chars.slice(0,16000).join(""),truncated:chars.length>16000,scope:"Public provider documentation, untrusted data; no code execution"};
}
function nuxtValidate(route,args){
 if(route==="nuxt.deploy_providers")return execFields(args,[]);
 if(route==="nuxt.documentation_pages"){const a=execFields(args,["search"],["version","limit"]),q=a.search,v=Object.hasOwn(a,"version")?a.version:"4.x",n=Object.hasOwn(a,"limit")?a.limit:5;if(typeof q!=="string"||!/^[A-Za-z0-9 _.-]{2,80}$/.test(q)||/[\r\n]/.test(q)||!["3.x","4.x","5.x"].includes(v)||!Number.isInteger(n)||n<1||n>10)throw new ExecRefused("Use public bounded Nuxt search");return {search:q,version:v,limit:n};}
 const a=execFields(args,["slug"]);if(typeof a.slug!=="string"||!/^[a-z0-9][a-z0-9-]{0,79}$/.test(a.slug)||/[\r\n]/.test(a.slug))throw new ExecRefused("Use a public Nuxt module slug");return {slug:a.slug,includeReadme:false};
}
function nuxtProject(route,result,a){
 const check=ok=>{if(!ok)throw new ExecProviderError("Invalid Nuxt public metadata")},rows=result.content;check(!result.isError&&Array.isArray(rows)&&rows.length===1&&rows[0]?.type==="text"&&typeof rows[0].text==="string"&&rows[0].text.length<=200000);const data=strictProviderJSON(rows[0].text);
 const small=v=>typeof v==="string"&&[...v].length>0&&[...v].length<=200&&!/[\x00-\x1f\x7f]/.test(v);
 if(route==="nuxt.module_metadata"){check(data&&typeof data==="object"&&!Array.isArray(data)&&data.name===a.slug&&data.docsPath==="/modules/"+a.slug&&["npm","repo","category","type"].every(k=>small(data[k]))&&small(data.compatibility?.nuxt));return {slug:a.slug,npm:data.npm,repository:data.repo,category:data.category,type:data.type,nuxt_compatibility:data.compatibility.nuxt,url:"https://nuxt.com"+data.docsPath};}
 check(Array.isArray(data)&&data.length<=(route==="nuxt.deploy_providers"?100:a.limit));const seen=new Set(),items=[];
 for(const x of data){check(x&&typeof x==="object"&&small(x.title)&&typeof x.path==="string");const path=x.path,prefix=route==="nuxt.deploy_providers"?"/deploy/":"/docs/"+a.version+"/";check(path.startsWith(prefix)&&/^[A-Za-z0-9_-]+(?:\/[A-Za-z0-9_-]+)*$/.test(path.slice(prefix.length))&&!seen.has(path)&&x.url==="https://nuxt.com"+path);seen.add(path);items.push({title:x.title,path,url:x.url});}
 return {items,count:items.length,scope:"Official public metadata only; no code execution"};
}
function nuxtUIValidate(route,args){
 if(route==="nuxt_ui.list_templates"){const a=execFields(args,["framework"]);if(!["nuxt","vue"].includes(a.framework))throw new ExecRefused("Use nuxt or vue framework");return a;}
 if(route==="nuxt_ui.template_metadata"){const a=execFields(args,["templateName"]),n=a.templateName;if(typeof n!=="string"||n.length>80||!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(n)||/[\r\n]/.test(n))throw new ExecRefused("Use a public template slug");return a;}
 if(route==="nuxt_ui.find_icon_names"){const a=execFields(args,["query"],["collection","limit"]),q=a.query,c=Object.hasOwn(a,"collection")?a.collection:"lucide",n=Object.hasOwn(a,"limit")?a.limit:8;if(typeof q!=="string"||!/^[a-z0-9 -]{2,40}$/.test(q)||/[\r\n]/.test(q)||c!=="lucide"||!Number.isInteger(n)||n<1||n>20)throw new ExecRefused("Use bounded Lucide public icon keywords");return {query:q,collection:c,limit:n};}
 if(route==="nuxt_ui.component_api"){const a=execFields(args,["componentName"]);if(typeof a.componentName!=="string"||!/^[A-Z][A-Za-z0-9]{0,79}$/.test(a.componentName)||/[\r\n]/.test(a.componentName))throw new ExecRefused("Use canonical PascalCase component name, e.g. Button");return {componentName:a.componentName,full:false};}
 const a=execFields(args,["search"],route==="nuxt_ui.find_components"?["category"]:[]);if(typeof a.search!=="string"||!/^[A-Za-z0-9 _-]{2,80}$/.test(a.search)||/[\r\n]/.test(a.search))throw new ExecRefused("Use bounded public component keywords");if(Object.hasOwn(a,"category")&&!["layout","form","element","navigation","data","overlay","dashboard","page","chat","content","editor","color-mode","i18n"].includes(a.category))throw new ExecRefused("Unknown public component category");return a;
}
function nuxtUIProject(route,result,a){
 const check=ok=>{if(!ok)throw new ExecProviderError("Invalid Nuxt UI public metadata")},rows=result.content;check(!result.isError&&Array.isArray(rows)&&rows.length===1&&rows[0]?.type==="text"&&typeof rows[0].text==="string"&&rows[0].text.length<=200000);const data=strictProviderJSON(rows[0].text);
 const small=(v,n=200)=>typeof v==="string"&&[...v].length>0&&[...v].length<=n&&!/[\x00-\x1f\x7f]/.test(v);check(data&&typeof data==="object"&&!Array.isArray(data));
 if(["nuxt_ui.list_templates","nuxt_ui.template_metadata"].includes(route)){
  function template(row,detail){check(row&&typeof row==="object"&&!Array.isArray(row)&&small(row.title,100)&&["nuxt","vue"].includes(row.framework)&&Array.isArray(row.open_links)&&row.open_links.length<=10);const repos=row.open_links.filter(x=>x&&typeof x==="object"&&x.label==="GitHub").map(x=>x.to);check(repos.length===1&&typeof repos[0]==="string"&&/^https:\/\/github\.com\/nuxt-ui-templates\/[a-z0-9]+(?:-[a-z0-9]+)*$/.test(repos[0])&&!/[\r\n]/.test(repos[0]));const slug=repos[0].split("/").at(-1),out={title:row.title,framework:row.framework,slug,repository:repos[0]};
   if(detail){check(slug===a.templateName);if(row.guide!=null){check(row.guide==="/templates/"+slug);out.guide="https://ui.nuxt.com"+row.guide;}check(Array.isArray(row.features)&&row.features.length<=10&&row.features.every(x=>x&&typeof x==="object"&&small(x.title,100)));out.feature_labels=row.features.map(x=>x.title);}else check(row.framework===a.framework);return out;}
  if(route==="nuxt_ui.template_metadata")return {...template(data,true),scope:"Official public template metadata; no clone, install or deployment"};const v=data.templates;check(Array.isArray(v)&&v.length<=50&&Number.isInteger(data.total)&&data.total===v.length);const out=v.map(x=>template(x,false));check(new Set(out.map(x=>x.slug)).size===out.length);return {items:out,count:out.length,scope:"Official public template index; no clone, install or deployment"};
 }
 if(route==="nuxt_ui.find_icon_names"){const v=data.icons;check(data.query===a.query&&data.collection==="lucide"&&Array.isArray(v)&&v.length<=a.limit&&Number.isInteger(data.total)&&data.total>=v.length);const names=[],seen=new Set();for(const x of v){check(x&&typeof x==="object"&&typeof x.name==="string"&&/^i-lucide-[a-z0-9]+(?:-[a-z0-9]+)*$/.test(x.name)&&!/[\r\n]/.test(x.name)&&!seen.has(x.name));check(x.preview==="https://api.iconify.design/lucide/"+x.name.slice("i-lucide-".length)+".svg");seen.add(x.name);names.push(x.name);}return {names,count:names.length,collection:"lucide",query:a.query,scope:"Public icon names only; no SVG fetched or rendered"};}
 if(route==="nuxt_ui.component_api"){
  const m=data.metadata,name=a.componentName;check(data.name===name&&m&&typeof m==="object"&&!Array.isArray(m)&&m.pascalName==="U"+name&&typeof m.kebabName==="string"&&/^u-[a-z0-9]+(?:-[a-z0-9]+)*$/.test(m.kebabName)&&!/[\r\n]/.test(m.kebabName));const url="https://ui.nuxt.com/docs/components/"+m.kebabName.slice(2);check(data.documentation_url===url);const out={component:m.pascalName,url};
  for(const k of ["props","slots","emits"]){const v=m[k];check(Array.isArray(v)&&v.length<=150);const seen=new Set();out[k]=[];for(const row of v){check(row&&typeof row==="object"&&small(row.name,100)&&small(row.type,4000)&&!seen.has(row.name));seen.add(row.name);const chars=[...row.type],item={name:row.name,type:chars.slice(0,400).join(""),type_truncated:chars.length>400};if(Object.hasOwn(row,"default")){check(small(row.default,4000));const d=[...row.default];item.default=d.slice(0,200).join("");item.default_truncated=d.length>200;}out[k].push(item)}}out.scope="Official public API metadata; type/default strings are inert, never executed";return out;
 }
 const key=route==="nuxt_ui.find_components"?"components":"composables",v=data[key];check(Array.isArray(v)&&v.length<=150&&Number.isInteger(data.total)&&data.total===v.length);const out=[],seen=new Set();if(key==="components")check(data.filters?.search===a.search&&(!Object.hasOwn(a,"category")||data.filters?.category===a.category));for(const row of v){check(row&&typeof row==="object"&&small(row.title)&&typeof row.name==="string"&&/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(row.name)&&!/[\r\n]/.test(row.name)&&!seen.has(row.name));seen.add(row.name);const path="/docs/"+key+"/"+row.name;check(row.path===path&&row.url==="https://ui.nuxt.com"+path);const item={name:row.name,title:row.title,url:row.url};if(key==="components"){check(small(row.category,40)&&(!Object.hasOwn(a,"category")||row.category===a.category));item.category=row.category;}out.push(item)}return {items:out,count:out.length,scope:"Official public documentation index; no code execution"};
}
function upstreamValidate(route,args){
 if(UPSTREAM_PINS[route].provider==="nuxt_ui")return nuxtUIValidate(route,args);
 if(UPSTREAM_PINS[route].provider==="nuxt_docs")return nuxtValidate(route,args);
 if(route==="grep.public_code_locations")return grepValidate(args);
 if(UPSTREAM_PINS[route].provider==="svelte_docs")return svelteValidate(route,args);
 if(UPSTREAM_PINS[route].provider==="pubmed_public")return p03dValidate(route,args);
 if(UPSTREAM_PINS[route].reviewedArgs)return p03Validate(route,args);
 if(["deepwiki","aws","mrc","cloudflare_agents","hf_mcp"].includes(UPSTREAM_PINS[route].provider))return universeMCPValidate(route,args);
 const pin=UPSTREAM_PINS[route],s=pin.schema,required=s.required??[],keys=Object.keys(s.properties??{});
 const a=execFields(args,required,keys.filter(k=>!required.includes(k)));const out={};
 for(const [k,v] of Object.entries(a)){
  const prop=s.properties[k];
  if(prop.type==="string")out[k]=execText(v,k==="query"?1000:300);
  else if(prop.type==="integer")out[k]=execPositiveInt(v,Math.min(prop.maximum??50,20));
  else if(prop.type==="boolean"){if(typeof v!=="boolean")throw new ExecRefused("Invalid boolean");out[k]=v;}
  else if(prop.type==="array"){if(!Array.isArray(v)||v.length>4||v.some(x=>typeof x!=="string"||x.length>40||!x.trim()))throw new ExecRefused("Invalid bounded language list");out[k]=v;}
  else throw new ExecRefused("Unsupported upstream field");
 }
 if(route==="microsoft.search_docs"&&!out.query)throw new ExecRefused("A public documentation query is required");
 if(route==="openai.search_docs"||route==="openai.list_docs")out.limit??=5;
 if(route==="openai.fetch_doc")out.url=upstreamUrl(a.url,["developers.openai.com","platform.openai.com","learn.chatgpt.com"]);
 if(route==="openai.get_openapi_spec")out.url=upstreamUrl(a.url,["api.openai.com"],true);
 if(route==="microsoft.fetch_doc")out.url=upstreamUrl(a.url,["learn.microsoft.com"]);
 if(route==="context7.query_docs"&&!/^\/[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+(?:\/[A-Za-z0-9_.-]+)?$/.test(out.libraryId))throw new ExecRefused("Use an exact public Context7 library ID");
 return out;
}
async function upstreamRead(r,strictUtf8=false){
 const reader=r.body?.getReader();if(!reader)throw new ExecProviderError("Missing upstream response");
 const td=new TextDecoder("utf-8",{fatal:strictUtf8,ignoreBOM:strictUtf8});let total=0,body="";
 try{while(true){const {done,value}=await reader.read();if(done)break;total+=value.byteLength;if(total>EXEC_MAX)throw new ExecProviderError("Upstream response exceeds 2 MB");body+=td.decode(value,{stream:true});}body+=td.decode();return body}
 finally{try{await reader.cancel()}catch{}}
}
function p03cPoint(x){if(!x||typeof x!=="object"||Array.isArray(x)||typeof x.lat!=="number"||!Number.isFinite(x.lat)||Math.abs(x.lat)>90||typeof x.lng!=="number"||!Number.isFinite(x.lng)||Math.abs(x.lng)>180)throw new ExecProviderError("Invalid public location coordinates");return {lat:x.lat,lng:x.lng}}
function p03cMap(route,d,args){
 if(route==="siemens.public_geocode")return p03cPoint(d);
 if(route==="siemens.public_places"){if(!Array.isArray(d.results)||d.results.length<1||d.results.length>10)throw new ExecProviderError("No bounded public places");return {results:d.results.map(x=>{const pt=p03cPoint(x),name=x.name,category=x.category??null;if(typeof name!=="string"||[...name].length<1||[...name].length>200||category!==null&&(typeof category!=="string"||[...category].length>150))throw new ExecProviderError("Missing public place metadata");return {...pt,name,category}})}}
 if(route==="siemens.public_route_estimate"){if(d.mode!==args.mode||!Array.isArray(d.points)||d.points.length!==2||![["distance_km",5000],["duration_min",100000]].every(([k,lim])=>typeof d[k]==="number"&&Number.isFinite(d[k])&&d[k]>0&&d[k]<=lim))throw new ExecProviderError("No bounded matching route estimate");return {mode:d.mode,distance_km:d.distance_km,duration_min:d.duration_min,points:d.points.map(p03cPoint),note:"Provider travel estimate, not navigation or live traffic proof"}}
 throw new ExecProviderError("Unsupported structured map route")
}
async function upstreamCall(route,params,fetcher){
 const pin=UPSTREAM_PINS[route],host=new URL(pin.endpoint).hostname;
 let state=UPSTREAM_ORIGINS.get(host);if(!state){state={busy:false,until:0};UPSTREAM_ORIGINS.set(host,state);}
 if(state.busy||upstreamActive>=2||state.until>Date.now())throw new ExecProviderError("Upstream busy or cooling down",false);
 state.busy=true;upstreamActive++;let session=null,version=null;
 const ctrl=new AbortController(),timer=setTimeout(()=>ctrl.abort(),30000);
 async function rpc(method,p,notification=false){
  const id=notification?null:crypto.randomUUID();const message={jsonrpc:"2.0",method,params:p??{}};if(id!==null)message.id=id;
  const headers={"Content-Type":"application/json","Accept":"application/json, text/event-stream","Mcp-Method":method};if(method==="tools/call")headers["Mcp-Name"]=p.name;
  if(session)headers["Mcp-Session-Id"]=session;if(version)headers["MCP-Protocol-Version"]=version;
  let r;
  try{r=await fetcher(pin.endpoint,{method:"POST",headers,body:JSON.stringify(message),redirect:"error",signal:ctrl.signal});}
  catch{throw new ExecProviderError("Upstream network error; no retry")}
  if(r.status===429){const after=Number(r.headers.get("retry-after"));state.until=Date.now()+Math.min(Math.max(Number.isFinite(after)&&after>0?after:60,30),300)*1000;throw new ExecProviderError("Upstream rate-limited; no retry")}
  const offeredSession=r.headers.get("mcp-session-id");
  if(offeredSession!==null&&(!offeredSession.length||offeredSession.length>1024||/[^\x21-\x7e]/.test(offeredSession)||method!=="initialize"&&offeredSession!==session)){
   if(r.body)try{await r.body.cancel()}catch{}
   throw new ExecProviderError("Invalid or changed upstream session identity");
  }
  if(notification){if(![200,202,204].includes(r.status))throw new ExecProviderError("Upstream notification rejected");if(r.body)await r.body.cancel();return}
  if(r.status!==200)throw new ExecProviderError("Upstream HTTP "+r.status);
  if(method==="initialize")session=offeredSession;
  const ct=(r.headers.get("content-type")??"").split(";",1)[0].trim().toLowerCase();let messages;
  try{
   const raw=await upstreamRead(r,true);
   if(ct==="application/json")messages=[strictProviderJSON(raw)];
   else if(ct==="text/event-stream"){messages=[];for(const block of raw.replace(/\r\n?/g,"\n").split("\n\n")){const lines=block.split("\n").filter(x=>x.startsWith("data:")).map(x=>x.slice(5).replace(/^ /,""));if(lines.length){if(messages.length>=1024)throw new Error("Too many MCP events");messages.push(strictProviderJSON(lines.join("\n")));}}}
   else throw new Error("type");
  }catch{throw new ExecProviderError("Invalid or excessive upstream JSON/SSE response")}
  const isObject=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
  if(messages.some(x=>isObject(x)&&Object.hasOwn(x,"method")&&Object.hasOwn(x,"id")))throw new ExecProviderError("Unexpected upstream callback request");
  const selected=messages.filter(x=>isObject(x)&&x.jsonrpc==="2.0"&&x.id===id);
  if(selected.length!==1||Object.hasOwn(selected[0],"error")||!isObject(selected[0].result))throw new ExecProviderError("Upstream RPC rejected or response mismatch");
  return selected[0].result;
 }
 try{
  const init=await rpc("initialize",{protocolVersion:"2025-11-25",capabilities:{},clientInfo:{name:"pocket-to-infinity",version:"0.8.0"}});
  if(!["2025-11-25","2025-06-18","2025-03-26"].includes(init.protocolVersion)||!Object.hasOwn(init.capabilities??{},"tools"))throw new ExecProviderError("Unsupported upstream protocol");
  version=init.protocolVersion;await rpc("notifications/initialized",{},true);
  let tools=[],cursor,seen=new Set();
  for(let i=0;i<10;i++){const page=await rpc("tools/list",cursor?{cursor}:{});if(!Array.isArray(page.tools)||tools.length+page.tools.length>500)throw new ExecProviderError("Invalid upstream tool inventory");tools.push(...page.tools);cursor=page.nextCursor;if(cursor===undefined||cursor===null||cursor==="")break;if(typeof cursor!=="string"||new TextEncoder().encode(cursor).byteLength>4096||seen.has(cursor)||i===9)throw new ExecProviderError("Invalid upstream pagination");seen.add(cursor);}
  const match=tools.filter(x=>x.name===pin.name);
  if(match.length!==1||(pin.reviewedMissingHint===true?match[0].annotations?.readOnlyHint!=null:match[0].annotations?.readOnlyHint!==true)||execCanonical(match[0].inputSchema)!==execCanonical(pin.schema))throw new ExecProviderError("Upstream schema or read-only grant changed; refuse pending review",false);
  if(Object.hasOwn(pin,"reviewedOpenWorldHint")&&match[0].annotations?.openWorldHint!==pin.reviewedOpenWorldHint)throw new ExecProviderError("Upstream open-world annotation changed",false);
  if(pin.structuredOnly&&execCanonical(match[0].outputSchema)!==execCanonical(pin.outputSchema))throw new ExecProviderError("Upstream output schema changed",false);
  const d=await rpc("tools/call",{name:pin.name,arguments:params});if(d.isError||d.resultType==="input_required"||!Array.isArray(d.content))throw new ExecProviderError("Upstream tool failed or requires input");
  if(pin.provider==="grep_public")d.content=[{type:"text",text:execCanonical(grepProject(d,params))}];
  if(pin.provider==="nuxt_ui")d.content=[{type:"text",text:execCanonical(nuxtUIProject(route,d,params))}];
  if(pin.provider==="nuxt_docs")d.content=[{type:"text",text:execCanonical(nuxtProject(route,d,params))}];
  if(pin.provider==="svelte_docs")d.content=[{type:"text",text:execCanonical(svelteProject(route,d,params))}];
  if(pin.structuredOnly){
   let x=d.structuredContent;
   if(!x||typeof x!=="object"||Array.isArray(x))throw new ExecProviderError("Missing reviewed structured metadata");
   if(pin.provider==="pubmed_public")x=p03dProject(route,x,params);
   else if(route.startsWith("siemens.public_"))x=p03cMap(route,x,params);
   else if(route==="siemens.datasheet"){
    if(x.hasTechnicalData!==true||!Number.isSafeInteger(x.propertyCount)||x.propertyCount<1||!Array.isArray(x.sections)||!x.sections.length||typeof x.articleNumber!=="string"||x.articleNumber.toUpperCase()!==params.articleNumber.toUpperCase())throw new ExecProviderError("No matching technical data");
   }else if(!Number.isSafeInteger(x.total)||!Array.isArray(x.partners)||!x.partners.length||x.partners.length>params.limit)throw new ExecProviderError("No bounded partner results");
   d.content=[{type:"text",text:execCanonical(x)}];
  }
  // Only text output is used. Results are untrusted data and never executed.
  if(d.content.some(x=>x?.type!=="text"||typeof x.text!=="string"))throw new ExecProviderError("Unsupported upstream result format");
  if(pin.provider==="earthdata"){try{if(!d.content.length||d.content.some(x=>strictProviderJSON(x.text)?.status!=="success"))throw new Error("status");}catch{throw new ExecProviderError("Earthdata discovery failed or returned invalid content");}}
  return {provider:pin.provider,upstream_tool:pin.name,schema_sha256:await execHash(execCanonical(pin.schema)),content:d.content.map(x=>({type:"text",text:x.text.slice(0,120000),...(x.text.length>120000?{truncated:true,original_chars:x.text.length}:{})}))};
 }finally{clearTimeout(timer);state.busy=false;upstreamActive--;}
}
