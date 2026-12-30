// Isolated execution extension: explicit, bounded, read-only routes.
// No generic URL, shell, credentials, arbitrary provider names or automatic installs.
const EXEC_ROUTE_DESCRIPTIONS = {
  "pocket.overview":"Read the bundled registry counts",
  "pocket.search":"Search the bundled registry",
  "pocket.get":"Get an exact bundled record",
  "github.repository":"Public GitHub repository metadata",
  "github.commit":"Public GitHub commit or branch revision",
  "github.pull_request":"Public GitHub pull request metadata",
  "huggingface.model":"Public Hugging Face model metadata, not inference",
  "huggingface.dataset":"Public Hugging Face dataset metadata, not dataset rows",
  "math.summary":"Local descriptive statistics",
  "math.sha256":"Local SHA-256 of supplied text"
};
const EXEC_EXTERNAL = new Set(["github.repository","github.commit","github.pull_request","huggingface.model","huggingface.dataset"]);
const EXEC_TOOL = {
  name:"pocket_execution",
  description:"List, inspect, plan and execute bound read-only, public MCP or deterministic computation routes. Workflows accept typed steps or workflow_json. Direct public MCP routes invoke the reviewed exact upstream tool. A catalog entry is not an executable route; unbound host actions require their own reviewed connection and authorization.",
  inputSchema:{type:"object",properties:{
    operation:{type:"string",enum:["list","catalog_status","inventory_summary","plan","execute","workflow_plan","workflow_execute","recommend"]},
    route:{type:"string"},arguments:{type:"object",description:"For recommend: route_arguments, allow_public, limit, optional resolve_by_schema (boolean; disambiguates only a unique validated bounded local schema), optional discover_by_schema (boolean; no selection, validated local input shape alternatives), workflow_intents, or exclusive task_recipe (reviewed local named-output plan). Recommendations never execute or grant access."},query:{type:"string"},steps:{type:"array",maxItems:128,items:{type:"object",properties:{id:{type:"string"},route:{type:"string"},arguments:{type:"object"},when:{type:"object",properties:{"$ref":{type:"string"},path:{type:"string"},equals:{anyOf:[{type:"null"},{type:"boolean"},{type:"number"},{type:"string"}]}},required:["$ref","path","equals"],additionalProperties:false}},required:["id","route","arguments"],additionalProperties:false}},controls:{type:"object",properties:{max_new_steps:{type:"integer",minimum:1,maximum:128},checkpoint:{type:"object"},cancel:{type:"boolean"},outputs:{type:"array",minItems:1,maxItems:16,items:{type:"object",properties:{name:{type:"string"},step:{type:"string"},path:{type:"string",maxLength:512}},required:["name","step","path"],additionalProperties:false}}},additionalProperties:false},workflow_json:{type:"string",description:"JSON array of workflow step objects; use this when the host cannot transmit object arrays."}
  },required:["operation"],additionalProperties:false}
};
const EXEC_MAX = 2000000;
const EXEC_LIMIT=4, EXEC_ORIGIN_LIMIT=2;
let execInFlight=0;
const EXEC_ORIGINS = new Map();
const EXEC_CATALOG_INDEX = new WeakMap();
class ExecRefused extends Error {}
class ExecProviderError extends Error { constructor(message,dispatched=true){super(message);this.dispatched=dispatched;} }
function execObject(v) { if(!v || typeof v!=="object" || Array.isArray(v))throw new ExecRefused("Expected an object");return v; }
function execFields(v,required=[],optional=[]) {
  const a=execObject(v);const keys=Object.keys(a);
  if(keys.some(k=>!required.includes(k)&&!optional.includes(k)) || required.some(k=>!Object.hasOwn(a,k)))throw new ExecRefused("Missing or unapproved input fields");
  if(new TextEncoder().encode(JSON.stringify(a)).byteLength>32768)throw new ExecRefused("Input exceeds bound");
  return a;
}
function execText(v,n=256,empty=false) {
  if(typeof v!=="string"||(!empty&&!v.trim())||v.length>n)throw new ExecRefused("Invalid text");
  return v;
}
function execPair(v) {
  const parts=execText(v,201).split("/");
  if(parts.length!==2 || parts.some(x=>!/^([A-Za-z0-9][A-Za-z0-9_.-]{0,99})$/.test(x)))throw new ExecRefused("Expected owner/name");
  return parts.map(encodeURIComponent).join("/");
}
function execPositiveInt(v,max) { if(!Number.isSafeInteger(v)||v<1||v>max)throw new ExecRefused("Invalid bounded integer");return v; }
function execCanonical(x) {
  if(Array.isArray(x))return "["+x.map(execCanonical).join(",")+"]";
  if(x&&typeof x==="object")return "{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+execCanonical(x[k])).join(",")+"}";
  return JSON.stringify(x);
}
async function execHash(text) {
  const b=typeof text==="string"?new TextEncoder().encode(text):text;
  return Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",b)),x=>x.toString(16).padStart(2,"0")).join("");
}
function execValidate(route,args) {
  if(Object.hasOwn(DISCOVERY,route)){discoveryCompute(route,args);return args;}
  if(Object.hasOwn(RESEARCH_ROUTES,route)){researchCompute(route,args);return args;}
  if(route==="dev.sri_verify"){devSriValidate(args);return args;}
  if(route==="dev.sri_compare"){devSriCompare(args);return args;}
  if (Object.hasOwn(DEV_ROUTES,route)) { devCompute(route,args);return args; }
  if(Object.hasOwn(P10_ROUTES,route)){p10Compute(route,args);return args;}
  if (Object.hasOwn(GALAXY_ROUTES, route)) {
    try { galaxyCompute(route, args); } catch (e) { throw new ExecRefused(e.message); }
    return args;
  }
  if(Object.hasOwn(UNIVERSE_REST,route))return universeRestValidate(route,args);
  if(Object.hasOwn(UPSTREAM_PINS,route))return upstreamValidate(route,args);
  if(Object.hasOwn(EXEC_TRANSFORMS,route)){
    const result=execTransforms(route,args);
    function finite(v){if(typeof v==="number"&&!Number.isFinite(v))throw new ExecRefused("Nonfinite output");if(v&&typeof v==="object")Object.values(v).forEach(finite);}
    finite(result);if(new TextEncoder().encode(JSON.stringify(result)).byteLength>1000000)throw new ExecRefused("Result exceeds bound");return args;
  }
  if(Object.hasOwn(EXEC_PUBLIC_MORE,route))return execPublicValidate(route,args);
  if(Object.hasOwn(EXEC_ANALYTICS,route)){
    const result=execAnalytics(route,args);
    function finite(v){if(typeof v==="number"&&!Number.isFinite(v))throw new ExecRefused("Nonfinite output");if(v&&typeof v==="object")Object.values(v).forEach(finite);}
    finite(result);return args;
  }
  if(route==="pocket.overview")return execFields(args);
  if(route==="pocket.search"||route==="pocket.get"){
    const a=execFields(args,["query"],route==="pocket.search"?["kind","limit"]:["kind"]);
    const q=execText(a.query,512),k=a.kind??"any";
    if(typeof k!=="string"||!["any","tool","skill","repository","plugin","mcp","ecosystem","model","space","dataset","workflow","adapter","frontier","recipe","plugin_lead"].includes(k))throw new ExecRefused("Unknown catalog group");
    return {query:q,kind:k,...(route==="pocket.search"?{limit:execPositiveInt(a.limit??10,20)}:{})};
  }
  if(route==="github.repository")return {repo:execPair(execFields(args,["repo"]).repo)};
  if(route==="github.commit"){
    const a=execFields(args,["repo","ref"]);const ref=execText(a.ref,100);
    if(!/^[A-Za-z0-9][A-Za-z0-9_.-]*$/.test(ref))throw new ExecRefused("Use a single branch name or SHA");
    return {repo:execPair(a.repo),ref};
  }
  if(route==="github.pull_request"){const a=execFields(args,["repo","number"]);return {repo:execPair(a.repo),number:execPositiveInt(a.number,10000000)};}
  if(route==="huggingface.model")return {model:execPair(execFields(args,["model"]).model)};
  if(route==="huggingface.dataset")return {dataset:execPair(execFields(args,["dataset"]).dataset)};
  if(route==="math.summary"){
    const a=execFields(args,["values"]);if(!Array.isArray(a.values)||a.values.length<1||a.values.length>1000||a.values.some(x=>typeof x!=="number"||!Number.isFinite(x)||Math.abs(x)>1e100))throw new ExecRefused("Invalid numeric sample");return a;
  }
  if(route==="math.sha256")return {text:execText(execFields(args,["text"]).text,16000,true)};
  throw new ExecRefused("Unbound route");
}
async function execFetchJSON(url,fetcher) {
  const u=new URL(url);
  if(u.protocol!=="https:"||!["api.github.com","huggingface.co"].includes(u.host)||u.username||u.password||u.hash)throw new ExecRefused("Destination refused");
  const now=Date.now();
  let state=EXEC_ORIGINS.get(u.host);
  if(!state){state={active:0,failures:0,until:0};EXEC_ORIGINS.set(u.host,state);}
  if(state.until>now)throw new ExecProviderError("Provider cooling down; no call made",false);
  if(execInFlight>=EXEC_LIMIT||state.active>=EXEC_ORIGIN_LIMIT)throw new ExecProviderError("Provider concurrency limit; no call made",false);
  state.active++;execInFlight++;
  let httpStatus=0;
  const c=new AbortController(),timer=setTimeout(()=>c.abort(),12000);
  try{
    const r=await fetcher(url,{method:"GET",redirect:"error",headers:{"Accept":"application/json","User-Agent":"Pocket-Execution-Bridge/0.3"},signal:c.signal});
    httpStatus=r.status;
    if(r.status!==200)throw new ExecProviderError("Provider HTTP "+r.status+"; no retry");
    if(!String(r.headers.get("content-type")||"").includes("json"))throw new ExecProviderError("Non-JSON response");
    if(!r.body)throw new ExecProviderError("Missing response body");
    const reader=r.body.getReader();let total=0;const chunks=[];
    while(true){const {done,value}=await reader.read();if(done)break;total+=value.byteLength;if(total>EXEC_MAX){await reader.cancel().catch(()=>{});throw new ExecProviderError("Response exceeds bound");}chunks.push(value);}
    const b=new Uint8Array(total);let off=0;for(const v of chunks){b.set(v,off);off+=v.byteLength;}
    const d=strictProviderJSON(new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(b));if(!d||typeof d!=="object"||d.error||d.isError)throw new ExecProviderError("Provider returned invalid result");state.failures=0;state.until=0;return d;
  }catch(e){
    if(httpStatus===429||httpStatus>=500||httpStatus===0){state.failures++;if(httpStatus===429||state.failures>=3)state.until=Date.now()+30000;}
    if(e instanceof ExecProviderError||e instanceof ExecRefused)throw e;throw new ExecProviderError("Provider request failed; no retry");
  }finally{clearTimeout(timer);state.active--;execInFlight--;}
}
function execPick(d,keys){return Object.fromEntries(keys.filter(k=>Object.hasOwn(d,k)).map(k=>[k,d[k]]));}
async function execHandler(route,a,data,fetcher) {
  if(Object.hasOwn(DISCOVERY,route))return discoveryCompute(route,a);
  if(route==="research.receipt_binding")return await researchReceiptBinding(a);
  if(Object.hasOwn(RESEARCH_V6,route))return await researchWave6(route,a);
  if(Object.hasOwn(RESEARCH_ROUTES,route))return researchCompute(route,a);
  if(route==="dev.sri_verify")return await devSriVerify(a);
  if(route==="dev.sri_compare")return devSriCompare(a);
  if (Object.hasOwn(DEV_ROUTES,route)) return devCompute(route,a);
  if(Object.hasOwn(P10_ROUTES,route))return p10Compute(route,a);
  if (Object.hasOwn(GALAXY_ROUTES, route)) return galaxyCompute(route, a);
  if(Object.hasOwn(UNIVERSE_REST,route))return universeRestCall(route,a,fetcher);
  if(Object.hasOwn(UPSTREAM_PINS,route))return upstreamCall(route,a,fetcher);
  if(Object.hasOwn(EXEC_TRANSFORMS,route))return execTransforms(route,a);
  if(Object.hasOwn(EXEC_PUBLIC_MORE,route))return execPublicMore(route,a,fetcher);
  if(Object.hasOwn(EXEC_ANALYTICS,route))return execAnalytics(route,a);
  if(route.startsWith("pocket.")){
    const out=toolResult({operation:route.slice(7),...a},data);
    if(out?.error)throw new ExecProviderError(out.error);return out;
  }
  if(route==="math.sha256")return {sha256:await execHash(a.text),bytes:new TextEncoder().encode(a.text).length};
  if(route==="math.summary"){
    const v=[...a.values].sort((x,y)=>x-y),n=v.length,mean=v.reduce((s,x)=>s+x/n,0);
    return {count:n,minimum:v[0],maximum:v[n-1],mean,median:n%2?v[(n-1)/2]:(v[n/2-1]/2+v[n/2]/2),population_stddev:Math.sqrt(v.reduce((s,x)=>s+((x-mean)**2)/n,0))};
  }
  if(route==="github.repository"){
    const d=await execFetchJSON("https://api.github.com/repos/"+a.repo,fetcher);
    if(!d||typeof d.full_name!=="string"||d.full_name.toLowerCase()!==a.repo.toLowerCase()||d.private!==false)throw new ExecProviderError("Repository identity missing, mismatched, or not verified public");
    return execPick(d,["full_name","private","default_branch","html_url","description","archived","pushed_at"]);
  }
  if(route==="github.commit"){
    const d=await execFetchJSON("https://api.github.com/repos/"+a.repo+"/commits/"+encodeURIComponent(a.ref),fetcher);
    if(!d||typeof d.sha!=="string"||!/^[0-9a-f]{40}$/.test(d.sha))throw new ExecProviderError("Missing commit digest");
    if(/^[0-9a-fA-F]{40}$/.test(a.ref)&&d.sha!==a.ref.toLowerCase())throw new ExecProviderError("Returned commit does not match requested exact revision");
    if(typeof d.commit?.message!=="string")throw new ExecProviderError("Incomplete public commit metadata");
    return {sha:d.sha,html_url:d.html_url,message:d.commit.message.slice(0,4000)};
  }
  if(route==="github.pull_request"){
    const d=await execFetchJSON("https://api.github.com/repos/"+a.repo+"/pulls/"+a.number,fetcher);
    if(!d||!Number.isSafeInteger(d.number)||d.number!==a.number)throw new ExecProviderError("Pull request number missing or mismatched");
    const sha=x=>typeof x==="string"&&/^[0-9a-f]{40}$/.test(x);
    if(!sha(d.head?.sha)||!sha(d.base?.sha))throw new ExecProviderError("Incomplete pull request head/base revision");
    const repo=d.base.repo;
    if(!repo||typeof repo.full_name!=="string"||repo.full_name.toLowerCase()!==a.repo.toLowerCase()||repo.private!==false)throw new ExecProviderError("Pull request base repository missing, mismatched, or not verified public");
    if(!["open","closed"].includes(d.state)||typeof d.merged!=="boolean"||d.merged&&d.state!=="closed")throw new ExecProviderError("Incomplete or inconsistent pull request state");
    if(Object.hasOwn(d,"draft")&&typeof d.draft!=="boolean"||Object.hasOwn(d,"mergeable")&&d.mergeable!==null&&typeof d.mergeable!=="boolean")throw new ExecProviderError("Invalid optional pull request status fields");
    return {...execPick(d,["number","state","title","draft","merged","mergeable","html_url"]),head:d.head.sha,base:d.base?.sha};
  }
  if(route.startsWith("huggingface.")){
    const model=route==="huggingface.model",d=await execFetchJSON("https://huggingface.co/api/"+(model?"models/"+a.model:"datasets/"+a.dataset),fetcher);
    if(!d||typeof d!=="object"||Array.isArray(d)||d.private!==false)throw new ExecProviderError("Hub metadata missing explicit public state");
    const requested=model?a.model:a.dataset,ids=["id","modelId"].filter(k=>Object.hasOwn(d,k)).map(k=>d[k]);
    if(!ids.length||!model&&!Object.hasOwn(d,"id")||ids.some(v=>typeof v!=="string"||v!==requested))throw new ExecProviderError("Hub metadata identity missing or mismatched");
    return execPick(d,["id","modelId","private","gated","pipeline_tag","library_name","sha","lastModified","tags","downloads","likes"]);
  }
  throw new ExecRefused("Unbound route");
}
const EXEC_SUBSETS = {
  "mcp__codex_apps__github_fetch":["github.repository","github.commit","github.pull_request","github.issue","github.branches","github.tags","github.releases","github.workflow_runs","github.check_runs"],
  "mcp__codex_apps__hugging_face_hub_repo_details":["huggingface.model","huggingface.dataset","huggingface.mcp_repo_details"],
  "mcp__codex_apps__hugging_face_model_search":["huggingface.model_search"],
  "mcp__codex_apps__hugging_face_dataset_search":["huggingface.dataset_search"],
  "mcp__codex_apps__context7_resolve_library_id":["context7.resolve_library"],
  "mcp__codex_apps__context7_query_docs":["context7.query_docs"]
};
function execCatalogStatus(data,query) {
  const rows=data.actions||[];
  let idx=EXEC_CATALOG_INDEX.get(data);if(!idx){idx=new Map(rows.map(r=>[r.name,r]));EXEC_CATALOG_INDEX.set(data,idx);}
  if(!query)return {catalog_records:rows.length,exact_name_count:new Set(rows.map(x=>x.name)).size,portable_public_subset_records:rows.filter(x=>EXEC_SUBSETS[x.name]).length,full_original_provider_calls_verified:0,unbound_original_provider_records:rows.length,local_route_count:Object.keys(EXEC_ROUTE_DESCRIPTIONS).length,direct_public_mcp_route_count:Object.keys(UPSTREAM_PINS).length,direct_public_mcp_providers:[...new Set(Object.values(UPSTREAM_PINS).map(p=>p.provider))],direct_public_rest_route_count:Object.keys(UNIVERSE_REST).length,detail:"Exact provider action execution needs separately authorized live connectors; known narrower public alternatives are not full original tool equivalents."};
  const x=idx.get(query);
  return x?{name:x.name,namespace:x.namespace,status:"HOST_CONNECTION_REQUIRED",portable_public_subset:EXEC_SUBSETS[x.name]||[],original_provider_verified:false}:{status:"UNKNOWN_CATALOG_RECORD"};
}
function execOwnerAuthorized(request,env){
  const actual=request?.headers?.get("oai-authenticated-user-email"),owner=env?.POCKET_EXECUTION_OWNER_EMAIL;
  return env?.POCKET_EXECUTION_ENABLED==="true"&&typeof owner==="string"&&owner.trim().length>0&&typeof actual==="string"&&actual.trim().toLowerCase()===owner.trim().toLowerCase()&&!!request?.headers?.get("oai-authenticated-user-id");
}
async function execTool(args,data,request,env,fetcher=fetch) {
  const start=Date.now();let attempted=false,route=null;
  const base={production_write_authorized:false,paid_call_authorized:false,trading_authorized:false};
  try{
    if(args?.operation==="workflow_plan"||args?.operation==="workflow_execute"){
      let steps;const keys=Object.keys(args).filter(k=>k!=="controls").sort().join(",");
      if(keys==="operation,steps")steps=args.steps;else if(keys==="operation,workflow_json"&&typeof args.workflow_json==="string"&&new TextEncoder().encode(args.workflow_json).byteLength<=131072){try{steps=strictIngressJSON(args.workflow_json)}catch{throw new ExecRefused("Invalid workflow JSON")}}else throw new ExecRefused("Invalid workflow fields");
      return await execWorkflow(steps,args.operation==="workflow_plan"?"plan":"execute",data,request,env,fetcher,args.controls);
    }
    const a=execFields(args,["operation"],["route","arguments","query"]);
    if(a.operation==="list")return {...base,status:"ROUTES_LISTED",routes:Object.entries(EXEC_ROUTE_DESCRIPTIONS).map(([id,description])=>({id,description,execution_binding:Object.hasOwn(UPSTREAM_PINS,id)?"direct_public_mcp":Object.hasOwn(UNIVERSE_REST,id)?"direct_public_rest":EXEC_EXTERNAL.has(id)?"public_https_read":"bundled_or_local",...(Object.hasOwn(UPSTREAM_PINS,id)?{provider:UPSTREAM_PINS[id].provider,upstream_tool:UPSTREAM_PINS[id].name}:{})})),catalog:execCatalogStatus(data)};
    if(a.operation==="recommend"){if(a.route!==undefined)throw new ExecRefused("Use query and routing options only");return {...base,...await execRecommendRequest(a.query,a.arguments??{},data,request,env,fetcher)};}
    if(a.operation==="inventory_summary"){
      const tables=data.inventory?.tables||{};
      const counts=Object.entries(tables).map(([name,v])=>({table:name,count:Array.isArray(v?.rows)?v.rows.length:0}));
      return {...base,status:"INVENTORY_COUNTED",historical_tables:counts.length,historical_rows:counts.reduce((n,x)=>n+x.count,0),catalog_group_rows:Object.values(makeGroups(data)).reduce((n,x)=>n+x.length,0),overlap_warning:"Historical tables and catalog groups overlap; these are record counts, not unique executable tools.",tables:counts};
    }
    if(a.operation==="catalog_status")return {...base,status:"CATALOG_CHECKED",...execCatalogStatus(data,a.query===undefined?undefined:execText(a.query,512))};
    if(!["plan","execute"].includes(a.operation))throw new ExecRefused("Unknown operation");
    route=execText(a.route,100);
    if(!Object.hasOwn(EXEC_ROUTE_DESCRIPTIONS,route))return {...base,status:"UNBOUND",route,attempted:false};
    const input=execValidate(route,a.arguments??{}),input_sha256=await execHash(execCanonical(input));
    if(a.operation==="plan")return {...base,status:"READY_TO_TEST",route,input_sha256,attempted:false};
    // Hosted Site supplies the caller identity. Keep execution disabled until operator reviews deployment config.
    if(!execOwnerAuthorized(request,env))return {...base,status:"REFUSED",route,input_sha256,attempted:false,detail:"Operator enablement and authenticated Site caller required"};
    attempted=true;
    const rawResult=await execHandler(route,input,data,fetcher);
    const result=JSON.parse(JSON.stringify(rawResult));
    const encoded=execCanonical(result);
    if(new TextEncoder().encode(encoded).byteLength>EXEC_MAX)throw new ExecProviderError("Normalized result too large");
    return {...base,status:"EXECUTED",route,attempted:true,input_sha256,result_sha256:await execHash(encoded),evidence_grade:Object.hasOwn(UPSTREAM_PINS,route)?"observed_direct_public_mcp":Object.hasOwn(UNIVERSE_REST,route)?"observed_public_rest":EXEC_EXTERNAL.has(route)?"observed_public_read":"bundled_or_local_compute",duration_ms:Date.now()-start,request_id:crypto.randomUUID(),result};
  }catch(e){return {...base,status:e instanceof ExecRefused?"REFUSED":"PROVIDER_FAILED",route,attempted:e instanceof ExecProviderError&&e.dispatched===false?false:attempted,detail:e instanceof ExecRefused||e instanceof ExecProviderError?e.message:"Execution failed; no retry"};}
}

// Analysis engine shared contract with portable executor. Every route operates on supplied JSON.
const EXEC_ANALYTICS={
 "math.quantile":"Interpolated sample quantile","math.correlation":"Pearson correlation","math.linear_fit":"Ordinary least squares fit","math.returns":"Simple or log returns for supplied positive series","math.histogram":"Count values in explicit bins","data.json_pointer":"Read a supplied JSON pointer","data.json_diff":"Compare JSON object paths","data.deduplicate":"Stable JSON deduplication","data.group_count":"Count rows by a field","data.join":"Bounded inner or left equality join","text.metrics":"Unicode text metrics","text.lines":"Read a bounded page of text lines"
};
Object.assign(EXEC_ROUTE_DESCRIPTIONS,EXEC_ANALYTICS);
function execArray(v){if(!Array.isArray(v)||v.length>1000)throw new ExecRefused("Invalid array");return v;}
function execNumbers(v){execArray(v);if(!v.length||v.some(x=>typeof x!=="number"||!Number.isFinite(x)||Math.abs(x)>1e100))throw new ExecRefused("Invalid numeric sample");return v;}
function execPointer(value,path){
 if(typeof path!=="string"||[...path].length>512||(path&&!path.startsWith("/")))throw new ExecRefused("Invalid JSON pointer");
 if(!path)return value;
 for(let k of path.slice(1).split("/")){
  if(/~(?![01])/.test(k))throw new ExecRefused("Invalid pointer escape");
  k=k.replace(/~1/g,"/").replace(/~0/g,"~");
  if(Array.isArray(value)){if(!/^(0|[1-9][0-9]*)$/.test(k)||k.length>=8||Number(k)>=value.length)throw new ExecRefused("Missing pointer target");value=value[Number(k)];}
  else if(value&&typeof value==="object"&&Object.hasOwn(value,k))value=value[k];
  else throw new ExecRefused("Missing pointer target");
 }
 return value;
}
function execAnalytics(route,a){
 if(route==="math.quantile"){
  a=execFields(a,["values","q"]);const v=[...execNumbers(a.values)].sort((x,y)=>x-y),q=a.q;
  if(typeof q!=="number"||!Number.isFinite(q)||q<0||q>1)throw new ExecRefused("Invalid quantile");
  const i=(v.length-1)*q,l=Math.floor(i),h=Math.ceil(i);return {quantile:l===h?v[l]:v[l]*(h-i)+v[h]*(i-l)};
 }
 if(route==="math.correlation"||route==="math.linear_fit"){
  a=execFields(a,["x","y"]);const x=execNumbers(a.x),y=execNumbers(a.y),n=x.length;
  if(n!==y.length||n<2)throw new ExecRefused("Paired samples required");
  const mx=x.reduce((s,v)=>s+v/n,0),my=y.reduce((s,v)=>s+v/n,0);
  let xx=0,yy=0,xy=0;for(let i=0;i<n;i++){const a=x[i]-mx,b=y[i]-my;xx+=a*a;yy+=b*b;xy+=a*b;}
  if(!xx||(route==="math.correlation"&&!yy))throw new ExecRefused("Zero sample variance");
  const corr=yy?Math.min(1,Math.max(-1,xy/Math.sqrt(xx)/Math.sqrt(yy))):0;
  if(route==="math.correlation")return {correlation:corr};
  return {slope:xy/xx,intercept:my-xy/xx*mx,r_squared:yy?corr*corr:1};
 }
 if(route==="math.returns"){
  a=execFields(a,["values","kind"]);const v=execNumbers(a.values);
  if(v.length<2||!["simple","log"].includes(a.kind)||v.some(x=>x<=0))throw new ExecRefused("Positive price series and return type required");
  const r=v.slice(1).map((y,i)=>a.kind==="simple"?(y-v[i])/v[i]:Math.log(y)-Math.log(v[i]));if(r.some(x=>!Number.isFinite(x)))throw new ExecRefused("Return overflow");return {returns:r};
 }
 if(route==="math.histogram"){
  a=execFields(a,["values","edges"]);const v=execNumbers(a.values),e=execNumbers(a.edges);
  if(e.length<2||e.length>101||e.some((x,i)=>i&&x<=e[i-1]))throw new ExecRefused("Ordered unique edges required");
  const counts=new Array(e.length-1).fill(0);let underflow=0,overflow=0;
  for(const x of v){if(x<e[0])underflow++;else if(x>e.at(-1))overflow++;else{let lo=0,hi=e.length-1;while(lo+1<hi){const m=(lo+hi)>>1;if(x<e[m])hi=m;else lo=m;}counts[lo]++;}}
  return {counts,underflow,overflow};
 }
 if(route==="data.json_pointer"){a=execFields(a,["value","pointer"]);return {value:execPointer(a.value,a.pointer)};}
 if(route==="data.json_diff"){
  a=execFields(a,["left","right"]);const out={added:[],removed:[],changed:[]};const esc=k=>k.replace(/~/g,"~0").replace(/\//g,"~1");
  const object=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
  function walk(l,r,p,depth){if(depth>24)throw new ExecRefused("Diff nesting bound");
   if(object(l)&&object(r)){for(const k of Object.keys(l)){if(!Object.hasOwn(r,k))out.removed.push(p+"/"+esc(k));else walk(l[k],r[k],p+"/"+esc(k),depth+1);}for(const k of Object.keys(r))if(!Object.hasOwn(l,k))out.added.push(p+"/"+esc(k));}
   else if(execCanonical(l)!==execCanonical(r))out.changed.push(p);
  }
  walk(a.left,a.right,"",0);Object.values(out).forEach(x=>x.sort());return out;
 }
 if(route==="data.deduplicate"){
  a=execFields(a,["items"]);const v=execArray(a.items),seen=new Set(),items=[];
  for(const x of v){const k=execCanonical(x);if(!seen.has(k)){seen.add(k);items.push(x);}}return {items,removed:v.length-items.length};
 }
 if(route==="data.group_count"||route==="data.join"){
  function rows(v,k){execArray(v);if(v.some(x=>!x||typeof x!=="object"||Array.isArray(x)||!Object.hasOwn(x,k)))throw new ExecRefused("Row missing key");return v;}
  if(route==="data.group_count"){a=execFields(a,["rows","key"]);const k=execText(a.key),g=new Map();for(const x of rows(a.rows,k)){const p=execCanonical(x[k]);if(!g.has(p))g.set(p,{value:x[k],count:0});g.get(p).count++;}return {groups:[...g.keys()].sort().map(k=>g.get(k))};}
  a=execFields(a,["left","right","key","kind"]);const k=execText(a.key),l=rows(a.left,k),r=rows(a.right,k);
  if(!["inner","left"].includes(a.kind))throw new ExecRefused("Invalid join type");const map=new Map(),out=[];
  for(const x of r){const q=execCanonical(x[k]);if(!map.has(q))map.set(q,[]);map.get(q).push(x);}
  for(const x of l){const matches=map.get(execCanonical(x[k]))??(a.kind==="left"?[null]:[]);if(out.length+matches.length>1000)throw new ExecRefused("Join output exceeds bound");for(const y of matches)out.push({left:x,right:y});}
  if(new TextEncoder().encode(execCanonical(out)).byteLength>1000000)throw new ExecRefused("Join output too large");return {rows:out};
 }
 if(route==="text.metrics"||route==="text.lines"){
  a=execFields(a,route==="text.metrics"?["text"]:["text","start","limit"]);const s=execText(a.text,16000,true),lines=s.replace(/\r\n/g,"\n").replace(/\r/g,"\n").split("\n");
  if(route==="text.metrics")return {bytes:new TextEncoder().encode(s).length,characters:[...s].length,words:(s.match(/[^\u0009-\u000d\u001c-\u001f\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+/gu)??[]).length,lines:lines.length};
  const start=execPositiveInt(a.start,16001),count=execPositiveInt(a.limit,100);return {lines:lines.slice(start-1,start-1+count),total:lines.length};
 }
 throw new ExecRefused("Unknown analytics route");
}
// Conservative workflow template preflight; unknown producer fields remain deferred.
const WORKFLOW_INPUTS={ "math.summary":{values:"number_array"},"math.quantile":{values:"number_array",q:"unit_interval"},"math.correlation":{x:"paired_array",y:"paired_array"},"math.linear_fit":{x:"paired_array",y:"paired_array"},"math.sha256":{text:"text"},"text.metrics":{text:"text"},"text.lines":{text:"text",start:"line_start",limit:"line_limit"} };
const WORKFLOW_OUTPUTS={ "math.summary":{"/count":"integer","/minimum":"number","/maximum":"number","/mean":"number","/median":"number","/population_stddev":"number"},"math.quantile":{"/quantile":"number"},"math.correlation":{"/correlation":"number"},"math.linear_fit":{"/slope":"number","/intercept":"number","/r_squared":"number"},"math.sha256":{"/sha256":"string","/bytes":"integer"},"text.metrics":{"/bytes":"integer","/characters":"integer","/words":"integer","/lines":"integer"},"text.lines":{"/lines":"string_array","/total":"integer"},"math.returns":{"/returns":"number_array"},"math.normalize":{"/values":"number_array"},"math.cumulative":{"/values":"number_array"},"math.zscore":{"/values":"number_array"},"math.moving_average":{"/values":"number_array"},"math.ema":{"/values":"number_array"},"math.difference":{"/values":"number_array"},"math.rolling_minmax":{"/minimum":"number_array","/maximum":"number_array"},"math.drawdown":{"/values":"number_array","/maximum_drawdown":"number"},"math.histogram":{"/counts":"integer_array","/underflow":"integer","/overflow":"integer"},"math.lag":{"/values":"nullable_number_array"},"data.deduplicate":{"/items":"array","/removed":"integer"} };
function workflowSourceType(ref,by){
 const producer=by.get(ref.$ref),route=producer.route;if(!Object.hasOwn(WORKFLOW_OUTPUTS,route))return null;if(ref.path==="")return "object";
 const parts=ref.path.slice(1).split("/"),first="/"+parts[0];let known=Object.hasOwn(WORKFLOW_OUTPUTS[route],first)?WORKFLOW_OUTPUTS[route][first]:null;
 for(const k of parts.slice(1)){
  if(known===null||known==="object")return null;
  if(["array","string_array","number_array","integer_array","nullable_number_array"].includes(known)){
   if(!/^(0|[1-9][0-9]*)$/.test(k)||k.length>=8)throw new ExecRefused("Known workflow array reference has invalid index");
   if(known==="nullable_number_array"){const p=producer.arguments.period;known=Number.isSafeInteger(p)&&p>0?(Number(k)<p?"null":"number"):"nullable_number"}
   else known={array:null,string_array:"string",number_array:"number",integer_array:"integer"}[known];
  }else throw new ExecRefused("Known workflow scalar reference cannot have a child");
 }
 return known;
}
function workflowCompatible(known,want){if(known===null)return true;if(["number","unit_interval","line_start","line_limit"].includes(want))return ["number","integer","nullable_number"].includes(known);if(["number_array","paired_array"].includes(want))return ["array","number_array","integer_array"].includes(known);if(want==="text")return known==="string";return known===want}
function workflowIsRef(v){return v&&typeof v==="object"&&!Array.isArray(v)&&Object.hasOwn(v,"$ref")}
function workflowCheckLiteral(v,want,by){
 if(workflowIsRef(v)){if(!workflowCompatible(workflowSourceType(v,by),want))throw new ExecRefused("Known workflow reference type mismatch");return}
 if(["number_array","paired_array"].includes(want)){if(!Array.isArray(v)||v.length<(want==="paired_array"?2:1)||v.length>1000)throw new ExecRefused("Invalid workflow literal array shape");for(const x of v)workflowCheckLiteral(x,"number",by)}
 else if(want==="text"){if(typeof v!=="string"||[...v].length>16000)throw new ExecRefused("Invalid workflow literal text")}
 else if(["line_start","line_limit"].includes(want)){if(!Number.isSafeInteger(v)||v<1||v>(want==="line_start"?16001:100))throw new ExecRefused("Invalid workflow literal bound")}
 else if(["number","unit_interval"].includes(want)){if(typeof v!=="number"||!Number.isFinite(v)||Math.abs(v)>1e100||want==="unit_interval"&&(v<0||v>1))throw new ExecRefused("Invalid workflow literal number")}
}
function workflowTypedTemplate(route,args,by){
 if(!Object.hasOwn(WORKFLOW_INPUTS,route))return false;
 if(workflowIsRef(args)){if(!workflowCompatible(workflowSourceType(args,by),"object"))throw new ExecRefused("Known workflow reference must be argument object");return true}
 const spec=WORKFLOW_INPUTS[route];if(Object.keys(args).length!==Object.keys(spec).length||Object.keys(spec).some(k=>!Object.hasOwn(args,k)))throw new ExecRefused("Invalid workflow argument fields");
 for(const [k,want] of Object.entries(spec))workflowCheckLiteral(args[k],want,by);
 if(["math.correlation","math.linear_fit"].includes(route)&&Array.isArray(args.x)&&Array.isArray(args.y)&&args.x.length!==args.y.length)throw new ExecRefused("Paired workflow arrays differ in length");
 return true;
}

async function execWorkflow(steps,mode,data,request,env,fetcher,controls={}){
 const base={production_write_authorized:false,paid_call_authorized:false,trading_authorized:false,mode};
 let attempted=false;
 const success=new Set(["EXECUTED","BRANCH_SKIPPED","DEPENDENCY_SKIPPED"]);
 const runtime="worker_js_v1";
 const scalar=x=>x===null||typeof x==="boolean"||typeof x==="string"||typeof x==="number"&&Number.isFinite(x)&&Math.abs(x)<=1e100;
 try{
  if(!Array.isArray(steps)||steps.length<1||steps.length>128||new TextEncoder().encode(JSON.stringify(steps)).byteLength>131072)throw new ExecRefused("Invalid workflow bounds");
  execObject(controls);
  if(Object.keys(controls).some(k=>!["max_new_steps","checkpoint","cancel","outputs"].includes(k))||new TextEncoder().encode(JSON.stringify(controls)).byteLength>65536)throw new ExecRefused("Invalid workflow controls");
  if(mode==="plan"&&Object.keys(controls).some(k=>k!=="outputs"))throw new ExecRefused("Execution controls are execute-only");
  const maxNew=Object.hasOwn(controls,"max_new_steps")?execPositiveInt(controls.max_new_steps,128):128;
  if(Object.hasOwn(controls,"cancel")&&typeof controls.cancel!=="boolean"||controls.cancel&&Object.keys(controls).length!==1)throw new ExecRefused("Invalid cancellation controls");
  const by=new Map(),deps=new Map();
  for(const s of steps){
   if(!s||typeof s!=="object"||Array.isArray(s)||!["arguments,id,route","arguments,id,route,when"].includes(Object.keys(s).sort().join(","))||typeof s.id!=="string"||!/^[A-Za-z][A-Za-z0-9_-]{0,31}$/.test(s.id)||by.has(s.id)||typeof s.route!=="string"||!Object.hasOwn(EXEC_ROUTE_DESCRIPTIONS,s.route))throw new ExecRefused("Invalid step or unbound route");
   execObject(s.arguments);by.set(s.id,s);
  }
  function ref(v,d){
   if(Object.keys(v).sort().join(",")!=="$ref,path"||typeof v.$ref!=="string"||!by.has(v.$ref)||typeof v.path!=="string"||[...v.path].length>512||(v.path&&!v.path.startsWith("/"))||/~(?![01])/.test(v.path))throw new ExecRefused("Invalid workflow reference");workflowSourceType(v,by);d.add(v.$ref);
  }
  function scan(v,d,depth=0){
   if(depth>24)throw new ExecRefused("Workflow nesting bound");
   if(Array.isArray(v)){for(const x of v)scan(x,d,depth+1);}
   else if(v&&typeof v==="object"){if(Object.hasOwn(v,"$ref"))ref(v,d);else for(const x of Object.values(v))scan(x,d,depth+1);}
  }
  const outputs=Object.hasOwn(controls,"outputs")?controls.outputs:[];
  if(Object.hasOwn(controls,"outputs")){
   if(!Array.isArray(outputs)||outputs.length<1||outputs.length>16)throw new ExecRefused("Invalid named output selectors");
   const names=new Set();for(const f of outputs){
    execObject(f);if(Object.keys(f).sort().join(",")!=="name,path,step"||typeof f.name!=="string"||!/^[A-Za-z][A-Za-z0-9_-]{0,31}$/.test(f.name)||names.has(f.name))throw new ExecRefused("Invalid named output selector");
    ref({$ref:f.step,path:f.path},new Set());names.add(f.name);
   }
  }
  const preflight={literal_validated:[],typed_template_deferred:[],untyped_template_deferred:[]};
  for(const [id,s] of by){
   const d=new Set();scan(s.arguments,d);const argRefs=d.size>0;
   if(Object.hasOwn(s,"when")){const w=execObject(s.when);if(Object.keys(w).sort().join(",")!=="$ref,equals,path"||!scalar(w.equals))throw new ExecRefused("Invalid branch condition");ref({$ref:w.$ref,path:w.path},d);if(["array","object","string_array","number_array","integer_array","nullable_number_array"].includes(workflowSourceType(w,by)))throw new ExecRefused("Known workflow branch output is not scalar");}
   deps.set(id,d);
   if(d.size&&(EXEC_EXTERNAL.has(s.route)||s.route.startsWith("pocket.")))throw new ExecRefused("Derived inputs may only enter local compute routes");
   if(!argRefs){execValidate(s.route,s.arguments);preflight.literal_validated.push(id)}
   else if(workflowTypedTemplate(s.route,s.arguments,by))preflight.typed_template_deferred.push(id);else preflight.untyped_template_deferred.push(id);
  }
  const remaining=new Set(by.keys()),order=[],levels=[];
  while(remaining.size){const ready=[...by.keys()].filter(k=>remaining.has(k)&&![...deps.get(k)].some(x=>remaining.has(x)));if(!ready.length)throw new ExecRefused("Cyclic workflow");levels.push(ready);for(const k of ready){remaining.delete(k);order.push(k);}}
  const workflow_sha256=await execHash(execCanonical(steps));
  if(mode==="plan")return {...base,status:"WORKFLOW_PLANNED",order,levels,dependencies:Object.fromEntries([...deps].map(([k,v])=>[k,[...v].sort()])),workflow_sha256,attempted:false,reference_preflight:preflight,...(outputs.length?{output_plan:outputs}:{})};
  if(!execOwnerAuthorized(request,env))throw new ExecRefused("Operator enablement and authenticated Site caller required");
  if(controls.cancel)return {...base,status:"WORKFLOW_CANCELLED",workflow_sha256,pending:order,steps:[],attempted:false};
  const checkpointMode=Object.hasOwn(controls,"max_new_steps")||Object.hasOwn(controls,"checkpoint");
  if(checkpointMode&&steps.some(s=>EXEC_EXTERNAL.has(s.route)||s.route.startsWith("pocket.")))throw new ExecRefused("Checkpoint requires built-in local compute routes");
  let completed=[];
  if(Object.hasOwn(controls,"checkpoint")){
   const prior=execObject(controls.checkpoint);
   if(Object.keys(prior).sort().join(",")!=="checkpoint_sha256,completed,runtime,workflow_sha256"||prior.runtime!==runtime||prior.workflow_sha256!==workflow_sha256||!Array.isArray(prior.completed))throw new ExecRefused("Checkpoint identity mismatch");
   const body={runtime,workflow_sha256,completed:prior.completed};
   if(await execHash(execCanonical(body))!==prior.checkpoint_sha256)throw new ExecRefused("Checkpoint hash mismatch");
   completed=prior.completed;
   if(completed.length<1||completed.length>=order.length)throw new ExecRefused("Invalid prefix length");
   completed.forEach((e,i)=>{execObject(e);if(Object.keys(e).sort().join(",")!=="id,result_sha256,status"||e.id!==order[i]||!success.has(e.status)||(e.result_sha256!==null&&(typeof e.result_sha256!=="string"||!/^[a-f0-9]{64}$/.test(e.result_sha256))))throw new ExecRefused("Invalid checkpoint prefix");});
  }
  const results=new Map();let total=0;const start=Date.now();
  class ExpandedArgumentLimit extends ExecRefused {}
  class MissingReference extends ExecRefused {
   constructor(source,path){super("Referenced result field is missing");this.reference={source_step:source,path}}
  }
  function resolve(v,limit=32768){
   // Charge compact UTF-8 before duplicating any derived data. Cache within one resolution only.
   let charged=0;const cache=new Map(),encoder=new TextEncoder();
   const bytes=x=>encoder.encode(x).byteLength,charge=n=>{charged+=n;if(charged>limit)throw new ExpandedArgumentLimit("Expanded workflow argument exceeds route input bound")};
   function visit(x){
    if(Array.isArray(x)){charge(2+Math.max(0,x.length-1));return x.map(visit)}
    if(x&&typeof x==="object"){
     if(Object.hasOwn(x,"$ref")){const k=JSON.stringify([x.$ref,x.path]);if(!cache.has(k)){let raw;try{raw=execCanonical(execPointer(results.get(x.$ref).result,x.path))}catch(e){if(e instanceof ExecRefused)throw new MissingReference(x.$ref,x.path);throw e}cache.set(k,{raw,n:bytes(raw)})}const {raw,n}=cache.get(k);charge(n);return JSON.parse(raw)}
     const entries=Object.entries(x);charge(2+Math.max(0,entries.length-1));return Object.fromEntries(entries.map(([k,val])=>{charge(bytes(execCanonical(k))+1);return [k,visit(val)]}))
    }
    charge(bytes(execCanonical(x)));return x;
   }
   return visit(v);
  }
  const entry=(id,r)=>({id,status:r.status,result_sha256:r.status==="EXECUTED"?(r.result_sha256??null):null});
  const horizon=Math.min(order.length,completed.length+maxNew),active=order.slice(0,horizon),activeSet=new Set(active);
  async function runStep(k){
   const s=by.get(k),guardDeps=s.when?[s.when.$ref]:[...deps.get(k)],states=guardDeps.map(d=>results.get(d).status);
   // Guard dependencies are evaluated first; the explicitly planned producer
   // steps still execute normally, but a false branch must not consume data.
   if(states.some(st=>!success.has(st)))return {status:"DEPENDENCY_FAILED",attempted:false,blocked_by:guardDeps.filter(d=>!success.has(results.get(d).status)).sort()};
   if(states.some(st=>st!=="EXECUTED"))return {status:"DEPENDENCY_SKIPPED",attempted:false};
   if(total>=1000000||Date.now()-start>60000)return {status:"WORKFLOW_LIMIT",attempted:false};
   try{
    if(s.when){const val=resolve({$ref:s.when.$ref,path:s.when.path});if(!scalar(val))throw new ExecRefused("Branch comparison requires scalar");if(val!==s.when.equals)return {status:"BRANCH_SKIPPED",attempted:false};}
    const dataStates=[...deps.get(k)].map(d=>results.get(d).status);
    if(dataStates.some(st=>!success.has(st)))return {status:"DEPENDENCY_FAILED",attempted:false,blocked_by:[...deps.get(k)].filter(d=>!success.has(results.get(d).status)).sort()};
    if(dataStates.some(st=>st!=="EXECUTED"))return {status:"DEPENDENCY_SKIPPED",attempted:false};
    const overhead=new TextEncoder().encode(execCanonical({operation:"execute",route:s.route,arguments:{}})).byteLength-2;
    return await execTool({operation:"execute",route:s.route,arguments:resolve(s.arguments,32768-overhead)},data,request,env,fetcher);
   }catch(e){if(e instanceof ExpandedArgumentLimit)return {status:"WORKFLOW_LIMIT",attempted:false,detail:"Expanded workflow argument exceeds route input bound"};if(e instanceof MissingReference)return {status:"REFERENCE_FAILED",attempted:false,detail:e.message,reference:e.reference};return {status:"REFERENCE_FAILED",attempted:false};}
  }
  let cursor=0;
  // In checkpoint mode keep a deterministic prefix and never re-run an external action.
  // Normal topological batches stay bounded to two independent steps.
  for(const layer of levels){
   const ready=layer.filter(k=>activeSet.has(k)),width=checkpointMode?1:2;
   for(let i=0;i<ready.length;i+=width){
    const batch=ready.slice(i,i+width),res=await Promise.all(batch.map(runStep));
    for(let j=0;j<batch.length;j++){
     let r=res[j];attempted=attempted||Boolean(r.attempted);total+=new TextEncoder().encode(JSON.stringify(r)).byteLength;
     // A result limit withholds only a completed result, never a nonexecution outcome.
     if(total>1000000&&r.status==="EXECUTED"&&Object.hasOwn(r,"result")){const {result,...rest}=r;r={...rest,status:"WORKFLOW_RESULT_LIMIT"};}
     if(cursor<completed.length&&execCanonical(entry(batch[j],r))!==execCanonical(completed[cursor]))throw new ExecRefused("Checkpoint deterministic prefix mismatch");
     results.set(batch[j],r);cursor++;
    }
   }
  }
  const pending=order.slice(horizon),ordered=active.map(id=>({id,receipt:results.get(id)}));
  const clean=[...results.values()].every(r=>success.has(r.status));const status=!clean?"WORKFLOW_PARTIAL":pending.length?"WORKFLOW_PAUSED":"WORKFLOW_EXECUTED";
  const out={...base,status,workflow_sha256,input_sha256:workflow_sha256,result_sha256:await execHash(execCanonical(ordered)),attempted,steps:ordered,pending,replayed_steps:completed.length};
  if(outputs.length){
   // Presentation-only values, bounded before copying; original receipts unchanged.
   let used=0;const selected=[],encoder=new TextEncoder();
   for(const f of outputs){const one={...f},r=results.get(f.step);
    if(!r)one.status="PENDING";
    else if(r.status!=="EXECUTED"){one.status="STEP_UNAVAILABLE";one.step_status=r.status}
    else try{const raw=execCanonical(execPointer(r.result,f.path)),n=encoder.encode(raw).byteLength;if(used+n>16384)one.status="OUTPUT_LIMIT";else{used+=n;one.status="AVAILABLE";one.value=JSON.parse(raw)}}catch{one.status="REFERENCE_FAILED"}
    selected.push(one);
   }
   out.outputs=selected;out.output_value_bytes=used;
   // Named-output delivery is not the same as successful calculation.
   const available=selected.filter(x=>x.status==="AVAILABLE").length,pendingOutputs=selected.filter(x=>x.status==="PENDING").length,unavailable=selected.length-available-pendingOutputs;
   out.output_summary={total:selected.length,available,pending:pendingOutputs,unavailable};
   out.output_status=available===selected.length?"OUTPUTS_COMPLETE":pendingOutputs&&!unavailable?"OUTPUTS_PENDING":available||pendingOutputs?"OUTPUTS_PARTIAL":"OUTPUTS_UNAVAILABLE";
  }
  if(pending.length&&clean){const body={runtime,workflow_sha256,completed:active.map(k=>entry(k,results.get(k)))};out.checkpoint={...body,checkpoint_sha256:await execHash(execCanonical(body))};}
  return out;
 }catch(e){return {...base,status:"REFUSED",attempted,detail:e instanceof ExecRefused?e.message:"Invalid workflow"};}
}
const EXEC_PUBLIC_MORE={
 "github.issue":"Public GitHub issue metadata","github.branches":"Public branch heads","github.tags":"Public tag heads","github.releases":"Public release metadata","github.workflow_runs":"Public GitHub Actions recent runs","github.check_runs":"Public checks for an exact ref","huggingface.model_search":"Public Hub model search","huggingface.dataset_search":"Public Hub dataset search"
};
Object.assign(EXEC_ROUTE_DESCRIPTIONS,EXEC_PUBLIC_MORE);Object.keys(EXEC_PUBLIC_MORE).forEach(x=>EXEC_EXTERNAL.add(x));
function execPublicValidate(route,a){
 if(route==="github.issue"){a=execFields(a,["repo","number"]);return {repo:execPair(a.repo),number:execPositiveInt(a.number,10000000)};}
 if(route.startsWith("github.")){
  if(route==="github.check_runs"){a=execFields(a,["repo","ref"],["limit"]);const ref=execText(a.ref,100);if(!/^[A-Za-z0-9][A-Za-z0-9_.-]*$/.test(ref))throw new ExecRefused("Invalid ref");return {repo:execPair(a.repo),ref,limit:execPositiveInt(a.limit??10,30)};}
  a=execFields(a,["repo"],["limit"]);return {repo:execPair(a.repo),limit:execPositiveInt(a.limit??10,30)};
 }
 a=execFields(a,["query"],["limit"]);return {query:execText(a.query,100),limit:execPositiveInt(a.limit??10,30)};
}
async function execPublicMore(route,a,fetcher){
 if(route==="github.issue"){
  const d=await execFetchJSON("https://api.github.com/repos/"+a.repo+"/issues/"+a.number,fetcher);
  if(d.number!==a.number)throw new ExecProviderError("Issue identity mismatch");
  return execPick(d,["number","state","title","created_at","updated_at","closed_at","html_url"]);
 }
 let d;
 if(route.startsWith("github.")){
  const suffix={"github.branches":"branches","github.tags":"tags","github.releases":"releases","github.workflow_runs":"actions/runs","github.check_runs":"commits/"+encodeURIComponent(a.ref??"")+"/check-runs"}[route];
  d=await execFetchJSON("https://api.github.com/repos/"+a.repo+"/"+suffix+"?per_page="+a.limit,fetcher);
  if(route==="github.workflow_runs"||route==="github.check_runs")d=d[route==="github.workflow_runs"?"workflow_runs":"check_runs"];
 }else d=await execFetchJSON("https://huggingface.co/api/"+(route==="huggingface.model_search"?"models":"datasets")+"?"+new URLSearchParams({search:a.query,limit:String(a.limit)}),fetcher);
 if(!Array.isArray(d)||d.length>a.limit||d.some(x=>!x||typeof x!=="object"||Array.isArray(x)))throw new ExecProviderError("Invalid bounded list");
 const sha=x=>typeof x==="string"&&/^[0-9a-f]{40}$/.test(x);
 return d.map(x=>{
  if(route==="github.branches"||route==="github.tags"){if(typeof x.name!=="string"||!sha(x.commit?.sha))throw new ExecProviderError("Missing Git identity");return {name:x.name,sha:x.commit.sha,...execPick(x,["protected"])};}
  if(route==="github.releases"){if(!Number.isSafeInteger(x.id)||typeof x.tag_name!=="string"||x.draft!==false)throw new ExecProviderError("Non-public or malformed release");return execPick(x,["id","tag_name","draft","prerelease","published_at","html_url","name"]);}
  if(route==="github.workflow_runs"||route==="github.check_runs"){if(!Number.isSafeInteger(x.id)||!sha(x.head_sha)||typeof x.status!=="string")throw new ExecProviderError("Missing run identity");return execPick(x,["id","head_sha","status","conclusion","name","html_url","created_at","updated_at","completed_at"]);}
  if(typeof x.id!=="string"||x.private===true)throw new ExecProviderError("Non-public or malformed Hub item");return execPick(x,["id","private","pipeline_tag","downloads","likes","gated","lastModified","sha"]);
 });
}
const EXEC_TRANSFORMS={
"math.cumulative":"Cumulative sums","math.moving_average":"Simple moving averages","math.ema":"Exponential moving average","math.normalize":"Min/max normalization","math.zscore":"Population standard scores","math.covariance":"Population covariance","math.dot":"Vector dot product","math.matrix_multiply":"Matrix multiplication","math.drawdown":"Peak-relative drawdown for positive series","math.lag":"Lagged series","math.difference":"Lagged difference","math.rolling_minmax":"Moving window min/max","math.weighted_mean":"Weighted average","math.rank":"Average-tie ascending ranks","data.select":"Project selected columns","data.filter":"Exact-value row filter","data.sort":"Stable numeric or text sort","data.aggregate":"Group numeric sum, count, mean","data.csv_parse":"Parse bounded CSV with header","data.csv_render":"Render bounded CSV","data.pivot":"Pivot unique row/column cells","data.unpivot":"Unpivot selected columns","text.find":"Find non-overlapping text matches","text.replace":"Bounded literal substitution","text.ngrams":"Count character n-grams","graph.toposort":"Stable topological sort"};
// Adapted from the user-supplied Offline Studio v25 docs.mjs CSV matrix
// implementation; no vendor dependencies, filesystem or automatic writes.
Object.assign(EXEC_TRANSFORMS,{"doc.csv_parse":"Parse headerless or ragged CSV into an ordered text-cell matrix with per-row widths","doc.csv_write":"Serialize a text-cell matrix into a UTF-8 CSV file artifact; no automatic file write"});
Object.assign(EXEC_ROUTE_DESCRIPTIONS,EXEC_TRANSFORMS);
function execTransforms(r,a){
 const fail=m=>{throw new ExecRefused(m);};
 const sum=v=>v.reduce((s,x)=>s+x,0),mean=v=>sum(v)/v.length, num=x=>{if(typeof x!=="number"||!Number.isFinite(x)||Math.abs(x)>1e100)fail("Invalid number");return x;};
 const keys=v=>{execArray(v);if(!v.length||v.length>100||new Set(v).size!==v.length)v=null;if(!v||v.some(x=>typeof x!=="string"||!x.trim()||x.length>100))fail("Invalid column list");return v;};
 const rows=(v,k)=>{execArray(v);if(v.some(x=>!x||typeof x!=="object"||Array.isArray(x)||k.some(y=>!Object.hasOwn(x,y))))fail("Missing row field");return v;};
 const str=(x,max=16000)=>execText(x,max,true);
 if(["math.cumulative","math.normalize","math.zscore","math.drawdown","math.rank"].includes(r)){
  const v=execNumbers(execFields(a,["values"]).values);
  if(r==="math.cumulative"){let s=0;return {values:v.map(x=>s+=x)};}
  if(r==="math.normalize"){const l=Math.min(...v),h=Math.max(...v);if(l===h)fail("Constant sample");return {values:v.map(x=>(x-l)/(h-l))};}
  if(r==="math.zscore"){const m=mean(v),sd=Math.sqrt(mean(v.map(x=>(x-m)**2)));if(!sd)fail("Constant sample");return {values:v.map(x=>(x-m)/sd)};}
  if(r==="math.drawdown"){if(v.some(x=>x<=0))fail("Positive series required");let peak=v[0];const values=v.map(x=>(peak=Math.max(peak,x),(x-peak)/peak));return {values,maximum_drawdown:-Math.min(...values)};}
  const sorted=[...v].sort((x,y)=>x-y),mapping=new Map();for(let i=0;i<sorted.length;){let j=i+1;while(j<sorted.length&&sorted[j]===sorted[i])j++;mapping.set(sorted[i],(i+1+j)/2);i=j;}return {ranks:v.map(x=>mapping.get(x))};
 }
 if(["math.moving_average","math.rolling_minmax","math.lag","math.difference","math.ema"].includes(r)){
  const k=["math.moving_average","math.rolling_minmax"].includes(r)?"window":r==="math.ema"?"alpha":"period";
  a=execFields(a,["values",k]);const v=execNumbers(a.values);
  if(r==="math.ema"){const alpha=num(a[k]);if(alpha<=0||alpha>1)fail("Invalid alpha");const out=[v[0]];for(const x of v.slice(1))out.push(alpha*x+(1-alpha)*out.at(-1));return {values:out};}
  const n=execPositiveInt(a[k],k==="window"?v.length:v.length-1);
  if(r==="math.lag")return {values:[...Array(n).fill(null),...v.slice(0,-n)]};
  if(r==="math.difference")return {values:v.slice(n).map((x,i)=>x-v[i])};
  const c=Array.from({length:v.length-n+1},(_,i)=>v.slice(i,i+n));
  if(r==="math.moving_average")return {values:c.map(mean)};
  return {minimum:c.map(x=>Math.min(...x)),maximum:c.map(x=>Math.max(...x))};
 }
 if(["math.covariance","math.dot","math.weighted_mean"].includes(r)){
  const k=r==="math.weighted_mean"?["values","weights"]:["x","y"];a=execFields(a,k);const x=execNumbers(a[k[0]]),y=execNumbers(a[k[1]]);
  if(x.length!==y.length)fail("Paired samples required");const products=x.map((v,i)=>v*y[i]);
  if(r==="math.dot")return {value:sum(products)};
  if(r==="math.weighted_mean"){if(y.some(w=>w<0)||!sum(y))fail("Positive total weight required");return {mean:sum(products)/sum(y)};}
  const mx=mean(x),my=mean(y);return {covariance:mean(x.map((v,i)=>(v-mx)*(y[i]-my)))};
 }
 if(r==="math.matrix_multiply"){
  a=execFields(a,["left","right"]);function matrix(m){execArray(m);if(!m.length||m.length>32)fail("Matrix size");m=m.map(execNumbers);if(m[0].length>32||m.some(x=>x.length!==m[0].length))fail("Matrix shape");return m;}
  const x=matrix(a.left),y=matrix(a.right);if(x[0].length!==y.length)fail("Matrix mismatch");
  return {matrix:x.map(row=>Array.from({length:y[0].length},(_,j)=>sum(row.map((v,i)=>v*y[i][j]))))};
 }
 if(r==="data.select"){a=execFields(a,["rows","keys"]);const k=keys(a.keys);return {rows:rows(a.rows,k).map(x=>Object.fromEntries(k.map(y=>[y,x[y]])))};}
 if(r==="data.filter"||r==="data.sort"){
  a=execFields(a,r==="data.filter"?["rows","key","equals"]:["rows","key","descending"]);const k=execText(a.key,100),v=rows(a.rows,[k]);
  if(r==="data.filter")return {rows:v.filter(x=>execCanonical(x[k])===execCanonical(a.equals))};
  if(typeof a.descending!=="boolean"||!(v.every(x=>typeof x[k]==="number")||v.every(x=>typeof x[k]==="string")))fail("Incompatible sortable values");
  return {rows:[...v].sort((x,y)=>(x[k]<y[k]?-1:x[k]>y[k]?1:0)*(a.descending?-1:1))};
 }
 if(r==="data.aggregate"){
  a=execFields(a,["rows","group","value"]);const g=execText(a.group,100),k=execText(a.value,100),out=new Map();
  for(const x of rows(a.rows,[g,k])){const t=execCanonical(x[g]),v=num(x[k]);if(!out.has(t))out.set(t,{key:x[g],count:0,sum:0});const b=out.get(t);b.count++;b.sum+=v;}
  return {groups:[...out.keys()].sort().map(t=>({...out.get(t),mean:out.get(t).sum/out.get(t).count}))};
 }
 if(r==="doc.csv_parse"){
  let text=execFields(a,["csv"]).csv;
  if(typeof text!=="string"||[...text].length>1000000)fail("CSV input exceeds text limit");
  if(text.charCodeAt(0)===0xfeff)text=text.slice(1);
  const table=[];let row=[],field="",quoted=false,closed=false,touched=false;
  function add(){if([...field].length>16000||row.length>=256)fail("CSV cell or column bound");row.push(field);field="";}
  function finish(){add();if(table.length>=10000)fail("CSV row bound");table.push(row);row=[];closed=false;touched=false;}
  for(let i=0;i<text.length;i++){
   const ch=text[i];
   if(quoted){if(ch==='"'&&text[i+1]==='"'){field+='"';i++;}else if(ch==='"'){quoted=false;closed=true;}else field+=ch;}
   else{
    if(closed&&ch!==","&&ch!=="\r"&&ch!=="\n")fail("Unexpected character after quoted CSV cell");
    if(ch==='"'){if(field.length||closed)fail("Unexpected CSV quote");quoted=true;touched=true;}
    else if(ch===","){add();closed=false;touched=true;}
    else if(ch==="\r"||ch==="\n"){finish();if(ch==="\r"&&text[i+1]==="\n")i++;}
    else{field+=ch;touched=true;}
   }
  }
  if(quoted)fail("CSV ends inside quoted cell");
  if(touched||row.length||field.length||closed)finish();
  return {rows:table,rowCount:table.length,columnCounts:table.map(row=>row.length)};
 }
 if(r==="doc.csv_write"){
  const matrix=execFields(a,["rows"]).rows;
  if(!Array.isArray(matrix)||!matrix.length||matrix.length>10000)fail("CSV row bound");
  const out=matrix.map(row=>{
   if(!Array.isArray(row)||!row.length||row.length>256)fail("CSV column bound");
   return row.map(value=>{
    if(typeof value!=="string"||[...value].length>16000)fail("CSV cells must be bounded strings");
    return /[",\r\n]|^\s|\s$/.test(value)||row.length===1&&value===""?'"'+value.replaceAll('"','""')+'"':value;
   }).join(",");
  }).join("\r\n")+"\r\n";
  const bytes=new TextEncoder().encode(out);
  if(bytes.length>65536)fail("CSV artifact exceeds byte bound");
  let binary="";for(const b of bytes)binary+=String.fromCharCode(b);
  return {rowCount:matrix.length,file:{name:"table.csv",mime:"text/csv;charset=utf-8",base64:btoa(binary)}};
 }
 if(r==="data.csv_parse"){
  const s=str(execFields(a,["text"]).text),data=[];let row=[],cell="",state=0,ended=false;
  const finish=()=>{row.push(cell);data.push(row);row=[];cell="";state=0;ended=true;if(data.length>1001)fail("CSV row limit");};
  for(let i=0;i<s.length;i++){
   const c=s[i];ended=false;
   if(state===2){if(c==='"'){if(s[i+1]==='"'){cell+='"';i++;}else state=3;}else cell+=c;continue;}
   if(c===","&&(state===0||state===1||state===3)){row.push(cell);cell="";state=0;continue;}
   if(c==="\n"||c==="\r"){if(c==="\r"&&s[i+1]==="\n")i++;finish();continue;}
   if(state===3)fail("Malformed CSV");
   if(c==='"'&&state===0){state=2;continue;}
   state=1;cell+=c;
  }
  if(state===2)fail("Malformed CSV quote");if(!ended&&s.length)finish();if(!data.length)fail("Empty CSV");
  const col=keys(data[0]);if(data.slice(1).some(x=>x.length!==col.length))fail("CSV row width mismatch");
  return {columns:col,rows:data.slice(1).map(row=>Object.fromEntries(col.map((k,i)=>[k,row[i]])))};
 }
 if(r==="data.csv_render"){
  a=execFields(a,["rows","columns"]);const col=keys(a.columns);
  function cell(v){if(v===null)v="";else if(typeof v==="boolean"||typeof v==="number")v=String(v);if(typeof v!=="string")fail("CSV cells must be scalar");return /[,"\r\n]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v;}
  return {text:[col,...rows(a.rows,col).map(row=>col.map(k=>row[k]))].map(row=>row.map(cell).join(",")).join("\n")+"\n"};
 }
 if(r==="data.pivot"){
  a=execFields(a,["rows","row","column","value"]);const rk=execText(a.row,100),ck=execText(a.column,100),vk=execText(a.value,100),out=new Map();
  for(const x of rows(a.rows,[rk,ck,vk])){const c=execText(x[ck],100),k=execCanonical(x[rk]);if(!out.has(k))out.set(k,{key:x[rk],values:Object.create(null)});const b=out.get(k);if(Object.hasOwn(b.values,c))fail("Duplicate pivot cell");b.values[c]=x[vk];}
  return {rows:[...out.keys()].sort().map(k=>out.get(k))};
 }
 if(r==="data.unpivot"){
  a=execFields(a,["rows","id_key","columns"]);const k=execText(a.id_key,100),cols=keys(a.columns),v=rows(a.rows,[k,...cols]);if(v.length*cols.length>1000)fail("Unpivot bound");
  return {rows:v.flatMap(row=>cols.map(c=>({key:row[k],column:c,value:row[c]})))};
 }
 if(r==="text.find"||r==="text.replace"){
  a=execFields(a,r==="text.find"?["text","query"]:["text","old","new","limit"]);const s=str(a.text),q=execText(r==="text.find"?a.query:a.old,512);let index=0,positions=[],out="",last=0;const n=r==="text.replace"?execPositiveInt(a.limit,1000):1001;
  while(positions.length<n&&(index=s.indexOf(q,last))!==-1){positions.push([...s.slice(0,index)].length);if(r==="text.replace")out+=s.slice(last,index)+str(a.new,512);last=index+q.length;}
  if(r==="text.find"){if(positions.length>1000)fail("Match count bound");return {positions};}
  out+=s.slice(last);if([...out].length>16000)fail("Replacement output bound");return {text:out,replaced:positions.length};
 }
 if(r==="text.ngrams"){
  a=execFields(a,["text","n"]);const s=[...str(a.text,4000)],n=execPositiveInt(a.n,16),g=new Map();
  for(let i=0;i+n<=s.length;i++){const t=s.slice(i,i+n).join("");g.set(t,(g.get(t)??0)+1);}
  if(g.size>1000)fail("N-gram count bound");return {grams:[...g.keys()].sort().map(k=>({gram:k,count:g.get(k)}))};
 }
 if(r==="graph.toposort"){
  a=execFields(a,["nodes","edges"]);const nodes=keys(a.nodes),edges=execArray(a.edges),d=new Map(nodes.map(k=>[k,new Set()]));
  for(const e of edges){if(!Array.isArray(e)||e.length!==2||e.some(x=>!d.has(x))||d.get(e[1]).has(e[0]))fail("Invalid/duplicate edge");d.get(e[1]).add(e[0]);}
  const remaining=new Set(nodes),order=[];while(remaining.size){const ready=nodes.filter(k=>remaining.has(k)&&![...d.get(k)].some(x=>remaining.has(x)));if(!ready.length)fail("Cyclic graph");for(const k of ready){order.push(k);remaining.delete(k);}}
  return {order};
 }
 fail("Unknown transform");
}

// BEGIN GALAXY COMPUTE
// Original deterministic computations on user-supplied JSON, with no network or interpreter.
const GALAXY_ROUTES = {
  "stats.wilson": "Estimate a binomial success rate with a two-sided 95% Wilson interval.",
  "stats.entropy": "Compute Shannon entropy in bits and effective category count from frequency weights.",
  "stats.classification": "Evaluate a binary classifier from 0 or 1 labels and predictions, with null for undefined ratios.",
  "stats.spearman": "Measure monotone association using Pearson correlation of average ranks, accounting for ties.",
  "stats.outliers": "Find outliers by Tukey fences with linearly interpolated quartiles and zero-based indices.",
  "forecast.holt": "Project a nonseasonal additive trend using Holt smoothing initialized from the first difference.",
  "forecast.seasonal_naive": "Repeat the most recent complete season as a forecasting baseline.",
  "forecast.errors": "Evaluate forecast errors with MAE, RMSE and signed mean forecast bias.",
  "forecast.autocorrelation": "Compute sample autocorrelation by lag with a common total sum of squares denominator.",
  "forecast.split_mean": "Locate the best single mean shift by explained sum of squares, without a significance claim.",
  "numerics.integrate": "Integrate samples over a strictly increasing, possibly uneven grid with the trapezoid rule.",
  "numerics.gradient": "Estimate the derivative on a uniform grid using second-order centered and one-sided differences.",
  "numerics.interpolate": "Evaluate piecewise linear interpolation on a strictly increasing grid without extrapolation.",
  "numerics.solve": "Solve a well-conditioned square linear system of up to 24 unknowns by pivoted elimination.",
  "numerics.principal_axis": "Fit a two-dimensional principal axis, reporting population variances and orientation in degrees.",
  "graph.shortest_path": "Find the lowest-cost directed path for nonnegative [from, to, cost] edges. Vertices start at zero.",
  "graph.components": "Partition an undirected edge list into connected components, including isolated vertices.",
  "graph.spanning_tree": "Connect all vertices at minimum total cost with Kruskal\u2019s algorithm on undirected weighted edges.",
  "graph.matching": "Match two sets with maximum cardinality under [left, right] compatibility constraints.",
  "graph.critical_path": "Schedule nonnegative task durations with precedence edges and unlimited parallel resources.",
  "geo.great_circle": "Estimate spherical distance in km and initial bearing between two [latitude, longitude] points.",
  "geo.map_tile": "Map WGS84 latitude and longitude in degrees to an XYZ Web Mercator tile at a given zoom.",
  "geometry.polygon": "Compute area, perimeter and centroid of a simple, ordered, planar polygon with no holes.",
  "geometry.convex_hull": "Find the counterclockwise convex hull of planar points, omitting collinear interior points.",
  "geometry.nearest_path": "Project a planar point onto a polyline and locate its nearest segment and cumulative distance.",
  "signal.spectrum": "Compute a one-sided amplitude spectrum of up to 128 uniform samples using a direct DFT.",
  "signal.convolve": "Compute full discrete linear convolution of a signal with an FIR kernel.",
  "signal.peaks": "Find thresholded interior peaks, representing plateaus by their lower midpoint sample.",
  "physics.rc_step": "Predict a capacitor\u2019s voltage after a constant DC step in an ideal series RC circuit.",
  "physics.wall_heat": "Estimate steady one-dimensional conduction through layers [thickness in m, conductivity in W/(m K)].",
  "optimize.knapsack": "Select whole items to maximize total value under an integer capacity constraint.",
  "optimize.schedule": "Choose a maximum-value compatible set of [start, end, value] half-open intervals.",
  "interval.union": "Merge touching and overlapping intervals and measure total coverage.",
  "text.edit_distance": "Compute the minimum number of code-point insertions, deletions and substitutions between strings.",
  "text.common_substring": "Locate a longest contiguous passage common to two strings using Unicode code-point offsets."
};
const GALAXY_FIELDS = {
  "stats.wilson": [
    "successes",
    "trials"
  ],
  "stats.entropy": [
    "counts"
  ],
  "stats.classification": [
    "actual",
    "predicted"
  ],
  "stats.spearman": [
    "x",
    "y"
  ],
  "stats.outliers": [
    "values"
  ],
  "forecast.holt": [
    "values",
    "alpha",
    "beta",
    "horizon"
  ],
  "forecast.seasonal_naive": [
    "values",
    "period",
    "horizon"
  ],
  "forecast.errors": [
    "actual",
    "predicted"
  ],
  "forecast.autocorrelation": [
    "values",
    "lags"
  ],
  "forecast.split_mean": [
    "values",
    "min_segment"
  ],
  "numerics.integrate": [
    "x",
    "y"
  ],
  "numerics.gradient": [
    "values",
    "spacing"
  ],
  "numerics.interpolate": [
    "x",
    "y",
    "points"
  ],
  "numerics.solve": [
    "matrix",
    "rhs"
  ],
  "numerics.principal_axis": [
    "x",
    "y"
  ],
  "graph.shortest_path": [
    "nodes",
    "edges",
    "start",
    "end"
  ],
  "graph.components": [
    "nodes",
    "edges"
  ],
  "graph.spanning_tree": [
    "nodes",
    "edges"
  ],
  "graph.matching": [
    "left",
    "right",
    "edges"
  ],
  "graph.critical_path": [
    "durations",
    "edges"
  ],
  "geo.great_circle": [
    "from",
    "to"
  ],
  "geo.map_tile": [
    "lat",
    "lon",
    "zoom"
  ],
  "geometry.polygon": [
    "points"
  ],
  "geometry.convex_hull": [
    "points"
  ],
  "geometry.nearest_path": [
    "points",
    "point"
  ],
  "signal.spectrum": [
    "values",
    "sample_hz"
  ],
  "signal.convolve": [
    "values",
    "kernel"
  ],
  "signal.peaks": [
    "values",
    "threshold"
  ],
  "physics.rc_step": [
    "ohm",
    "farad",
    "initial_v",
    "supply_v",
    "seconds"
  ],
  "physics.wall_heat": [
    "layers",
    "area_m2",
    "inside_c",
    "outside_c"
  ],
  "optimize.knapsack": [
    "weights",
    "values",
    "capacity"
  ],
  "optimize.schedule": [
    "jobs"
  ],
  "interval.union": [
    "intervals"
  ],
  "text.edit_distance": [
    "left",
    "right"
  ],
  "text.common_substring": [
    "left",
    "right"
  ]
};
const P04_SCIENCE_ROUTES = {
  "linear.cholesky": "Cholesky factor of a well-conditioned symmetric positive definite matrix, maximum 24 by 24.",
  "linear.qr_factor": "Thin QR decomposition of a full-column-rank matrix using reorthogonalized Gram-Schmidt.",
  "linear.least_squares": "Solve an overdetermined full-column-rank system using thin QR, with residual norm.",
  "linear.symmetric_eigen": "Compute ascending real eigenvalues of a symmetric matrix by bounded Jacobi sweeps.",
  "numerics.simpson": "Integrate odd uniformly spaced samples by composite Simpson one-third rule.",
  "numerics.polynomial_bracket": "Find a bracketed real root of a polynomial by bounded bisection; coefficients in descending order.",
  "numerics.cubic_spline": "Evaluate a natural cubic spline at points within strictly increasing knots, without extrapolation.",
  "uncertainty.linear_covariance": "Propagate input covariance through a linear Jacobian, including correlated uncertainties; positive semidefinite covariance required.",
  "units.convert": "Convert common SI and US customary quantities with dimension checking and absolute temperature offsets.",
  "physics.ideal_gas": "Estimate pressure of an ideal gas in Pa from amount (mol), absolute temperature (K) and volume (m3).",
  "physics.thermal_radiation": "Estimate net thermal radiation in W for a gray surface in an ideal isothermal enclosure.",
  "physics.reynolds": "Calculate a dimensionless Reynolds number from SI density, speed, characteristic length and dynamic viscosity.",
  "optics.thin_lens": "Compute signed image distance and magnification using the paraxial thin-lens equation.",
  "chemistry.dilution": "Calculate stock and diluent volumes for an ideal additive-volume concentration dilution, not a lab safety instruction."
};
Object.assign(GALAXY_ROUTES,P04_SCIENCE_ROUTES);
Object.assign(GALAXY_FIELDS,{
  "linear.cholesky": [
    "matrix"
  ],
  "linear.qr_factor": [
    "matrix"
  ],
  "linear.least_squares": [
    "matrix",
    "rhs"
  ],
  "linear.symmetric_eigen": [
    "matrix"
  ],
  "numerics.simpson": [
    "values",
    "spacing"
  ],
  "numerics.polynomial_bracket": [
    "coefficients",
    "lower",
    "upper",
    "tolerance"
  ],
  "numerics.cubic_spline": [
    "knots",
    "values",
    "points"
  ],
  "uncertainty.linear_covariance": [
    "jacobian",
    "covariance"
  ],
  "units.convert": [
    "value",
    "from_unit",
    "to_unit"
  ],
  "physics.ideal_gas": [
    "moles",
    "kelvin",
    "volume_m3"
  ],
  "physics.thermal_radiation": [
    "kelvin",
    "ambient_kelvin",
    "emissivity",
    "area_m2"
  ],
  "physics.reynolds": [
    "density_kg_m3",
    "speed_m_s",
    "length_m",
    "viscosity_pa_s"
  ],
  "optics.thin_lens": [
    "focal_m",
    "object_m"
  ],
  "chemistry.dilution": [
    "stock_mol_l",
    "target_mol_l",
    "final_l"
  ]
});
// P04: deterministic, dependency-free scientific routes. All inputs bounded.
function p04ScienceCompute(route,a) {
 const C=(ok,msg="Invalid scientific input")=>{if(!ok)throw Error(msg)}, E=1e-12;
 const num=x=>{C(typeof x==="number"&&Number.isFinite(x)&&Math.abs(x)<=1e12);return x};
 const vec=(a,n=256,min=1)=>{C(Array.isArray(a)&&a.length>=min&&a.length<=n);return a.map(num)};
 const mat=(a,sq=false)=>{C(Array.isArray(a)&&a.length>=1&&a.length<=64);const b=a.map(r=>vec(r,24));C(b.every(r=>r.length===b[0].length)&&(!sq||b.length===b[0].length));return b};
 const sum=a=>a.reduce((s,x)=>s+x,0), range=n=>Array.from({length:n},(_,i)=>i), dot=(a,b)=>sum(a.map((x,i)=>x*b[i]));
 const zero=(m,n)=>range(m).map(()=>Array(n).fill(0));
 const symmetric=a=>{let scale=Math.max(...a.flat().map(Math.abs));C(a.every((row,i)=>row.every((v,j)=>Math.abs(v-a[j][i])<=E*scale)),"Matrix must be symmetric");return scale};
 const chol=(a,semi=false)=>{let scale=symmetric(a),n=a.length,l=zero(n,n);for(let i=0;i<n;i++)for(let j=0;j<=i;j++){let v=a[i][j]-sum(range(j).map(k=>l[i][k]*l[j][k]));if(i===j){if(semi){C(v>=-E*scale,"Covariance must be positive semidefinite");l[i][j]=v>0?Math.sqrt(v):0}else{C(v>E*scale,"Matrix is not well-conditioned positive definite");l[i][j]=Math.sqrt(v)}}else if(l[j][j])l[i][j]=v/l[j][j];else C(Math.abs(v)<=E*scale,"Covariance must be positive semidefinite")}return l};
 const qr=a=>{let m=a.length,n=a[0].length;C(m>=n,"Require rows >= columns");let q=zero(m,n),r=zero(n,n),scale=Math.max(...a.flat().map(Math.abs));C(scale>0,"Rank deficient");for(let j=0;j<n;j++){let v=a.map(row=>row[j]);for(let pass=0;pass<2;pass++)for(let i=0;i<j;i++){let d=sum(range(m).map(k=>q[k][i]*v[k]));r[i][j]+=d;for(let k=0;k<m;k++)v[k]-=d*q[k][i]}let norm=Math.hypot(...v);C(norm>E*scale,"Rank deficient or ill-conditioned");r[j][j]=norm;for(let k=0;k<m;k++)q[k][j]=v[k]/norm}return [q,r]};
 const horner=(c,x)=>{let y=c.reduce((s,v)=>s*x+v,0);C(Number.isFinite(y),"Polynomial result out of range");return y};
 const units={
 'm':['length',1,0],'cm':['length',.01,0],'mm':['length',.001,0],'km':['length',1000,0],'in':['length',.0254,0],'ft':['length',.3048,0],'mi':['length',1609.344,0],
 'kg':['mass',1,0],'g':['mass',.001,0],'mg':['mass',1e-6,0],'lb':['mass',.45359237,0],
 's':['time',1,0],'min':['time',60,0],'h':['time',3600,0],
 'K':['temperature',1,0],'C':['temperature',1,273.15],'F':['temperature',5/9,273.15-32*5/9],
 'Pa':['pressure',1,0],'kPa':['pressure',1000,0],'bar':['pressure',100000,0],'atm':['pressure',101325,0],'psi':['pressure',6894.757293168,0],
 'J':['energy',1,0],'kJ':['energy',1000,0],'Wh':['energy',3600,0],'kWh':['energy',3600000,0],
 'm/s':['speed',1,0],'km/h':['speed',1/3.6,0],'mph':['speed',.44704,0],
 'L':['volume',.001,0],'mL':['volume',1e-6,0],'m3':['volume',1,0],'gal_us':['volume',.003785411784,0],
 'W':['power',1,0],'kW':['power',1000,0],'MW':['power',1e6,0],'N':['force',1,0],'lbf':['force',4.4482216152605,0],'rad':['angle',1,0],'deg':['angle',Math.PI/180,0]
 };
 let result;
 switch(route){
 case 'linear.cholesky':result={lower:chol(mat(a.matrix,true))};break;
 case 'linear.qr_factor':case 'linear.least_squares':{
   let m=mat(a.matrix),[q,r]=qr(m),n=m[0].length;
   if(route.endsWith('qr_factor')){result={q,r};break}
   let b=vec(a.rhs,64);C(b.length===m.length);
   let c=range(n).map(i=>sum(q.map((row,k)=>row[i]*b[k]))),x=Array(n).fill(0);
   for(let i=n-1;i>=0;i--)x[i]=(c[i]-sum(range(n-i-1).map(k=>r[i][k+i+1]*x[k+i+1])))/r[i][i];
   result={solution:x,residual_l2:Math.hypot(...m.map((row,i)=>dot(row,x)-b[i]))};break;
 }
 case 'linear.symmetric_eigen':{
   let m=mat(a.matrix,true),scale=symmetric(m),n=m.length;
   const off=()=>Math.max(0,...m.flatMap((r,i)=>r.slice(0,i).map(Math.abs)));
   for(let sweep=0;sweep<60&&off()>E*scale;sweep++)for(let i=0;i<n;i++)for(let j=i+1;j<n;j++){
     let d=m[i][j];if(Math.abs(d)<=E*scale)continue;
     let t=.5*Math.atan2(2*d,m[j][j]-m[i][i]),c=Math.cos(t),s=Math.sin(t),x=m[i][i],y=m[j][j];
     m[i][i]=c*c*x-2*s*c*d+s*s*y;m[j][j]=s*s*x+2*s*c*d+c*c*y;m[i][j]=m[j][i]=0;
     for(let k=0;k<n;k++){if(k===i||k===j)continue;x=m[k][i];y=m[k][j];m[k][i]=m[i][k]=c*x-s*y;m[k][j]=m[j][k]=s*x+c*y;}
   }
   C(off()<=E*scale,"Eigenvalue solver did not converge");result={eigenvalues:range(n).map(i=>m[i][i]).sort((x,y)=>x-y)};break;
 }
 case 'numerics.simpson':{let v=vec(a.values,255,3),h=num(a.spacing);C(h>0&&v.length%2===1,"Require positive spacing and odd sample count");result={area:h/3*(v[0]+v.at(-1)+sum(v.slice(1,-1).map((x,i)=>x*(i%2?2:4))))};break;}
 case 'numerics.polynomial_bracket':{let c=vec(a.coefficients,24,2),lo=num(a.lower),hi=num(a.upper),tol=num(a.tolerance);C(c[0]!==0&&lo<hi&&tol>=1e-12&&tol<=1,"Invalid bracket or tolerance");
   let f=horner(c,lo),g=horner(c,hi);C(f===0||g===0||(f<0)!==(g<0),"Endpoints must bracket a root");
   if(f===0)hi=lo;else if(g===0)lo=hi;else for(let i=0;i<256&&hi-lo>tol;i++){let m=lo+(hi-lo)/2;C(lo<m&&m<hi,"Tolerance below floating-point resolution");let z=horner(c,m);if(z===0){lo=hi=m;break}if((z<0)===(f<0)){lo=m;f=z}else hi=m}
   C(hi-lo<=tol,"Iteration bound reached");let root=lo+(hi-lo)/2;result={root,lower:lo,upper:hi,residual:horner(c,root)};break;}
 case 'numerics.cubic_spline':{let x=vec(a.knots,128,2),y=vec(a.values,128,2),p=vec(a.points),n=x.length;
   C(y.length===n&&x.every((v,i)=>!i||v>x[i-1])&&p.every(t=>t>=x[0]&&t<=x.at(-1)),"Invalid knots or extrapolation");
   let h=x.slice(1).map((v,i)=>v-x[i]),lo=Array(n).fill(0),di=Array(n).fill(1),up=Array(n).fill(0),rhs=Array(n).fill(0);
   for(let i=1;i<n-1;i++){lo[i]=h[i-1];di[i]=2*(h[i-1]+h[i]);up[i]=h[i];rhs[i]=6*((y[i+1]-y[i])/h[i]-(y[i]-y[i-1])/h[i-1])}
   for(let i=1;i<n;i++){let t=lo[i]/di[i-1];di[i]-=t*up[i-1];rhs[i]-=t*rhs[i-1]}
   let z=Array(n).fill(0);for(let i=n-2;i>0;i--)z[i]=(rhs[i]-up[i]*z[i+1])/di[i];
   result={values:p.map(t=>{let i=x.slice(1).findIndex(v=>t<=v),u=(x[i+1]-t)/h[i],v=(t-x[i])/h[i];return u*y[i]+v*y[i+1]+((u**3-u)*z[i]+(v**3-v)*z[i+1])*h[i]**2/6})};break;}
 case 'uncertainty.linear_covariance':{let j=mat(a.jacobian),c=mat(a.covariance,true),n=c.length;C(j[0].length===n&&j.length<=24,"Wrong Jacobian dimensions");
   let l=chol(c,true),b=j.map(row=>range(n).map(i=>sum(row.map((v,k)=>v*l[k][i])))),o=b.map(p=>b.map(q=>dot(p,q)));result={covariance:o,standard_uncertainties:o.map((r,i)=>Math.sqrt(r[i]))};break;}
 case 'units.convert':{let u=a.from_unit,v=a.to_unit;C(typeof u==="string"&&typeof v==="string"&&Object.hasOwn(units,u)&&Object.hasOwn(units,v));let [d,s,o]=units[u],[d2,s2,o2]=units[v];C(d===d2,"Incompatible dimensions");let si=num(a.value)*s+o;C(d!=="temperature"||si>=-1e-10,"Below absolute zero");if(d==="temperature")si=Math.max(0,si);result={value:(si-o2)/s2,unit:v,dimension:d};break;}
 case 'physics.ideal_gas':{let n=num(a.moles),t=num(a.kelvin),v=num(a.volume_m3);C(n>=0&&t>0&&v>0);result={pressure_pa:n*8.31446261815324*t/v};break;}
 case 'physics.thermal_radiation':{let t=num(a.kelvin),b=num(a.ambient_kelvin),e=num(a.emissivity),s=num(a.area_m2);C(t>=0&&b>=0&&e>=0&&e<=1&&s>=0);result={net_watts:e*5.670374419e-8*s*(t-b)*(t+b)*(t*t+b*b)};break;}
 case 'physics.reynolds':{let d=num(a.density_kg_m3),s=num(a.speed_m_s),l=num(a.length_m),v=num(a.viscosity_pa_s);C(d>0&&s>=0&&l>0&&v>0);result={reynolds:d*s*l/v};break;}
 case 'optics.thin_lens':{let f=num(a.focal_m),o=num(a.object_m);C(f!==0&&o>0&&Math.abs(o-f)>E*Math.max(Math.abs(o),Math.abs(f)),"Singular focus");let i=f*o/(o-f);result={image_m:i,magnification:-i/o};break;}
 case 'chemistry.dilution':{let s=num(a.stock_mol_l),t=num(a.target_mol_l),f=num(a.final_l);C(s>0&&t>=0&&t<=s&&f>0);let stock=t/s*f;result={stock_l:stock,diluent_l:f-stock};break;}
 default:throw Error("Unknown scientific computation");
 }
 JSON.stringify(result,(_,u)=>{C(typeof u!=="number"||Number.isFinite(u),"Result exceeds numeric range");return u});return result;
}

const P04_WAVE2_ROUTES={
  "linear.pivot_rank": "Numerical row-pivot rank with relative pivot tolerance; not an SVD rank certificate.",
  "linear.slogdet": "Signed log absolute determinant of square matrix using relative pivot tolerance; singular result sign 0, log null.",
  "linear.tridiagonal_solve": "Bounded Thomas tridiagonal solve; refuses unstable pivots rather than silently swapping rows.",
  "linear.conjugate_gradient": "Solve a well-conditioned SPD matrix by conjugate gradient with verified residual; refuses nonconvergence.",
  "numerics.polynomial_calculus": "Analytical polynomial derivative coefficients and definite integral; coefficients descending.",
  "numerics.barycentric": "Barycentric polynomial interpolation of distinct ordered knots; refuses extrapolation and poorly conditioned evaluation.",
  "numerics.richardson": "Richardson extrapolation for paired estimates at h and h/2; known leading error order and estimated correction (not a certified error bound).",
  "numerics.gauss_legendre5": "Five-point Gauss-Legendre quadrature for degree <=9 polynomial with descending coefficients.",
  "geometry.affine2d": "Apply 2-D affine transformation and compute signed area scale; no coordinate-system assumptions.",
  "signal.cross_correlation": "Unnormalized finite discrete cross-correlation at signed lags k = sum x[i] y[i+k]. Equal-length signals."
};
Object.assign(GALAXY_ROUTES,P04_WAVE2_ROUTES);
Object.assign(GALAXY_FIELDS,{
  "linear.pivot_rank": [
    "matrix",
    "relative_tolerance"
  ],
  "linear.slogdet": [
    "matrix",
    "relative_tolerance"
  ],
  "linear.tridiagonal_solve": [
    "lower",
    "diagonal",
    "upper",
    "rhs"
  ],
  "linear.conjugate_gradient": [
    "matrix",
    "rhs",
    "relative_tolerance",
    "max_iterations"
  ],
  "numerics.polynomial_calculus": [
    "coefficients",
    "lower",
    "upper"
  ],
  "numerics.barycentric": [
    "knots",
    "values",
    "points"
  ],
  "numerics.richardson": [
    "coarse",
    "fine",
    "order"
  ],
  "numerics.gauss_legendre5": [
    "coefficients",
    "lower",
    "upper"
  ],
  "geometry.affine2d": [
    "matrix",
    "offset",
    "points"
  ],
  "signal.cross_correlation": [
    "left",
    "right",
    "max_lag"
  ]
});
function p04Wave2(route,a){
 const C=(v,m='Invalid scientific input')=>{if(!v)throw Error(m)},num=v=>{C(typeof v==='number'&&Number.isFinite(v)&&Math.abs(v)<=1e12);return v},vec=(v,n=256,min=1)=>{C(Array.isArray(v)&&v.length>=min&&v.length<=n);return v.map(num)},mat=(v,sq=false)=>{C(Array.isArray(v)&&v.length>=1&&v.length<=64);let m=v.map(r=>vec(r,24));C(m.every(r=>r.length===m[0].length)&&(!sq||m.length===m[0].length));return m},sum=v=>v.reduce((s,x)=>s+x,0),dot=(a,b)=>sum(a.map((x,i)=>x*b[i])),range=n=>Array.from({length:n},(_,i)=>i),integer=(v,l,h)=>{num(v);C(Number.isInteger(v)&&v>=l&&v<=h);return v},tol=v=>{num(v);C(v>=1e-15&&v<=.01);return v},horner=(c,x)=>c.reduce((s,v)=>s*x+v,0);let out;
 if(route==='linear.pivot_rank'||route==='linear.slogdet'){
   let m=mat(a.matrix,route.endsWith('slogdet')),t=tol(a.relative_tolerance),scale=Math.max(...m.flat().map(Math.abs)),rank=0,sign=1,log=0;
   if(scale)for(let j=0;j<m[0].length&&rank<m.length;j++){let k=rank;for(let i=rank+1;i<m.length;i++)if(Math.abs(m[i][j])>Math.abs(m[k][j]))k=i;let p=m[k][j];if(Math.abs(p)<=t*scale)continue;if(k!==rank){[m[k],m[rank]]=[m[rank],m[k]];sign=-sign}if(p<0)sign=-sign;log+=Math.log(Math.abs(p));for(let i=rank+1;i<m.length;i++){let f=m[i][j]/p;for(let l=j+1;l<m[0].length;l++)m[i][l]-=f*m[rank][l];m[i][j]=0}rank++}
   out=route.endsWith('pivot_rank')?{rank}:rank===m.length?{sign,log_abs_det:log}:{sign:0,log_abs_det:null};
 }else if(route==='linear.tridiagonal_solve'){
   let d=vec(a.diagonal,256,2),n=d.length,l=vec(a.lower),u=vec(a.upper),b=vec(a.rhs);C(l.length===n-1&&u.length===n-1&&b.length===n);let scale=Math.max(...d.concat(l,u).map(Math.abs));C(scale>0);
   for(let i=1;i<n;i++){C(Math.abs(d[i-1])>1e-12*scale,'Unstable pivot');let f=l[i-1]/d[i-1];d[i]-=f*u[i-1];b[i]-=f*b[i-1]} C(Math.abs(d[n-1])>1e-12*scale);let x=Array(n).fill(0);x[n-1]=b[n-1]/d[n-1];for(let i=n-2;i>=0;i--)x[i]=(b[i]-u[i]*x[i+1])/d[i];out={solution:x};
 }else if(route==='linear.conjugate_gradient'){
   let m=mat(a.matrix,true),n=m.length,b=vec(a.rhs,24);C(b.length===n);p04ScienceCompute('linear.cholesky',{matrix:m});let t=tol(a.relative_tolerance),lim=integer(a.max_iterations,1,256),x=Array(n).fill(0),res=b.slice(),p=res.slice(),rr=dot(res,res),bn=Math.sqrt(rr),steps=0;
   while(Math.sqrt(rr)>t*bn&&steps<lim){let ap=m.map(r=>dot(r,p)),den=dot(p,ap);C(den>0);let alpha=rr/den;x=x.map((v,i)=>v+alpha*p[i]);res=res.map((v,i)=>v-alpha*ap[i]);let nn=dot(res,res);p=res.map((v,i)=>v+nn/rr*p[i]);rr=nn;steps++}let actual=Math.hypot(...m.map((r,i)=>dot(r,x)-b[i]));C(actual<=t*bn,'Requested relative residual not reached');out={solution:x,residual_l2:actual,iterations:steps};
 }else if(route==='numerics.polynomial_calculus'||route==='numerics.gauss_legendre5'){
   let c=vec(a.coefficients,24),lo=num(a.lower),hi=num(a.upper);C(lo<hi);
   if(route.endsWith('calculus')){let n=c.length-1,anti=c.map((v,i)=>v/(n-i+1)).concat(0);out={derivative:n?c.slice(0,-1).map((v,i)=>v*(n-i)):[0],integral:horner(anti,hi)-horner(anti,lo)}}
   else{C(c.length<=10);let nodes=[0,.5384693101056831,-.5384693101056831,.9061798459386640,-.9061798459386640],w=[.5688888888888889,.4786286704993665,.4786286704993665,.2369268850561891,.2369268850561891],mid=(lo+hi)/2,h=(hi-lo)/2;out={integral:h*sum(nodes.map((v,i)=>w[i]*horner(c,mid+h*v)))}}
 }else if(route==='numerics.barycentric'){
   let x=vec(a.knots,24,2),y=vec(a.values,24,2),p=vec(a.points);C(x.length===y.length&&x.every((v,i)=>!i||v>x[i-1])&&p.every(v=>x[0]<=v&&v<=x.at(-1)));let span=x.at(-1)-x[0],x0=x[0],t=x.map(v=>(v-x0)/span);C(t.every((v,i)=>!i||v-t[i-1]>1e-9));let w=t.map((v,i)=>1/t.reduce((k,u,j)=>i===j?k:k*(v-u),1));out={values:p.map(z=>{let j=x.indexOf(z);if(j>=0)return y[j];let zz=(z-x0)/span,v=w.map((wi,i)=>wi/(zz-t[i])),den=sum(v);C(Math.abs(den)>1e-13*sum(v.map(Math.abs)),'Ill-conditioned evaluation');return dot(v,y)/den})};
 }else if(route==='numerics.richardson'){
   let c=vec(a.coarse),f=vec(a.fine),p=integer(a.order,1,16),k=2**p-1;C(c.length===f.length);out={extrapolated:f.map((v,i)=>v+(v-c[i])/k),estimated_correction:f.map((v,i)=>Math.abs(v-c[i])/k)};
 }else if(route==='geometry.affine2d'){
   let m=mat(a.matrix),o=vec(a.offset,2,2),p=mat(a.points);C(m.length===2&&m[0].length===2&&p[0].length===2);out={points:p.map(q=>m.map((row,i)=>dot(row,q)+o[i])),signed_area_scale:m[0][0]*m[1][1]-m[0][1]*m[1][0]};
 }else if(route==='signal.cross_correlation'){
   let x=vec(a.left),y=vec(a.right),l=integer(a.max_lag,0,255);C(x.length===y.length&&l<x.length);let lags=range(2*l+1).map(i=>i-l);out={lags,correlation:lags.map(k=>{let s=0;for(let i=Math.max(0,-k);i<Math.min(x.length,x.length-k);i++)s+=x[i]*y[i+k];return s})};
 }else throw Error('Unknown numerical route');
 JSON.stringify(out,(_,v)=>{C(typeof v!=='number'||Number.isFinite(v),'Result exceeds numeric range');return v});return out;
}

const P04_WAVE3_ROUTES={
  "linear.lu_factor": "Partial-pivot LU factorization with P A = L U; rejects unstable pivots.",
  "linear.condition_1": "One-norm matrix condition number from pivoted LU; rejects numerical singularity.",
  "numerics.pchip": "Shape-preserving piecewise cubic Hermite interpolation on ordered knots; no extrapolation.",
  "numerics.finite_difference_weights": "Derivative weights for irregular distinct knots; orders 0\u20134, interpolation polynomial basis.",
  "numerics.polynomial_division": "Polynomial long division with descending coefficient vectors; remainder retains degree padding.",
  "uncertainty.independent_product": "Exact product mean and variance from independent variables with given means and standard uncertainties.",
  "uncertainty.inverse_variance_mean": "Inverse-variance weighted mean of independent unbiased measurements and standard uncertainty.",
  "units.temperature_delta": "Convert temperature differences only, no absolute offset, between K, C and F.",
  "geometry.bezier_curve": "Evaluate bounded two- or three-dimensional Bezier curve using de Casteljau interpolation.",
  "geometry.triangle_metrics": "Perimeter and stable Heron area from positive nondegenerate triangle side lengths."
};
Object.assign(GALAXY_ROUTES,P04_WAVE3_ROUTES);
Object.assign(GALAXY_FIELDS,{
  "linear.lu_factor": [
    "matrix"
  ],
  "linear.condition_1": [
    "matrix"
  ],
  "numerics.pchip": [
    "knots",
    "values",
    "points"
  ],
  "numerics.finite_difference_weights": [
    "knots",
    "center",
    "derivative_order"
  ],
  "numerics.polynomial_division": [
    "dividend",
    "divisor"
  ],
  "uncertainty.independent_product": [
    "means",
    "standard_uncertainties"
  ],
  "uncertainty.inverse_variance_mean": [
    "values",
    "standard_uncertainties"
  ],
  "units.temperature_delta": [
    "value",
    "from_unit",
    "to_unit"
  ],
  "geometry.bezier_curve": [
    "control_points",
    "parameters"
  ],
  "geometry.triangle_metrics": [
    "sides"
  ]
});
function p04Wave3(route,a){
 const C=(v,m='Invalid scientific input')=>{if(!v)throw Error(m)},num=v=>{C(typeof v==='number'&&Number.isFinite(v)&&Math.abs(v)<=1e12);return v},vec=(v,n=256,min=1)=>{C(Array.isArray(v)&&v.length>=min&&v.length<=n);return v.map(num)},mat=(v,sq=false)=>{C(Array.isArray(v)&&v.length>=1&&v.length<=64);let m=v.map(r=>vec(r,24));C(m.every(r=>r.length===m[0].length)&&(!sq||m.length===m[0].length));return m},sum=v=>v.reduce((s,x)=>s+x,0),dot=(a,b)=>sum(a.map((x,i)=>x*b[i])),range=n=>Array.from({length:n},(_,i)=>i);let out;
 function lu(m){let n=m.length,scale=Math.max(...m.flat().map(Math.abs)),p=range(n);C(scale>0);for(let j=0;j<n;j++){let k=j;for(let i=j+1;i<n;i++)if(Math.abs(m[i][j])>Math.abs(m[k][j]))k=i;C(Math.abs(m[k][j])>1e-12*scale,'Singular or ill-conditioned pivot');[m[j],m[k]]=[m[k],m[j]];[p[j],p[k]]=[p[k],p[j]];for(let i=j+1;i<n;i++){m[i][j]/=m[j][j];for(let l=j+1;l<n;l++)m[i][l]-=m[i][j]*m[j][l]}}return p}
 if(route==='linear.lu_factor'||route==='linear.condition_1'){
  let m=mat(a.matrix,true),n=m.length,norm=Math.max(...range(n).map(j=>sum(m.map(r=>Math.abs(r[j]))))),p=lu(m);
  if(route.endsWith('lu_factor'))out={permutation:p,lower:m.map((row,i)=>row.map((v,j)=>i>j?v:Number(i===j))),upper:m.map((row,i)=>row.map((v,j)=>i<=j?v:0))};
  else{let sums=[];for(let col=0;col<n;col++){let y=Array(n).fill(0),x=Array(n).fill(0);for(let i=0;i<n;i++)y[i]=Number(p[i]===col)-dot(m[i].slice(0,i),y.slice(0,i));for(let i=n-1;i>=0;i--)x[i]=(y[i]-dot(m[i].slice(i+1),x.slice(i+1)))/m[i][i];sums.push(sum(x.map(Math.abs)))}out={condition_1:norm*Math.max(...sums)}}
 }else if(route==='numerics.pchip'){
  let x=vec(a.knots,128,2),y=vec(a.values,128,2),z=vec(a.points),n=x.length;C(y.length===n&&x.every((v,i)=>!i||v>x[i-1])&&z.every(v=>x[0]<=v&&v<=x.at(-1)));let h=x.slice(1).map((v,i)=>v-x[i]);C(Math.min(...h)>1e-12*(x.at(-1)-x[0]));let d=h.map((v,i)=>(y[i+1]-y[i])/v),s=Array(n).fill(0);
  function endpoint(h0,h1,d0,d1){let v=((2*h0+h1)*d0-h0*d1)/(h0+h1);if(v*d0<=0)return 0;if(d0*d1<0&&Math.abs(v)>3*Math.abs(d0))return 3*d0;return v}
  if(n===2)s=[d[0],d[0]];else{s[0]=endpoint(h[0],h[1],d[0],d[1]);s[n-1]=endpoint(h.at(-1),h.at(-2),d.at(-1),d.at(-2));for(let i=1;i<n-1;i++)if(d[i-1]*d[i]>0){let w1=2*h[i]+h[i-1],w2=h[i]+2*h[i-1];s[i]=(w1+w2)/(w1/d[i-1]+w2/d[i])}}
  out={values:z.map(v=>{let i=x.slice(1).findIndex(u=>v<=u),t=(v-x[i])/h[i];return (2*t**3-3*t*t+1)*y[i]+(t**3-2*t*t+t)*h[i]*s[i]+(-2*t**3+3*t*t)*y[i+1]+(t**3-t*t)*h[i]*s[i+1]})};
 }else if(route==='numerics.finite_difference_weights'){
  let x=vec(a.knots,12,2),c=num(a.center),k=num(a.derivative_order),n=x.length;C(Number.isInteger(k)&&k>=0&&k<=Math.min(4,n-1)&&Math.min(...x)<=c&&c<=Math.max(...x));let scale=Math.max(...x.map(v=>Math.abs(v-c)));C(scale>0);let t=x.map(v=>(v-c)/scale);C(t.every((v,i)=>t.slice(0,i).every(u=>Math.abs(v-u)>1e-5)));let fact=1;for(let j=1;j<=k;j++)fact*=j;
  out={weights:t.map((v,i)=>{let poly=[1],den=1;for(let j=0;j<n;j++)if(i!==j){let u=t[j],q=Array(poly.length+1).fill(0);poly.forEach((p,l)=>{q[l]-=p*u;q[l+1]+=p});poly=q;den*=v-u}return poly[k]*fact/den/scale**k})};
 }else if(route==='numerics.polynomial_division'){
  let c=vec(a.dividend,24),d=vec(a.divisor,24);C(c[0]!==0&&d[0]!==0);if(c.length<d.length)out={quotient:[0],remainder:c};else{let q=[];for(let i=0;i<c.length-d.length+1;i++){let t=c[i]/d[0];q.push(t);d.forEach((u,j)=>c[i+j]-=t*u)}out={quotient:q,remainder:c.slice(q.length).length?c.slice(q.length):[0]}}
 }else if(route==='uncertainty.independent_product'||route==='uncertainty.inverse_variance_mean'){
  let x=vec(route.endsWith('product')?a.means:a.values,12),u=vec(a.standard_uncertainties,12);C(x.length===u.length&&Math.min(...u)>=0);
  if(route.endsWith('product')){let m=1,v=0;x.forEach((mu,i)=>{let s=u[i];v=v*(mu*mu+s*s)+m*m*s*s;m*=mu});out={mean:m,standard_uncertainty:Math.sqrt(v)}}
  else{let base=Math.min(...u);C(base>0);let w=u.map(v=>(base/v)**2),sw=sum(w);out={mean:dot(x,w)/sw,standard_uncertainty:base/Math.sqrt(sw)}}
 }else if(route==='units.temperature_delta'){
  let u=a.from_unit,v=a.to_unit,sc={K:1,C:1,F:5/9};C(typeof u==='string'&&typeof v==='string'&&Object.hasOwn(sc,u)&&Object.hasOwn(sc,v));out={value:num(a.value)*sc[u]/sc[v],unit:v};
 }else if(route==='geometry.bezier_curve'){
  let p=mat(a.control_points),t=vec(a.parameters);C(p.length>=2&&p.length<=24&&[2,3].includes(p[0].length)&&Math.min(...t)>=0&&Math.max(...t)<=1);out={points:t.map(v=>{let q=p.map(r=>r.slice());while(q.length>1)q=q.slice(0,-1).map((r,i)=>r.map((x,j)=>(1-v)*x+v*q[i+1][j]));return q[0]})};
 }else if(route==='geometry.triangle_metrics'){
  let [a1,b,c]=vec(a.sides,3,3).sort((a,b)=>b-a);C(c>0&&c>a1-b);out={perimeter:a1+b+c,area:.25*Math.sqrt((a1+(b+c))*(c-(a1-b))*(c+(a1-b))*(a1+(b-c)))};
 }else throw Error('Unknown scientific method');
 JSON.stringify(out,(_,v)=>{C(typeof v!=='number'||Number.isFinite(v),'Nonfinite result');return v});return out;
}

const P11_GRAPH3_ROUTES={
  "graph.bipartite": "Exact bipartite test with deterministic two-coloring of a simple undirected graph.",
  "graph.core_numbers": "Compute every vertex core number (maximum k-core membership) of a simple undirected graph.",
  "graph.dominators": "Compute exact directed dominators and immediate dominators from one source; unreachable vertices explicit.",
  "graph.tree_diameter": "Compute unweighted tree diameter and one deterministic longest path.",
  "optimize.stable_matching": "Proposer-optimal stable matching with complete strict preference lists.",
  "optimize.contiguous_partition": "Minimize maximum sum of exactly k nonempty contiguous groups of nonnegative integer jobs.",
  "optimize.huffman_lengths": "Optimal binary prefix code lengths and weighted cost; deterministic ties and single-symbol length zero.",
  "optimize.longest_increasing_subsequence": "Exact strictly increasing subsequence with lexicographically earliest source-index tie."
};
const P11_GRAPH3_FIELDS={
  "graph.bipartite": [
    "nodes",
    "edges"
  ],
  "graph.core_numbers": [
    "nodes",
    "edges"
  ],
  "graph.dominators": [
    "nodes",
    "edges",
    "source"
  ],
  "graph.tree_diameter": [
    "nodes",
    "edges"
  ],
  "optimize.stable_matching": [
    "proposers",
    "receivers"
  ],
  "optimize.contiguous_partition": [
    "values",
    "groups"
  ],
  "optimize.huffman_lengths": [
    "weights"
  ],
  "optimize.longest_increasing_subsequence": [
    "values"
  ]
};
Object.assign(GALAXY_ROUTES,P11_GRAPH3_ROUTES);
Object.assign(GALAXY_FIELDS,P11_GRAPH3_FIELDS);
function p11Graph3(route,a){
 const req=(v,m='Invalid graph or optimization input')=>{if(!v)throw new ExecRefused(m)},int=(x,l,h)=>{req(Number.isInteger(x)&&x>=l&&x<=h);return x},rows=(x,w,c=256)=>{req(Array.isArray(x)&&x.length<=c&&x.every(r=>Array.isArray(r)&&r.length===w));return x},range=n=>Array.from({length:n},(_,i)=>i),vec=(v,l,h,n=256)=>{req(Array.isArray(v)&&v.length>=1&&v.length<=n);return v.map(x=>int(x,l,h))},sort=v=>[...v].sort((a,b)=>a-b);
 execFields(a,P11_GRAPH3_FIELDS[route]);
 function bfs(adj,s){let d=Array(adj.length).fill(-1),p=d.slice(),q=[s];d[s]=0;for(let i of q)for(let j of adj[i])if(d[j]<0){d[j]=d[i]+1;p[j]=i;q.push(j)}return [d,p]}
 if(route.startsWith('graph.')){
  let n=int(a.nodes,1,128),adj=range(n).map(()=>new Set());for(let [i,j] of rows(a.edges,2,512)){i=int(i,0,n-1);j=int(j,0,n-1);req(i!==j);adj[i].add(j);if(route!=='graph.dominators')adj[j].add(i)}adj=adj.map(sort);
  if(route==='graph.bipartite'){let c=Array(n).fill(-1);for(let i=0;i<n;i++){if(c[i]>=0)continue;c[i]=0;let q=[i];for(let u of q)for(let v of adj[u]){if(c[v]<0){c[v]=1-c[u];q.push(v)}else if(c[v]===c[u])return {bipartite:false,colors:[]}}}return {bipartite:true,colors:c}}
  if(route==='graph.core_numbers'){let d=adj.map(r=>r.length),done=new Set();for(let k=0;k<n;k++){let u=-1;for(let i=0;i<n;i++)if(!done.has(i)&&(u<0||d[i]<d[u]))u=i;done.add(u);for(let v of adj[u])if(!done.has(v)&&d[v]>d[u])d[v]--}return {core_numbers:d,degeneracy:Math.max(...d)}}
  if(route==='graph.dominators'){let s=int(a.source,0,n-1),[d]=bfs(adj,s),reachable=range(n).filter(i=>d[i]>=0),pred=range(n).map(()=>[]),dom=range(n).map(i=>new Set(i===s?[s]:d[i]>=0?reachable:[]));
   adj.forEach((r,i)=>r.forEach(j=>pred[j].push(i)));let converged=false;for(let k=0;k<n;k++){let change=false;for(let i of reachable){if(i===s)continue;let ps=pred[i].filter(j=>d[j]>=0),v=new Set([i,...reachable.filter(j=>ps.every(p=>dom[p].has(j)))]);if(v.size!==dom[i].size||[...v].some(j=>!dom[i].has(j))){dom[i]=v;change=true}}if(!change){converged=true;break}}req(converged,'Dominator convergence bound');
   let immediate=Array(n).fill(null);for(let i of reachable){if(i===s)continue;let cand=sort(dom[i]).filter(j=>j!==i),best=cand[0];for(let j of cand)if(dom[j].size>dom[best].size)best=j;immediate[i]=best}return {dominators:dom.map(sort),immediate}}
  if(route==='graph.tree_diameter'){req(adj.reduce((s,r)=>s+r.length,0)===2*(n-1));let [d]=bfs(adj,0);req(Math.min(...d)>=0);let s=d.indexOf(Math.max(...d)),p;[d,p]=bfs(adj,s);let t=d.indexOf(Math.max(...d)),path=[t];while(path.at(-1)!==s)path.push(p[path.at(-1)]);return {diameter:d[t],path:path.reverse()}}
 }
 if(route==='optimize.stable_matching'){
  req(Array.isArray(a.proposers)&&a.proposers.length>=1&&a.proposers.length<=40);let n=a.proposers.length;req(Array.isArray(a.receivers)&&a.receivers.length===n);
  let p=rows(a.proposers,n,40).map(x=>vec(x,0,n-1,n)),r=rows(a.receivers,n,40).map(x=>vec(x,0,n-1,n));req(p.concat(r).every(x=>new Set(x).size===n));
  let rank=r.map(x=>{let b=Array(n);x.forEach((v,j)=>b[v]=j);return b}),partner=Array(n).fill(-1),next=Array(n).fill(0),q=range(n);
  for(let i of q){let j=p[i][next[i]++],old=partner[j];if(old<0||rank[j][i]<rank[j][old]){partner[j]=i;if(old>=0)q.push(old)}else q.push(i)}let out=Array(n);partner.forEach((i,j)=>out[i]=j);return {proposer_to_receiver:out}
 }
 if(route==='optimize.contiguous_partition'){let v=vec(a.values,0,1e6,128),n=v.length,k=int(a.groups,1,Math.min(32,n)),pre=[0];for(let x of v)pre.push(pre.at(-1)+x);let dp=range(k+1).map(()=>Array(n+1).fill(null)),prev=range(k+1).map(()=>Array(n+1).fill(null));dp[0][0]=0;
 for(let g=1;g<=k;g++)for(let i=g;i<=n;i++)for(let j=g-1;j<i;j++){if(dp[g-1][j]===null)continue;let v=Math.max(dp[g-1][j],pre[i]-pre[j]);if(dp[g][i]===null||v<dp[g][i]){dp[g][i]=v;prev[g][i]=j}}let cuts=[n],i=n;for(let g=k;g>0;g--){i=prev[g][i];cuts.push(i)}return {max_sum:dp[k][n],boundaries:cuts.reverse()}}
 if(route==='optimize.huffman_lengths'){let w=vec(a.weights,1,1e6),n=w.length,q=w.map((x,i)=>[x,i,[i]]),lengths=Array(n).fill(0);while(q.length>1){q.sort((a,b)=>a[0]-b[0]||a[1]-b[1]);let [x,i,a1]=q.shift(),[y,j,b]=q.shift(),c=a1.concat(b);for(let u of c)lengths[u]++;q.push([x+y,Math.min(i,j),c])}return {lengths,weighted_cost:lengths.reduce((s,x,i)=>s+x*w[i],0)}}
 if(route==='optimize.longest_increasing_subsequence'){let v=vec(a.values,-1e9,1e9),n=v.length,dp=Array(n).fill(1);for(let i=n-1;i>=0;i--)for(let j=i+1;j<n;j++)if(v[j]>v[i])dp[i]=Math.max(dp[i],1+dp[j]);let rem=Math.max(...dp),indices=[];for(let i=0;i<n;i++)if(rem&&dp[i]>=rem&&(!indices.length||v[i]>v[indices.at(-1)])){indices.push(i);rem--}return {length:indices.length,indices,values:indices.map(i=>v[i])}}
 throw new ExecRefused('Unknown graph method')
}

const P04_WAVE4_ROUTES={
  "linear.matrix_power": "Square matrix nonnegative integer power, exponent 0\u201332, repeated squaring.",
  "linear.matrix_exponential": "Matrix exponential with bounded norm and dimension via scaling, Taylor sum and squaring.",
  "linear.singular_values": "Singular values of tall/square matrix using bounded one-sided Jacobi sweeps; tiny values subject to floating precision.",
  "numerics.romberg_samples": "Romberg integral table for 2^k+1 uniformly spaced samples; input is sampled function values.",
  "numerics.chebyshev_approximation": "Chebyshev interpolant from values sampled at cos(pi*(j+0.5)/n), evaluate on [-1,1].",
  "signal.dct2": "Orthonormal type-II discrete cosine transform of bounded samples.",
  "signal.idct2": "Inverse orthonormal type-II discrete cosine transform of supplied coefficients.",
  "geometry.point_in_polygon": "Even-odd classification against polygon outline, explicit approximate edge boundary.",
  "uncertainty.affine_interval": "Exact real-number affine range over independent box bounds, subject to floating point rounding; not outward certified.",
  "physics.parallel_resistance": "Equivalent resistance of positive ideal parallel resistors, ohms; informational arithmetic."
};
Object.assign(GALAXY_ROUTES,P04_WAVE4_ROUTES);
Object.assign(GALAXY_FIELDS,{
  "linear.matrix_power": [
    "matrix",
    "exponent"
  ],
  "linear.matrix_exponential": [
    "matrix"
  ],
  "linear.singular_values": [
    "matrix"
  ],
  "numerics.romberg_samples": [
    "values",
    "spacing"
  ],
  "numerics.chebyshev_approximation": [
    "values",
    "points"
  ],
  "signal.dct2": [
    "values"
  ],
  "signal.idct2": [
    "coefficients"
  ],
  "geometry.point_in_polygon": [
    "vertices",
    "points"
  ],
  "uncertainty.affine_interval": [
    "coefficients",
    "lower",
    "upper",
    "offset"
  ],
  "physics.parallel_resistance": [
    "resistances_ohm"
  ]
});
function p04Wave4(route,a){
 const C=(v,m='Invalid scientific input')=>{if(!v)throw Error(m)},num=v=>{C(typeof v==='number'&&Number.isFinite(v)&&Math.abs(v)<=1e12);return v},vec=(v,n=256,min=1)=>{C(Array.isArray(v)&&v.length>=min&&v.length<=n);return v.map(num)},mat=(v,sq=false)=>{C(Array.isArray(v)&&v.length>=1&&v.length<=64);let m=v.map(r=>vec(r,24));C(m.every(r=>r.length===m[0].length)&&(!sq||m.length===m[0].length));return m},sum=v=>v.reduce((s,x)=>s+x,0),dot=(a,b)=>sum(a.map((x,i)=>x*b[i])),range=n=>Array.from({length:n},(_,i)=>i),eye=n=>range(n).map(i=>range(n).map(j=>Number(i===j))),mul=(a,b)=>a.map(r=>range(b[0].length).map(j=>sum(r.map((v,k)=>v*b[k][j])))),norm=m=>Math.max(...m.map(r=>sum(r.map(Math.abs))));let out;
 if(route==='linear.matrix_power'){
  let m=mat(a.matrix,true),k=num(a.exponent),r=eye(m.length);C(Number.isInteger(k)&&k>=0&&k<=32);while(k){if(k%2)r=mul(r,m);k=Math.floor(k/2);if(k)m=mul(m,m)}out={matrix:r};
 }else if(route==='linear.matrix_exponential'){
  let m=mat(a.matrix,true),n=m.length,size=norm(m),s=0;C(n<=12&&size<=128);while(size>0.5){size/=2;s++}
  let a1=m.map(r=>r.map(v=>v/2**s)),term=eye(n),r=eye(n);
  for(let k=1;k<25;k++){term=mul(term,a1).map(r=>r.map(v=>v/k));r=r.map((row,i)=>row.map((x,j)=>x+term[i][j]))}
  for(let j=0;j<s;j++)r=mul(r,r);out={matrix:r};
 }else if(route==='linear.singular_values'){
  let m=mat(a.matrix),n=m[0].length;C(m.length>=n);let scale=Math.max(...m.flat().map(Math.abs));
  if(scale===0)out={singular_values:Array(n).fill(0)};
  else{let c=range(n).map(i=>m.map(r=>r[i]/scale)),converged=false;
   for(let sweep=0;sweep<60;sweep++){let changed=false;for(let i=0;i<n;i++)for(let j=i+1;j<n;j++){
    let aa=dot(c[i],c[i]),bb=dot(c[j],c[j]),ab=dot(c[i],c[j]);if(aa<=1e-28||bb<=1e-28||Math.abs(ab)<=1e-12*Math.sqrt(aa*bb))continue;
    let t=(bb-aa)/(2*ab),q=(t<0||Object.is(t,-0)?-1:1)/(Math.abs(t)+Math.hypot(1,t)),cs=1/Math.hypot(1,q),sn=cs*q,x=c[i],y=c[j];c[i]=x.map((v,k)=>cs*v-sn*y[k]);c[j]=x.map((v,k)=>sn*v+cs*y[k]);changed=true;
   }if(!changed){converged=true;break}}
   C(converged,'Singular value iteration did not converge');out={singular_values:c.map(v=>scale*Math.hypot(...v)).sort((x,y)=>y-x)};
  }
 }else if(route==='numerics.romberg_samples'){
  let y=vec(a.values,129,3),h=num(a.spacing),n=y.length-1;C(h>0&&(n&(n-1))===0);let k=Math.log2(n),t=[];
  for(let j=0;j<=k;j++){let stride=2**(k-j),s=0;for(let i=stride;i<n;i+=stride)s+=y[i];let row=[h*stride*(.5*(y[0]+y[n])+s)];for(let i=1;i<=j;i++)row.push(row.at(-1)+(row.at(-1)-t.at(-1)[i-1])/(4**i-1));t.push(row)}out={integral:t.at(-1).at(-1),table:t};
 }else if(route==='numerics.chebyshev_approximation'){
  let v=vec(a.values,64),p=vec(a.points),n=v.length;C(Math.min(...p)>=-1&&Math.max(...p)<=1);let c=range(n).map(k=>2/n*sum(v.map((y,j)=>y*Math.cos(Math.PI*k*(j+.5)/n))));c[0]/=2;out={coefficients:c,values:p.map(x=>sum(c.map((z,k)=>z*Math.cos(k*Math.acos(x)))))};
 }else if(route==='signal.dct2'||route==='signal.idct2'){
  let v=vec(route==='signal.dct2'?a.values:a.coefficients),n=v.length,alpha=k=>Math.sqrt((k===0?1:2)/n);if(route==='signal.dct2')out={coefficients:range(n).map(k=>alpha(k)*sum(v.map((x,j)=>x*Math.cos(Math.PI*k*(j+.5)/n))))};else out={values:range(n).map(j=>sum(v.map((x,k)=>alpha(k)*x*Math.cos(Math.PI*k*(j+.5)/n))))};
 }else if(route==='geometry.point_in_polygon'){
  let v=mat(a.vertices),p=mat(a.points);C(v.length>=3&&v[0].length===2&&p[0].length===2&&v.every((r,i)=>r[0]!==v[(i+1)%v.length][0]||r[1]!==v[(i+1)%v.length][1]));
  out={classification:p.map(([x,y])=>{let hit=false;for(let i=0;i<v.length;i++){let [ax,ay]=v[i],[bx,by]=v[(i+1)%v.length],dx=bx-ax,dy=by-ay,size=Math.max(Math.abs(dx),Math.abs(dy)),eps=1e-12*size,cross=(x-ax)*dy-(y-ay)*dx;if(Math.abs(cross)<=eps*size&&Math.min(ax,bx)-eps<=x&&x<=Math.max(ax,bx)+eps&&Math.min(ay,by)-eps<=y&&y<=Math.max(ay,by)+eps)return 'boundary';if((ay>y)!==(by>y)&&x<ax+(y-ay)*(bx-ax)/(by-ay))hit=!hit}return hit?'inside':'outside'})};
 }else if(route==='uncertainty.affine_interval'){
  let c=vec(a.coefficients),lo=vec(a.lower),hi=vec(a.upper),off=num(a.offset);C(c.length===lo.length&&c.length===hi.length&&lo.every((v,i)=>v<=hi[i]));out={lower:off+sum(c.map((v,i)=>Math.min(v*lo[i],v*hi[i]))),upper:off+sum(c.map((v,i)=>Math.max(v*lo[i],v*hi[i])))};
 }else if(route==='physics.parallel_resistance'){
  let x=vec(a.resistances_ohm),m=Math.min(...x);C(m>0);out={equivalent_ohm:m/sum(x.map(v=>m/v))};
 }else throw Error('Unknown scientific computation');
 JSON.stringify(out,(_,v)=>{C(typeof v!=='number'||Number.isFinite(v),'Nonfinite result');return v});return out;
}

const P12D_ROUTES={
  "stats.jackknife_variance": "Delete-one jackknife bias and standard error for unbiased sample variance; IID observation assumption.",
  "stats.block_bootstrap_mean_ci": "Circular moving-block bootstrap percentile mean interval with deterministic seed; stationarity/dependence assumptions, not guaranteed coverage.",
  "stats.sign_test": "Exact two-sided paired sign test; ties omitted, independent paired signs under null.",
  "stats.mcnemar_exact": "Exact two-sided McNemar test on paired binary observations; discordant pairs only.",
  "stats.friedman": "Tie-corrected Friedman rank statistic for complete repeated-measure blocks, no p-value.",
  "stats.cramers_v": "Pearson chi-square and uncorrected Cramer V effect size for contingency counts; no significance claim.",
  "stats.holm_adjust": "Holm step-down family-wise adjusted p-values; arbitrary dependence allowed with valid input p-values.",
  "forecast.interval_coverage": "Empirical closed-interval coverage, separate lower/upper misses and mean width; no calibration guarantee.",
  "forecast.quantile_calibration": "Empirical strict and nonstrict quantile hit rates, ties explicit, observed-minus-target gap.",
  "forecast.loss_difference_hac": "Mean loss difference and Bartlett/Newey-West long-run variance standardized difference; ordered nonnegative losses, no p-value."
};
Object.assign(GALAXY_ROUTES,P12D_ROUTES);
Object.assign(GALAXY_FIELDS,{
  "stats.jackknife_variance": [
    "values"
  ],
  "stats.block_bootstrap_mean_ci": [
    "values",
    "block_length",
    "replicates",
    "seed",
    "alpha"
  ],
  "stats.sign_test": [
    "x",
    "y"
  ],
  "stats.mcnemar_exact": [
    "x",
    "y"
  ],
  "stats.friedman": [
    "blocks"
  ],
  "stats.cramers_v": [
    "counts"
  ],
  "stats.holm_adjust": [
    "values"
  ],
  "forecast.interval_coverage": [
    "actual",
    "lower",
    "upper"
  ],
  "forecast.quantile_calibration": [
    "actual",
    "predicted",
    "quantile"
  ],
  "forecast.loss_difference_hac": [
    "loss_a",
    "loss_b",
    "lag"
  ]
});
function p12dStatistics(route,a){
 const C=(v,m='Invalid or degenerate statistical input')=>{if(!v)throw Error(m)},num=v=>{C(typeof v==='number'&&Number.isFinite(v)&&Math.abs(v)<=1e12);return v},vec=(v,n=256)=>{C(Array.isArray(v)&&v.length>=1&&v.length<=n);return v.map(num)},integer=(v,l,h)=>{num(v);C(Number.isInteger(v)&&v>=l&&v<=h);return v},sum=v=>v.reduce((s,x)=>s+x,0),avg=v=>sum(v)/v.length,range=n=>Array.from({length:n},(_,i)=>i),quantile=(v,p)=>{let s=v.slice().sort((a,b)=>a-b),b=p*(s.length-1),i=Math.floor(b);return s[i]+(b-i)*(s[Math.min(i+1,s.length-1)]-s[i])},mat=v=>{C(Array.isArray(v)&&v.length>=2&&v.length<=128);let m=v.map(r=>vec(r,24));C(m[0].length>=2&&m.every(r=>r.length===m[0].length));return m};let out;
 function binomial(a,b){let n=a+b;if(!n)return 1;let p=2**(-n),total=p;for(let i=1;i<=Math.min(a,b);i++){p*=(n-i+1)/i;total+=p}return Math.min(1,2*total)}
 function ranks(v){let order=range(v.length).sort((i,j)=>v[i]-v[j]||i-j),r=Array(v.length).fill(0),ties=0,i=0;while(i<v.length){let j=i+1;while(j<v.length&&v[order[j]]===v[order[i]])j++;for(let k=i;k<j;k++)r[order[k]]=(i+1+j)/2;ties+=(j-i)**3-(j-i);i=j}return [r,ties]}
 if(route==='stats.jackknife_variance'){
  let v=vec(a.values),n=v.length;C(n>=3);let variance=x=>{let m=avg(x);return sum(x.map(u=>(u-m)**2))/(x.length-1)},est=variance(v),leave=range(n).map(i=>variance(v.slice(0,i).concat(v.slice(i+1)))),m=avg(leave);out={variance:est,bias_estimate:(n-1)*(m-est),standard_error:Math.sqrt((n-1)/n*sum(leave.map(x=>(x-m)**2)))};
 }else if(route==='stats.block_bootstrap_mean_ci'){
  let v=vec(a.values),n=v.length;C(n>=2);let b=integer(a.block_length,1,n),k=integer(a.replicates,100,2000),seed=integer(a.seed,0,0xffffffff),alpha=num(a.alpha);C(alpha>0&&alpha<1);let means=[];
  function rand(){seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296}
  for(let j=0;j<k;j++){let sample=[];while(sample.length<n){let s=Math.floor(rand()*n),len=Math.min(b,n-sample.length);for(let i=0;i<len;i++)sample.push(v[(s+i)%n])}means.push(avg(sample))}
  out={mean:avg(v),lower:quantile(means,alpha/2),upper:quantile(means,1-alpha/2),replicates:k,block_length:b};
 }else if(route==='stats.sign_test'||route==='stats.mcnemar_exact'){
  let x=vec(a.x),y=vec(a.y);C(x.length===y.length);if(route==='stats.mcnemar_exact')C(x.concat(y).every(v=>v===0||v===1));let pos=x.filter((v,i)=>v>y[i]).length,neg=x.filter((v,i)=>v<y[i]).length;out={positive:pos,negative:neg,ties:x.length-pos-neg,p_value:binomial(pos,neg)};
 }else if(route==='stats.friedman'){
  let m=mat(a.blocks),n=m.length,k=m[0].length;C(k>=3);let rs=Array(k).fill(0),t=0;for(let row of m){let [r,t1]=ranks(row);rs=rs.map((x,i)=>x+r[i]);t+=t1}let correction=1-t/(n*k*(k*k-1));C(correction>0);let q=(12*sum(rs.map(x=>x*x))/(n*k*(k+1))-3*n*(k+1))/correction;out={statistic:Math.max(0,q),df:k-1,blocks:n,rank_sums:rs};
 }else if(route==='stats.cramers_v'){
  let m=mat(a.counts),nr=m.length,nc=m[0].length;C(m.every(r=>r.every(v=>v>=0&&Number.isInteger(v))));let rr=m.map(sum),cc=range(nc).map(j=>sum(m.map(r=>r[j]))),n=sum(rr);C(Math.min(...rr)>0&&Math.min(...cc)>0);let q=sum(m.map((r,i)=>sum(r.map((v,j)=>(v-rr[i]*cc[j]/n)**2/(rr[i]*cc[j]/n)))));out={v:Math.sqrt(q/(n*Math.min(nr-1,nc-1))),chi_square:q,df:(nr-1)*(nc-1),total:n};
 }else if(route==='stats.holm_adjust'){
  let v=vec(a.values),n=v.length;C(Math.min(...v)>=0&&Math.max(...v)<=1);let order=range(n).sort((i,j)=>v[i]-v[j]||i-j),r=Array(n).fill(0),m=0;order.forEach((i,j)=>{m=Math.max(m,(n-j)*v[i]);r[i]=Math.min(1,m)});out={adjusted:r,count:n};
 }else if(route==='forecast.interval_coverage'){
  let y=vec(a.actual),lo=vec(a.lower),hi=vec(a.upper);C(y.length===lo.length&&y.length===hi.length&&lo.every((v,i)=>v<=hi[i]));let below=y.filter((v,i)=>v<lo[i]).length,above=y.filter((v,i)=>v>hi[i]).length,n=y.length;out={coverage:(n-below-above)/n,below,above,count:n,mean_width:avg(hi.map((v,i)=>v-lo[i]))};
 }else if(route==='forecast.quantile_calibration'){
  let y=vec(a.actual),p=vec(a.predicted),q=num(a.quantile);C(y.length===p.length&&q>0&&q<1);let below=y.filter((v,i)=>v<p[i]).length,ties=y.filter((v,i)=>v===p[i]).length,n=y.length;out={empirical_below:below/n,empirical_at_or_below:(below+ties)/n,count:n,target_quantile:q,calibration_gap:(below+ties)/n-q};
 }else if(route==='forecast.loss_difference_hac'){
  let x=vec(a.loss_a),y=vec(a.loss_b),n=x.length;C(y.length===n&&n>=3&&Math.min(...x,...y)>=0);let lag=integer(a.lag,0,Math.min(32,n-1)),d=x.map((v,i)=>v-y[i]),m=avg(d),z=d.map(v=>v-m),cov=k=>sum(z.slice(k).map((v,j)=>v*z[j]))/n,variance=cov(0)+2*sum(range(lag).map(j=>(1-(j+1)/(lag+1))*cov(j+1)));C(variance>0);let se=Math.sqrt(variance/n);out={mean_difference:m,long_run_variance:variance,standard_error:se,standardized_difference:m/se,lag,count:n};
 }else throw Error('Unknown statistical method');
 JSON.stringify(out,(_,v)=>{C(typeof v!=='number'||Number.isFinite(v),'Nonfinite result');return v});return out;
}

const P04_WAVE17_ROUTES={"physics.layered_wall_profile":"Steady one-dimensional layered wall resistance and interface temperatures from supplied thickness, conductivity and film resistances; no thermal bridges or certification.","physics.surface_condensation_screen":"Compare supplied surface temperatures to uniform indoor dew point and requested temperature margin; liquid-water screening, not frost or mold prediction.","physics.indoor_rh_limit":"Estimate indoor relative humidity ceiling for supplied coldest surface and requested margin using Magnus liquid-water saturation relation; not a guarantee."};
const P04_WAVE17_FIELDS={"physics.layered_wall_profile":["indoor_c","outdoor_c","thickness_m","conductivity_w_mk","inside_film_m2k_w","outside_film_m2k_w"],"physics.surface_condensation_screen":["surface_temperatures_c","dew_point_c","requested_margin_c"],"physics.indoor_rh_limit":["indoor_c","surface_temperatures_c","requested_margin_c"]};
Object.assign(GALAXY_ROUTES,P04_WAVE17_ROUTES);Object.assign(GALAXY_FIELDS,P04_WAVE17_FIELDS);
function p04Wave17(route,a){
 const C=(v,m='Invalid heat/moisture input')=>{if(!v)throw Error(m)},num=v=>{C(typeof v==='number'&&Number.isFinite(v)&&Math.abs(v)<=1e12);return v},vec=(v,n)=>{C(Array.isArray(v)&&v.length>0&&v.length<=n);return v.map(num)},sum=v=>v.reduce((s,x)=>s+x,0),surfaces=v=>{let x=vec(v,64);C(x.every(t=>t>=0&&t<=60),'Liquid-water screening assumes surface 0–60 C');return x},sat=t=>.61094*Math.exp(17.625*t/(t+243.04));
 if(route==='physics.layered_wall_profile'){
  const [ti,to,ri,ro]=['indoor_c','outdoor_c','inside_film_m2k_w','outside_film_m2k_w'].map(k=>num(a[k])),d=vec(a.thickness_m,32),k=vec(a.conductivity_w_mk,32);
  C(ti>=-60&&ti<=80&&to>=-60&&to<=80&&ri>=.001&&ri<=10&&ro>=.001&&ro<=10&&d.length===k.length&&d.every(v=>v>=.00001&&v<=10)&&k.every(v=>v>=.001&&v<=1000));
  const res=[ri,...d.map((x,i)=>x/k[i]),ro],total=sum(res),q=(ti-to)/total,T=res.slice(0,-1).map((_,i)=>ti-q*sum(res.slice(0,i+1)));
  return {total_resistance_m2k_w:total,u_value_w_m2k:1/total,heat_flux_w_m2:q,interface_temperatures_c:T,inside_surface_c:T[0],outside_surface_c:T.at(-1),assumptions:'steady_1d_no_thermal_bridges'}
 }else if(route==='physics.surface_condensation_screen'){
  const ts=surfaces(a.surface_temperatures_c),dp=num(a.dew_point_c),m=num(a.requested_margin_c);C(dp>=-100&&dp<=60&&m>=0&&m<=20);const d=ts.map(x=>x-dp),statuses=d.map(x=>x<-1e-7?'CONDENSATION_POSSIBLE':Math.abs(x)<=1e-7?'AT_DEW_POINT':x<m?'LOW_MARGIN':'ABOVE_MARGIN');
  return {margin_c:d,statuses,minimum_margin_c:Math.min(...d),all_above_requested_margin:d.every(x=>x>=m&&x>1e-7),assumptions:'liquid_water_screen_uniform_indoor_dew_point'}
 }else{
  const t=num(a.indoor_c),ts=surfaces(a.surface_temperatures_c),m=num(a.requested_margin_c);C(t>=0&&t<=60&&m>=0&&m<=20);const s=Math.min(...ts),target=s-m;
  return {max_relative_humidity:Math.min(1,sat(target)/sat(t)),target_dew_point_c:target,limiting_surface_c:s,assumptions:'magnus_water_saturation_approximation'}
 }
}

const P04_WAVE16_ROUTES={"geometry.mesh_mass_properties": "Integrate uniform density rigid-body mass and inertia about centroid of supplied closed connected consistently oriented triangular mesh; self intersections not certified.", "physics.rotate_inertia_tensor": "Apply proper orthonormal rotation to physical centroidal inertia tensor using R I R transpose.", "physics.combine_mass_properties": "Combine positive component mass, centroids and physical centroidal inertia tensors in a common orientation via parallel axis theorem."};
const P04_WAVE16_FIELDS={"geometry.mesh_mass_properties": ["vertices", "faces", "density_kg_m3"], "physics.rotate_inertia_tensor": ["inertia_kg_m2", "rotation"], "physics.combine_mass_properties": ["masses_kg", "centroids_m", "inertias_kg_m2"]};
Object.assign(GALAXY_ROUTES,P04_WAVE16_ROUTES);Object.assign(GALAXY_FIELDS,P04_WAVE16_FIELDS);
function p04Wave16(route,a){
 const C=(v,m='Invalid mass property input')=>{if(!v)throw Error(m)},num=v=>{C(typeof v==='number'&&Number.isFinite(v)&&Math.abs(v)<=1e12);return v},vec=(v,n=64)=>{C(Array.isArray(v)&&v.length>0&&v.length<=n);return v.map(num)},mat=v=>{C(Array.isArray(v)&&v.length>0&&v.length<=64);let r=v.map(x=>vec(x,3));C(r.every(x=>x.length===3));return r},mat3=v=>{let m=mat(v);C(m.length===3);return m},sum=v=>v.reduce((s,x)=>s+x,0),dot=(a,b)=>sum(a.map((x,i)=>x*b[i])),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],det=A=>dot(A[0],cross(A[1],A[2])),range=[0,1,2];
 function psd(A){const scale=Math.max(...A.flat().map(Math.abs));if(!scale)return;const B=A.map(r=>r.map(x=>x/scale)),tol=1e-9;C(range.every(i=>B[i][i]>=-tol&&range.slice(0,i).every(j=>B[i][i]*B[j][j]-B[i][j]**2>=-tol))&&det(B)>=-tol,'Nonphysical inertia tensor')}
 function tensor(v){let A=mat3(v),scale=Math.max(1e-12,...A.flat().map(Math.abs));C(range.every(i=>range.slice(0,i).every(j=>Math.abs(A[i][j]-A[j][i])<=1e-9*scale)),'Asymmetric inertia tensor');A=range.map(i=>range.map(j=>(A[i][j]+A[j][i])/2));const tr=sum(range.map(i=>A[i][i]));psd(A);psd(range.map(i=>range.map(j=>(i===j?tr/2:0)-A[i][j])));return A}
 if(route==='geometry.mesh_mass_properties'){
  const v=mat(a.vertices),density=num(a.density_kg_m3);C(density>=1e-6&&density<=1e6);const ref=v[0],p=v.map(r=>r.map((x,i)=>x-ref[i])),scale=Math.max(...p.map(r=>Math.hypot(...r)));C(scale>=1e-5&&scale<=1000);
  const metrics=p04Wave9('geometry.closed_mesh_metrics',{vertices:p,faces:a.faces}),center=metrics.centroid,V=metrics.volume,mass=density*V;C(mass>0&&mass<=1e12);
  const q=p.map(r=>r.map((x,i)=>x-center[i])),sign=metrics.orientation==='outward'?1:-1,Q=range.map(()=>[0,0,0]);
  for(const face of a.faces){const[A,B,D]=face.map(i=>q[i]),vol=sign*dot(A,cross(B,D))/6,s=range.map(i=>A[i]+B[i]+D[i]);for(const i of range)for(const j of range)Q[i][j]+=density*vol*(s[i]*s[j]+A[i]*A[j]+B[i]*B[j]+D[i]*D[j])/20}
  const tr=sum(range.map(i=>Q[i][i])),I=tensor(range.map(i=>range.map(j=>(i===j?tr:0)-Q[i][j])));
  return {mass_kg:mass,centroid_m:range.map(i=>ref[i]+center[i]),inertia_kg_m2:I,volume_m3:V,topology:'closed_connected_edge_manifold; self_intersections_not_tested'}
 }else if(route==='physics.rotate_inertia_tensor'){
  const A=tensor(a.inertia_kg_m2),R=mat3(a.rotation);C(range.every(i=>range.every(j=>Math.abs(dot(R[i],R[j])-(i===j?1:0))<=1e-9))&&Math.abs(det(R)-1)<=1e-9,'Expected proper orthonormal rotation');
  const B=range.map(i=>range.map(j=>dot(R[i],range.map(k=>A[k][j]))));return {inertia_kg_m2:tensor(range.map(i=>range.map(j=>dot(B[i],R[j]))))}
 }else{
  const m=vec(a.masses_kg),c=mat(a.centroids_m),t=a.inertias_kg_m2;C(Array.isArray(t)&&m.length===c.length&&m.length===t.length&&m.every(x=>x>0));const T=t.map(tensor),total=sum(m);C(total<=1e12);const ref=c[0],local=c.map(r=>r.map((x,i)=>x-ref[i])),center=range.map(i=>sum(m.map((x,k)=>x*local[k][i]))/total),ds=local.map(r=>r.map((x,i)=>x-center[i]));
  const I=tensor(range.map(i=>range.map(j=>sum(T.map((A,k)=>A[i][j]+m[k]*((i===j?dot(ds[k],ds[k]):0)-ds[k][i]*ds[k][j]))))));return {mass_kg:total,centroid_m:range.map(i=>ref[i]+center[i]),inertia_kg_m2:I}
 }
}
const P04_WAVE14_ROUTES={"optics.depth_of_field": "Estimate ideal paraxial near/far sharpness bounds and hyperfocal distance from focal length, aperture, focus distance and chosen sensor circle of confusion.", "optics.focus_stack_plan": "Plan bounded ideal focus-stack distances over supplied subject range, with reciprocal-distance overlap and explicit incomplete coverage if frame cap reached.", "optics.focus_stack_verify": "Verify ideal depth interval union against supplied subject span, report uncovered distance gaps without rendering or camera commands.", "optics.sensor_field_of_view": "Compute ideal finite-focus field of view and subject-plane framing from supplied sensor size and focal length."};
const P04_WAVE14_FIELDS={"optics.depth_of_field": ["focal_length_mm", "f_number", "circle_of_confusion_mm", "focus_distance_mm"], "optics.focus_stack_plan": ["focal_length_mm", "f_number", "circle_of_confusion_mm", "near_target_mm", "far_target_mm", "overlap_fraction", "max_frames"], "optics.focus_stack_verify": ["focal_length_mm", "f_number", "circle_of_confusion_mm", "near_target_mm", "far_target_mm", "focus_distances_mm"], "optics.sensor_field_of_view": ["focal_length_mm", "focus_distance_mm", "sensor_width_mm", "sensor_height_mm"]};
Object.assign(GALAXY_ROUTES,P04_WAVE14_ROUTES);Object.assign(GALAXY_FIELDS,P04_WAVE14_FIELDS);
function p04Wave14(route,a){
 const C=v=>{if(!v)throw Error('Invalid optics input')},num=v=>{C(typeof v==='number'&&Number.isFinite(v)&&Math.abs(v)<=1e12);return v},vec=v=>{C(Array.isArray(v)&&v.length>=1&&v.length<=128);return v.map(num)},degrees=x=>x*180/Math.PI;
 if(route==='optics.sensor_field_of_view'){const[f,s,w,h]=P04_WAVE14_FIELDS[route].map(k=>num(a[k]));C(f>=1&&f<=2000&&s>=1.001*f&&s<=1e9&&w>=.1&&w<=200&&h>=.1&&h<=200);const v=f*s/(s-f);return {horizontal_fov_deg:degrees(2*Math.atan(w/(2*v))),vertical_fov_deg:degrees(2*Math.atan(h/(2*v))),subject_width_mm:w*(s-f)/f,subject_height_mm:h*(s-f)/f,image_distance_mm:v}}
 const [f,N,c]=['focal_length_mm','f_number','circle_of_confusion_mm'].map(k=>num(a[k]));C(f>=1&&f<=2000&&N>=.5&&N<=128&&c>=.00001&&c<=1&&c<f/N);const k=c*N/(f*f),depth=s=>{const p=1/s,d=k*(1-f*p),lo=p-d,hi=p+d;return [1/hi,s<f+1/k&&lo>0?1/lo:null]};
 if(route==='optics.depth_of_field'){const s=num(a.focus_distance_mm);C(s>=1.001*f&&s<=1e9);const[n,h]=depth(s);return {near_mm:n,far_mm:h,far_is_infinite:h===null,hyperfocal_mm:f+1/k}}
 const n=num(a.near_target_mm),h=num(a.far_target_mm);C(n>=1.001*f&&n<h&&h<=1e9);
 if(route==='optics.focus_stack_plan'){const overlap=num(a.overlap_fraction),cap=num(a.max_frames);C(overlap>=0&&overlap<=.5&&Number.isInteger(cap)&&cap>=1&&cap<=128);const qhi=1/n,qlo=1/h,tol=1e-12*qlo,focus=[];let current=qhi,reached=qhi;
  for(let i=0;i<cap;i++){const p=Math.max(qlo,(current-k)/(1-k*f)),s=1/p;focus.push(Math.min(h,Math.max(n,s)));const d=k*(1-f/focus.at(-1)),lower=1/focus.at(-1)-d;reached=Math.min(reached,lower);if(reached<=qlo+tol)break;const next=lower+overlap*2*d;C(next<current);current=next}
  return {focus_distances_mm:focus,frame_count:focus.length,coverage_complete:reached<=qlo+tol,covered_far_mm:reached<=qlo+tol?h:1/reached}
 }
 const focus=vec(a.focus_distances_mm);C(focus.every(s=>s>=1.001*f&&s<=1e9));const intervals=[];for(const s of focus){let[lo,hi]=depth(s);lo=Math.max(n,lo);hi=hi===null?h:Math.min(h,hi);if(hi>=lo)intervals.push([lo,hi])}intervals.sort((a,b)=>a[0]-b[0]||a[1]-b[1]);let current=n;const gaps=[],tol=1e-10*Math.max(1,h);
 for(const[lo,hi]of intervals){if(lo>current+1e-10*Math.max(1,lo,current))gaps.push([current,lo]);current=Math.max(current,hi)}if(current<h-tol)gaps.push([current,h]);return {coverage_complete:gaps.length===0,gaps_mm:gaps,frame_count:focus.length,target_near_mm:n,target_far_mm:h}
}
const P04_WAVE13_ROUTES={"physics.solar_plane_of_array": "Convert supplied sun angles and DNI/DHI into isotropic tilted plane-of-array irradiance components; no weather prediction or shade model.", "physics.pv_cell_temperature": "Estimate PV cell temperature from supplied ambient, irradiance and NOCT using simple linear NOCT model.", "physics.pv_inverter_clipping": "Calculate modeled PV inverter output, clipping, conversion and below-startup loss from supplied DC power and fixed inverter assumptions; no actual dispatch."};
const P04_WAVE13_FIELDS={"physics.solar_plane_of_array": ["sun_elevation_deg", "sun_azimuth_deg", "dni_w_m2", "dhi_w_m2", "panel_tilt_deg", "panel_azimuth_deg", "ground_albedo"], "physics.pv_cell_temperature": ["ambient_c", "poa_w_m2", "noct_c"], "physics.pv_inverter_clipping": ["dc_kw", "efficiency", "rated_ac_kw", "startup_dc_kw"]};
Object.assign(GALAXY_ROUTES,P04_WAVE13_ROUTES);Object.assign(GALAXY_FIELDS,P04_WAVE13_FIELDS);
function p04Wave13(route,a){
 const C=v=>{if(!v)throw Error('Invalid solar engineering input')},num=v=>{C(typeof v==='number'&&Number.isFinite(v)&&Math.abs(v)<=1e12);return v},vec=v=>{C(Array.isArray(v)&&v.length>=1&&v.length<=256);return v.map(num)},R=x=>x*Math.PI/180;
 if(route==='physics.solar_plane_of_array'){
  const [el,az,dni,dhi]=P04_WAVE13_FIELDS[route].slice(0,4).map(k=>vec(a[k])),[tilt,pa,alb]=P04_WAVE13_FIELDS[route].slice(4).map(k=>num(a[k]));C(el.length===az.length&&el.length===dni.length&&el.length===dhi.length&&el.every(x=>x>=-90&&x<=90)&&az.every(x=>x>=0&&x<360)&&dni.concat(dhi).every(x=>x>=0&&x<=1500)&&el.every((x,i)=>x>0||dni[i]===0)&&tilt>=0&&tilt<=90&&pa>=0&&pa<360&&alb>=0&&alb<=1);
  const t=R(tilt),beam=[],sky=[],ground=[],horizontal=[],cosines=[];for(let i=0;i<el.length;i++){const e=R(el[i]),c=Math.max(-1,Math.min(1,Math.sin(e)*Math.cos(t)+Math.cos(e)*Math.sin(t)*Math.cos(R(az[i]-pa)))),g=dni[i]*Math.max(0,Math.sin(e))+dhi[i];beam.push(el[i]>0?dni[i]*Math.max(0,c):0);sky.push(dhi[i]*(1+Math.cos(t))/2);ground.push(g*alb*(1-Math.cos(t))/2);horizontal.push(g);cosines.push(c)}
  return {poa_w_m2:beam.map((x,i)=>x+sky[i]+ground[i]),beam_w_m2:beam,sky_diffuse_w_m2:sky,ground_reflected_w_m2:ground,ghi_w_m2:horizontal,incidence_cosine:cosines}
 }else if(route==='physics.pv_cell_temperature'){
  const amb=vec(a.ambient_c),g=vec(a.poa_w_m2),noct=num(a.noct_c);C(amb.length===g.length&&amb.every(x=>x>=-60&&x<=70)&&g.every(x=>x>=0&&x<=2000)&&noct>=25&&noct<=70);return {cell_temperature_c:amb.map((x,i)=>x+(noct-20)*g[i]/800)}
 }else{
  const dc=vec(a.dc_kw),eta=num(a.efficiency),rate=num(a.rated_ac_kw),start=num(a.startup_dc_kw);C(dc.every(x=>x>=0&&x<=1e6)&&eta>0&&eta<=1&&rate>0&&rate<=1e6&&start>=0&&start<=1e6);const ac=[],clip=[],conversion=[],idle=[];
  for(const v of dc){if(v<start){ac.push(0);clip.push(0);conversion.push(0);idle.push(v)}else{const raw=eta*v,output=Math.min(raw,rate);ac.push(output);clip.push(raw-output);conversion.push(v-raw);idle.push(0)}}return {ac_kw:ac,clipped_kw:clip,conversion_loss_kw:conversion,below_startup_kw:idle,peak_ac_kw:Math.max(...ac)}
 }
}
const P04_WAVE12_ROUTES={"acoustic.absorption_budget": "Compute frequency-specific equivalent absorption area from supplied room surface areas and coefficients.", "acoustic.reverberation_time": "Estimate diffuse-field room reverberation time using Sabine and Eyring approximations; not measured acoustics.", "acoustic.treatment_area": "Estimate surface-replacement treatment area for a target Eyring reverberation time, bounded by available area; not measured or guaranteed.", "acoustic.combine_levels": "Combine independent incoherent same-reference sound power or sound pressure levels at the same receiver, not exposure assessment."};
const P04_WAVE12_FIELDS={"acoustic.absorption_budget": ["surface_area_m2", "absorption_coefficient"], "acoustic.reverberation_time": ["volume_m3", "total_surface_m2", "absorption_area_m2"], "acoustic.treatment_area": ["volume_m3", "total_surface_m2", "absorption_area_m2", "target_seconds", "existing_coefficient", "treatment_coefficient", "available_surface_m2"], "acoustic.combine_levels": ["levels_db"]};
Object.assign(GALAXY_ROUTES,P04_WAVE12_ROUTES);Object.assign(GALAXY_FIELDS,P04_WAVE12_FIELDS);
function p04Wave12(route,a){
 const C=(v,m='Invalid acoustics input')=>{if(!v)throw Error(m)},num=v=>{C(typeof v==='number'&&Number.isFinite(v)&&Math.abs(v)<=1e12);return v},vec=v=>{C(Array.isArray(v)&&v.length>0&&v.length<=256);return v.map(num)},sum=v=>v.reduce((s,x)=>s+x,0);
 if(route==='acoustic.absorption_budget'){
  const x=vec(a.surface_area_m2),c=vec(a.absorption_coefficient);C(x.length===c.length&&x.every(v=>v>0&&v<=1e6)&&c.every(v=>v>=0&&v<=1));
  const absorb=x.map((v,i)=>v*c[i]),S=sum(x),A=sum(absorb);return {surface_absorption_m2:absorb,total_surface_m2:S,absorption_area_m2:A,mean_absorption_coefficient:A/S}
 }else if(route==='acoustic.reverberation_time'||route==='acoustic.treatment_area'){
  const V=num(a.volume_m3),S=num(a.total_surface_m2),A=num(a.absorption_area_m2);C(V>=1e-3&&V<=1e7&&S>=1e-3&&S<=1e7&&A>=1e-8&&A<S&&A/S<=.999999);const rt=b=>.161*V/(-S*Math.log1p(-b/S));
  if(route==='acoustic.reverberation_time')return {sabine_seconds:.161*V/A,eyring_seconds:rt(A),mean_absorption_coefficient:A/S};
  const t=num(a.target_seconds),old=num(a.existing_coefficient),n=num(a.treatment_coefficient),avail=num(a.available_surface_m2);C(t>=.01&&t<=100&&old>=0&&old<n&&n<=1&&n-old>=1e-8&&avail>=0&&avail<=S&&avail*old<=A+1e-10*S&&avail*(1-old)<=S-A+1e-10*S);
  const target=-S*Math.expm1(-.161*V/(S*t)),required=Math.max(0,target-A)/(n-old),used=Math.min(required,avail),final=A+used*(n-old);C(final/S<=.999999);
  return {required_treatment_m2:required,used_treatment_m2:used,final_absorption_area_m2:final,estimated_eyring_seconds:rt(final),target_met:required<=avail+1e-10*Math.max(1,avail)}
 }else{
  const v=vec(a.levels_db);C(v.every(x=>x>=-120&&x<=180));const mx=Math.max(...v);return {combined_level_db:mx+10*Math.log10(sum(v.map(x=>10**((x-mx)/10)))),source_count:v.length}
 }
}
const P04_WAVE11_ROUTES={"physics.rainwater_capture": "Estimate roof runoff and first-flush loss for each supplied discrete rainfall event, not drinking water quality.", "physics.water_storage_profile": "Model inflow, overflow before demand, and served/unmet nonpotable water demand per interval.", "physics.envelope_heat_demand": "Estimate steady envelope conduction energy from given overall thermal resistance and temperatures; excludes ventilation, solar and storage.", "physics.heat_pump_energy": "Convert supplied thermal load and COP per interval to modeled electricity and cost, no actual device control."};
const P04_WAVE11_FIELDS={"physics.rainwater_capture": ["rainfall_mm", "roof_area_m2", "runoff_fraction", "first_flush_l"], "physics.water_storage_profile": ["inflow_l", "demand_l", "capacity_l", "initial_l"], "physics.envelope_heat_demand": ["outside_c", "inside_c", "resistance_k_per_w", "step_hours"], "physics.heat_pump_energy": ["thermal_demand_kwh", "cop", "electricity_price_per_kwh"]};
Object.assign(GALAXY_ROUTES,P04_WAVE11_ROUTES);Object.assign(GALAXY_FIELDS,P04_WAVE11_FIELDS);
function p04Wave11(route,a){
 const C=v=>{if(!v)throw Error('Invalid engineering input')},num=v=>{C(typeof v==='number'&&Number.isFinite(v)&&Math.abs(v)<=1e12);return v},vec=v=>{C(Array.isArray(v)&&v.length>0&&v.length<=256);return v.map(num)},sum=v=>v.reduce((s,x)=>s+x,0);
 if(route==='physics.rainwater_capture'){
  const rain=vec(a.rainfall_mm),area=num(a.roof_area_m2),f=num(a.runoff_fraction),flush=num(a.first_flush_l);C(rain.every(x=>x>=0&&x<=1000)&&area>0&&area<=1e6&&f>=0&&f<=1&&flush>=0&&flush<=1e9);
  const gross=rain.map(x=>x*area*f),capture=gross.map(x=>Math.max(0,x-flush));return {capture_l:capture,discarded_first_flush_l:gross.map((x,i)=>x-capture[i]),total_capture_l:sum(capture)}
 }else if(route==='physics.water_storage_profile'){
  const x=vec(a.inflow_l),d=vec(a.demand_l),cap=num(a.capacity_l);let s=num(a.initial_l);C(x.length===d.length&&x.concat(d).every(v=>v>=0&&v<=1e9)&&cap>0&&cap<=1e9&&s>=0&&s<=cap);
  const state=[s],spill=[],served=[],unmet=[];for(let i=0;i<x.length;i++){const overflow=Math.max(0,s+x[i]-cap),available=Math.min(cap,s+x[i]),use=Math.min(d[i],available);s=available-use;spill.push(overflow);served.push(use);unmet.push(d[i]-use);state.push(s)}
  return {state_l:state,overflow_l:spill,served_l:served,unmet_l:unmet,total_unmet_l:sum(unmet),total_overflow_l:sum(spill),demand_served_fraction:sum(d)?sum(served)/sum(d):null}
 }else if(route==='physics.envelope_heat_demand'){
  const o=vec(a.outside_c),inside=num(a.inside_c),R=num(a.resistance_k_per_w),dt=num(a.step_hours);C(o.every(v=>v>=-100&&v<=100)&&inside>=-50&&inside<=60&&R>=1e-8&&R<=1e9&&dt>0&&dt<=24);
  const q=o.map(v=>(inside-v)/R/1000*dt),h=q.map(v=>Math.max(0,v)),c=q.map(v=>Math.max(0,-v));return {heating_kwh:h,cooling_kwh:c,total_heating_kwh:sum(h),total_cooling_kwh:sum(c)}
 }else{
  const d=vec(a.thermal_demand_kwh),cop=vec(a.cop),price=num(a.electricity_price_per_kwh);C(d.length===cop.length&&d.every(v=>v>=0&&v<=1e9)&&cop.every(v=>v>=.1&&v<=20)&&price>=0&&price<=100);const e=d.map((x,i)=>x/cop[i]);return {electricity_kwh:e,total_electricity_kwh:sum(e),modeled_cost:sum(e)*price,effective_cop:sum(e)?sum(d)/sum(e):null}
 }
}
const P04_WAVE10_ROUTES={
 'physics.ventilation_load':'Calculate modeled ventilation thermal and moisture load from moist-air enthalpy/humidity ratio.',
 'physics.pv_power_profile':'Approximate PV DC/AC power from supplied irradiance and cell temperature, no inverter clipping model.',
 'physics.battery_energy_balance':'Bounded modeled battery energy balance with efficiency, power and capacity limits; no device control.',
 'physics.pump_operating_point':'Interpolate intersecting monotonic supplied pump and system curves, with modeled hydraulic/input power.',
 'signal.psd_band_power':'Integrate linear interpolated one-sided PSD over a supplied frequency band and total range.',
 'geometry.mesh_affine_transform':'Apply supplied nonsingular 3D affine transform to vertices; return determinant, bounds and volume scale.',
 'geometry.mesh_vertex_normals':'Compute area-weighted smooth vertex normals and per-face normals for supplied nondegenerate consistently usable mesh.'
};
const P04_WAVE10_FIELDS={'physics.ventilation_load':['air_mass_kg_s','outdoor_enthalpy_kj_kg','indoor_enthalpy_kj_kg','outdoor_humidity_ratio','indoor_humidity_ratio'],'physics.pv_power_profile':['irradiance_w_m2','cell_temperature_c','rated_dc_kw','temperature_coefficient_per_c','inverter_efficiency'],'physics.battery_energy_balance':['net_power_kw','step_hours','capacity_kwh','initial_kwh','max_charge_kw','max_discharge_kw','charge_efficiency','discharge_efficiency'],'physics.pump_operating_point':['flow_m3_s','pump_head_m','system_head_m','density_kg_m3','efficiency'],'signal.psd_band_power':['frequency','psd','band_low','band_high'],'geometry.mesh_affine_transform':['vertices','matrix','offset'],'geometry.mesh_vertex_normals':['vertices','faces']};
Object.assign(GALAXY_ROUTES,P04_WAVE10_ROUTES);Object.assign(GALAXY_FIELDS,P04_WAVE10_FIELDS);
function p04Wave10(route,a){
 const C=(v,m='Invalid engineering input')=>{if(!v)throw Error(m)},num=v=>{C(typeof v==='number'&&Number.isFinite(v)&&Math.abs(v)<=1e12);return v},vec=(v,n=256,min=1)=>{C(Array.isArray(v)&&v.length>=min&&v.length<=n);return v.map(num)},mat=(v,sq=false)=>{C(Array.isArray(v)&&v.length>=1&&v.length<=64);let m=v.map(r=>vec(r,24));C(m.every(r=>r.length===m[0].length)&&(!sq||m.length===m[0].length));return m},sum=v=>v.reduce((s,x)=>s+x,0),dot=(a,b)=>sum(a.map((x,i)=>x*b[i])),range=n=>Array.from({length:n},(_,i)=>i),integer=(v,l,h)=>{num(v);C(Number.isInteger(v)&&v>=l&&v<=h);return v},cross=(u,v)=>[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]],sub=(x,y)=>x.map((v,i)=>v-y[i]);let out;
 if(route==='physics.ventilation_load'){const[m,ho,hi,wo,wi]=P04_WAVE10_FIELDS[route].map(k=>num(a[k]));C(m>=0&&m<=1000&&ho>=-100&&ho<=500&&hi>=-100&&hi<=500&&wo>=0&&wo<=.2&&wi>=0&&wi<=.2);out={total_load_kw:m*(ho-hi),moisture_change_kg_h:3600*m*(wo-wi),enthalpy_difference_kj_kg:ho-hi}}
 else if(route==='physics.pv_power_profile'){const g=vec(a.irradiance_w_m2),t=vec(a.cell_temperature_c),P=num(a.rated_dc_kw),k=num(a.temperature_coefficient_per_c),eta=num(a.inverter_efficiency);C(g.length===t.length&&g.every(x=>x>=0&&x<=1500)&&t.every(x=>x>=-40&&x<=100)&&P>=0&&P<=1e6&&k>=-.02&&k<=0&&eta>0&&eta<=1);const dc=g.map((x,i)=>P*x/1000*Math.max(0,1+k*(t[i]-25))),ac=dc.map(x=>x*eta);out={dc_kw:dc,ac_kw:ac,peak_ac_kw:Math.max(...ac)}}
 else if(route==='physics.battery_energy_balance'){const v=vec(a.net_power_kw,128);let[dt,cap,e,pc,pd,ec,ed]=P04_WAVE10_FIELDS[route].slice(1).map(k=>num(a[k]));C(dt>0&&dt<=24&&cap>0&&cap<=1e9&&e>=0&&e<=cap&&pc>=0&&pc<=1e9&&pd>=0&&pd<=1e9&&ec>0&&ec<=1&&ed>0&&ed<=1&&v.every(x=>Math.abs(x)<=1e9));const states=[e],charge=[],discharge=[],spill=[],unmet=[],loss=[];for(const x of v){let ci,di,sp,un,lo,newE;if(x>=0){ci=Math.min(x*dt,pc*dt,Math.max(0,cap-e)/ec);di=0;sp=x*dt-ci;un=0;newE=Math.min(cap,Math.max(0,e+ci*ec));lo=ci-ci*ec}else{ci=0;di=Math.min(-x*dt,pd*dt,e*ed);sp=0;un=-x*dt-di;newE=Math.min(cap,Math.max(0,e-di/ed));lo=di/ed-di}charge.push(ci);discharge.push(di);spill.push(sp);unmet.push(un);loss.push(lo);e=newE;states.push(e)}out={state_kwh:states,charge_input_kwh:charge,discharge_output_kwh:discharge,spilled_kwh:spill,unmet_kwh:unmet,loss_kwh:loss,final_kwh:e,total_unmet_kwh:sum(unmet),total_spilled_kwh:sum(spill)}}
 else if(route==='physics.pump_operating_point'){const q=vec(a.flow_m3_s,128,2),p=vec(a.pump_head_m,128,2),s=vec(a.system_head_m,128,2),n=q.length,rho=num(a.density_kg_m3),eta=num(a.efficiency);C(p.length===n&&s.length===n&&q.every(x=>x>=0&&x<=1000)&&p.concat(s).every(x=>x>=0&&x<=1e5)&&q.every((x,i)=>!i||x>q[i-1]&&p[i]<p[i-1]&&s[i]>s[i-1])&&rho>=500&&rho<=1500&&eta>0&&eta<=1);const d=p.map((x,i)=>x-s[i]);C(d[0]>=0&&d.at(-1)<=0);const i=d.findIndex((x,i)=>i<n-1&&x>=0&&d[i+1]<=0),t=d[i]/(d[i]-d[i+1]),flow=q[i]+t*(q[i+1]-q[i]),head=p[i]+t*(p[i+1]-p[i]),power=rho*9.80665*flow*head;out={flow_m3_s:flow,head_m:head,hydraulic_power_w:power,input_power_w:power/eta,interval:[i,i+1]}}
 else if(route==='signal.psd_band_power'){const f=vec(a.frequency),p=vec(a.psd),lo=num(a.band_low),hi=num(a.band_high);C(f.length===p.length&&f.length>=2&&f.concat(p).every(x=>x>=0)&&f.every((x,i)=>!i||x>f[i-1])&&f[0]<=lo&&lo<hi&&hi<=f.at(-1));let power=0,total=0;for(let i=0;i<f.length-1;i++){const l=Math.max(lo,f[i]),u=Math.min(hi,f[i+1]),dx=f[i+1]-f[i];total+=dx*(p[i]+p[i+1])/2;if(u>l){const slope=(p[i+1]-p[i])/dx,a0=p[i]+slope*(l-f[i]),a1=p[i]+slope*(u-f[i]);power+=(u-l)*(a0+a1)/2}}power=Math.max(0,power);out={band_power:power,band_rms:Math.sqrt(power),total_power:total,fraction_of_total:total?power/total:null}}
 else if(route==='geometry.mesh_affine_transform'){const v=mat(a.vertices),m=mat(a.matrix,true),o=vec(a.offset,3,3);C(v[0].length===3&&m.length===3);const det=dot(m[0],cross(m[1],m[2])),scale=Math.max(...m.flat().map(Math.abs));C(scale>0&&Math.abs(det)>1e-12*scale**3);const pts=v.map(p=>m.map((r,i)=>dot(r,p)+o[i]));out={vertices:pts,determinant:det,volume_scale:Math.abs(det),orientation_reversed:det<0,min:range(3).map(i=>Math.min(...pts.map(r=>r[i]))),max:range(3).map(i=>Math.max(...pts.map(r=>r[i])))}}
 else if(route==='geometry.mesh_vertex_normals'){const v=mat(a.vertices),n=v.length;let f=a.faces;C(v[0].length===3&&n>=3&&n<=64&&Array.isArray(f)&&f.length>=1&&f.length<=128&&f.every(x=>Array.isArray(x)&&x.length===3));f=f.map(x=>x.map(i=>integer(i,0,n-1)));C(f.every(x=>new Set(x).size===3)&&new Set(f.map(x=>[...x].sort((a,b)=>a-b).join(','))).size===f.length);const normals=v.map(()=>[0,0,0]),mag=Array(n).fill(0),areas=[],face_norm=[];for(const[i,j,k]of f){const u=sub(v[j],v[i]),w=sub(v[k],v[i]),c=cross(u,w),length=Math.hypot(...c);C(length>1e-12*Math.hypot(...u)*Math.hypot(...w));areas.push(length/2);face_norm.push(c.map(x=>x/length));for(const z of[i,j,k]){normals[z]=normals[z].map((x,i)=>x+c[i]);mag[z]+=length}}for(let i=0;i<normals.length;i++){const length=Math.hypot(...normals[i]);C(mag[i]>0&&length>1e-12*mag[i]);normals[i]=normals[i].map(x=>x/length)}out={vertex_normals:normals,face_normals:face_norm,face_areas:areas}}
 else throw Error('Unknown engineering route');JSON.stringify(out,(_,v)=>{C(typeof v!=='number'||Number.isFinite(v),'Nonfinite result');return v});return out;
}

const P04_WAVE9_ROUTES={
 'signal.design_lowpass_fir':'Design a normalized Hamming-windowed low-pass FIR for bounded sampling rates and odd taps.',
 'signal.biquad_filter':'Apply a stable second-order digital filter to supplied samples with zero initial state.',
 'physics.psychrometric_properties':'Approximate moist-air dew point, vapor pressure, humidity ratio and enthalpy from temperature, RH fraction and pressure.',
 'physics.heat_exchanger_ntu':'Counterflow heat-exchanger effectiveness and outlet temperatures from capacity rates and UA.',
 'physics.thermal_zone_profile':'Exact piecewise-constant lumped thermal RC profile with temperature and energy balance.',
 'physics.energy_meter_profile':'Trapezoidal interval energy and peak-sample/average power from irregular measured kW timestamps.',
 'physics.water_pipe_loss':'Estimate straight water-pipe friction head and pressure loss; laminar or bounded turbulent, not transition.',
 'geometry.closed_mesh_metrics':'Closed consistently oriented connected triangular mesh volume, surface and centroid; no self-intersection test.'
};
const P04_WAVE9_FIELDS={'signal.design_lowpass_fir':['taps','cutoff_hz','sampling_rate'],'signal.biquad_filter':['values','numerator','denominator'],'physics.psychrometric_properties':['temperature_c','relative_humidity','pressure_kpa'],'physics.heat_exchanger_ntu':['hot_in_c','cold_in_c','hot_capacity_w_k','cold_capacity_w_k','ua_w_k'],'physics.thermal_zone_profile':['initial_c','outside_c','heat_w','resistance_k_w','capacity_j_k','step_seconds'],'physics.energy_meter_profile':['hours','power_kw'],'physics.water_pipe_loss':['length_m','diameter_m','flow_m3_s','roughness_m','density_kg_m3','dynamic_viscosity_pa_s'],'geometry.closed_mesh_metrics':['vertices','faces']};
Object.assign(GALAXY_ROUTES,P04_WAVE9_ROUTES);Object.assign(GALAXY_FIELDS,P04_WAVE9_FIELDS);
function p04Wave9(route,a){
 const C=(v,m='Invalid engineering input')=>{if(!v)throw Error(m)},num=v=>{C(typeof v==='number'&&Number.isFinite(v)&&Math.abs(v)<=1e12);return v},vec=(v,n=256,min=1)=>{C(Array.isArray(v)&&v.length>=min&&v.length<=n);return v.map(num)},mat=(v)=>{C(Array.isArray(v)&&v.length>=1&&v.length<=64);let m=v.map(r=>vec(r,24));C(m.every(r=>r.length===m[0].length));return m},sum=v=>v.reduce((s,x)=>s+x,0),dot=(a,b)=>sum(a.map((x,i)=>x*b[i])),range=n=>Array.from({length:n},(_,i)=>i),integer=(v,l,h)=>{num(v);C(Number.isInteger(v)&&v>=l&&v<=h);return v},cross=(u,v)=>[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];let out;
 if(route==='signal.design_lowpass_fir'){const n=integer(a.taps,3,127),fc=num(a.cutoff_hz),fs=num(a.sampling_rate);C(n%2===1&&fs>0&&fs<=1e9&&fc>0&&fc<fs/2);const f=2*fc/fs,mid=(n-1)/2,h=range(n).map(k=>(k===mid?f:Math.sin(Math.PI*f*(k-mid))/(Math.PI*(k-mid)))*(.54-.46*Math.cos(2*Math.PI*k/(n-1)))),gain=sum(h);C(gain>0);out={coefficients:h.map(v=>v/gain),delay_samples:mid,cutoff_hz:fc,sampling_rate:fs}}
 else if(route==='signal.biquad_filter'){const x=vec(a.values),c=vec(a.denominator,3,3);let b=vec(a.numerator,3,3);C(c[0]!==0);b=b.map(v=>v/c[0]);const p=c[1]/c[0],q=c[2]/c[0];C(Math.abs(q)<1-1e-10&&1+p+q>1e-10&&1-p+q>1e-10);const y=[];for(let i=0;i<x.length;i++)y.push(b[0]*x[i]+(i>=1?b[1]*x[i-1]-p*y[i-1]:0)+(i>=2?b[2]*x[i-2]-q*y[i-2]:0));out={values:y}}
 else if(route==='physics.psychrometric_properties'){const t=num(a.temperature_c),rh=num(a.relative_humidity),p=num(a.pressure_kpa);C(t>=-20&&t<=60&&rh>0&&rh<=1&&p>=60&&p<=110);const sat=.61094*Math.exp(17.625*t/(t+243.04)),v=rh*sat;C(v<p);const g=Math.log(v/.61094),dew=243.04*g/(17.625-g),w=.62198*v/(p-v);out={saturation_vapor_pressure_kpa:sat,vapor_pressure_kpa:v,dew_point_c:dew,humidity_ratio_kg_kg:w,enthalpy_kj_kg_dry_air:1.006*t+w*(2501+1.86*t)}}
 else if(route==='physics.heat_exchanger_ntu'){const [th,tc,hh,hc,ua]=P04_WAVE9_FIELDS[route].map(k=>num(a[k]));C(tc>=-100&&tc<=th&&th<=200&&hh>0&&hc>0&&ua>=0);const lo=Math.min(hh,hc),hi=Math.max(hh,hc),cr=lo/hi,ntu=ua/lo;let eff;if(1-cr<1e-10)eff=ntu/(1+ntu);else{const z=-Math.expm1(-ntu*(1-cr));eff=z/((1-cr)+cr*z)}const q=eff*lo*(th-tc);out={effectiveness:eff,heat_w:q,hot_out_c:th-q/hh,cold_out_c:tc+q/hc,ntu}}
 else if(route==='physics.thermal_zone_profile'){let x=num(a.initial_c);const outs=vec(a.outside_c,128),heats=vec(a.heat_w,128),R=num(a.resistance_k_w),cap=num(a.capacity_j_k),h=num(a.step_seconds);C(x>=-100&&x<=200&&outs.length===heats.length&&outs.every(v=>v>=-100&&v<=200)&&R>0&&R<=1000&&cap>0&&cap<=1e12&&h>0&&h<=86400&&R*cap>0);const k=-Math.expm1(-h/(R*cap)),states=[x],storage=[],external=[],energy=[];for(let i=0;i<outs.length;i++){const y=x+(outs[i]+R*heats[i]-x)*k,d=cap*(y-x)/3600000,w=heats[i]*h/3600000;storage.push(d);external.push(d-w);energy.push(w);x=y;states.push(x)}out={temperatures_c:states,input_energy_kwh:energy,storage_change_kwh:storage,envelope_energy_kwh:external,final_c:x,total_input_kwh:sum(energy)}}
 else if(route==='physics.energy_meter_profile'){const hours=vec(a.hours),p=vec(a.power_kw),n=hours.length;C(n===p.length&&n>=2&&p.every(x=>x>=0&&x<=1e9));const h=hours.slice(1).map((x,i)=>x-hours[i]);C(h.every(x=>x>0)&&sum(h)<=8784);const e=h.map((x,i)=>x*(p[i]+p[i+1])/2),total=sum(e);out={interval_energy_kwh:e,total_kwh:total,duration_hours:sum(h),average_kw:total/sum(h),sample_peak_kw:Math.max(...p)}}
 else if(route==='physics.water_pipe_loss'){const [L,D,Q,k,rho,mu]=P04_WAVE9_FIELDS[route].map(x=>num(a[x]));C(L>0&&L<=1e6&&D>=1e-4&&D<=100&&Q>=0&&Q<=1000&&k>=0&&k<D/10&&rho>=500&&rho<=1500&&mu>=1e-5&&mu<=1);const v=Q/(Math.PI*D*D/4),Re=rho*v*D/mu;let f,regime;if(Re===0){f=0;regime='zero'}else if(Re<=2300){f=64/Re;regime='laminar'}else{C(Re>=4000&&Re<=1e8);f=.25/Math.log10(k/(3.7*D)+5.74/Re**.9)**2;regime='turbulent_approx'}const dp=f*(L/D)*rho*v*v/2;out={velocity_m_s:v,reynolds:Re,darcy_factor:f,pressure_loss_pa:dp,head_loss_m:dp/(rho*9.80665),regime}}
 else if(route==='geometry.closed_mesh_metrics'){const v=mat(a.vertices),n=v.length;let faces=a.faces;C(n>=4&&n<=64&&v[0].length===3&&Array.isArray(faces)&&faces.length>=4&&faces.length<=128&&faces.every(f=>Array.isArray(f)&&f.length===3));faces=faces.map(f=>f.map(i=>integer(i,0,n-1)));C(faces.every(f=>new Set(f).size===3)&&new Set(faces.map(f=>[...f].sort((a,b)=>a-b).join(','))).size===faces.length);const sub=(a,b)=>a.map((x,i)=>x-b[i]),ref=v[0],p=v.map(x=>sub(x,ref)),scale=Math.max(...p.map(x=>Math.hypot(...x)));C(scale>0);const edges=new Map(),areas=[],vol=[],cent=[];
 for(let k=0;k<faces.length;k++){const [i,j,l]=faces[k],area=Math.hypot(...cross(sub(p[j],p[i]),sub(p[l],p[i])))/2;C(area>1e-12*scale*scale);areas.push(area);for(const[x,y]of [[i,j],[j,l],[l,i]]){const key=Math.min(x,y)+','+Math.max(x,y);if(!edges.has(key))edges.set(key,[]);edges.get(key).push([x,y,k])}vol.push(dot(p[i],cross(p[j],p[l]))/6);cent.push(range(3).map(d=>(p[i][d]+p[j][d]+p[l][d])/4))}
 C(new Set(faces.flat()).size===n&&[...edges.values()].every(e=>e.length===2&&e[0][0]===e[1][1]&&e[0][1]===e[1][0]));const adj=faces.map(()=>new Set());for(const e of edges.values()){const i=e[0][2],j=e[1][2];adj[i].add(j);adj[j].add(i)}const q=[0],seen=new Set(q);for(const i of q)for(const j of adj[i])if(!seen.has(j)){seen.add(j);q.push(j)}C(seen.size===faces.length);const V=sum(vol);C(Math.abs(V)>1e-12*scale**3);out={volume:Math.abs(V),surface_area:sum(areas),centroid:range(3).map(d=>ref[d]+sum(vol.map((w,i)=>w*cent[i][d]))/V),faces:faces.length,orientation:V>0?'outward':'inward',topology:'closed_edge_manifold_connected; self_intersections_not_tested'}}
 else throw Error('Unknown engineering route');JSON.stringify(out,(_,v)=>{C(typeof v!=='number'||Number.isFinite(v),'Nonfinite result');return v});return out;
}

const P04_WAVE8_ROUTES={
 'linear.orthogonal_project':'Orthogonal projection onto the column span of a supplied full-rank basis, with residual.',
 'linear.cyclic_tridiagonal_solve':'Solve bounded cyclic tridiagonal system with explicit corner coefficients and residual.',
 'numerics.gauss_legendre_rule':'Generate Gauss-Legendre nodes and weights on [-1,1] for order one through 32.',
 'numerics.legendre_series':'Evaluate a supplied Legendre polynomial series on [-1,1].',
 'numerics.ode_backward_euler_linear':'Fixed-step implicit backward Euler of a supplied affine linear ODE, with stable pivot refusal.',
 'signal.phase_unwrap':'Unwrap radians by removing jumps exceeding pi, preserving pi ties.',
 'signal.fir_decimate':'Apply supplied causal FIR with zero initial state then integer decimation, returning sample indices.',
 'signal.fir_group_delay':'Group delay in samples of supplied FIR at radians/sample; refuse response zeros.',
 'geometry.quaternion_slerp':'Shortest-arc spherical interpolation of scalar-first quaternions.',
 'geometry.tetrahedron_metrics':'Tetrahedron volume, individual face areas, surface area and centroid.'
};
const P04_WAVE8_FIELDS={'linear.orthogonal_project':['basis','vector'],'linear.cyclic_tridiagonal_solve':['lower','diagonal','upper','corner_upper','corner_lower','rhs'],'numerics.gauss_legendre_rule':['order'],'numerics.legendre_series':['coefficients','points'],'numerics.ode_backward_euler_linear':['matrix','offset','initial','step','steps'],'signal.phase_unwrap':['radians'],'signal.fir_decimate':['values','coefficients','factor'],'signal.fir_group_delay':['coefficients','radians'],'geometry.quaternion_slerp':['first','second','fractions'],'geometry.tetrahedron_metrics':['vertices']};
Object.assign(GALAXY_ROUTES,P04_WAVE8_ROUTES);Object.assign(GALAXY_FIELDS,P04_WAVE8_FIELDS);
function p04Wave8(route,a){
 const C=(v,m='Invalid scientific input')=>{if(!v)throw Error(m)},num=v=>{C(typeof v==='number'&&Number.isFinite(v)&&Math.abs(v)<=1e12);return v},vec=(v,n=256,min=1)=>{C(Array.isArray(v)&&v.length>=min&&v.length<=n);return v.map(num)},mat=(v,sq=false)=>{C(Array.isArray(v)&&v.length>=1&&v.length<=64);let m=v.map(r=>vec(r,24));C(m.every(r=>r.length===m[0].length)&&(!sq||m.length===m[0].length));return m},sum=v=>v.reduce((s,x)=>s+x,0),dot=(a,b)=>sum(a.map((x,i)=>x*b[i])),range=n=>Array.from({length:n},(_,i)=>i),integer=(v,l,h)=>{num(v);C(Number.isInteger(v)&&v>=l&&v<=h);return v},cross=(u,v)=>[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];let out;
 function solve(m,b){const n=m.length,q=m.map((r,i)=>r.concat(b[i])),scale=Math.max(...m.flat().map(Math.abs));C(scale>0);for(let k=0;k<n;k++){let i=k;for(let j=k+1;j<n;j++)if(Math.abs(q[j][k])>Math.abs(q[i][k]))i=j;C(Math.abs(q[i][k])>1e-12*scale);[q[i],q[k]]=[q[k],q[i]];for(i=k+1;i<n;i++){const f=q[i][k]/q[k][k];for(let j=k+1;j<=n;j++)q[i][j]-=f*q[k][j]}}let x=Array(n).fill(0);for(let i=n-1;i>=0;i--)x[i]=(q[i][n]-dot(q[i].slice(i+1,n),x.slice(i+1)))/q[i][i];return x}
 function legendre(n,x){let a=1,b=x;if(n===0)return [1,0];for(let k=2;k<=n;k++)[a,b]=[b,((2*k-1)*x*b-(k-1)*a)/k];return [b,a]}
 if(route==='linear.orthogonal_project'){const m=mat(a.basis),v=vec(a.vector,64),r=m.length,n=m[0].length,scale=Math.max(...m.flat().map(Math.abs));C(v.length===r&&r>=n&&scale>0);const q=range(r).map(()=>Array(n).fill(0));for(let j=0;j<n;j++){let z=m.map(row=>row[j]);for(let pass=0;pass<2;pass++)for(let i=0;i<j;i++){const d=sum(q.map((row,k)=>row[i]*z[k]));z=z.map((v,k)=>v-d*q[k][i])}const norm=Math.hypot(...z);C(norm>1e-12*scale);for(let k=0;k<r;k++)q[k][j]=z[k]/norm}const coef=range(n).map(j=>dot(q.map(row=>row[j]),v)),p=q.map(row=>dot(row,coef)),res=v.map((x,i)=>x-p[i]);out={projection:p,residual:res,residual_l2:Math.hypot(...res)}}
 else if(route==='linear.cyclic_tridiagonal_solve'){const d=vec(a.diagonal,24,3),n=d.length,l=vec(a.lower,23,2),u=vec(a.upper,23,2),b=vec(a.rhs,24,3),cu=num(a.corner_upper),cl=num(a.corner_lower);C(l.length===n-1&&u.length===n-1&&b.length===n);const m=range(n).map(i=>range(n).map(j=>i===j?d[i]:i===j+1?l[j]:j===i+1?u[i]:i===0&&j===n-1?cu:j===0&&i===n-1?cl:0)),x=solve(m,b);out={solution:x,residual_l2:Math.hypot(...m.map((row,i)=>dot(row,x)-b[i]))}}
 else if(route==='numerics.gauss_legendre_rule'){const n=integer(a.order,1,32),nodes=[];for(let i=0;i<Math.ceil(n/2);i++){let x=Math.cos(Math.PI*(i+.75)/(n+.5)),ok=false;for(let j=0;j<32;j++){const[v,p]=legendre(n,x),d=n*(p-x*v)/(1-x*x),dx=v/d;x-=dx;if(Math.abs(dx)<=1e-15){ok=true;break}}C(ok);if(2*i+1===n)x=0;const[v,p]=legendre(n,x),d=n*(p-x*v)/(1-x*x),w=2/((1-x*x)*d*d);nodes.push([x,w]);if(2*i+1!==n)nodes.push([-x,w])}nodes.sort((a,b)=>a[0]-b[0]);out={nodes:nodes.map(x=>x[0]),weights:nodes.map(x=>x[1])}}
 else if(route==='numerics.legendre_series'){const c=vec(a.coefficients,65),p=vec(a.points);C(p.every(x=>x>=-1&&x<=1));out={values:p.map(x=>{let v=c[0],prev=1,cur=x;if(c.length>1)v+=c[1]*x;for(let k=2;k<c.length;k++){[prev,cur]=[cur,((2*k-1)*x*cur-(k-1)*prev)/k];v+=c[k]*cur}return v})}}
 else if(route==='numerics.ode_backward_euler_linear'){const m=mat(a.matrix,true),n=m.length,b=vec(a.offset,12),h=num(a.step),steps=integer(a.steps,1,128);let x=vec(a.initial,12);C(n<=12&&h>0&&h<=10&&b.length===n&&x.length===n);const M=m.map((r,i)=>r.map((v,j)=>Number(i===j)-h*v)),states=[x.slice()];for(let i=0;i<steps;i++){x=solve(M,x.map((v,j)=>v+h*b[j]));states.push(x.slice())}out={states,final:x}}
 else if(route==='signal.phase_unwrap'){const v=vec(a.radians);C(v.every(x=>Math.abs(x)<=1e6));const radians=[v[0]],period=2*Math.PI;let offset=0;for(let i=1;i<v.length;i++){const d=v[i]-v[i-1];let wrapped=(d+Math.PI)%period;if(wrapped<0)wrapped+=period;wrapped-=Math.PI;if(wrapped===-Math.PI&&d>0)wrapped=Math.PI;if(Math.abs(d)>=Math.PI)offset+=wrapped-d;radians.push(v[i]+offset)}out={radians}}
 else if(route==='signal.fir_decimate'){const v=vec(a.values),c=vec(a.coefficients,128),factor=integer(a.factor,1,128),indices=[];for(let i=0;i<v.length;i+=factor)indices.push(i);out={values:indices.map(i=>sum(c.slice(0,i+1).map((x,k)=>x*v[i-k]))),indices}}
 else if(route==='signal.fir_group_delay'){const c=vec(a.coefficients,128),p=vec(a.radians),norm=sum(c.map(Math.abs));C(norm>0&&p.every(v=>v>=0&&v<=Math.PI));out={samples:p.map(x=>{const re=sum(c.map((v,k)=>v*Math.cos(k*x))),im=-sum(c.map((v,k)=>v*Math.sin(k*x))),dr=sum(c.map((v,k)=>k*v*Math.cos(k*x))),di=-sum(c.map((v,k)=>k*v*Math.sin(k*x))),mag=Math.hypot(re,im);C(mag>1e-10*norm);return (re/mag)*(dr/mag)+(im/mag)*(di/mag)})}}
 else if(route==='geometry.quaternion_slerp'){let x=vec(a.first,4,4),y=vec(a.second,4,4);const p=vec(a.fractions),nx=Math.hypot(...x),ny=Math.hypot(...y);C(nx>0&&ny>0&&p.every(v=>v>=0&&v<=1));x=x.map(v=>v/nx);y=y.map(v=>v/ny);let d=dot(x,y);if(d<0){y=y.map(v=>-v);d=-d}d=Math.max(-1,Math.min(1,d));const theta=Math.acos(d),s=Math.sin(theta);out={quaternions:p.map(t=>{const z=t===0?x.slice():t===1?y.slice():s<1e-6?x.map((u,i)=>(1-t)*u+t*y[i]):x.map((u,i)=>(Math.sin((1-t)*theta)*u+Math.sin(t*theta)*y[i])/s);const norm=Math.hypot(...z);return z.map(v=>v/norm)})}}
 else if(route==='geometry.tetrahedron_metrics'){const v=mat(a.vertices);C(v.length===4&&v[0].length===3);const sub=(p,q)=>p.map((x,i)=>x-q[i]),[u,w,z]=v.slice(1).map(p=>sub(p,v[0])),area=[[0,1,2],[0,1,3],[0,2,3],[1,2,3]].map(([i,j,k])=>Math.hypot(...cross(sub(v[j],v[i]),sub(v[k],v[i])))/2);out={volume:Math.abs(dot(u,cross(w,z)))/6,face_areas:area,surface_area:sum(area),centroid:range(3).map(j=>sum(v.map(r=>r[j]))/4)}}
 else throw Error('Unknown scientific route');JSON.stringify(out,(_,v)=>{C(typeof v!=='number'||Number.isFinite(v),'Nonfinite result');return v});return out;
}

const P04_WAVE7_ROUTES={
 'linear.jacobi_solve':'Bounded Jacobi iteration for a strictly diagonally dominant real system; explicit convergence status.',
 'linear.schur_complement':'Compute C minus B transpose A inverse B for supplied bounded blocks.',
 'linear.cholesky_rank1':'Rank-one update or downdate of a lower Cholesky factor; refuse unstable/nonpositive result.',
 'numerics.pade_series':'Padé numerator and denominator from ascending Taylor coefficients, bounded degrees.',
 'numerics.natural_spline_integral':'Integrate natural cubic spline on ordered samples, including each interval integral.',
 'signal.savitzky_golay':'Interior Savitzky-Golay smoothing or derivative with explicit offset and sample spacing.',
 'signal.welch_psd':'One-sided Welch power spectral density with periodic Hann window, per-segment mean removal and overlap.',
 'geometry.triangle_barycentric':'Barycentric coordinates of a planar point relative to a nondegenerate triangle.',
 'geometry.quaternion_rotate':'Rotate a three-dimensional vector using a normalized scalar-first quaternion.',
 'geometry.aabb_overlap':'Intersection and area/volume of two axis-aligned closed boxes in 2D or 3D.'
};
const P04_WAVE7_FIELDS={'linear.jacobi_solve':['matrix','rhs','initial','iterations','tolerance'],'linear.schur_complement':['leading','cross','trailing'],'linear.cholesky_rank1':['lower','vector','direction'],'numerics.pade_series':['coefficients','numerator_degree','denominator_degree'],'numerics.natural_spline_integral':['knots','values'],'signal.savitzky_golay':['values','window','degree','derivative','spacing'],'signal.welch_psd':['values','sampling_rate','segment_length','overlap'],'geometry.triangle_barycentric':['vertices','point'],'geometry.quaternion_rotate':['quaternion','vector'],'geometry.aabb_overlap':['first_min','first_max','second_min','second_max']};
Object.assign(GALAXY_ROUTES,P04_WAVE7_ROUTES);Object.assign(GALAXY_FIELDS,P04_WAVE7_FIELDS);
function p04Wave7(route,a){
 const C=(v,m='Invalid scientific input')=>{if(!v)throw Error(m)},num=v=>{C(typeof v==='number'&&Number.isFinite(v)&&Math.abs(v)<=1e12);return v},vec=(v,n=256,min=1)=>{C(Array.isArray(v)&&v.length>=min&&v.length<=n);return v.map(num)},mat=(v,sq=false)=>{C(Array.isArray(v)&&v.length>=1&&v.length<=64);let m=v.map(r=>vec(r,24));C(m.every(r=>r.length===m[0].length)&&(!sq||m.length===m[0].length));return m},sum=v=>v.reduce((s,x)=>s+x,0),dot=(a,b)=>sum(a.map((x,i)=>x*b[i])),range=n=>Array.from({length:n},(_,i)=>i),integer=(v,l,h)=>{num(v);C(Number.isInteger(v)&&v>=l&&v<=h);return v};let out;
 function solve(m,b){const n=m.length,q=m.map((r,i)=>r.concat(b[i])),scale=Math.max(...m.flat().map(Math.abs));C(scale>0);for(let k=0;k<n;k++){let i=k;for(let j=k+1;j<n;j++)if(Math.abs(q[j][k])>Math.abs(q[i][k]))i=j;C(Math.abs(q[i][k])>1e-12*scale);[q[i],q[k]]=[q[k],q[i]];for(i=k+1;i<n;i++){const f=q[i][k]/q[k][k];for(let j=k+1;j<=n;j++)q[i][j]-=f*q[k][j]}}let x=Array(n).fill(0);for(let i=n-1;i>=0;i--)x[i]=(q[i][n]-dot(q[i].slice(i+1,n),x.slice(i+1)))/q[i][i];return x}
 if(route==='linear.jacobi_solve'){const m=mat(a.matrix,true),n=m.length,b=vec(a.rhs,24),k=integer(a.iterations,1,256),tol=num(a.tolerance);let x=vec(a.initial,24);C(b.length===n&&x.length===n&&tol>0&&tol<=1&&m.every((r,i)=>Math.abs(r[i])>sum(r.map((v,j)=>i===j?0:Math.abs(v)))));const scale=Math.max(1,Math.hypot(...b));let res=Math.hypot(...m.map((r,i)=>dot(r,x)-b[i])),count=0;while(count<k&&res>tol*scale){x=m.map((r,i)=>(b[i]-sum(r.map((v,j)=>i===j?0:v*x[j])))/r[i]);count++;res=Math.hypot(...m.map((r,i)=>dot(r,x)-b[i]))}out={solution:x,iterations:count,converged:res<=tol*scale,residual_l2:res}}
 else if(route==='linear.schur_complement'){const m=mat(a.leading,true),b=mat(a.cross),c=mat(a.trailing,true),i=m.length,j=c.length;C(b.length===i&&b[0].length===j&&i<=12&&j<=12);const z=range(j).map(k=>solve(m,b.map(r=>r[k])));out={matrix:c.map((r,p)=>r.map((v,q)=>v-dot(b.map(row=>row[p]),z[q])))}}
 else if(route==='linear.cholesky_rank1'){const l=mat(a.lower,true),v=vec(a.vector,24),n=l.length,dir=a.direction;C(v.length===n&&['update','downdate'].includes(dir)&&l.every((r,i)=>r[i]>0&&r.slice(i+1).every(x=>x===0)));const sign=dir==='update'?1:-1,m=l.map((r,i)=>l.map((s,j)=>dot(r,s)+sign*v[i]*v[j])),scale=Math.max(...m.flat().map(Math.abs)),z=range(n).map(()=>Array(n).fill(0));for(let i=0;i<n;i++)for(let j=0;j<=i;j++){const r=m[i][j]-sum(range(j).map(k=>z[i][k]*z[j][k]));if(i===j){C(r>1e-12*scale);z[i][j]=Math.sqrt(r)}else z[i][j]=r/z[j][j]}out={lower:z}}
 else if(route==='numerics.pade_series'){const c=vec(a.coefficients,17),m=integer(a.numerator_degree,0,8),n=integer(a.denominator_degree,0,8);C(c.length===m+n+1);const q=[1,...(n?solve(range(n).map(i=>range(n).map(j=>c[m+i-j]??0)),range(n).map(i=>-c[m+1+i])):[])];out={numerator:range(m+1).map(k=>sum(range(Math.min(k,n)+1).map(j=>q[j]*c[k-j]))),denominator:q}}
 else if(route==='numerics.natural_spline_integral'){const x=vec(a.knots,65,2),y=vec(a.values,65,2),n=x.length;C(y.length===n);const h=x.slice(1).map((v,i)=>v-x[i]);C(h.every((v,i)=>v>0&&v>1e-12*Math.max(Math.abs(x[i]),Math.abs(x[i+1]))));const d=range(n-2).map(k=>2*(h[k]+h[k+1])),rhs=range(n-2).map(k=>6*((y[k+2]-y[k+1])/h[k+1]-(y[k+1]-y[k])/h[k]));for(let k=1;k<n-2;k++){const f=h[k]/d[k-1];d[k]-=f*h[k];rhs[k]-=f*rhs[k-1]}const z=Array(n).fill(0);for(let k=n-3;k>=0;k--)z[k+1]=(rhs[k]-(k<n-3?h[k+1]*z[k+2]:0))/d[k];const pieces=h.map((v,i)=>v*(y[i]+y[i+1])/2-v**3*(z[i]+z[i+1])/24);out={integral:sum(pieces),interval_integrals:pieces}}
 else if(route==='signal.savitzky_golay'){const x=vec(a.values),w=integer(a.window,3,31),p=integer(a.degree,0,5),d=integer(a.derivative,0,p),spacing=num(a.spacing);C(w%2===1&&p<w&&w<=x.length&&spacing>0);const half=(w-1)/2,t=range(w).map(i=>(i-half)/half),V=t.map(v=>range(p+1).map(j=>v**j)),M=range(p+1).map(i=>range(p+1).map(j=>sum(V.map(v=>v[i]*v[j])))),rhs=Array(p+1).fill(0);let f=1;for(let i=2;i<=d;i++)f*=i;rhs[d]=f/(half*spacing)**d;const coef=solve(M,rhs),weights=V.map(r=>dot(r,coef));out={values:range(x.length-w+1).map(i=>dot(x.slice(i,i+w),weights)),offset:half}}
 else if(route==='signal.welch_psd'){const x=vec(a.values),fs=num(a.sampling_rate),n=integer(a.segment_length,4,128),overlap=integer(a.overlap,0,n-1);C(fs>0&&n<=x.length);const w=range(n).map(i=>.5-.5*Math.cos(2*Math.PI*i/n)),scale=fs*dot(w,w),p=Array(Math.floor(n/2)+1).fill(0);let count=0;for(let i=0;i+n<=x.length;i+=n-overlap){const y=x.slice(i,i+n),mean=sum(y)/n,z=y.map((v,j)=>(v-mean)*w[j]);for(let k=0;k<p.length;k++){const real=sum(z.map((v,j)=>v*Math.cos(2*Math.PI*k*j/n))),imag=sum(z.map((v,j)=>v*Math.sin(2*Math.PI*k*j/n)));p[k]+=(real*real+imag*imag)/scale*(k===0||2*k===n?1:2)}count++}out={frequency:range(p.length).map(k=>fs*k/n),psd:p.map(v=>v/count),segments:count}}
 else if(route==='geometry.triangle_barycentric'){const v=mat(a.vertices),p=vec(a.point,2,2);C(v.length===3&&v[0].length===2);const u=v[1].map((x,i)=>x-v[0][i]),w=v[2].map((x,i)=>x-v[0][i]),z=p.map((x,i)=>x-v[0][i]),det=u[0]*w[1]-u[1]*w[0];C(Math.abs(det)>1e-12*Math.hypot(...u)*Math.hypot(...w));const b=(z[0]*w[1]-z[1]*w[0])/det,c=(u[0]*z[1]-u[1]*z[0])/det;out={weights:[1-b-c,b,c]}}
 else if(route==='geometry.quaternion_rotate'){const q=vec(a.quaternion,4,4),v=vec(a.vector,3,3),norm=Math.hypot(...q);C(norm>0);const [w,...u]=q.map(x=>x/norm),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],t=cross(u,v).map(x=>2*x),z=cross(u,t);out={vector:v.map((x,i)=>x+w*t[i]+z[i])}}
 else if(route==='geometry.aabb_overlap'){const [p,q,u,v]=P04_WAVE7_FIELDS[route].map(k=>vec(a[k],3,2)),n=p.length;C(q.length===n&&u.length===n&&v.length===n&&p.every((x,i)=>x<=q[i]&&u[i]<=v[i]));const lo=p.map((x,i)=>Math.max(x,u[i])),hi=q.map((x,i)=>Math.min(x,v[i])),intersects=lo.every((x,i)=>x<=hi[i]);out={intersects,intersection_min:intersects?lo:null,intersection_max:intersects?hi:null,measure:intersects?hi.reduce((z,x,i)=>z*(x-lo[i]),1):0}}
 else throw Error('Unknown scientific route');
 JSON.stringify(out,(_,v)=>{C(typeof v!=='number'||Number.isFinite(v),'Nonfinite result');return v});return out;
}

const P04_WAVE6_ROUTES={
 'linear.ldlt_factor':'Unpivoted LDL transpose factorization for stable symmetric positive definite matrices.',
 'linear.sylvester_solve':'Solve AX+XB=C for bounded real matrices, with residual and singularity refusal.',
 'linear.householder_reflect':'Reflect a vector through an origin hyperplane with supplied nonzero normal.',
 'numerics.polynomial_compose':'Compose two ascending-coefficient polynomials with output degree at most 64.',
 'numerics.newton_divided_differences':'Newton divided-difference coefficients and interpolation inside ordered knots.',
 'signal.fir_frequency_response':'Real, imaginary and magnitude of supplied finite impulse response at radians/sample.',
 'geometry.circle_from_points':'Circumcircle of three noncollinear two-dimensional points.',
 'geometry.segment_intersection':'Intersection of two nondegenerate planar segments, refusing collinear and unresolved near-parallel cases.',
 'geometry.project_plane':'Orthogonal projection of a point onto a three-dimensional plane and signed distance.',
 'linear.gershgorin_disks':'Gershgorin disk centers/radii and real-part bounds for a real square matrix.'
};
const P04_WAVE6_FIELDS={
'linear.ldlt_factor':['matrix'],'linear.sylvester_solve':['left','right','target'],'linear.householder_reflect':['normal','vector'],'numerics.polynomial_compose':['outer','inner'],'numerics.newton_divided_differences':['knots','values','points'],'signal.fir_frequency_response':['coefficients','radians'],'geometry.circle_from_points':['points'],'geometry.segment_intersection':['first','second'],'geometry.project_plane':['normal','point','origin'],'linear.gershgorin_disks':['matrix']};
Object.assign(GALAXY_ROUTES,P04_WAVE6_ROUTES);Object.assign(GALAXY_FIELDS,P04_WAVE6_FIELDS);
function p04Wave6(route,a){
 const C=(v,m='Invalid scientific input')=>{if(!v)throw Error(m)},num=v=>{C(typeof v==='number'&&Number.isFinite(v)&&Math.abs(v)<=1e12);return v},vec=(v,n=256,min=1)=>{C(Array.isArray(v)&&v.length>=min&&v.length<=n);return v.map(num)},mat=(v,sq=false)=>{C(Array.isArray(v)&&v.length>=1&&v.length<=64);let m=v.map(r=>vec(r,24));C(m.every(r=>r.length===m[0].length)&&(!sq||m.length===m[0].length));return m},sum=v=>v.reduce((s,x)=>s+x,0),dot=(a,b)=>sum(a.map((x,i)=>x*b[i])),range=n=>Array.from({length:n},(_,i)=>i),cross=(a,b)=>a[0]*b[1]-a[1]*b[0];let out;
 function solve(m,b){const n=m.length,q=m.map((r,i)=>r.concat(b[i])),scale=Math.max(...m.flat().map(Math.abs));C(scale>0);for(let k=0;k<n;k++){let i=k;for(let j=k+1;j<n;j++)if(Math.abs(q[j][k])>Math.abs(q[i][k]))i=j;C(Math.abs(q[i][k])>1e-12*scale);[q[i],q[k]]=[q[k],q[i]];for(i=k+1;i<n;i++){const f=q[i][k]/q[k][k];for(let j=k+1;j<=n;j++)q[i][j]-=f*q[k][j]}}let x=Array(n).fill(0);for(let i=n-1;i>=0;i--)x[i]=(q[i][n]-dot(q[i].slice(i+1,n),x.slice(i+1)))/q[i][i];return x}
 if(route==='linear.ldlt_factor'){const m=mat(a.matrix,true),n=m.length,scale=Math.max(...m.flat().map(Math.abs));C(scale>0&&m.every((r,i)=>r.every((z,j)=>Math.abs(z-m[j][i])<=1e-12*scale)));const l=range(n).map(i=>range(n).map(j=>Number(i===j))),d=Array(n).fill(0);for(let i=0;i<n;i++){d[i]=m[i][i]-sum(range(i).map(k=>l[i][k]**2*d[k]));C(d[i]>1e-12*scale);for(let j=i+1;j<n;j++)l[j][i]=(m[j][i]-sum(range(i).map(k=>l[j][k]*l[i][k]*d[k])))/d[i]}out={lower:l,diagonal:d}}
 else if(route==='linear.sylvester_solve'){const A=mat(a.left,true),b=mat(a.right,true),c=mat(a.target),m=A.length,n=b.length;C(m<=4&&n<=4&&c.length===m&&c[0].length===n);const k=range(m).flatMap(i=>range(n).map(j=>range(m).flatMap(u=>range(n).map(v=>A[i][u]*Number(j===v)+b[v][j]*Number(i===u)))));let x=solve(k,c.flat());x=range(m).map(i=>x.slice(i*n,(i+1)*n));const res=range(m).flatMap(i=>range(n).map(j=>dot(A[i],x.map(r=>r[j]))+dot(x[i],b.map(r=>r[j]))-c[i][j]));out={solution:x,residual_l2:Math.hypot(...res)}}
 else if(route==='linear.householder_reflect'){let n=vec(a.normal),v=vec(a.vector),norm=Math.hypot(...n);C(n.length===v.length&&norm>0);n=n.map(x=>x/norm);const d=dot(n,v);out={vector:v.map((x,i)=>x-2*d*n[i])}}
 else if(route==='numerics.polynomial_compose'){const p=vec(a.outer,33),q=vec(a.inner,33);C((p.length-1)*(q.length-1)<=64);let x=[p.at(-1)];for(let z of p.slice(0,-1).reverse()){const y=Array(x.length+q.length-1).fill(0);for(let i=0;i<x.length;i++)for(let j=0;j<q.length;j++)y[i+j]+=x[i]*q[j];y[0]+=z;x=y}out={coefficients:x}}
 else if(route==='numerics.newton_divided_differences'){const x=vec(a.knots,33),y=vec(a.values,33),p=vec(a.points),n=x.length;C(n===y.length&&x.every((v,i)=>!i||v>x[i-1]&&v-x[i-1]>1e-12*Math.max(Math.abs(v),Math.abs(x[i-1])))&&p.every(v=>v>=x[0]&&v<=x.at(-1)));const d=y.slice();for(let j=1;j<n;j++)for(let i=n-1;i>=j;i--)d[i]=(d[i]-d[i-1])/(x[i]-x[i-j]);out={coefficients:d,values:p.map(z=>{let v=d.at(-1);for(let i=n-2;i>=0;i--)v=d[i]+(z-x[i])*v;return v})}}
 else if(route==='signal.fir_frequency_response'){const c=vec(a.coefficients),w=vec(a.radians);C(w.every(x=>x>=0&&x<=Math.PI));const re=w.map(z=>sum(c.map((v,j)=>v*Math.cos(j*z)))),im=w.map(z=>-sum(c.map((v,j)=>v*Math.sin(j*z))));out={real:re,imaginary:im,magnitude:re.map((x,i)=>Math.hypot(x,im[i]))}}
 else if(route==='geometry.circle_from_points'){const p=mat(a.points);C(p.length===3&&p[0].length===2);const u=p[1].map((x,i)=>x-p[0][i]),v=p[2].map((x,i)=>x-p[0][i]),s=Math.max(Math.hypot(...u),Math.hypot(...v));C(s>0&&Math.abs(cross(u,v))>1e-12*s*s);const d=2*cross(u,v),z=[(dot(u,u)*v[1]-dot(v,v)*u[1])/d,(u[0]*dot(v,v)-v[0]*dot(u,u))/d];out={center:p[0].map((x,i)=>x+z[i]),radius:Math.hypot(...z)}}
 else if(route==='geometry.segment_intersection'){const p=mat(a.first),q=mat(a.second);C(p.length===2&&q.length===2&&p[0].length===2&&q[0].length===2);const u=p[1].map((x,i)=>x-p[0][i]),v=q[1].map((x,i)=>x-q[0][i]),w=q[0].map((x,i)=>x-p[0][i]),nu=Math.hypot(...u),nv=Math.hypot(...v);C(nu>0&&nv>0);const d=cross(u,v);if(Math.abs(d)<=1e-12*nu*nv){C(d===0&&Math.abs(cross(w,u))>1e-12*Math.max(Math.hypot(...w)*nu,nu*nu));out={intersects:false,point:null}}else{const t=cross(w,v)/d,s=cross(w,u)/d,inside=t>=0&&t<=1&&s>=0&&s<=1;out={intersects:inside,point:inside?p[0].map((x,i)=>x+t*u[i]):null}}}
 else if(route==='geometry.project_plane'){let n=vec(a.normal,3,3),p=vec(a.point,3,3),o=vec(a.origin,3,3),norm=Math.hypot(...n);C(norm>0);n=n.map(x=>x/norm);const d=dot(n,p.map((x,i)=>x-o[i]));out={point:p.map((x,i)=>x-d*n[i]),signed_distance:d}}
 else if(route==='linear.gershgorin_disks'){const m=mat(a.matrix,true),c=m.map((r,i)=>r[i]),r=m.map((row,i)=>sum(row.map((x,j)=>i===j?0:Math.abs(x))));out={centers:c,radii:r,real_lower:Math.min(...c.map((x,i)=>x-r[i])),real_upper:Math.max(...c.map((x,i)=>x+r[i]))}}
 else throw Error('Unknown science route');
 JSON.stringify(out,(_,v)=>{C(typeof v!=='number'||Number.isFinite(v),'Nonfinite result');return v});return out;
}

const P04_WAVE5_ROUTES={
  "linear.kronecker_product": "Kronecker tensor product of supplied bounded matrices; output at most 24 by 24.",
  "linear.matrix_norms": "Matrix one, infinity, Frobenius and maximum absolute element norms.",
  "linear.triangular_solve": "Solve exact upper/lower triangular matrix with bounded pivot and residual.",
  "numerics.hermite_interpolation": "Piecewise cubic Hermite interpolation from supplied knot values and derivatives; no extrapolation.",
  "numerics.ode_rk4_linear": "Fixed-step RK4 integration of supplied affine linear ODE; conservative step-norm bound, no arbitrary functions.",
  "numerics.clenshaw_curtis_samples": "Clenshaw-Curtis integral over [-1,1] of samples at cos(pi*j/N), j=0..N.",
  "signal.haar_transform": "Orthonormal dyadic Haar transform; coefficients ordered coarsest to finest.",
  "signal.haar_inverse": "Inverse orthonormal dyadic Haar transform in coarsest-to-finest order.",
  "units.dimension_product": "Combine SI dimensional exponent vectors in order m,kg,s,A,K,mol,cd with integer powers; no unit-scale conversion.",
  "geometry.polyline_resample": "Equally spaced arc-length samples of supplied 2D/3D polyline; repeated points ignored."
};
Object.assign(GALAXY_ROUTES,P04_WAVE5_ROUTES);
Object.assign(GALAXY_FIELDS,{
  "linear.kronecker_product": [
    "left",
    "right"
  ],
  "linear.matrix_norms": [
    "matrix"
  ],
  "linear.triangular_solve": [
    "matrix",
    "rhs",
    "triangle"
  ],
  "numerics.hermite_interpolation": [
    "knots",
    "values",
    "derivatives",
    "points"
  ],
  "numerics.ode_rk4_linear": [
    "matrix",
    "offset",
    "initial",
    "step",
    "steps"
  ],
  "numerics.clenshaw_curtis_samples": [
    "values"
  ],
  "signal.haar_transform": [
    "values"
  ],
  "signal.haar_inverse": [
    "coefficients"
  ],
  "units.dimension_product": [
    "dimensions",
    "powers"
  ],
  "geometry.polyline_resample": [
    "points",
    "count"
  ]
});
function p04Wave5(route,a){
 const C=(v,m='Invalid scientific input')=>{if(!v)throw Error(m)},num=v=>{C(typeof v==='number'&&Number.isFinite(v)&&Math.abs(v)<=1e12);return v},vec=(v,n=256,min=1)=>{C(Array.isArray(v)&&v.length>=min&&v.length<=n);return v.map(num)},mat=(v,sq=false)=>{C(Array.isArray(v)&&v.length>=1&&v.length<=64);let m=v.map(r=>vec(r,24));C(m.every(r=>r.length===m[0].length)&&(!sq||m.length===m[0].length));return m},integer=(v,l,h)=>{num(v);C(Number.isInteger(v)&&v>=l&&v<=h);return v},sum=v=>v.reduce((s,x)=>s+x,0),dot=(a,b)=>sum(a.map((x,i)=>x*b[i])),range=n=>Array.from({length:n},(_,i)=>i);let out;
 if(route==='linear.kronecker_product'){let x=mat(a.left),y=mat(a.right);C(x.length*y.length<=24&&x[0].length*y[0].length<=24);out={matrix:x.flatMap(row=>y.map(yr=>row.flatMap(u=>yr.map(v=>u*v))))}}
 else if(route==='linear.matrix_norms'){let m=mat(a.matrix);out={one:Math.max(...range(m[0].length).map(j=>sum(m.map(r=>Math.abs(r[j]))))),infinity:Math.max(...m.map(r=>sum(r.map(Math.abs)))),frobenius:Math.hypot(...m.flat()),max_abs:Math.max(...m.flat().map(Math.abs))}}
 else if(route==='linear.triangular_solve'){let m=mat(a.matrix,true),n=m.length,b=vec(a.rhs,24),t=a.triangle;C(['lower','upper'].includes(t)&&b.length===n);let scale=Math.max(...m.flat().map(Math.abs));C(scale>0&&m.every((r,i)=>Math.abs(r[i])>1e-12*scale));let lower=t==='lower';C(m.every((r,i)=>r.every((v,j)=>(lower?j>i:j<i)?v===0:true)));let x=Array(n).fill(0);for(let k=0;k<n;k++){let i=lower?k:n-1-k,s=0;for(let j=lower?0:i+1;j<(lower?i:n);j++)s+=m[i][j]*x[j];x[i]=(b[i]-s)/m[i][i]}out={solution:x,residual_l2:Math.hypot(...m.map((r,i)=>dot(r,x)-b[i]))}}
 else if(route==='numerics.hermite_interpolation'){let x=vec(a.knots,128,2),y=vec(a.values,128,2),d=vec(a.derivatives,128,2),p=vec(a.points),n=x.length;C(y.length===n&&d.length===n&&x.every((v,i)=>!i||v>x[i-1])&&p.every(v=>x[0]<=v&&v<=x.at(-1)));out={values:p.map(z=>{let i=x.slice(1).findIndex(v=>z<=v),h=x[i+1]-x[i],t=(z-x[i])/h;return (2*t**3-3*t*t+1)*y[i]+(t**3-2*t*t+t)*h*d[i]+(-2*t**3+3*t*t)*y[i+1]+(t**3-t*t)*h*d[i+1]})}}
 else if(route==='numerics.ode_rk4_linear'){let m=mat(a.matrix,true),n=m.length,b=vec(a.offset,12),x=vec(a.initial,12),h=num(a.step),steps=integer(a.steps,1,128);C(n<=12&&b.length===n&&x.length===n&&Math.abs(h)>0&&Math.abs(h)<=10&&Math.abs(h)*Math.max(...m.map(r=>sum(r.map(Math.abs))))<=1);let f=q=>m.map((row,i)=>dot(row,q)+b[i]),shift=(q,k,s)=>q.map((x,i)=>x+s*k[i]),states=[x.slice()];for(let i=0;i<steps;i++){let k1=f(x),k2=f(shift(x,k1,h/2)),k3=f(shift(x,k2,h/2)),k4=f(shift(x,k3,h));x=x.map((v,j)=>v+h/6*(k1[j]+2*k2[j]+2*k3[j]+k4[j]));states.push(x.slice())}out={states,final:x}}
 else if(route==='numerics.clenshaw_curtis_samples'){let v=vec(a.values,129,2),n=v.length-1,c=range(n+1).map(k=>2/n*(.5*v[0]+sum(v.slice(1,n).map((y,j)=>y*Math.cos(Math.PI*k*(j+1)/n)))+.5*v[n]*(-1)**k));c[0]/=2;c[n]/=2;out={integral:sum(c.map((v,k)=>k%2?0:v*2/(1-k*k)))}}
 else if(route==='signal.haar_transform'||route==='signal.haar_inverse'){let v=vec(route.endsWith('transform')?a.values:a.coefficients),n=v.length,scale=Math.sqrt(2);C((n&(n-1))===0);if(route.endsWith('transform')){let levels=[];while(v.length>1){let s=[],d=[];for(let i=0;i<v.length;i+=2){s.push((v[i]+v[i+1])/scale);d.push((v[i]-v[i+1])/scale)}levels.push(d);v=s}out={coefficients:v.concat(levels.reverse().flat())}}
 else{let r=[v[0]],pos=1;while(pos<n){let q=[];for(let j=0;j<r.length;j++)q.push((r[j]+v[pos+j])/scale,(r[j]-v[pos+j])/scale);r=q;pos*=2}out={values:r}}}
 else if(route==='units.dimension_product'){let d=mat(a.dimensions),p=vec(a.powers,64);C(p.length===d.length&&d[0].length===7);d=d.map(r=>r.map(v=>integer(v,-16,16)));p=p.map(v=>integer(v,-16,16));out={dimensions:range(7).map(j=>sum(d.map((r,i)=>r[j]*p[i])))}}
 else if(route==='geometry.polyline_resample'){let p=mat(a.points),n=integer(a.count,2,256);C(p.length>=2&&[2,3].includes(p[0].length));let q=[p[0]],cum=[0];for(let row of p.slice(1)){let dist=Math.hypot(...row.map((v,i)=>v-q.at(-1)[i]));if(dist>0){q.push(row);cum.push(cum.at(-1)+dist)}}let total=cum.at(-1);C(total>0);let r=[q[0]],i=0;for(let k=1;k<n-1;k++){let d=total*k/(n-1);while(i<q.length-2&&d>cum[i+1])i++;let t=(d-cum[i])/(cum[i+1]-cum[i]);r.push(q[i].map((x,j)=>x+t*(q[i+1][j]-x)))}r.push(q.at(-1));out={points:r,length:total}}
 else throw Error('Unknown scientific method');
 JSON.stringify(out,(_,v)=>{C(typeof v!=='number'||Number.isFinite(v),'Nonfinite result');return v});return out;
}

const P12E_ROUTES={"stats.wilcoxon_signed_rank_exact": "Exact conditional paired signed-rank sign-flip test with midranks, independent symmetric nonzero differences.", "stats.runs_test_exact": "Exact equal-tail runs test conditional on binary counts; exchangeability null.", "stats.kaplan_meier": "Product-limit survival curve, events before censoring at ties; independent censoring assumption, no clinical inference.", "forecast.weighted_interval_score": "Weighted interval score for supplied nested central quantiles and median; no forecast guarantee."};
Object.assign(GALAXY_ROUTES,P12E_ROUTES);
Object.assign(GALAXY_FIELDS,{"stats.wilcoxon_signed_rank_exact": ["x", "y"], "stats.runs_test_exact": ["sequence"], "stats.kaplan_meier": ["times", "events"], "forecast.weighted_interval_score": ["actual", "median", "alphas", "lower", "upper"]});
function p12eStatistics(route,a){
 const C=v=>{if(!v)throw Error('Invalid statistical input')},num=v=>{C(typeof v==='number'&&Number.isFinite(v)&&Math.abs(v)<=1e12);return v},vec=(v,n=256)=>{C(Array.isArray(v)&&v.length>=1&&v.length<=n);return v.map(num)},sum=v=>v.reduce((s,x)=>s+x,0);let out;
 if(route==='stats.wilcoxon_signed_rank_exact'){
  let x=vec(a.x,40),y=vec(a.y,40);C(x.length===y.length);let d=x.map((u,i)=>u-y[i]).filter(v=>v!==0),n=d.length,z=d.map(Math.abs),o=Array.from({length:n},(_,i)=>i).sort((i,j)=>z[i]-z[j]||i-j),w=Array(n).fill(0),i=0;
  while(i<n){let j=i+1;while(j<n&&z[o[j]]===z[o[i]])j++;for(let k=i;k<j;k++)w[o[k]]=i+1+j;i=j}
  let total=sum(w),plus=sum(w.filter((v,i)=>d[i]>0)),m=Math.min(plus,total-plus),ways=Array(total+1).fill(0);ways[0]=1;let used=0;for(let v of w){for(let j=used;j>=0;j--)ways[j+v]+=ways[j];used+=v}
  out={positive_rank_sum:plus/2,negative_rank_sum:(total-plus)/2,statistic:m/2,nonzero_pairs:n,zero_pairs:x.length-n,p_value:Math.min(1,2*sum(ways.slice(0,m+1))/2**n)};
 }else if(route==='stats.runs_test_exact'){
  const v=vec(a.sequence,40);C(v.every(x=>x===0||x===1));let p=sum(v),n=v.length-p;C(Math.min(p,n)>0);const runs=1+v.slice(1).filter((x,i)=>x!==v[i]).length;
  function c(a,b){if(b<0||b>a)return 0;b=Math.min(b,a-b);let r=1;for(let j=1;j<=b;j++)r=r*(a-j+1)/j;return Math.round(r)}
  function count(r){let k=Math.floor(r/2);return r%2===0?2*c(p-1,k-1)*c(n-1,k-1):c(p-1,k)*c(n-1,k-1)+c(p-1,k-1)*c(n-1,k)}
  let lo=0,hi=0;for(let r=1;r<=v.length;r++){let w=count(r);if(r<=runs)lo+=w;if(r>=runs)hi+=w}out={runs,ones:p,zeros:n,expected_runs:1+2*p*n/(p+n),p_value:Math.min(1,2*Math.min(lo,hi)/c(p+n,p))};
 }else if(route==='stats.kaplan_meier'){
  const t=vec(a.times),e=vec(a.events);C(t.length===e.length&&Math.min(...t)>=0&&e.every(x=>x===0||x===1));let risk=t.length,s=1,g=0,numr=1n,denr=1n,median=null;const curve=[];
  for(const time of [...new Set(t)].sort((a,b)=>a-b)){let events=0,censored=0;for(let i=0;i<t.length;i++)if(t[i]===time){if(e[i]===1)events++;else censored++}
   numr*=BigInt(risk-events);denr*=BigInt(risk);if(median===null&&2n*numr<=denr)median=time;s*=1-events/risk;if(events&&risk>events)g+=events/(risk*(risk-events));curve.push({time,at_risk:risk,events,censored,survival:s,greenwood_se:s>0?s*Math.sqrt(g):null});risk-=events+censored}
  out={curve,median_survival:median,count:t.length};
 }else if(route==='forecast.weighted_interval_score'){
  const y=vec(a.actual),m=vec(a.median),alpha=vec(a.alphas,8);C(y.length===m.length&&alpha.every((x,i)=>x>0&&x<1&&(!i||alpha[i-1]<x)));C(Array.isArray(a.lower)&&Array.isArray(a.upper)&&a.lower.length===alpha.length&&a.upper.length===alpha.length);
  const lo=a.lower.map(x=>vec(x)),hi=a.upper.map(x=>vec(x));C(lo.concat(hi).every(x=>x.length===y.length));const scores=y.map((v,j)=>{let med=m[j];C(alpha.every((q,k)=>lo[k][j]<=med&&med<=hi[k][j]&&(!k||lo[k-1][j]<=lo[k][j]&&hi[k-1][j]>=hi[k][j])));return (.5*Math.abs(v-med)+sum(alpha.map((q,k)=>q/2*(hi[k][j]-lo[k][j])+Math.max(0,lo[k][j]-v)+Math.max(0,v-hi[k][j]))))/(alpha.length+.5)});
  out={mean_score:sum(scores)/scores.length,scores,count:y.length,interval_levels:alpha.length};
 }else throw Error('Unknown statistical route');JSON.stringify(out,(_,v)=>{C(typeof v!=='number'||Number.isFinite(v));return v});return out;
}
const P12F_ROUTES={"stats.clopper_pearson": "Equal-tailed exact binomial confidence interval for independent Bernoulli trials; conservatively covers nominal level under model.", "stats.logrank_two_sample": "Two-group logrank risk-set statistic with hypergeometric tie variance; noninformative censoring, no p-value or causal inference.", "forecast.brier_decomposition": "Exact Murphy Brier score decomposition by distinct forecast probabilities; descriptive reliability, resolution and uncertainty.", "forecast.ensemble_rank_histogram": "Descriptive ensemble rank histogram with fractional mass across tied ranks; exchangeability target, no significance claim."};
Object.assign(GALAXY_ROUTES,P12F_ROUTES);
Object.assign(GALAXY_FIELDS,{"stats.clopper_pearson": ["trials", "successes", "alpha"], "stats.logrank_two_sample": ["times", "events", "groups"], "forecast.brier_decomposition": ["actual", "probabilities"], "forecast.ensemble_rank_histogram": ["actual", "ensemble"]});
function p12fStatistics(route,a){
 const C=(v,m='Invalid statistical input')=>{if(!v)throw Error(m)},num=v=>{C(typeof v==='number'&&Number.isFinite(v)&&Math.abs(v)<=1e12);return v},vec=(v,n=256)=>{C(Array.isArray(v)&&v.length>=1&&v.length<=n);return v.map(num)},integer=(v,l,h)=>{num(v);C(Number.isInteger(v)&&v>=l&&v<=h);return v},sum=v=>v.reduce((s,x)=>s+x,0),avg=v=>sum(v)/v.length;let out;
 if(route==='stats.clopper_pearson'){
  const n=integer(a.trials,1,256),k=integer(a.successes,0,n),alpha=num(a.alpha);C(alpha>=1e-6&&alpha<=.5);
  const logs=[0];for(let j=1;j<=n;j++)logs.push(logs[j-1]+Math.log(n-j+1)-Math.log(j));
  function tail(p,lo,hi){let s=0,lp=Math.log(p),lq=Math.log1p(-p);for(let j=lo;j<=hi;j++)s+=Math.exp(logs[j]+j*lp+(n-j)*lq);return s}
  function invert(lo,hi,increasing){let l=0,r=1;for(let i=0;i<60;i++){let mid=(l+r)/2;if(mid===l||mid===r)break;if((tail(mid,lo,hi)<alpha/2)===increasing)l=mid;else r=mid}return (l+r)/2}
  out={estimate:k/n,lower:k===0?0:invert(k,n,true),upper:k===n?1:invert(0,k,false),confidence:1-alpha,trials:n,successes:k};
 }else if(route==='stats.logrank_two_sample'){
  const t=vec(a.times),e=vec(a.events),g=vec(a.groups);C(t.length===e.length&&t.length===g.length&&Math.min(...t)>=0&&e.concat(g).every(x=>x===0||x===1)&&new Set(g).size===2);let observed=0,expected=0,variance=0;
  for(const tm of [...new Set(t.filter((x,i)=>e[i]===1))].sort((a,b)=>a-b)){let n=0,n1=0,d=0,d1=0;for(let i=0;i<t.length;i++){if(t[i]>=tm){n++;n1+=g[i]}if(t[i]===tm&&e[i]===1){d++;d1+=g[i]}}observed+=d1;expected+=d*n1/n;if(n>1)variance+=d*(n-d)*n1*(n-n1)/(n*n*(n-1))}
  C(variance>0,"No informative event risk sets");out={observed_group1:observed,expected_group1:expected,variance,statistic:(observed-expected)**2/variance,df:1,count:t.length};
 }else if(route==='forecast.brier_decomposition'){
  const y=vec(a.actual),p=vec(a.probabilities),n=y.length;C(p.length===n&&y.every(v=>v===0||v===1)&&p.every(v=>v>=0&&v<=1));const bins=new Map();p.forEach((q,i)=>{if(!bins.has(q))bins.set(q,[]);bins.get(q).push(y[i])});let base=avg(y),reliability=0,resolution=0;
  const groups=[...bins.entries()].sort((a,b)=>a[0]-b[0]).map(([probability,v])=>{let count=v.length,observed_rate=avg(v);reliability+=count/n*(probability-observed_rate)**2;resolution+=count/n*(observed_rate-base)**2;return {probability,count,observed_rate}});
  out={brier:avg(y.map((v,i)=>(v-p[i])**2)),reliability,resolution,uncertainty:base*(1-base),base_rate:base,groups,count:n};
 }else if(route==='forecast.ensemble_rank_histogram'){
  const y=vec(a.actual);C(Array.isArray(a.ensemble)&&a.ensemble.length===y.length);const rows=a.ensemble.map(v=>vec(v,32)),k=rows[0].length;C(k>=2&&rows.every(v=>v.length===k));let counts=Array(k+1).fill(0),ties=0;
  rows.forEach((r,i)=>{const lo=r.filter(v=>v<y[i]).length,eq=r.filter(v=>v===y[i]).length;ties+=eq>0?1:0;for(let j=lo;j<=lo+eq;j++)counts[j]+=1/(eq+1)});let expected=y.length/(k+1);out={rank_counts:counts,expected_per_rank:expected,count:y.length,ensemble_size:k,tied_cases:ties,chi_square_descriptive:sum(counts.map(c=>(c-expected)**2/expected))};
 }else throw Error('Unknown statistical method');JSON.stringify(out,(_,v)=>{C(typeof v!=='number'||Number.isFinite(v));return v});return out;
}
const P12G_ROUTES={"stats.mann_kendall": "Mann-Kendall monotonic trend score and tie-adjusted variance/z, independent ordering under null; no p-value or trend guarantee.", "stats.spearman_permutation_exact": "Exact two-sided Spearman rank permutation test, midranks and labeled permutations, independent paired rows and exchangeability; n<=8.", "stats.cochran_q": "Cochran Q statistic for complete paired binary repeated observations, no significance value; independent blocks.", "forecast.partial_autocorrelation": "Levinson-Durbin partial autocorrelation using biased sample autocovariance, lag bounded, descriptive stationary-series diagnostic."};
Object.assign(GALAXY_ROUTES,P12G_ROUTES);
Object.assign(GALAXY_FIELDS,{"stats.mann_kendall": ["values"], "stats.spearman_permutation_exact": ["x", "y"], "stats.cochran_q": ["blocks"], "forecast.partial_autocorrelation": ["values", "max_lag"]});
function p12gStatistics(route,a){
 const C=(v,m="Invalid statistical input")=>{if(!v)throw Error(m)},num=v=>{C(typeof v==="number"&&Number.isFinite(v)&&Math.abs(v)<=1e12);return v},vec=(v,n=256)=>{C(Array.isArray(v)&&v.length>=1&&v.length<=n);return v.map(num)},integer=(v,l,h)=>{num(v);C(Number.isInteger(v)&&v>=l&&v<=h);return v},sum=v=>v.reduce((s,x)=>s+x,0),avg=v=>sum(v)/v.length;let out;
 if(route==="stats.mann_kendall"){
  const x=vec(a.values),n=x.length;C(n>=3);const f=new Map();x.forEach(v=>f.set(v,(f.get(v)||0)+1));let variance=(n*(n-1)*(2*n+5)-sum([...f.values()].map(t=>t*(t-1)*(2*t+5))))/18;C(variance>0,"All values tied");let score=0;for(let j=1;j<n;j++)for(let i=0;i<j;i++)score+=Math.sign(x[j]-x[i]);out={score,variance,z_continuity_corrected:(score-Math.sign(score))/Math.sqrt(variance),count:n};
 }else if(route==="stats.spearman_permutation_exact"){
  const x=vec(a.x,8),y=vec(a.y,8),n=x.length;C(n>=2&&y.length===n);
  function rank2(z){let o=Array.from({length:n},(_,i)=>i).sort((i,j)=>z[i]-z[j]||i-j),r=Array(n),i=0;while(i<n){let j=i+1;while(j<n&&z[o[j]]===z[o[i]])j++;for(let k=i;k<j;k++)r[o[k]]=i+j-n;i=j}return r}
  const u=rank2(x),v=rank2(y),den=Math.sqrt(sum(u.map(t=>t*t))*sum(v.map(t=>t*t)));C(den>0,"Constant rank vector");const dot=sum(u.map((t,i)=>t*v[i])),observed=Math.abs(dot);let extreme=0,total=0;
  const counts=new Map();for(const t of v)counts.set(t,(counts.get(t)||0)+1);
  const values=[...counts.keys()],left=[...counts.values()];
  // Distinct tied-rank arrangements represent product(tie!) labeled permutations.
  const factorial=n=>{let f=1;for(let i=2;i<=n;i++)f*=i;return f},multiplicity=left.reduce((p,c)=>p*factorial(c),1);total=factorial(n);
  if(values.length===n){
   function walk(i,mask,d){if(i===n){if(Math.abs(d)>=observed)extreme++;return}for(let j=0;j<n;j++)if(!(mask&(1<<j)))walk(i+1,mask|(1<<j),d+u[i]*v[j])}walk(0,0,0);
  }else{
   function walk(i,d){if(i===n){if(Math.abs(d)>=observed)extreme+=multiplicity;return}for(let j=0;j<values.length;j++)if(left[j]){left[j]--;walk(i+1,d+u[i]*values[j]);left[j]++}}walk(0,0);
  }out={rho:dot/den,p_value:extreme/total,permutations:total,extreme,count:n};
 }else if(route==="stats.cochran_q"){
  C(Array.isArray(a.blocks)&&a.blocks.length>=2&&a.blocks.length<=128);const m=a.blocks.map(row=>vec(row,24)),n=m.length,k=m[0].length;C(k>=3&&m.every(row=>row.length===k&&row.every(v=>v===0||v===1)));const rs=m.map(sum),cs=Array.from({length:k},(_,j)=>sum(m.map(row=>row[j]))),total=sum(rs),den=k*total-sum(rs.map(t=>t*t));C(den>0,"No informative paired blocks");out={statistic:(k-1)*(k*sum(cs.map(t=>t*t))-total*total)/den,df:k-1,blocks:n,column_successes:cs};
 }else if(route==="forecast.partial_autocorrelation"){
  const x=vec(a.values),n=x.length,lag=integer(a.max_lag,1,Math.min(32,n-2));C(n>=3);const m=avg(x),z=x.map(t=>t-m),c=Array.from({length:lag+1},(_,j)=>sum(z.slice(j).map((t,i)=>t*z[i]))/n);C(c[0]>0,"Constant series");const rho=c.map(t=>t/c[0]);let err=1,coeff=[],pac=[];
  for(let k=1;k<=lag;k++){C(err>1e-12,"Near-singular autocovariance");const phi=(rho[k]-sum(coeff.map((t,j)=>t*rho[k-j-1])))/err;C(Math.abs(phi)<1,"Invalid autocovariance recursion");coeff=coeff.map((t,j)=>t-phi*coeff[k-2-j]).concat(phi);err*=1-phi*phi;pac.push(phi)}out={pacf:pac,innovation_variance:err*c[0],lag,count:n};
 }else throw Error("Unknown statistical method");JSON.stringify(out,(_,v)=>{C(typeof v!=="number"||Number.isFinite(v));return v});return out;
}
const P12H_ROUTES={"stats.ks_two_sample_exact":"Exact two-sided two-sample Kolmogorov-Smirnov test, independent continuous null and no pooled ties, n,m<=25.","stats.kruskal_wallis":"Kruskal-Wallis rank statistic with tie correction, independent groups; no asymptotic p-value.","stats.brown_forsythe_k_group":"Median-centered Brown-Forsythe k-group variance comparison statistic, independent groups; no p-value.","stats.partial_correlation":"Pearson partial correlation controlling one supplied variable by residualization, descriptive association; no causal or significance claim."};
Object.assign(GALAXY_ROUTES,P12H_ROUTES);Object.assign(GALAXY_FIELDS,{"stats.ks_two_sample_exact":["x","y"],"stats.kruskal_wallis":["groups"],"stats.brown_forsythe_k_group":["groups"],"stats.partial_correlation":["x","y","control"]});
function p12hStatistics(route,a){
 const C=(v,m="Invalid statistical input")=>{if(!v)throw Error(m)},num=v=>{C(typeof v==="number"&&Number.isFinite(v)&&Math.abs(v)<=1e12);return v},vec=(v,n=256)=>{C(Array.isArray(v)&&v.length>=1&&v.length<=n);return v.map(num)},sum=v=>v.reduce((s,x)=>s+x,0),avg=v=>sum(v)/v.length,dot=(u,v)=>sum(u.map((x,i)=>x*v[i]));let r;
 function groups(){C(Array.isArray(a.groups)&&a.groups.length>=2&&a.groups.length<=12);const g=a.groups.map(x=>vec(x,64));C(g.every(x=>x.length>=2));return g}
 if(route==="stats.ks_two_sample_exact"){
  const x=vec(a.x,25),y=vec(a.y,25),n=x.length,m=y.length;C(new Set([...x,...y]).size===n+m,"Exact continuous null requires no pooled ties");let i=0,j=0,d=0;
  for(const [,z] of [...x.map(v=>[v,0]),...y.map(v=>[v,1])].sort((u,v)=>u[0]-v[0])){if(z===0)i++;else j++;d=Math.max(d,Math.abs(i*m-j*n));}
  const dp=Array.from({length:n+1},()=>Array(m+1).fill(0)),all=Array.from({length:n+1},()=>Array(m+1).fill(0));dp[0][0]=all[0][0]=1;
  for(i=0;i<=n;i++)for(j=0;j<=m;j++)if(i+j){all[i][j]=(i?all[i-1][j]:0)+(j?all[i][j-1]:0);if(Math.abs(i*m-j*n)<d)dp[i][j]=(i?dp[i-1][j]:0)+(j?dp[i][j-1]:0)}
  const labelings=all[n][m],extreme=labelings-dp[n][m];r={distance:d/(n*m),p_value:extreme/labelings,extreme,labelings,n,m};
 }else if(route==="stats.kruskal_wallis"){
  const g=groups(),flat=g.flat(),n=flat.length,o=Array.from({length:n},(_,i)=>i).sort((i,j)=>flat[i]-flat[j]||i-j),rank=Array(n);let i=0,ties=0,t=0;while(i<n){let j=i+1;while(j<n&&flat[o[j]]===flat[o[i]])j++;const c=j-i;ties+=c**3-c;for(let k=i;k<j;k++)rank[o[k]]=(i+1+j)/2;i=j}const tie_correction=1-ties/(n**3-n);C(tie_correction>0,"All observations tied");i=0;for(const row of g){t+=sum(rank.slice(i,i+row.length))**2/row.length;i+=row.length}r={statistic:Math.max(0,(12*t/(n*(n+1))-3*(n+1))/tie_correction),df:g.length-1,group_sizes:g.map(x=>x.length),tie_correction};
 }else if(route==="stats.brown_forsythe_k_group"){
  const g=groups(),median=row=>{const x=[...row].sort((a,b)=>a-b),n=x.length;return n%2?x[(n-1)/2]:(x[n/2-1]+x[n/2])/2};let z=g.map(row=>{const m=median(row);return row.map(x=>Math.abs(x-m))});const scale=Math.max(...z.flat());C(scale>0,"Zero spread");z=z.map(row=>row.map(x=>x/scale));const n=sum(z.map(row=>row.length)),k=z.length,means=z.map(avg),grand=avg(z.flat()),between=sum(z.map((row,i)=>row.length*(means[i]-grand)**2)),within=sum(z.map((row,i)=>sum(row.map(x=>(x-means[i])**2))));C(within>0,"Zero within-group deviation variance");r={statistic:(between/(k-1))/(within/(n-k)),df_between:k-1,df_within:n-k,group_sizes:g.map(x=>x.length)};
 }else if(route==="stats.partial_correlation"){
  const x=vec(a.x),y=vec(a.y),z=vec(a.control),n=x.length;C(n>=4&&y.length===n&&z.length===n);function norm(v){const m=avg(v);let d=v.map(x=>x-m),s=Math.max(...d.map(Math.abs));C(s>0,"Constant vector");d=d.map(x=>x/s);s=Math.sqrt(dot(d,d));return d.map(x=>x/s)}const [u,v,w]=[x,y,z].map(norm),ux=dot(u,w),vy=dot(v,w),r1=u.map((x,i)=>x-ux*w[i]),r2=v.map((x,i)=>x-vy*w[i]),n1=dot(r1,r1),n2=dot(r2,r2);C(n1>1e-12&&n2>1e-12,"Near-collinear control");r={partial_r:Math.max(-1,Math.min(1,dot(r1,r2)/Math.sqrt(n1*n2))),count:n,control_count:1};
 }else throw Error("Unknown inference method");JSON.stringify(r,(_,v)=>{C(typeof v!=="number"||Number.isFinite(v));return v});return r;
}
const P12I_ROUTES={"stats.newcombe_difference_ci":"Compare independent group rates B minus A with Newcombe Wilson score confidence interval (approximate).","stats.relative_risk_log_ci":"Relative success probability B/A with Katz log approximate confidence interval; each cell >=5.","stats.odds_ratio_log_ci":"Success odds ratio B/A with log Wald approximate confidence interval; each cell >=5.","stats.proportion_sample_size":"Plan sample size for estimated proportion margin under independent simple random sampling and normal approximation."};
Object.assign(GALAXY_ROUTES,P12I_ROUTES);const P12I_COUNTS=["success_a","total_a","success_b","total_b","confidence_percent"];Object.assign(GALAXY_FIELDS,{"stats.newcombe_difference_ci":P12I_COUNTS,"stats.relative_risk_log_ci":P12I_COUNTS,"stats.odds_ratio_log_ci":P12I_COUNTS,"stats.proportion_sample_size":["expected_proportion","margin","confidence_percent"]});
function p12iStatistics(route,a){
 const C=(x,m="Invalid statistical input")=>{if(!x)throw Error(m)},num=x=>{C(typeof x==="number"&&Number.isFinite(x)&&Math.abs(x)<=1e12);return x},integer=(x,l,h)=>{num(x);C(Number.isInteger(x)&&x>=l&&x<=h);return x},confidence=integer(a.confidence_percent,90,99),Z={90:1.6448536269514722,95:1.959963984540054,99:2.5758293035489004},z=Z[confidence];C(Number.isFinite(z),"Confidence must be 90, 95 or 99");let r;
 if(route==="stats.proportion_sample_size"){const p=num(a.expected_proportion),margin=num(a.margin);C(p>0&&p<1&&margin>=.001&&margin<=.5);const n=Math.ceil(z*z*p*(1-p)/(margin*margin));C(n>=1&&n<=10000000);r={minimum_sample_size:n,expected_proportion:p,target_margin:margin,estimated_margin:z*Math.sqrt(p*(1-p)/n),confidence_percent:confidence,assumption:"Independent simple random sampling, normal approximation; no design effect or nonresponse adjustment"};}
 else{const na=integer(a.total_a,1,1000000),nb=integer(a.total_b,1,1000000),sa=integer(a.success_a,0,na),sb=integer(a.success_b,0,nb),pa=sa/na,pb=sb/nb,base={rate_a:pa,rate_b:pb,confidence_percent:confidence,orientation:"B compared with A"};
  if(route==="stats.newcombe_difference_ci"){function wilson(p,n){const d=1+z*z/n,c=(p+z*z/(2*n))/d,w=z*Math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d;return [Math.max(0,c-w),Math.min(1,c+w)]}const [la,ua]=wilson(pa,na),[lb,ub]=wilson(pb,nb),difference=pb-pa;r={...base,difference,ci_low:Math.max(-1,difference-Math.hypot(pb-lb,ua-pa)),ci_high:Math.min(1,difference+Math.hypot(ub-pb,pa-la)),assumption:"Independent binomial groups, Newcombe Wilson-score approximate interval"};}
  else{const fa=na-sa,fb=nb-sb;C(Math.min(sa,sb,fa,fb)>=5,"Each success/failure cell must have at least five observations for log approximation");let ratio,se,key,assumption;if(route==="stats.relative_risk_log_ci"){ratio=pb/pa;se=Math.sqrt(1/sb-1/nb+1/sa-1/na);key="relative_risk";assumption="Independent binomial groups, Katz log risk-ratio approximate interval";}else if(route==="stats.odds_ratio_log_ci"){ratio=sb*fa/(fb*sa);se=Math.sqrt(1/sa+1/fa+1/sb+1/fb);key="odds_ratio";assumption="Independent binomial groups, log odds-ratio Wald approximate interval";}else throw Error("Unknown comparison");r={...base,[key]:ratio,ci_low:Math.exp(Math.log(ratio)-z*se),ci_high:Math.exp(Math.log(ratio)+z*se),assumption};}
 }JSON.stringify(r,(_,v)=>{C(typeof v!=="number"||Number.isFinite(v));return v});return r;
}
const P03_SITE_ROUTES={"site.landing_portfolio":"Build a responsive self-contained portfolio HTML artifact from text sections and a fixed theme.","site.quiz":"Build a self-contained local quiz HTML artifact with fixed grading logic and escaped inputs.","site.dashboard":"Build a self-contained sortable dashboard HTML artifact with bounded supplied values."};
Object.assign(GALAXY_ROUTES,P03_SITE_ROUTES);Object.assign(GALAXY_FIELDS,{"site.landing_portfolio":["title","eyebrow","headline","summary","theme","sections"],"site.quiz":["title","intro","questions"],"site.dashboard":["title","intro","rows"]});
const SITE_STYLE="*{box-sizing:border-box}body{margin:0;color:#163044;background:#edf3f5;font-family:system-ui,-apple-system,sans-serif;line-height:1.6}main{max-width:960px;margin:auto;padding:clamp(18px,5vw,56px)}h1{font-size:clamp(2rem,6vw,4rem);letter-spacing:-.05em;line-height:1.05;margin:.6em 0}h2{letter-spacing:-.02em}p{white-space:pre-wrap}header{background:#fff;border:1px solid #d4e0e5;border-radius:24px;padding:clamp(18px,4vw,36px)}.eyebrow{font-size:.74rem;letter-spacing:.18em;text-transform:uppercase;color:#0e6671;font-weight:800}.theme-ocean{--accent:#0e6671;--shade:#e0f2f3}.theme-clay{--accent:#974429;--shade:#fff1e9}.theme-grove{--accent:#345c44;--shade:#e8f3ea}.theme-ocean,.theme-clay,.theme-grove{background:var(--shade)}.theme-ocean .eyebrow,.theme-clay .eyebrow,.theme-grove .eyebrow{color:var(--accent)}nav{display:flex;gap:16px;flex-wrap:wrap;margin:12px 0}nav a{color:inherit;font-weight:700;text-decoration:underline;text-underline-offset:.25em}section.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:14px;margin:24px 0}.card,fieldset,.table-card{border:1px solid #d4e0e5;background:#fff;border-radius:18px;padding:20px;min-width:0;margin:16px 0}.card{margin:0}.ordinal{color:#0e6671;font-weight:700;font-size:.85rem}button{font:inherit;font-weight:700;background:#163044;color:white;padding:12px 18px;border:0;border-radius:12px;cursor:pointer}button:focus-visible,a:focus-visible,input:focus-visible{outline:3px solid #d17a00;outline-offset:3px}label{display:flex;align-items:flex-start;gap:10px;padding:8px 0;cursor:pointer}input{width:20px;height:20px;flex:none}legend{font-weight:700}output{display:block;margin:14px 0;color:#0e6671;font-weight:700}table{border-collapse:collapse;width:100%}th,td{text-align:left;padding:10px;border-bottom:1px solid #d4e0e5}th button{padding:6px 12px;border-radius:8px}.table-card{overflow-x:auto}svg{width:100%;height:auto}.bar{fill:#0e6671}.label{font:14px system-ui;fill:#163044}.metric{display:inline-block;background:#fff;border:1px solid #d4e0e5;border-radius:16px;padding:16px;margin:8px 8px 8px 0;font-weight:700}footer{font-size:.86rem;color:#536f7d;margin-top:32px}@media(max-width:600px){main{padding:16px}th,td{padding:8px}fieldset,.table-card{padding:12px}}";
const SITE_QUIZ_SCRIPT="const grade=document.getElementById('grade');grade.addEventListener('click',()=>{let score=0,answered=0;const qs=Array.from(document.querySelectorAll('fieldset'));for(const q of qs){const choice=q.querySelector('input:checked');const explanation=q.querySelector('.explanation');if(explanation)explanation.hidden=!choice;if(choice){answered++;if(Number(choice.value)===Number(q.dataset.correct))score++;}}document.getElementById('result').textContent=answered+' of '+qs.length+' answered; '+score+' correct.';});";
const SITE_DASH_SCRIPT="const table=document.getElementById('summary-table');const headers=Array.from(table.querySelectorAll('th'));let prior=-1,ascending=true;for(const button of table.querySelectorAll('th button')){button.addEventListener('click',()=>{const index=Number(button.dataset.column);ascending=prior===index?!ascending:true;prior=index;const rows=Array.from(table.tBodies[0].rows);rows.sort((a,b)=>{const x=a.cells[index].textContent,y=b.cells[index].textContent;const v=index===2?Number(x)-Number(y):x.localeCompare(y,'en');return ascending?v:-v;});for(const row of rows)table.tBodies[0].append(row);for(const h of headers)h.removeAttribute('aria-sort');headers[index].setAttribute('aria-sort',ascending?'ascending':'descending');});}";
const SITE_STYLE_SHA="We4BPsdYBwHsjKJ7fB6lSPNIs/OwSba4hOUGjhTnAqE=";
const SITE_QUIZ_SHA="k3wcoo0ly/RrzuUXmdZJe3sClPWIwhxyaW6beTUBaOE=";
const SITE_DASH_SHA="gScCO7yI77X80jNQQLr/HWxTbG517bGUGFdv/sa3Wc0=";
function p03SiteArtifacts(route,a){
 const C=ok=>{if(!ok)throw Error("Invalid site artifact fields, type or bounds")};
 const text=(v,cap,lo=1)=>{C(typeof v==="string"&&[...v].length>=lo&&[...v].length<=cap&&(lo===0||v.trim().length>0)&&!/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f\ud800-\udfff]/u.test(v));return v};
 const esc=v=>v.replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
 const arr=(v,l,h)=>{C(Array.isArray(v)&&v.length>=l&&v.length<=h);return v},integer=(v,l,h)=>{C(Number.isSafeInteger(v)&&v>=l&&v<=h);return v};
 const artifact=(name,title,body,theme='',script='',scriptSha='')=>{const policy="default-src 'none'; base-uri 'none'; form-action 'none'; object-src 'none'; connect-src 'none'; img-src 'none'; font-src 'none'; media-src 'none'; frame-src 'none'; script-src "+(script?"'sha256-"+scriptSha+"'":"'none'")+"; script-src-attr 'none'; style-src 'sha256-"+SITE_STYLE_SHA+"'; style-src-attr 'none'";
 const h='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="'+policy+'"><meta name="referrer" content="no-referrer"><title>'+esc(title)+'</title><style>'+SITE_STYLE+'</style></head><body'+(theme?' class="theme-'+theme+'"':'')+'><main>'+body+'<footer>Local, self-contained artifact. No external resources or uploads.</footer></main>'+(script?'<script>'+script+'</scr'+'ipt>':'')+'</body></html>';
 const raw=new TextEncoder().encode(h);C(raw.length<=160000);let s='';for(let i=0;i<raw.length;i+=8192)s+=String.fromCharCode(...raw.subarray(i,i+8192));return {file:{name,mime:'text/html',base64:btoa(s)},bytes:raw.length};};
 const title=text(a.title,route==='site.landing_portfolio'?72:80);
 if(route==='site.landing_portfolio'){
  const theme=a.theme;C(['ocean','clay','grove'].includes(theme));const eyebrow=text(a.eyebrow,48),headline=text(a.headline,120),summary=text(a.summary,520);
  const cards=arr(a.sections,1,6).map((item,i)=>{const q=execFields(item,['title','body']),name=text(q.title,64),desc=text(q.body,600);return '<article class="card"><span class="ordinal">'+String(i+1).padStart(2,'0')+'</span><h2>'+esc(name)+'</h2><p>'+esc(desc)+'</p></article>'}).join('');
  const body='<nav aria-label="Page sections"><a href="#top">Home</a><a href="#details">Selected work</a></nav><header id="top"><div class="eyebrow">'+esc(eyebrow)+'</div><h1>'+esc(headline)+'</h1><p>'+esc(summary)+'</p></header><section class="cards" id="details" aria-label="Selected work">'+cards+'</section>';
  return artifact('portfolio.html',title,body,theme);
 }
 const intro=text(a.intro,360);
 if(route==='site.quiz'){
  const blocks=arr(a.questions,1,12).map((item,i)=>{const q=execFields(item,['prompt','choices','correct_index'],['explanation']),prompt=text(q.prompt,240),choices=arr(q.choices,2,5).map(c=>text(c,120)),correct=integer(q.correct_index,0,choices.length-1),exp=text(Object.hasOwn(q,'explanation')?q.explanation:'',280,0);
  const options=choices.map((c,j)=>'<label><input type="radio" name="q'+i+'" value="'+j+'"><span>'+esc(c)+'</span></label>').join('');return '<fieldset data-correct="'+correct+'"><legend>'+(i+1)+'. '+esc(prompt)+'</legend>'+options+(exp?'<p class="explanation" hidden>'+esc(exp)+'</p>':'')+'</fieldset>';}).join('');
  const body='<header><div class="eyebrow">Knowledge check</div><h1>'+esc(title)+'</h1><p>'+esc(intro)+'</p></header><section aria-label="Quiz questions">'+blocks+'</section><button id="grade" type="button">Check my answers</button><output id="result" aria-live="polite"></output>';
  return artifact('offline-quiz.html',title,body,'',SITE_QUIZ_SCRIPT,SITE_QUIZ_SHA);
 }
 const rows=arr(a.rows,1,40).map(item=>{const q=execFields(item,['name','category','value']);return [text(q.name,64),text(q.category,48),integer(q.value,0,1000000)]});
 const maximum=Math.max(1,...rows.map(z=>z[2])),height=rows.length*36+12;
 const bars=rows.map(([name,category,v],i)=>{const y=i*36+10,w=Math.floor(v*360/maximum);return '<text class="label" x="0" y="'+(y+14)+'">'+esc([...name].slice(0,20).join(''))+'</text><rect class="bar" x="180" y="'+y+'" width="'+w+'" height="20" rx="4"/><text class="label" x="'+(190+w)+'" y="'+(y+14)+'">'+v+'</text>';}).join('');
 const table=rows.map(([name,category,v])=>'<tr><td>'+esc(name)+'</td><td>'+esc(category)+'</td><td>'+v+'</td></tr>').join('');
 const headers=['Name','Category','Value'].map((v,i)=>'<th scope="col"><button type="button" data-column="'+i+'">'+v+'</button></th>').join('');
 const body='<header><div class="eyebrow">Offline data view</div><h1>'+esc(title)+'</h1><p>'+esc(intro)+'</p></header><div class="metric">'+rows.length+' records</div><div class="metric">Total '+rows.reduce((s,z)=>s+z[2],0)+'</div><section class="card"><h2>Values</h2><svg role="img" aria-label="Bar chart of supplied values" viewBox="0 0 620 '+height+'">'+bars+'</svg></section><section class="table-card"><h2>Details</h2><table id="summary-table"><thead><tr>'+headers+'</tr></thead><tbody>'+table+'</tbody></table></section>';
 return artifact('offline-dashboard.html',title,body,'',SITE_DASH_SCRIPT,SITE_DASH_SHA);
}
const P12P_ROUTES={"stats.bland_altman":"Compare paired measurement bias and conventional approximate agreement limits.","stats.lin_concordance":"Calculate Lin concordance, separating correlation from location and scale disagreement.","stats.deming_fit":"Fit paired measurements by Deming errors-in-variables regression with supplied error variance ratio.","stats.paired_tolerance_agreement":"Measure inclusive paired absolute tolerance agreement with Wilson uncertainty."};
Object.assign(GALAXY_ROUTES,P12P_ROUTES);Object.assign(GALAXY_FIELDS,{"stats.bland_altman":["reference","comparison"],"stats.lin_concordance":["reference","comparison"],"stats.deming_fit":["reference","comparison","error_variance_ratio"],"stats.paired_tolerance_agreement":["reference","comparison","absolute_tolerance","confidence_percent"]});
function p12pStatistics(route,a){
 const C=(ok,m="Invalid paired measurement inputs")=>{if(!ok)throw Error(m)},num=(v,l,h)=>{C(typeof v==="number"&&Number.isFinite(v)&&v>=l&&v<=h);return v},sum=x=>x.reduce((s,v)=>s+v,0),Z={90:1.6448536269514722,95:1.959963984540054,99:2.5758293035489004};
 C(Array.isArray(a.reference)&&Array.isArray(a.comparison)&&a.reference.length>=2&&a.reference.length<=256&&a.reference.length===a.comparison.length);const x=a.reference.map(v=>num(v,-1e12,1e12)),y=a.comparison.map(v=>num(v,-1e12,1e12)),n=x.length,d=y.map((v,i)=>v-x[i]);let r;
 if(route==="stats.bland_altman"){const bias=sum(d)/n,scale=Math.max(...d.map(v=>Math.abs(v-bias))),sd=scale?scale*Math.sqrt(sum(d.map(v=>((v-bias)/scale)**2))/(n-1)):0,z=Z[95];r={bias,sample_sd:sd,agreement_low:bias-z*sd,agreement_high:bias+z*sd,pairs:n,assumption:"Comparison minus reference; conventional approximate 95% agreement limits assuming independent, approximately normal paired differences with stable spread; not a confidence interval or guarantee"}}
 else if(route==="stats.paired_tolerance_agreement"){const tol=num(a.absolute_tolerance,0,2e12),conf=a.confidence_percent;C(typeof conf==="number"&&Object.hasOwn(Z,conf));const below=d.filter(v=>v < -tol).length,above=d.filter(v=>v > tol).length,hits=n-below-above,p=hits/n,z=Z[conf],den=1+z*z/n,center=(p+z*z/(2*n))/den,half=z*Math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den;r={within:hits,below,above,pairs:n,agreement_fraction:p,wilson_low:Math.max(0,center-half),wilson_high:Math.min(1,center+half),absolute_tolerance:tol,confidence_percent:conf,assumption:"Inclusive absolute error tolerance; Wilson interval assumes independent pairs from one stable population; no guarantee for future pairs"}}
 else{const ox=x[0],oy=y[0],dx=x.map(v=>v-ox),dy=y.map(v=>v-oy),mx=sum(dx)/n,my=sum(dy)/n,rawX=dx.map(v=>v-mx),rawY=dy.map(v=>v-my),rawBias=(oy-ox)+(my-mx),scale=Math.max(Math.abs(rawBias),...rawX.map(Math.abs),...rawY.map(Math.abs))||1,cx=rawX.map(v=>v/scale),cy=rawY.map(v=>v/scale),vx=sum(cx.map(v=>v*v))/n,vy=sum(cy.map(v=>v*v))/n,cov=sum(cx.map((v,i)=>v*cy[i]))/n,bias=rawBias/scale;
 if(route==="stats.lin_concordance"){const den=vx+vy+bias*bias;C(den>0,"Concordance undefined for equal constant series");const spread=vx>0&&vy>0?Math.sqrt(vx)*Math.sqrt(vy):0;r={concordance:Math.max(-1,Math.min(1,2*cov/den)),pearson:spread>0?Math.max(-1,Math.min(1,cov/spread)):null,bias_correction:spread>0?2*spread/den:0,pairs:n,assumption:"Paired population-moment Lin concordance statistic; penalizes location and scale disagreement, not just correlation; no inferential claim"}}
 else{const ratio=num(a.error_variance_ratio,1e-6,1e6);C(vx>0&&vy>0&&cov!==0,"Nonzero variance and covariance required");const delta=vy-ratio*vx,gap=Math.hypot(delta,2*Math.sqrt(ratio)*cov),slope=delta>=0?(delta+gap)/(2*cov):2*ratio*cov/(gap-delta);r={slope,intercept:oy+my-slope*(ox+mx),error_variance_ratio:ratio,pairs:n,assumption:"Comparison as y and reference as x; fixed supplied y/x measurement-error variance ratio, linear errors-in-variables model, no confidence interval or causal claim"}}}
 C(Object.values(r).every(v=>typeof v!=="number"||Number.isFinite(v)),"Nonfinite statistic");return r;
}
const P12O_ROUTES={"stats.meta_heterogeneity":"Calculate Cochran Q, I-squared and DerSimonian-Laird between-study variance from independent estimates.","stats.meta_fixed_effect":"Pool independent same-scale estimates by inverse variance with normal approximate interval.","stats.meta_random_effect":"Pool independent same-scale estimates with supplied nonnegative between-study variance and normal interval.","stats.fisher_combined_p":"Combine independent valid p-values under a joint null using Fisher chi-square survival."};
Object.assign(GALAXY_ROUTES,P12O_ROUTES);Object.assign(GALAXY_FIELDS,{"stats.meta_heterogeneity":["effects","standard_errors"],"stats.meta_fixed_effect":["effects","standard_errors","confidence_percent"],"stats.meta_random_effect":["effects","standard_errors","tau_squared","confidence_percent"],"stats.fisher_combined_p":["p_values"]});
function p12oStatistics(route,a){
 const C=(ok,m="Invalid independent-study inputs")=>{if(!ok)throw Error(m)},num=(v,l,h)=>{C(typeof v==="number"&&Number.isFinite(v)&&v>=l&&v<=h);return v},vec=(v,l,h,cap)=>{C(Array.isArray(v)&&v.length>=2&&v.length<=cap);return v.map(x=>num(x,l,h))},sum=x=>x.reduce((s,v)=>s+v,0),Z={90:1.6448536269514722,95:1.959963984540054,99:2.5758293035489004};let r;
 if(route==="stats.fisher_combined_p"){const p=vec(a.p_values,1e-12,1,24),x=-sum(p.map(Math.log));let t=1,series=1;for(let k=1;k<p.length;k++){t*=x/k;series+=t}r={statistic:2*x,df:2*p.length,combined_p:Math.min(1,Math.exp(-x)*series),studies:p.length,assumption:"Independent valid p-values under a joint null; no shared samples, direction, effect size or causal claim"}}
 else{const x=vec(a.effects,-1e12,1e12,64),s=vec(a.standard_errors,1e-6,1e12,64),n=x.length;C(n===s.length);const tau=route==="stats.meta_random_effect"?num(a.tau_squared,0,1e26):0,w=s.map(v=>1/(v*v+tau)),sw=sum(w),origin=x[0],center=sum(x.map((v,i)=>w[i]*(v-origin)))/sw,m=origin+center;
 if(route==="stats.meta_heterogeneity"){const q=sum(x.map((v,i)=>w[i]*((v-origin)-center)**2)),df=n-1;let c=0;for(let i=0;i<n;i++)for(let j=i+1;j<n;j++)c+=w[i]*w[j];c=2*c/sw;r={q,df,i_squared:q>0?Math.max(0,1-df/q):0,tau_squared:Math.max(0,(q-df)/c),studies:n,assumption:"Independent estimates on one common scale; Cochran Q, I-squared fraction and nonnegative DerSimonian-Laird between-study variance; descriptive, no causal claim"}}
 else{const conf=a.confidence_percent;C(typeof conf==="number"&&Object.hasOwn(Z,conf));const se=Math.sqrt(1/sw),z=Z[conf];r={estimate:m,standard_error:se,ci_low:m-z*se,ci_high:m+z*se,confidence_percent:conf,studies:n,tau_squared:tau,assumption:route==="stats.meta_random_effect"?"Independent estimates on one common scale; normal approximation with supplied fixed between-study variance; does not account for uncertainty in tau or dependence":"Independent estimates of a common effect on one scale, known standard errors and normal approximation; no causal claim"}}}
 C(Object.values(r).every(v=>typeof v!=="number"||Number.isFinite(v)),"Nonfinite statistic");return r;
}
const P12N_ROUTES={"stats.one_way_anova_effects":"Summarize independent groups and descriptive one-way ANOVA F, eta-squared and omega-squared.","stats.hedges_g_summary":"Exact small-sample bias-corrected standardized mean difference from independent group summaries.","stats.glass_delta_summary":"Directional standardized mean difference relative to the control group's sample SD.","stats.cliffs_delta":"Empirical pairwise ordinal dominance with exact win/loss/tie counts."};
Object.assign(GALAXY_ROUTES,P12N_ROUTES);Object.assign(GALAXY_FIELDS,{"stats.one_way_anova_effects":["groups"],"stats.hedges_g_summary":["treated","control"],"stats.glass_delta_summary":["treated","control"],"stats.cliffs_delta":["treated","control"]});
function p12nStatistics(route,a){
 const C=(x,m="Invalid effect-size input")=>{if(!x)throw Error(m)},num=x=>{C(typeof x==="number"&&Number.isFinite(x)&&Math.abs(x)<=1e12);return x},integer=(x,l,h)=>{num(x);C(Number.isInteger(x)&&x>=l&&x<=h);return x},sum=x=>x.reduce((s,v)=>s+v,0),vec=(v,n=256)=>{C(Array.isArray(v)&&v.length>=1&&v.length<=n);return v.map(num)},summary=v=>{C(v&&typeof v==="object"&&!Array.isArray(v)&&Object.keys(v).sort().join(",")==="mean,n,sample_variance");const n=integer(v.n,2,256),m=num(v.mean),s=v.sample_variance;C(typeof s==="number"&&Number.isFinite(s)&&s>=0&&s<=4e24);return [n,m,s]},correction=df=>{let d=df%2===0?2:3,j=d===2?1/Math.sqrt(Math.PI):Math.sqrt(Math.PI/6);while(d<df){j*=d/(d-1)*Math.sqrt(d/(d+2));d+=2}return j};let r;
 if(route==="stats.one_way_anova_effects"){C(Array.isArray(a.groups)&&a.groups.length>=2&&a.groups.length<=12);const groups=a.groups.map(g=>vec(g)),n=sum(groups.map(g=>g.length)),k=groups.length;C(groups.every(g=>g.length>=2)&&n<=1024);const offset=groups[0][0],xs=groups.map(g=>g.map(v=>v-offset)),means=xs.map(g=>sum(g)/g.length),variance=(g,m)=>sum(g.map(v=>(v-m)**2)),within=sum(xs.map((g,i)=>variance(g,means[i]))),grand=sum(xs.map((g,i)=>g.length*means[i]))/n,between=sum(xs.map((g,i)=>g.length*(means[i]-grand)**2)),total=within+between;C(total>0,"All group values are constant");const dfb=k-1,dfw=n-k,msw=within/dfw,ss=xs.map((g,i)=>({n:g.length,mean:means[i]+offset,sample_variance:variance(g,means[i])/(g.length-1)}));r={groups:ss,items:n,df_between:dfb,df_within:dfw,ss_between:between,ss_within:within,f_statistic:msw>0?(between/dfb)/msw:null,eta_squared:between/total,omega_squared:(between-dfb*msw)/(total+msw),assumption:"Independent groups; descriptive one-way ANOVA effect sizes, omega squared may be negative; no p-value, equal-variance or causal claim"}}
 else if(route==="stats.hedges_g_summary"||route==="stats.glass_delta_summary"){const[nt,mt,vt]=summary(a.treated),[nc,mc,vc]=summary(a.control),d=mt-mc;
 if(route==="stats.hedges_g_summary"){const df=nt+nc-2,sd=Math.sqrt(((nt-1)*vt+(nc-1)*vc)/df);C(sd>0,"Pooled SD is zero");const j=correction(df);r={hedges_g:j*d/sd,cohen_d:d/sd,correction:j,df,assumption:"Independent groups, pooled sample SD and exact small-sample gamma correction; sign treated minus control, no causal or significance claim"}}
 else{const sd=Math.sqrt(vc);C(sd>0,"Control SD is zero");r={glass_delta:d/sd,control_sd:sd,assumption:"Independent groups; standardizes treated minus control by control sample SD only; no causal or significance claim"}}
 }else{const x=vec(a.treated),y=vec(a.control),n=x.length*y.length;let wins=0,losses=0;for(const v of x)for(const w of y){if(v>w)wins++;else if(v<w)losses++}r={delta:(wins-losses)/n,wins,losses,ties:n-wins-losses,pairs:n,assumption:"Independent groups; empirical pairwise ordinal dominance, ties count zero, sign treated minus control"}}
 C(Object.values(r).every(v=>typeof v!=="number"||Number.isFinite(v)),"Nonfinite effect statistic");return r;
}
const P12M_ROUTES={"stats.conformal_class_calibrate":"Marginal split conformal classification LAC threshold with exact finite-sample rank; rare sample may yield full set.","stats.conformal_classwise_calibrate":"Class-conditional split conformal LAC thresholds with explicit rare or absent class handling.","stats.conformal_class_sets":"Generate bounded classification prediction sets using supplied class thresholds.","stats.conformal_class_evaluate":"Measure empirical prediction-set coverage, size, and class coverage on supplied independent labels."};
Object.assign(GALAXY_ROUTES,P12M_ROUTES);Object.assign(GALAXY_FIELDS,{"stats.conformal_class_calibrate":["truth","probabilities","categories","alpha_basis_points"],"stats.conformal_classwise_calibrate":["truth","probabilities","categories","alpha_basis_points"],"stats.conformal_class_sets":["probabilities","thresholds","categories"],"stats.conformal_class_evaluate":["truth","sets","categories"]});
function p12mStatistics(route,a){
 const C=(x,m="Invalid conformal classification input")=>{if(!x)throw Error(m)},num=x=>{C(typeof x==="number"&&Number.isFinite(x)&&Math.abs(x)<=1e12);return x},integer=(x,l,h)=>{num(x);C(Number.isInteger(x)&&x>=l&&x<=h);return x},sum=x=>x.reduce((s,v)=>s+v,0),vec=(v,n=256)=>{C(Array.isArray(v)&&v.length>=1&&v.length<=n);return v.map(num)},k=integer(a.categories,2,12),labels=v=>vec(v).map(x=>integer(x,0,k-1)),probabilities=v=>{C(Array.isArray(v)&&v.length>=1&&v.length<=256);const p=v.map(row=>vec(row,12));C(p.every(row=>row.length===k&&row.every(x=>x>=0&&x<=1)&&Math.abs(sum(row)-1)<=1e-9));return p},threshold=(s,alpha)=>{const n=s.length,rank=Math.floor(((n+1)*(10000-alpha)+9999)/10000),trivial=rank>n;return [trivial?1:[...s].sort((a,b)=>a-b)[rank-1],rank,trivial]};let r;
 if(route==="stats.conformal_class_calibrate"||route==="stats.conformal_classwise_calibrate"){const y=labels(a.truth),p=probabilities(a.probabilities),n=y.length;C(p.length===n);const alpha=integer(a.alpha_basis_points,1,9999),scores=y.map((j,i)=>1-p[i][j]);
 if(route==="stats.conformal_class_calibrate"){const [t,rank,trivial]=threshold(scores,alpha);r={thresholds:Array(k).fill(t),rank,items:n,trivial_full_set:trivial,alpha_basis_points:alpha,assumption:"Marginal split conformal LAC: exchangeable held-out calibration and new examples, fixed previously trained predictor; no actual coverage guarantee without assumptions"}}
 else{const rows=Array.from({length:k},(_,j)=>{const x=scores.filter((_,i)=>y[i]===j),[t,rank,trivial]=threshold(x,alpha);return {category:j,n:x.length,threshold:t,rank,trivial_include_class:trivial}});r={thresholds:rows.map(x=>x.threshold),by_class:rows,items:n,alpha_basis_points:alpha,assumption:"Class-conditional split conformal LAC under within-class exchangeability and fixed predictor; rare or absent class can be included trivially"}}
 }else if(route==="stats.conformal_class_sets"){const p=probabilities(a.probabilities),t=vec(a.thresholds,12);C(t.length===k&&t.every(v=>v>=0&&v<=1));const sets=p.map(row=>row.map((x,j)=>[x,j]).filter(([x,j])=>1-x<=t[j]).map(([,j])=>j)),n=sets.length;r={sets,items:n,categories:k,mean_size:sum(sets.map(x=>x.length))/n,empty_sets:sets.filter(x=>!x.length).length,assumption:"Set uses inclusive score 1-probability <= corresponding supplied threshold; no coverage claim without independent calibration"}}
 else{const y=labels(a.truth),sets=a.sets,n=y.length;C(Array.isArray(sets)&&sets.length===n);const res=sets.map(row=>{C(Array.isArray(row)&&row.length<=k);const v=row.map(x=>integer(x,0,k-1));C(new Set(v).size===v.length,"Duplicate class in prediction set");return v}),hit=y.map((j,i)=>Number(res[i].includes(j))),rows=Array.from({length:k},(_,j)=>{const count=y.filter(v=>v===j).length,covered=sum(hit.filter((_,i)=>y[i]===j));return {category:j,items:count,covered,coverage:count?covered/count:null}});r={items:n,covered:sum(hit),coverage:sum(hit)/n,mean_size:sum(res.map(x=>x.length))/n,empty_sets:res.filter(x=>!x.length).length,by_class:rows,assumption:"Empirical coverage on supplied labels; use untouched test set and independently verified label quality; no future performance conclusion"}}
 return r;
}
const P12L_ROUTES={"stats.top_label_calibration":"Estimate confidence calibration of top predicted labels, output equal-width reliability bins and ECE.","stats.classwise_calibration":"Compute per-class one-vs-rest calibration, reliability bins and macro ECE.","stats.selective_risk_curve":"Describe risk versus coverage with grouped confidence ties and grouped area, not an operating recommendation.","stats.multiclass_ovr_auc":"Calculate one-vs-rest AUC by class and macro across defined classes; discrimination not calibration."};
Object.assign(GALAXY_ROUTES,P12L_ROUTES);Object.assign(GALAXY_FIELDS,{"stats.top_label_calibration":["truth","probabilities","categories","bins"],"stats.classwise_calibration":["truth","probabilities","categories","bins"],"stats.selective_risk_curve":["confidence","correct"],"stats.multiclass_ovr_auc":["truth","probabilities","categories"]});
function p12lStatistics(route,a){
 const C=(x,m="Invalid calibration input")=>{if(!x)throw Error(m)},num=x=>{C(typeof x==="number"&&Number.isFinite(x)&&Math.abs(x)<=1e12);return x},integer=(x,l,h)=>{num(x);C(Number.isInteger(x)&&x>=l&&x<=h);return x},sum=x=>x.reduce((s,v)=>s+v,0),vec=(v,n=256)=>{C(Array.isArray(v)&&v.length>=1&&v.length<=n);return v.map(num)},bins=(c,z,b)=>{const rows=Array.from({length:b},(_,i)=>{const v=c.map((x,j)=>[x,z[j]]).filter(([x])=>Math.min(b-1,Math.floor(x*b))===i),n=v.length;return {bin:i,count:n,mean_confidence:n?sum(v.map(x=>x[0]))/n:null,observed_frequency:n?sum(v.map(x=>x[1]))/n:null}});return [rows,sum(rows.filter(x=>x.count).map(x=>x.count*Math.abs(x.mean_confidence-x.observed_frequency)))/c.length]};let r;
 if(route==="stats.selective_risk_curve"){const c=vec(a.confidence),z=vec(a.correct).map(x=>integer(x,0,1)),n=c.length;C(n===z.length&&c.every(x=>x>=0&&x<=1));const groups=new Map();c.forEach((x,i)=>{const g=groups.get(x)??[0,0];g[0]++;g[1]+=1-z[i];groups.set(x,g)});let seen=0,errors=0,area=0;const points=[];for(const [threshold,[count,wrong]] of [...groups].sort((x,y)=>y[0]-x[0])){seen+=count;errors+=wrong;const risk=errors/seen;area+=count/n*risk;points.push({threshold,coverage:seen/n,risk,retained:seen})}r={points,grouped_aurc:area,items:n,assumption:"Equal-confidence items retained together; right-endpoint grouped area is descriptive, not a recommended threshold"}}
 else{const k=integer(a.categories,2,12),y=vec(a.truth).map(x=>integer(x,0,k-1)),n=y.length;C(Array.isArray(a.probabilities)&&a.probabilities.length===n);const p=a.probabilities.map(x=>vec(x,12));C(p.every(row=>row.length===k&&row.every(x=>x>=0&&x<=1)&&Math.abs(sum(row)-1)<=1e-9));
 if(route==="stats.top_label_calibration"){const b=integer(a.bins,2,20),c=p.map(row=>Math.max(...row)),pred=p.map((row,i)=>row.indexOf(c[i])),z=y.map((v,i)=>Number(v===pred[i])),[rows,e]=bins(c,z,b);r={bins:rows,ece:e,confidence:c,correct:z,items:n,assumption:"Equal-width bins [lo,hi), last includes 1; ties choose lowest class code; ECE is sample- and bin-dependent"}}
 else if(route==="stats.classwise_calibration"){const b=integer(a.bins,2,20),rows=Array.from({length:k},(_,j)=>{const z=y.map(x=>Number(x===j)),[x,e]=bins(p.map(row=>row[j]),z,b);return {category:j,support:sum(z),bins:x,ece:e}});r={classes:rows,macro_ece:sum(rows.map(x=>x.ece))/k,items:n,assumption:"One-vs-rest probability calibration, equal-width bins; absent classes included with observed frequency zero"}}
 else{const rows=Array.from({length:k},(_,j)=>{const pos=p.filter((_,i)=>y[i]===j).map(row=>row[j]),neg=p.filter((_,i)=>y[i]!==j).map(row=>row[j]);let score=null;if(pos.length&&neg.length){let s=0;for(const a of pos)for(const b of neg)s+=a>b?1:a===b?.5:0;score=s/(pos.length*neg.length)}return {category:j,support:pos.length,auc:score}}),valid=rows.filter(x=>x.auc!==null).map(x=>x.auc);r={classes:rows,macro_auc:valid.length?sum(valid)/valid.length:null,defined_classes:valid.length,items:n,assumption:"One-vs-rest discrimination AUC, equal class weight; undefined absent or all-positive classes excluded; not calibration"}}
 }return r;
}
const P12K_ROUTES={"stats.multiclass_confusion":"Build labelled multiclass confusion matrix, rows truth and columns predictions.","stats.multiclass_metrics":"Evaluate confusion matrix with class precision, recall, F1, balanced accuracy and MCC; absent cases are null.","stats.multiclass_log_loss":"Mean natural-log probability loss for supplied labels; zero observed probability refused.","stats.multiclass_brier":"Unscaled multiclass Brier score (0 to 2) from complete probability vectors and supplied labels."};
Object.assign(GALAXY_ROUTES,P12K_ROUTES);Object.assign(GALAXY_FIELDS,{"stats.multiclass_confusion":["truth","predicted","categories"],"stats.multiclass_metrics":["confusion"],"stats.multiclass_log_loss":["truth","probabilities","categories"],"stats.multiclass_brier":["truth","probabilities","categories"]});
function p12kStatistics(route,a){
 const C=(x,m="Invalid multiclass evaluation input")=>{if(!x)throw Error(m)},num=x=>{C(typeof x==="number"&&Number.isFinite(x)&&Math.abs(x)<=1e12);return x},integer=(x,l,h)=>{num(x);C(Number.isInteger(x)&&x>=l&&x<=h);return x},sum=x=>x.reduce((s,v)=>s+v,0),vec=(v,n=256)=>{C(Array.isArray(v)&&v.length>=1&&v.length<=n);return v.map(num)},labels=(v,k)=>vec(v).map(x=>integer(x,0,k-1));let r;
 if(route==="stats.multiclass_confusion"){const k=integer(a.categories,2,12),y=labels(a.truth,k),p=labels(a.predicted,k),n=y.length;C(n===p.length);const m=Array.from({length:k},()=>Array(k).fill(0));y.forEach((v,i)=>m[v][p[i]]++);r={confusion:m,items:n,categories:k,assumption:"Rows are supplied truth, columns predictions; no claim labels are valid or representative"}}
 else if(route==="stats.multiclass_metrics"){const m=a.confusion;C(Array.isArray(m)&&m.length>=2&&m.length<=12);const k=m.length;C(m.every(row=>Array.isArray(row)&&row.length===k));m.forEach(row=>row.forEach(x=>integer(x,0,1000000)));const rs=m.map(sum),cs=m.map((_,j)=>sum(m.map(row=>row[j]))),n=sum(rs);C(n>=1&&n<=1000000);const d=m.map((row,i)=>row[i]),t=sum(d),recall=d.map((v,i)=>rs[i]?v/rs[i]:null),precision=d.map((v,i)=>cs[i]?v/cs[i]:null),f1=d.map((v,i)=>rs[i]+cs[i]?2*v/(rs[i]+cs[i]):null),observed=recall.filter(x=>x!==null),valid=f1.filter(x=>x!==null),den=Math.sqrt((n*n-sum(rs.map(x=>x*x)))*(n*n-sum(cs.map(x=>x*x))));r={accuracy:t/n,balanced_accuracy:sum(observed)/observed.length,macro_f1:sum(valid)/valid.length,mcc:den?(n*t-sum(rs.map((x,i)=>x*cs[i])))/den:null,precision,recall,f1,support:rs,items:n,assumption:"Balanced accuracy averages observed truth classes; macro F1 averages classes present in truth or predictions; undefined class metrics and MCC are null"}}
 else{const k=integer(a.categories,2,12),y=labels(a.truth,k),n=y.length;C(Array.isArray(a.probabilities)&&a.probabilities.length===n);const rows=a.probabilities.map(row=>vec(row,12));C(rows.every(row=>row.length===k&&row.every(x=>x>=0&&x<=1)&&Math.abs(sum(row)-1)<=1e-9));
 if(route==="stats.multiclass_log_loss"){C(rows.every((row,i)=>row[y[i]]>0),"Zero probability for observed class gives infinite loss");r={log_loss:-sum(rows.map((row,i)=>Math.log(row[y[i]])))/n,items:n,categories:k,assumption:"Natural logarithm; exact zero assigned to observed class is refused rather than clipped"}}
 else r={brier:sum(rows.map((row,i)=>sum(row.map((x,j)=>(x-(j===y[i]?1:0))**2))))/n,items:n,categories:k,assumption:"Unscaled multiclass squared probability error, range 0 to 2; lower is better on supplied labels only"}}
 return r;
}
const P12J_ROUTES={"stats.cohen_kappa":"Nominal paired reviewer agreement beyond chance, with confusion matrix; not accuracy.","stats.weighted_kappa":"Linear or quadratic ordinal weighted kappa from confusion matrix; assumes equally spaced category codes.","stats.fleiss_kappa":"Nominal multi-rater agreement beyond chance from equal complete category counts per item.","stats.icc_absolute_single":"Two-way random absolute agreement single-measure ICC(2,1) for complete numeric ratings; descriptive, no confidence interval."};
Object.assign(GALAXY_ROUTES,P12J_ROUTES);Object.assign(GALAXY_FIELDS,{"stats.cohen_kappa":["ratings_a","ratings_b","categories"],"stats.weighted_kappa":["confusion","weighting"],"stats.fleiss_kappa":["counts"],"stats.icc_absolute_single":["ratings"]});
function p12jStatistics(route,a){
 const C=(x,m="Invalid agreement input")=>{if(!x)throw Error(m)},num=x=>{C(typeof x==="number"&&Number.isFinite(x)&&Math.abs(x)<=1e12);return x},integer=(x,l,h)=>{num(x);C(Number.isInteger(x)&&x>=l&&x<=h);return x},sum=x=>x.reduce((s,v)=>s+v,0),avg=x=>sum(x)/x.length,vec=(v,n=256)=>{C(Array.isArray(v)&&v.length>=1&&v.length<=n);return v.map(num)},matrix=(v,n=256,k=12,lim=1000000)=>{C(Array.isArray(v)&&v.length>=2&&v.length<=n&&v.every(x=>Array.isArray(x)&&x.length>=2&&x.length<=k));C(v.every(x=>x.length===v[0].length));return v.map(row=>row.map(x=>integer(x,0,lim)))};let r;
 if(route==="stats.cohen_kappa"){const k=integer(a.categories,2,12),x=vec(a.ratings_a).map(v=>integer(v,0,k-1)),y=vec(a.ratings_b).map(v=>integer(v,0,k-1)),n=x.length;C(n>=2&&y.length===n);const m=Array.from({length:k},()=>Array(k).fill(0));x.forEach((v,i)=>m[v][y[i]]++);const observed_agreement=sum(m.map((v,i)=>v[i]))/n,expected_agreement=sum(m.map((v,i)=>sum(v)*sum(m.map(row=>row[i]))))/(n*n);C(1-expected_agreement>1e-12,"Undefined chance correction");r={kappa:(observed_agreement-expected_agreement)/(1-expected_agreement),observed_agreement,expected_agreement,confusion:m,items:n,categories:k,assumption:"Two raters, paired complete nominal labels; agreement is not ground-truth accuracy"};}
 else if(route==="stats.weighted_kappa"){const m=matrix(a.confusion,12,12),k=m.length;C(m[0].length===k);const n=sum(m.map(sum)),mode=a.weighting;C(n>=2&&n<=1000000&&["linear","quadratic"].includes(mode));const power=mode==="linear"?1:2,rs=m.map(sum),cs=m.map((_,j)=>sum(m.map(row=>row[j])));let observed_disagreement=0,expected_disagreement=0;for(let i=0;i<k;i++)for(let j=0;j<k;j++){const w=(Math.abs(i-j)/(k-1))**power;observed_disagreement+=w*m[i][j]/n;expected_disagreement+=w*(rs[i]/n)*(cs[j]/n)}C(expected_disagreement>1e-12,"Undefined chance correction");r={kappa:1-observed_disagreement/expected_disagreement,observed_disagreement,expected_disagreement,weighting:mode,items:n,categories:k,assumption:"Ordered equally spaced category codes; weighting measures disagreement, not correctness"};}
 else if(route==="stats.fleiss_kappa"){const m=matrix(a.counts,256,12,64),n=m.length,k=m[0].length,raters=sum(m[0]);C(raters>=2&&raters<=64&&m.every(row=>sum(row)===raters));const p=m[0].map((_,j)=>sum(m.map(row=>row[j]))/(n*raters)),observed_agreement=avg(m.map(row=>sum(row.map(v=>v*(v-1)))/(raters*(raters-1)))),expected_agreement=sum(p.map(v=>v*v));C(1-expected_agreement>1e-12,"Undefined chance correction");r={kappa:(observed_agreement-expected_agreement)/(1-expected_agreement),observed_agreement,expected_agreement,items:n,raters_per_item:raters,categories:k,assumption:"Equal complete rating counts per item, nominal labels; no rater identity or ground truth"};}
 else if(route==="stats.icc_absolute_single"){C(Array.isArray(a.ratings)&&a.ratings.length>=2&&a.ratings.length<=128);const m=a.ratings.map(row=>vec(row,24)),n=m.length,k=m[0].length;C(k>=2&&m.every(row=>row.length===k));let g=avg(m.flat());const scale=Math.max(...m.flat().map(x=>Math.abs(x-g)));C(scale>0,"Constant ratings");const v=m.map(row=>row.map(x=>(x-g)/scale));g=avg(v.flat());const rs=v.map(avg),cs=v[0].map((_,j)=>avg(v.map(row=>row[j]))),msr=k*sum(rs.map(x=>(x-g)**2))/(n-1),msc=n*sum(cs.map(x=>(x-g)**2))/(k-1),mse=sum(v.map((row,i)=>sum(row.map((x,j)=>(x-rs[i]-cs[j]+g)**2))))/((n-1)*(k-1)),d=msr+(k-1)*mse+k*(msc-mse)/n;C(d>1e-12,"Undefined or near-degenerate ICC");r={icc:(msr-mse)/d,items:n,raters:k,model:"ICC(2,1) two-way random absolute agreement single measure",assumption:"Same complete set of raters for all items; descriptive ICC, no confidence interval or validity claim"};}
 else throw Error("Unknown agreement metric");JSON.stringify(r,(_,v)=>{C(typeof v!=="number"||Number.isFinite(v));return v});return r;
}
function galaxyCompute(route, a) {
 if(Object.hasOwn(P03_SITE_ROUTES,route)){execFields(a,GALAXY_FIELDS[route]);return p03SiteArtifacts(route,a)}
 if(Object.hasOwn(VECTOR_ARTIFACT_ROUTES,route))return vectorArtifact(route,a);
 if(Object.hasOwn(P12P_ROUTES,route))return p12pStatistics(route,a);
 if(Object.hasOwn(P12O_ROUTES,route))return p12oStatistics(route,a);
 if(Object.hasOwn(P12N_ROUTES,route))return p12nStatistics(route,a);
 if(Object.hasOwn(P12M_ROUTES,route))return p12mStatistics(route,a);
 if(Object.hasOwn(P12L_ROUTES,route))return p12lStatistics(route,a);
 if(Object.hasOwn(P12K_ROUTES,route))return p12kStatistics(route,a);
  if (Object.hasOwn(P11_GRAPH10_ROUTES, route)) return p11Graph10(route,a);
  if (Object.hasOwn(P11_GRAPH11_ROUTES, route)) return p11Graph11(route,a);
  if (Object.hasOwn(P11_GRAPH12_ROUTES, route)) return p11Graph12(route,a);
  if (Object.hasOwn(P11_GRAPH13_ROUTES, route)) return p11Graph13(route,a);
  if (Object.hasOwn(P11_GRAPH14_ROUTES, route)) return p11Graph14(route,a);
  if (Object.hasOwn(P11_GRAPH15_ROUTES, route)) return p11Graph15(route,a);
  if (Object.hasOwn(P11_GRAPH16_ROUTES, route)) return p11Graph16(route,a);
 if(Object.hasOwn(P12J_ROUTES,route))return p12jStatistics(route,a);
  if (Object.hasOwn(P11_GRAPH9_ROUTES, route)) return p11Graph9(route,a);
 if(Object.hasOwn(P12I_ROUTES,route))return p12iStatistics(route,a);
  if (Object.hasOwn(P11_GRAPH8_ROUTES, route)) return p11Graph8(route,a);
 if(Object.hasOwn(P12H_ROUTES,route))return p12hStatistics(route,a);
  if (Object.hasOwn(P11_GRAPH7_ROUTES, route)) return p11Graph7(route,a);
 if(Object.hasOwn(P12G_ROUTES,route))return p12gStatistics(route,a);
  if (Object.hasOwn(P11_GRAPH6_ROUTES, route)) return p11Graph6(route,a);
 if(Object.hasOwn(P12F_ROUTES,route))return p12fStatistics(route,a);
  if (Object.hasOwn(P11_GRAPH5_ROUTES, route)) return p11Graph5(route,a);
 if (Object.hasOwn(P12E_ROUTES,route)) return p12eStatistics(route,a);
  if (Object.hasOwn(P11_GRAPH4_ROUTES, route)) return p11Graph4(route,a);
  if (Object.hasOwn(P11_GRAPH3_ROUTES, route)) return p11Graph3(route,a);
  if (Object.hasOwn(P11_GRAPH2_ROUTES, route)) return p11Graph2(route,a);
  if (Object.hasOwn(P11_ROUTES, route)) return p11Compute(route,a);
  if (Object.hasOwn(P12D_ROUTES,route)) return p12dStatistics(route,a);
  if (Object.hasOwn(P12C_ROUTES,route)) return p12cStatistics(route,a);
  if (Object.hasOwn(P12B_ROUTES,route)) return p12bStatistics(route,a);
  if (Object.hasOwn(P12_STAT_ROUTES,route)) return p12Statistics(route,a);
  const check=(ok, msg="Invalid numeric input or incompatible dimensions")=>{if(!ok)throw new Error(msg)};
  check(typeof route==="string"&&Object.hasOwn(GALAXY_ROUTES,route),"Unknown computation");
  const keys=GALAXY_FIELDS[route];
  check(a && typeof a==="object" && !Array.isArray(a) && keys.length===Object.keys(a).length && keys.every(k=>Object.hasOwn(a,k)), "Use exactly these fields: "+keys.join(", "));
  check(new TextEncoder().encode(JSON.stringify(a)).length<=32768,"Input exceeds 32 KiB");
  if(Object.hasOwn(P04_SCIENCE_ROUTES,route))return p04ScienceCompute(route,a);
  if(Object.hasOwn(P04_WAVE2_ROUTES,route))return p04Wave2(route,a);
  if(Object.hasOwn(P04_WAVE3_ROUTES,route))return p04Wave3(route,a);
  if(Object.hasOwn(P04_WAVE4_ROUTES,route))return p04Wave4(route,a);
  if(Object.hasOwn(P04_WAVE17_ROUTES,route))return p04Wave17(route,a);
  if(Object.hasOwn(P04_WAVE16_ROUTES,route))return p04Wave16(route,a);
  if(Object.hasOwn(P04_WAVE14_ROUTES,route))return p04Wave14(route,a);
  if(Object.hasOwn(P04_WAVE13_ROUTES,route))return p04Wave13(route,a);
  if(Object.hasOwn(P04_WAVE12_ROUTES,route))return p04Wave12(route,a);
  if(Object.hasOwn(P04_WAVE11_ROUTES,route))return p04Wave11(route,a);
  if(Object.hasOwn(P04_WAVE10_ROUTES,route))return p04Wave10(route,a);
  if(Object.hasOwn(P04_WAVE9_ROUTES,route))return p04Wave9(route,a);
  if(Object.hasOwn(P04_WAVE8_ROUTES,route))return p04Wave8(route,a);
  if(Object.hasOwn(P04_WAVE7_ROUTES,route))return p04Wave7(route,a);
  if(Object.hasOwn(P04_WAVE6_ROUTES,route))return p04Wave6(route,a);
  if(Object.hasOwn(P04_WAVE5_ROUTES,route))return p04Wave5(route,a);
  const num=v=>Number.isFinite(v)&&Math.abs(v)<=1e12;
  const int=(v,n,lo=0)=>Number.isInteger(v)&&v>=lo&&v<=n;
  const arr=(v,n=256,m=1)=>Array.isArray(v)&&int(v.length,n,m);
  const sum=v=>v.reduce((x,y)=>x+y,0), mean=v=>sum(v)/v.length;
  const span=n=>Array.from({length:n},(_,i)=>i), asc=(x,y)=>x-y;
  for(const k of keys){
    const v=a[k];
    if(route.startsWith("text."))check(typeof v==="string"&&[...v].length<=256,"Use strings up to 256 code points");
    else if(["matrix","points","edges","jobs","layers","intervals"].includes(k)&&route!=="numerics.interpolate"){
      const width=k==="matrix"?v?.length:k==="jobs"||k==="edges"&&["graph.shortest_path","graph.spanning_tree"].includes(route)?3:2;
      check(arr(v,k==="matrix"?24:256,k==="edges"?0:1)&&v.every(row=>arr(row,width,width)&&row.every(num)));
    }else if(["x","y","values","counts","actual","predicted","points","rhs","durations","from","to","point","kernel","seconds","weights"].includes(k)){
      check(arr(v)&&v.every(num));
    }else check(num(v));
  }
  let {x,y,values:v,actual, predicted,edges,points:p}=a;
  if(x)check(x.length===y.length&&x.length>=2);
  if(actual)check(actual.length===predicted.length);
  if(Object.hasOwn(a,"horizon"))check(int(a.horizon,128,1));
  if(route==="numerics.integrate"||route==="numerics.interpolate")check(x.every((u,i)=>!i||u>x[i-1]),"x must be strictly increasing");
  if(edges){
    const n=route==="graph.matching"?a.left:route==="graph.critical_path"?a.durations.length:a.nodes;
    const m=route==="graph.matching"?a.right:n;
    check(int(n,128,1)&&int(m,128,1)&&edges.every(([u,w])=>int(u,n-1)&&int(w,m-1)),"Vertices must be zero-based and in bounds");
  }
  const result=solve();
  JSON.stringify(result,(_,u)=>{check(typeof u!=="number"||Number.isFinite(u),"Result exceeds numeric range");return u});
  return result;
  function solve(){
    switch(route){
      case "stats.wilson":{
        const n=a.trials,z=1.959963984540054;
        check(int(n,1e12,1)&&int(a.successes,n));
        const rate=a.successes/n,d=1+z*z/n,c=(rate+z*z/(2*n))/d,h=z*Math.sqrt((rate*(1-rate)+z*z/(4*n))/n)/d;
        return {rate,lower:Math.max(0,c-h),upper:Math.min(1,c+h)};
      }
      case "stats.entropy":{
        const n=sum(a.counts);check(n>0&&a.counts.every(t=>t>=0));
        const bits=-sum(a.counts.filter(t=>t>0).map(t=>t/n*Math.log2(t/n)));
        return {bits,effective_categories:2**bits};
      }
      case "stats.classification":{
        check([...actual,...predicted].every(t=>int(t,1)));
        let tp=0,tn=0,fp=0,fn=0;
        actual.forEach((t,i)=>{if(t)predicted[i]?tp++:fn++;else predicted[i]?fp++:tn++});
        const div=(a,b)=>b?a/b:null;
        return {tp,tn,fp,fn,accuracy:(tp+tn)/actual.length,precision:div(tp,tp+fp),recall:div(tp,tp+fn),f1:div(2*tp,2*tp+fp+fn)};
      }
      case "stats.spearman":{
        const rank=v=>{const w=v.slice().sort(asc);return v.map(z=>(w.indexOf(z)+w.lastIndexOf(z)-v.length+1)/2)};
        const u=rank(x),w=rank(y),sd=Math.hypot(...u)*Math.hypot(...w);check(sd>0);
        return {rho:Math.max(-1,Math.min(1,sum(u.map((z,i)=>z*w[i]))/sd))};
      }
      case "stats.outliers":{
        check(v.length>=4);const t=v.slice().sort(asc);
        const q=h=>{const b=h*(t.length-1),i=Math.floor(b);return t[i]+(b-i)*(t[i+1]-t[i])};
        const q1=q(.25),q3=q(.75),d=1.5*(q3-q1),lower=q1-d,upper=q3+d;
        return {q1,q3,lower,upper,indices:span(v.length).filter(i=>v[i]<lower||v[i]>upper)};
      }
      case "forecast.holt":{
        check(v.length>=2&&a.alpha>0&&a.alpha<=1&&a.beta>=0&&a.beta<=1);
        let level=v[0],trend=v[1]-v[0];
        for(const value of v.slice(1)){let prev=level;level=a.alpha*value+(1-a.alpha)*(level+trend);trend=a.beta*(level-prev)+(1-a.beta)*trend}
        return {level,trend,forecast:span(a.horizon).map(i=>level+(i+1)*trend)};
      }
      case "forecast.seasonal_naive":{
        check(int(a.period,v.length,1));return {forecast:span(a.horizon).map(i=>v[v.length-a.period+i%a.period])};
      }
      case "forecast.errors":{
        let e=actual.map((t,i)=>predicted[i]-t);return {mae:mean(e.map(Math.abs)),rmse:Math.sqrt(mean(e.map(t=>t*t))),bias:mean(e)};
      }
      case "forecast.autocorrelation":{
        check(int(a.lags,v.length-1,1)&&Math.min(...v)!==Math.max(...v));
        let c=mean(v),u=v.map(t=>t-c),s=sum(u.map(t=>t*t)),lags=span(a.lags).map(i=>i+1);
        return {lags,acf:lags.map(h=>sum(u.slice(h).map((t,i)=>t*u[i]))/s)};
      }
      case "forecast.split_mean":{
        let n=v.length,k=a.min_segment;check(int(k,Math.floor(n/2),1));let best;
        for(let i=k;i<=n-k;i++){let l=mean(v.slice(0,i)),r=mean(v.slice(i)),gain=i*(n-i)/n*(l-r)**2;
          if(!best||gain>best.gain)best={split:i,left_mean:l,right_mean:r,gain}}
        return best;
      }
      case "numerics.integrate":return {area:sum(x.slice(1).map((t,i)=>(t-x[i])*(y[i]+y[i+1])/2))};
      case "numerics.gradient":{
        check(a.spacing>0&&v.length>=3);const n=v.length-1;
        return {derivative:v.map((t,i)=>(i===0?-3*t+4*v[1]-v[2]:i===n?3*t-4*v[n-1]+v[n-2]:v[i+1]-v[i-1])/(2*a.spacing))};
      }
      case "numerics.interpolate":return {values:p.map(t=>{check(t>=x[0]&&t<=x.at(-1));let i=x.findIndex(u=>u>=t);return x[i]===t?y[i]:y[i-1]+(t-x[i-1])/(x[i]-x[i-1])*(y[i]-y[i-1])})};
      case "numerics.solve":{
        const n=a.matrix.length,scale=Math.max(...a.matrix.flat().map(Math.abs));check(a.rhs.length===n&&scale>0);
        const b=a.matrix.map((row,i)=>row.concat(a.rhs[i]));
        for(let i=0;i<n;i++){
          let pivot=i;for(let j=i+1;j<n;j++)if(Math.abs(b[j][i])>Math.abs(b[pivot][i]))pivot=j;
          [b[i],b[pivot]]=[b[pivot],b[i]];const d=b[i][i];check(Math.abs(d)>1e-12*scale,"Singular or poorly scaled system");
          for(let k=i;k<=n;k++)b[i][k]/=d;
          for(let j=0;j<n;j++)if(i!==j){let w=b[j][i];for(let k=i;k<=n;k++)b[j][k]-=w*b[i][k]}
        }
        const solution=b.map(row=>row[n]);
        return {solution,max_abs_residual:Math.max(...a.matrix.map((row,i)=>Math.abs(sum(row.map((t,j)=>t*solution[j]))-a.rhs[i])))};
      }
      case "numerics.principal_axis":{
        const cx=mean(x),cy=mean(y),u=mean(x.map(t=>(t-cx)**2)),w=mean(y.map(t=>(t-cy)**2)),s=mean(x.map((t,i)=>(t-cx)*(y[i]-cy))),gap=Math.hypot(u-w,2*s);
        check(gap>1e-12*(u+w),"No unique principal axis");return {major:(u+w+gap)/2,minor:Math.max(0,(u+w-gap)/2),angle_deg:Math.atan2(2*s,u-w)*90/Math.PI};
      }
      case "graph.shortest_path":{
        let {nodes:n,start,end}=a;check(int(start,n-1)&&int(end,n-1)&&edges.every(e=>e[2]>=0));
        let d=Array(n).fill(Infinity),prev=Array(n).fill(-1),visited=new Set();d[start]=0;
        for(let k=0;k<n;k++){
          let u=-1;for(let i=0;i<n;i++)if(!visited.has(i)&&d[i]<(u<0?Infinity:d[u]))u=i;
          if(u<0||u===end)break;visited.add(u);
          for(let [i,j,cost]of edges)if(i===u&&d[u]+cost<d[j]){d[j]=d[u]+cost;prev[j]=i}
        }
        const path=[];if(!Number.isFinite(d[end]))return {distance:null,path};
        for(let i=end;i>=0;i=prev[i])path.unshift(i);return {distance:d[end],path};
      }
      case "graph.components":case "graph.spanning_tree":{
        let ids=span(a.nodes),forest=[],cost=0,tree=route==="graph.spanning_tree";
        for(let e of tree?edges.slice().sort((u,w)=>u[2]-w[2]):edges){
          let i=ids[e[0]],j=ids[e[1]];if(i===j)continue;ids=ids.map(t=>t===j?i:t);
          if(tree){forest.push(e);cost+=e[2]}
        }
        if(tree){check(forest.length===a.nodes-1,"Graph is disconnected");return {cost,edges:forest}}
        return {components:[...new Set(ids)].map(k=>span(a.nodes).filter(i=>ids[i]===k))};
      }
      case "graph.matching":{
        const bound=Array(a.right).fill(-1),adj=span(a.left).map(()=>[]);for(let [i,j]of edges)adj[i].push(j);
        function visit(i,seen){for(let j of adj[i])if(!seen.has(j)){seen.add(j);if(bound[j]===-1||visit(bound[j],seen)){bound[j]=i;return true}}return false}
        for(let i=0;i<a.left;i++)visit(i,new Set());let pairs=bound.flatMap((i,j)=>i<0?[]:[[i,j]]);return {size:pairs.length,pairs};
      }
      case "graph.critical_path":{
        let d=a.durations,n=d.length;check(d.every(t=>t>=0));
        let start=Array(n).fill(0),finish=[],prev=Array(n).fill(-1),deg=Array(n).fill(0);
        for(let [i,j]of edges)deg[j]++;let q=span(n).filter(i=>!deg[i]);
        for(let i of q){finish[i]=start[i]+d[i];for(let [u,j] of edges)if(i===u){
          if(finish[i]>start[j]||prev[j]<0){start[j]=finish[i];prev[j]=i}
          if(!--deg[j])q.push(j)
        }}
        check(q.length===n,"Cyclic dependencies");let duration=Math.max(...finish),path=[];
        for(let i=finish.indexOf(duration);i>=0;i=prev[i])path.unshift(i);
        return {start,finish,duration,path};
      }
      case "geo.great_circle":{
        const rad=Math.PI/180;
        for(const z of [a.from,a.to])check(z.length===2&&Math.abs(z[0])<=90&&Math.abs(z[1])<=180);
        const m=a.from[0]*rad,n=a.to[0]*rad,t=(a.to[1]-a.from[1])*rad;
        const u=Math.sin(t)*Math.cos(n),w=Math.cos(m)*Math.sin(n)-Math.sin(m)*Math.cos(n)*Math.cos(t),d=Math.sin(m)*Math.sin(n)+Math.cos(m)*Math.cos(n)*Math.cos(t),cross=Math.hypot(u,w);
        return {km:6371.0088*Math.atan2(cross,d),bearing_deg:cross<1e-14||Math.abs(a.from[0])===90?null:(Math.atan2(u,w)/rad+360)%360};
      }
      case "geo.map_tile":{
        check(Math.abs(a.lat)<=85.05112878&&Math.abs(a.lon)<=180&&int(a.zoom,24));
        let n=2**a.zoom,clamp=x=>Math.max(0,Math.min(n-1,Math.floor(n*x)));
        return {x:clamp((180+a.lon)/360),y:clamp((1-Math.asinh(Math.tan(a.lat*Math.PI/180))/Math.PI)/2),z:a.zoom};
      }
      case "geometry.polygon":{
        check(p.length>=3);let s=0,cx=0,cy=0,perimeter=0;
        for(let i=0;i<p.length;i++){
          let [x,y]=p[i],[u,w]=p[(i+1)%p.length],d=x*w-y*u;
          s+=d;cx+=(x+u)*d;cy+=(y+w)*d;perimeter+=Math.hypot(x-u,y-w)
        }
        check(s!==0);return {area:Math.abs(s)/2,perimeter,centroid:[cx/(3*s),cy/(3*s)]};
      }
      case "geometry.convex_hull":{
        const sorted=p.slice().sort((u,w)=>u[0]-w[0]||u[1]-w[1]).filter((u,i,a)=>!i||u[0]!==a[i-1][0]||u[1]!==a[i-1][1]);
        const cross=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
        const half=v=>{let h=[];for(let u of v){while(h.length>=2&&cross(h.at(-2),h.at(-1),u)<=0)h.pop();h.push(u)}return h.slice(0,-1)};
        return {hull:sorted.length===1?sorted:half(sorted).concat(half(sorted.reverse()))};
      }
      case "geometry.nearest_path":{
        check(p.length>=2&&a.point.length===2);let best,along=0;
        for(let i=0;i<p.length-1;i++){
          let [x,y]=p[i],dx=p[i+1][0]-x,dy=p[i+1][1]-y,n=dx*dx+dy*dy;
          let q=n?Math.max(0,Math.min(1,((a.point[0]-x)*dx+(a.point[1]-y)*dy)/n)):0;
          let point=[x+dx*q,y+dy*q],distance=Math.hypot(a.point[0]-point[0],a.point[1]-point[1]);
          if(!best||distance<best.distance)best={point,distance,segment:i,along:along+Math.sqrt(n)*q};along+=Math.sqrt(n)
        }
        return best;
      }
      case "signal.spectrum":{
        const n=v.length;check(n>=2&&n<=128&&a.sample_hz>0);const bins=span(Math.floor(n/2)+1);
        return {hz:bins.map(i=>i*a.sample_hz/n),amplitudes:bins.map(k=>{let re=0,im=0;v.forEach((z,i)=>{let t=2*Math.PI*k*i/n;re+=z*Math.cos(t);im-=z*Math.sin(t)});return Math.hypot(re,im)/n*(k&&2*k!==n?2:1)})};
      }
      case "signal.convolve":{
        const values=Array(v.length+a.kernel.length-1).fill(0);v.forEach((z,i)=>a.kernel.forEach((k,j)=>values[i+j]+=z*k));return {values};
      }
      case "signal.peaks":{
        check(v.length>=3);let indices=[];
        for(let i=1;i<v.length-1;i++){let j=i;while(j+1<v.length&&v[j+1]===v[i])j++;if(v[i]>=a.threshold&&v[i]>v[i-1]&&v[i]>v[j+1])indices.push(Math.floor((i+j)/2));i=j}
        return {indices,heights:indices.map(i=>v[i])};
      }
      case "physics.rc_step":{
        const tau_seconds=a.ohm*a.farad;check(a.ohm>0&&a.farad>0&&tau_seconds>0&&a.seconds.every(x=>x>=0));
        return {tau_seconds,volts:a.seconds.map(t=>a.initial_v+(a.supply_v-a.initial_v)*-Math.expm1(-t/tau_seconds))};
      }
      case "physics.wall_heat":{
        check(a.layers.every(([d,k])=>d>0&&k>0)&&a.area_m2>0&&a.inside_c>=-273.15&&a.outside_c>=-273.15);
        let r=a.layers.map(([d,k])=>d/k/a.area_m2),resistance_k_per_w=sum(r),heat_w=(a.inside_c-a.outside_c)/resistance_k_per_w,boundary_c=[a.inside_c];
        for(let v of r)boundary_c.push(boundary_c.at(-1)-heat_w*v);return {resistance_k_per_w,heat_w,boundary_c};
      }
      case "optimize.knapsack":{
        let n=v.length,c=a.capacity,w=a.weights;check(n<=64&&w.length===n&&int(c,1024)&&w.every(t=>int(t,1e9,1)));
        const table=[Array(c+1).fill(0)];for(let i=0;i<n;i++){let last=table.at(-1);table.push(last.map((z,j)=>j<w[i]?z:Math.max(z,last[j-w[i]]+v[i])))}
        const value=table[n][c],indices=[];for(let i=n-1;i>=0;i--)if(table[i+1][c]>table[i][c]){indices.unshift(i);c-=w[i]}return {value,indices};
      }
      case "optimize.schedule":{
        const jobs=a.jobs.map((j,i)=>[...j,i]).sort((u,v)=>u[1]-v[1]);check(jobs.every(([x,y])=>x<y));
        const scores=[0],prev=[];jobs.forEach(([x,y,v],i)=>{let j=i;while(j>0&&jobs[j-1][1]>x)j--;prev.push(j);scores.push(Math.max(scores[i],scores[j]+v))});
        let indices=[];for(let n=jobs.length;n>0;)if(scores[n]>scores[n-1]){indices.unshift(jobs[n-1][3]);n=prev[n-1]}else n--;
        return {value:scores.at(-1),indices};
      }
      case "interval.union":{
        let intervals=[];for(let [x,y]of a.intervals.slice().sort((p,q)=>p[0]-q[0])){check(x<=y);let t=intervals.at(-1);if(!t||t[1]<x)intervals.push([x,y]);else t[1]=Math.max(t[1],y)}
        return {intervals,length:sum(intervals.map(([x,y])=>y-x))};
      }
      case "text.edit_distance":case "text.common_substring":{
        let l=[...a.left],r=[...a.right];const edit=route==="text.edit_distance";
        if(edit){
          let start=0,leftEnd=l.length,rightEnd=r.length;
          while(start<Math.min(leftEnd,rightEnd)&&l[start]===r[start])start++;
          while(leftEnd>start&&rightEnd>start&&l[leftEnd-1]===r[rightEnd-1]){leftEnd--;rightEnd--}
          l=l.slice(start,leftEnd);r=r.slice(start,rightEnd);
        }
        let prev=span(r.length+1).map(x=>edit?x:0),length=0,left_start=0,right_start=0;
        for(let i=0;i<l.length;i++){
          let row=[edit?i+1:0];
          for(let j=0;j<r.length;j++){
            if(edit)row.push(l[i]===r[j]?prev[j]:1+Math.min(prev[j],prev[j+1],row[j]));
            else{let n=l[i]===r[j]?prev[j]+1:0;row.push(n);if(n>length){length=n;left_start=i+1-n;right_start=j+1-n}}
          }
          prev=row;
        }
        return edit?{distance:prev.at(-1)}:{text:l.slice(left_start,left_start+length).join(""),length,left_start,right_start};
      }
      default:throw new Error("Unknown computation");
    }
  }
}
const DEV_ROUTES={
"dev.semver_compare":"Strict SemVer 2.0.0 precedence compare; build metadata ignored",
"dev.semver_select":"Select best supplied SemVer using explicit comparator conjunction; no package-manager range aliases",
"dev.dependency_audit":"Check supplied flat installed SemVer inventory against explicit dependency constraints",
"dev.license_policy":"Evaluate bounded SPDX-style boolean expression against caller-provided allow/deny identifiers; unknown is review, not legal advice",
"dev.lock_diff":"Compare supplied normalized flat lock entries (name, SemVer, opaque integrity) and flag same-version changes",
"dev.manifest_verify":"Verify claimed SHA-256 manifests; compares supplied digests and does not read files",
"dev.patch_lines":"Apply exact non-overlapping zero-based line hunks to supplied lines; no file writes, fuzzy matching or code execution",
"dev.declaration_diff":"Compare supplied scoped dependency declarations, treating constraints as opaque strings; no dependency resolution",
"dev.api_contract_diff":"Compare supplied public symbol kinds and opaque signatures; flags removals or changes for review, not semantic compatibility proof"
};
function devCheck(ok,msg="Invalid developer input"){if(!ok)throw new ExecRefused(msg)}
const devString=(v,limit=256)=>{devCheck(typeof v==="string"&&v.length>0&&v.length<=limit&&!/[^ -~]/.test(v));return v};
const devSeq=(v,limit=256)=>{devCheck(Array.isArray(v)&&v.length<=limit);return v};
const devSign=(x,y)=>x>y?1:x<y?-1:0;
const devNum=(x,y)=>devSign(x.length,y.length)||devSign(x,y);
const devVersion=(v)=>{
 let m=devString(v).match(/^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$/);
 devCheck(m,"Strict SemVer required");
 let p=m[4]?m[4].split("."):[];
 devCheck(p.every(x=>!/^0[0-9]+$/.test(x)),"Invalid leading zero");return [m.slice(1,4),p];
};
function devCmp(a,b){
 let [x,p]=devVersion(a),[y,q]=devVersion(b);
 for(let i=0;i<3;i++){let n=devNum(x[i],y[i]);if(n)return n}
 if(!p.length||!q.length)return devSign(!p.length,!q.length);
 for(let i=0;i<Math.min(p.length,q.length);i++){
  let u=p[i],v=q[i];if(u===v)continue;let un=/^[0-9]+$/.test(u),vn=/^[0-9]+$/.test(v);
  if(un&&vn)return devNum(u,v);if(un!==vn)return un?-1:1;return devSign(u,v);
 }
 return devSign(p.length,q.length)
}
function devConstraint(v){let m=devString(v).match(/^(<=|>=|=|<|>)(.+)$/);devCheck(m,"Explicit comparator required");devVersion(m[2]);return [m[1],m[2]]}
function devPasses(v,c){let [op,t]=devConstraint(c),n=devCmp(v,t);return {"<":n<0,"<=":n<=0,">":n>0,">=":n>=0,"=":n===0}[op]}
function devName(v){devCheck(/^[A-Za-z0-9@][A-Za-z0-9@/_.-]{0,127}$/.test(devString(v,128)));return v}
function devPath(v){devCheck(devString(v).split("/").every(p=>/^[A-Za-z0-9_.-]{1,100}$/.test(p)&&p!=="."&&p!==".."),"Expected normalized relative ASCII path");return v}
function devRows(v,width,first=devName){
 let out=new Map();
 for(let r of devSeq(v)){devCheck(Array.isArray(r)&&r.length===width);let k=first(r[0]);devCheck(!out.has(k),"Duplicate identity");out.set(k,r.slice(1))}
 return out
}
const devIdent=/^[A-Za-z0-9][A-Za-z0-9.+:-]{0,127}(?: WITH [A-Za-z0-9][A-Za-z0-9.+:-]{0,127})?$/;
function devLicense(a){
 const exp=devString(a.expression,512),allowed=new Set(),denied=new Set(),operators=new Set(["AND","OR","WITH","(",")"]);
 for(const [vals,dest] of [[a.allowed,allowed],[a.denied,denied]])for(const x of devSeq(vals)){devCheck(devIdent.test(devString(x))&&!operators.has(x)&&!dest.has(x));dest.add(x)}
 devCheck(![...allowed].some(x=>denied.has(x)),"Conflicting policy");
 const tokens=exp.match(/\(|\)|[A-Za-z0-9][A-Za-z0-9.+:-]*/g)||[];
 devCheck(tokens.join("")===exp.replace(/ /g,"")&&tokens.length>0&&tokens.length<=128,"Malformed expression");
 let i=0,ids=new Set();
 function atom(d){
  devCheck(i<tokens.length&&d<=24,"Malformed or too deeply nested expression");
  if(tokens[i]==="("){i++;let v=or(d+1);devCheck(tokens[i]===")");i++;return v}
  let k=tokens[i++];devCheck(!operators.has(k)&&devIdent.test(k));
  if(tokens[i]==="WITH"){i++;devCheck(i<tokens.length&&!operators.has(tokens[i]));k+=" WITH "+tokens[i++];devCheck(devIdent.test(k))}
  ids.add(k);return allowed.has(k)?2:denied.has(k)?0:1
 }
 function and(d){let res=atom(d);while(tokens[i]==="AND"){i++;res=Math.min(res,atom(d))}return res}
 function or(d){let res=and(d);while(tokens[i]==="OR"){i++;res=Math.max(res,and(d))}return res}
 let result=or(0);devCheck(i===tokens.length,"Trailing expression token");
 return {decision:["DENY","REVIEW","ALLOW"][result],identifiers:[...ids].sort(),unknown:[...ids].filter(k=>!allowed.has(k)&&!denied.has(k)).sort()}
}
function devLines(v){return devSeq(v).map(x=>{devCheck(typeof x==="string"&&x.length<=512&&!/[^\t -~]/.test(x),"Expected bounded ASCII line");return x})}
function devDeclarations(v){let out=new Map();for(const r of devSeq(v)){devCheck(Array.isArray(r)&&r.length===3);let [scope,n,c]=r;devCheck(["runtime","dev","peer","optional"].includes(scope));let k=scope+"\0"+devName(n);devCheck(!out.has(k),"Duplicate scoped dependency");out.set(k,devString(c,256))}return out}
function devPatch(a){let src=devLines(a.source),out=[],cursor=0,last=-1,removed=0,inserted=0;for(const h of devSeq(a.hunks,64)){execFields(h,["start","remove","insert"]);let start=h.start,old=devLines(h.remove),next=devLines(h.insert);devCheck(Number.isSafeInteger(start)&&cursor<=start&&start<=src.length&&start>last&&start+old.length<=src.length&&(old.length||next.length),"Invalid/overlapping hunk");devCheck(old.every((x,i)=>src[start+i]===x),"Exact source mismatch");out.push(...src.slice(cursor,start),...next);cursor=start+old.length;last=start;removed+=old.length;inserted+=next.length;devCheck(out.length<=512,"Output line cap")}out.push(...src.slice(cursor));devCheck(out.length<=512&&out.reduce((n,x)=>n+x.length+1,0)<=32768,"Output cap");return {lines:out,removed,inserted}}
const devPep440=v=>{
 const m=devString(v,256).match(/^(?:(0|[1-9][0-9]*)!)?((?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){0,11})(?:(a|b|rc)(0|[1-9][0-9]*))?(?:\.post(0|[1-9][0-9]*))?(?:\.dev(0|[1-9][0-9]*))?(?:\+([a-z0-9]+(?:\.[a-z0-9]+)*))?$/);
 devCheck(m,"Canonical lowercase PEP 440 subset required");
 const [,epoch,rel,pre,pn,post,dev,local]=m,n=x=>[x.length,x];
 const rr=rel.split('.');while(rr.length<12)rr.push('0');
 const prekey=pre===undefined&&post===undefined&&dev!==undefined?[-1]:pre===undefined?[3]:[['a','b','rc'].indexOf(pre),n(pn)];
 const loc=local===undefined?[]:local.split('.').map(x=>{if(/^[0-9]+$/.test(x)){const k=x.replace(/^0+/,'')||'0';return [1,k.length,k]}return [0,0,x]});
 return [n(epoch??'0'),rr.map(n),prekey,post===undefined?[-1]:[0,n(post)],dev===undefined?[1]:[0,n(dev)],loc];
};
function devPepCmp(a,b){
 const cmp=(x,y)=>{if(Array.isArray(x)&&Array.isArray(y)){for(let i=0;i<Math.min(x.length,y.length);i++){const n=cmp(x[i],y[i]);if(n)return n}return devSign(x.length,y.length)}return devSign(x,y)};
 return cmp(devPep440(a),devPep440(b));
}
function devProject(x){devCheck(/^[A-Za-z0-9](?:[A-Za-z0-9._-]{0,126}[A-Za-z0-9])?$/.test(x),"Invalid project or extra name");return x.toLowerCase().replace(/[-_.]+/g,'-')}
function devPins(a){
 let ignored=0;const pins=[],seen=new Set();
 for(let raw of devLines(a.lines)){
  raw=raw.trim();if(!raw||raw.startsWith('#')){ignored++;continue}
  const m=raw.match(/^([A-Za-z0-9._-]+)(?:\[([A-Za-z0-9._-]+(?:,[A-Za-z0-9._-]+)*)\])?==([^ \t]+)$/);
  devCheck(m,"Only exact pinned requirements, no URLs, options or markers");const project=devProject(m[1]),version=m[3];devPep440(version);
  const extras=m[2]?m[2].split(',').map(devProject):[];
  devCheck(new Set(extras).size===extras.length&&!seen.has(project),"Duplicate normalized project or extra");seen.add(project);pins.push({project,extras:extras.sort(),version});
 }
 return {pins,ignored_lines:ignored};
}
function devConflict(a){
 const vs=devSeq(a.versions),req=devSeq(a.requirements,32);devCheck(typeof a.include_prerelease==='boolean');
 vs.forEach(devVersion);devCheck(new Set(vs).size===vs.length,"Duplicate candidate version");
 const seen=new Set(),clauses=req.map(r=>{devCheck(Array.isArray(r)&&r.length===2);const n=devName(r[0]),c=r[1];devConstraint(c);const k=JSON.stringify([n,c]);devCheck(!seen.has(k),"Duplicate constraint");seen.add(k);return [n,c]});
 const cand=vs.filter(v=>a.include_prerelease||!devVersion(v)[1].length);
 const valid=clauses.map(([,c])=>new Set(cand.filter(v=>devPasses(v,c))));
 const feasible=ids=>cand.filter(v=>ids.every(i=>valid[i].has(v)));
 let ids=clauses.map((_,i)=>i),matching=feasible(ids);
 if(!cand.length)return {status:'NO_CANDIDATES',selected:null,matching:[],conflict_core:[]};
 if(matching.length){matching.sort((x,y)=>devCmp(y,x)||devSign(x,y));return {status:'MATCHED',selected:matching[0],matching,conflict_core:[]}}
 for(const i of [...ids]){const trial=ids.filter(j=>j!==i);if(!feasible(trial).length)ids=trial}
 return {status:'NO_MATCH_IN_SUPPLIED_SET',selected:null,matching:[],conflict_core:ids.map(i=>clauses[i])};
}
function devHunks(a){
 const src=devLines(a.lines),hunks=[];let cursor=0,delta=0,removed=0,added=0,i=0,last=-1;
 const rule=/^@@ -(0|[1-9][0-9]{0,5})(?:,(0|[1-9][0-9]{0,5}))? \+(0|[1-9][0-9]{0,5})(?:,(0|[1-9][0-9]{0,5}))? @@(?: [ -~]{0,200})?$/;
 while(i<src.length){
  const m=src[i++].match(rule);devCheck(m,"Expected single-file hunk header");
  const old=Number(m[1]),oc=Number(m[2]??'1'),nw=Number(m[3]),nc=Number(m[4]??'1'),oldstart=oc===0?old:old-1,newstart=nc===0?nw:nw-1;
  devCheck(oldstart>=0&&oldstart<=256&&newstart>=0&&newstart<=512&&oc<=256&&nc<=256&&oldstart>=cursor&&oldstart>last&&newstart===oldstart+delta&&hunks.length<64,"Invalid or overlapping hunk coordinates");
  const before=[],after=[];let r=0,ad=0;
  while(before.length<oc||after.length<nc){
   devCheck(i<src.length&&src[i].length>0&&' +-'.includes(src[i][0]),"Bad hunk line");const lead=src[i][0],line=src[i++].slice(1);
   if(lead===' '||lead==='-')before.push(line);if(lead===' '||lead==='+')after.push(line);
   if(lead==='-')r++;if(lead==='+')ad++;
   devCheck(before.length<=oc&&after.length<=nc,"Hunk header counts do not match");
  }
  devCheck(r+ad>0,"Empty change");cursor=oldstart+oc;last=oldstart;delta+=nc-oc;removed+=r;added+=ad;hunks.push({start:oldstart,remove:before,insert:after});
 }
 devCheck(hunks.length>0,"No hunks");return {hunks,changed_removed:removed,changed_added:added,line_delta:delta};
}
function devPortable(a){
 const seen=new Map(),dirs=new Map(),invalid_indices=[];
 devSeq(a.paths).forEach((v,i)=>{
  devString(v,256);const parts=v.split('/');
  if(parts.some(p=>!(/^[A-Za-z0-9_. -]{1,100}$/.test(p))||p==='.'||p==='..'||/[ .]$/.test(p)||/^(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])$/i.test(p.split('.')[0]))){invalid_indices.push(i);return}
  const k=v.toLowerCase();if(!seen.has(k))seen.set(k,[]);seen.get(k).push(i);
  for(let n=1;n<parts.length;n++){const orig=parts.slice(0,n).join('/'),lo=orig.toLowerCase();if(!dirs.has(lo))dirs.set(lo,new Map());const g=dirs.get(lo);if(!g.has(orig))g.set(orig,[]);g.get(orig).push(i)}
 });
 const kk=[...seen.keys()].sort(),case_or_duplicate_groups=kk.map(k=>seen.get(k)).filter(g=>g.length>1),file_directory_conflicts=[];
 for(const k of kk){const parts=k.split('/');for(let i=1;i<parts.length;i++){const parent=parts.slice(0,i).join('/');if(seen.has(parent))file_directory_conflicts.push([seen.get(parent)[0],seen.get(k)[0]])}}
 const directory_case_conflicts=[...dirs.keys()].sort().map(k=>dirs.get(k)).filter(g=>g.size>1).map(g=>[...g.values()]);
 return {portable:!(invalid_indices.length||case_or_duplicate_groups.length||file_directory_conflicts.length||directory_case_conflicts.length),invalid_indices,case_or_duplicate_groups,file_directory_conflicts,directory_case_conflicts};
}

Object.assign(DEV_ROUTES,{"dev.pep440_compare": "Compare canonical lowercase PEP 440 versions including epochs/pre/post/dev/local labels; no package install.", "dev.pinned_requirements_parse": "Parse exact pinned Python package requirements with normalized names and extras; refuse URLs, executable options and markers.", "dev.semver_conflict_core": "Return a candidate-relative irreducible constraint conflict or highest observed matching SemVer; never infer unsatisfiable beyond supplied versions.", "dev.unified_hunk_parse": "Parse exact bounded single-file unified diff hunks into in-memory patch_lines input; validate header counts and offsets, no paths or writes.", "dev.path_portability_audit": "Audit supplied ASCII relative bundle file names for Windows reserved names, case aliases, traversal and file/directory conflicts; does not read paths."});
Object.assign(DEV_ROUTES,{"dev.pep440_select":"Select supplied canonical PEP 440 versions by explicit total-order comparators; not pip specifier or dependency resolution","dev.dependency_impact":"Trace reverse impact in supplied exact package dependency graph with selected scopes and deterministic shortest witness; no package retrieval","dev.patch_verify":"Verify an exact in-memory line patch against independently supplied expected output; returns mismatch index, no raw source or writes"});
function devPepSelect(a){
 const vs=devSeq(a.versions),cs=devSeq(a.constraints,32);devCheck(typeof a.include_prerelease==='boolean');vs.forEach(devPep440);devCheck(new Set(vs).size===vs.length,"Duplicate candidate version");
 const clauses=cs.map(c=>{const m=devString(c).match(/^(<=|>=|=|<|>)(.+)$/);devCheck(m,"Explicit total-order comparator required");devPep440(m[2]);return [m[1],m[2]]});
 const matching=vs.filter(v=>{const beforeLocal=v.split('+')[0];if(!a.include_prerelease&&/(?:a|b|rc)\d|\.dev\d/.test(beforeLocal))return false;return clauses.every(([op,k])=>{const n=devPepCmp(v,k);return {'<':n<0,'<=':n<=0,'=':n===0,'>=':n>=0,'>':n>0}[op]})}).sort((x,y)=>devPepCmp(y,x)||devSign(x,y));
 return {selected:matching[0]??null,matching};
}
function devDependencyImpact(a){
 const pk=devSeq(a.packages).map(devName),changed=devSeq(a.changed).map(devName),scopes=devSeq(a.scopes,4),valid=['runtime','dev','peer','optional'];const rev=new Map(pk.map(k=>[k,new Set()]));
 devCheck(pk.length&&rev.size===pk.length&&changed.length&&new Set(changed).size===changed.length&&changed.every(k=>rev.has(k)),"Invalid package or changed identities");devCheck(scopes.length&&scopes.every(x=>valid.includes(x))&&new Set(scopes).size===scopes.length,"Invalid scope set");const seen=new Set();
 for(const r of devSeq(a.dependencies)){devCheck(Array.isArray(r)&&r.length===3);const [consumer,dependency,scope]=[devName(r[0]),devName(r[1]),r[2]];devCheck(rev.has(consumer)&&rev.has(dependency)&&valid.includes(scope),"Invalid dependency endpoint or scope");const k=JSON.stringify([consumer,dependency,scope]);devCheck(!seen.has(k),"Duplicate scoped edge");seen.add(k);if(scopes.includes(scope))rev.get(dependency).add(consumer)}
 const queue=[...changed].sort(),w=new Map(queue.map(k=>[k,[0,null,k]]));for(let i=0;i<queue.length;i++){const dep=queue[i],[distance,,root]=w.get(dep);for(const consumer of [...rev.get(dep)].sort())if(!w.has(consumer)){w.set(consumer,[distance+1,dep,root]);queue.push(consumer)}}
 return {affected:[...w.keys()].sort().map(k=>({package:k,distance:w.get(k)[0],via:w.get(k)[1],root:w.get(k)[2]})),unaffected:pk.filter(k=>!w.has(k)).sort()};
}
function devPatchVerify(a){const expected=devLines(a.expected),actual=devPatch({source:a.source,hunks:a.hunks}),got=actual.lines;let mismatch=null;for(let i=0;i<Math.min(got.length,expected.length);i++)if(got[i]!==expected[i]){mismatch=i;break}if(mismatch===null&&got.length!==expected.length)mismatch=Math.min(got.length,expected.length);return {matches:mismatch===null,first_mismatch:mismatch,actual_lines:got.length,expected_lines:expected.length,removed:actual.removed,inserted:actual.inserted}}

Object.assign(DEV_ROUTES,{"dev.npm_range_select":"Select supplied strict SemVer versions by bounded npm range subset (OR, caret, tilde, wildcard/partial, full hyphen/comparators); default prerelease admission, no package resolution."});
function devNpmSelect(a){
 const vs=devSeq(a.versions);devCheck(new Set(vs).size===vs.length,"Duplicate candidate");for(const v of vs)devVersion(v);
 const expr=devString(a.range,512),groups=expr.split("||");devCheck(groups.length<=8);
 const inc=x=>(BigInt(x)+1n).toString();
 function expand(t){
  if(t==="*")return [];
  let m=t.match(/^(0|[1-9][0-9]*)(?:\.(0|[1-9][0-9]*)(?:\.[xX*])?|\.[xX*](?:\.[xX*])?)?$/);
  if(m){let x=m[1],y=m[2],lo=x+"."+(y||"0")+".0",hi=y!==undefined?x+"."+inc(y)+".0-0":inc(x)+".0.0-0";return [[">=",lo],["<",hi]]}
  m=t.match(/^(<=|>=|=|<|>|\^|~)?(.+)$/);devCheck(m);let op=m[1]||"=",v=m[2],[[x,y,z]]=devVersion(v);
  if(op==="~")return [[">=",v],["<",x+"."+inc(y)+".0-0"]];
  if(op==="^"){let hi=x!=="0"?inc(x)+".0.0-0":y!=="0"?"0."+inc(y)+".0-0":"0.0."+inc(z)+"-0";return [[">=",v],["<",hi]]}
  return [[op,v]]
 }
 const parsed=groups.map(g=>{
  let t=g.trim().split(/ +/);devCheck(g.trim()&&t.length<=16,"Empty range branch or too many tokens");
  let clauses;if(t.length===3&&t[1]==="-"){devVersion(t[0]);devVersion(t[2]);clauses=[[">=",t[0]],["<=",t[2]]]}else clauses=t.flatMap(expand);
  let explicit=[];for(let token of t){let raw=token.replace(/^(?:<=|>=|=|<|>|\^|~)/,"");try{explicit.push(devVersion(raw))}catch{}}
  for(const [op,target] of clauses)devVersion(target);return {clauses,explicit}
 });
 let matching=vs.filter(v=>{let [core,pre]=devVersion(v);return parsed.some(({clauses,explicit})=>(!pre.length||explicit.some(([c,p])=>p.length&&c.every((x,i)=>x===core[i])))&&clauses.every(([op,t])=>devPasses(v,op+t)))});
 matching.sort((x,y)=>devCmp(y,x)||devSign(x,y));return {selected:matching[0]??null,matching}
}


Object.assign(DEV_ROUTES,{"dev.sri_verify":"Verify supplied canonical base64 bytes against strongest SHA-256/384/512 SRI digest tokens; no file retrieval or authenticity claim.","dev.sri_compare":"Compare supplied canonical SRI metadata for strongest digest overlap or algorithm downgrade; no content verification."});
const DEV_SRI_LENGTHS={sha256:32,sha384:48,sha512:64};
function devSriDecode(v,limit){
 devCheck(typeof v==="string"&&v.length<=limit&&/^[A-Za-z0-9+/]*={0,2}$/.test(v),"Invalid canonical base64");
 let raw;try{raw=atob(v)}catch{throw new ExecRefused("Invalid canonical base64")}
 devCheck(btoa(raw)===v,"Invalid canonical base64");return Uint8Array.from(raw,x=>x.charCodeAt(0));
}
function devSriTokens(v){
 const tokens=devString(v,2048).split(" ");devCheck(tokens.length>=1&&tokens.length<=16&&tokens.every(Boolean),"Invalid SRI token count or separators");
 const groups=new Map();for(const token of tokens){
  const m=token.match(/^(sha256|sha384|sha512)-(.+)$/);devCheck(m,"Only SHA-256/384/512 SRI tokens supported");
  const [_,algorithm,encoded]=m;devCheck(devSriDecode(encoded,88).length===DEV_SRI_LENGTHS[algorithm],"Incorrect digest length");
  if(!groups.has(algorithm))groups.set(algorithm,new Set());devCheck(!groups.get(algorithm).has(encoded),"Duplicate SRI token");groups.get(algorithm).add(encoded);
 }
 const strongest=[...groups.keys()].sort((a,b)=>DEV_SRI_LENGTHS[b]-DEV_SRI_LENGTHS[a])[0];return [groups,strongest];
}
function devSriValidate(a){execFields(a,["bytes_base64","integrity"]);return [devSriDecode(a.bytes_base64,16000),...devSriTokens(a.integrity)]}
async function devSriVerify(a){
 const [raw,groups,strongest]=devSriValidate(a),digest=new Uint8Array(await crypto.subtle.digest("SHA-"+strongest.slice(3),raw));
 const actual=btoa(String.fromCharCode(...digest));return {algorithm:strongest,computed_integrity:strongest+"-"+actual,matched:groups.get(strongest).has(actual),strongest_candidates:groups.get(strongest).size,bytes:raw.length,authenticity_proven:false};
}
function devSriCompare(a){
 execFields(a,["before","after"]);const [x,l]=devSriTokens(a.before),[y,r]=devSriTokens(a.after);
 const shared=Object.fromEntries([...x.keys()].filter(k=>y.has(k)).sort().map(k=>[k,[...x.get(k)].filter(v=>y.get(k).has(v)).length]));
 return {comparison:l!==r?"STRENGTH_CHANGED":shared[l]?"STRONGEST_DIGEST_INTERSECTION":"STRONGEST_DIGEST_DISJOINT",before_strongest:l,after_strongest:r,strength_downgrade:DEV_SRI_LENGTHS[r]<DEV_SRI_LENGTHS[l],shared_digest_counts:shared,metadata_only:true,authenticity_proven:false};
}


Object.assign(DEV_ROUTES,{"dev.lock_closure":"Audit supplied exact package lock graph from explicit roots and dependency scopes: reachable, orphans, missing targets and deterministic shortest witnesses. No install or resolution.","dev.semver_change":"Classify supplied strict SemVer transition by precedence direction, first changed core component, prerelease and build metadata; no compatibility guarantee."});
function devLockClosure(a){
 const pk=devSeq(a.packages).map(devName),roots=devSeq(a.roots).map(devName),scopes=devSeq(a.scopes,4),allowed=["runtime","dev","peer","optional"];
 const adj=new Map(pk.map(x=>[x,[]]));devCheck(pk.length&&adj.size===pk.length&&roots.length&&new Set(roots).size===roots.length&&roots.every(x=>adj.has(x)),"Invalid package or root identities");
 devCheck(scopes.length&&scopes.every(x=>typeof x==="string"&&allowed.includes(x))&&new Set(scopes).size===scopes.length,"Invalid scope set");
 const seen=new Set(),missing=[];
 for(const row of devSeq(a.dependencies)){
  devCheck(Array.isArray(row)&&row.length===3);let [src,dst,scope]=row;src=devName(src);dst=devName(dst);
  devCheck(adj.has(src)&&typeof scope==="string"&&allowed.includes(scope),"Invalid dependency source or scope");
  const edge=JSON.stringify([src,dst,scope]);devCheck(!seen.has(edge),"Duplicate dependency edge");seen.add(edge);if(scopes.includes(scope))adj.get(src).push([dst,scope]);
 }
 const q=roots.slice().sort(),w=new Map(q.map(x=>[x,[0,null,x]]));
 for(const src of q){const [d,_,root]=w.get(src);for(const [dst,scope] of adj.get(src).sort((a,b)=>devSign(a[0],b[0])||devSign(a[1],b[1]))){
  if(!adj.has(dst))missing.push({consumer:src,dependency:dst,scope,root,distance:d+1});
  else if(!w.has(dst)){w.set(dst,[d+1,src,root]);q.push(dst)}
 }}
 missing.sort((a,b)=>devSign(a.consumer,b.consumer)||devSign(a.dependency,b.dependency)||devSign(a.scope,b.scope));
 return {reachable:[...w.keys()].sort().map(k=>({package:k,distance:w.get(k)[0],via:w.get(k)[1],root:w.get(k)[2]})),unreachable:pk.filter(k=>!w.has(k)).sort(),missing,all_reachable_selected_targets_present:missing.length===0};
}
function devSemverChange(a){
 const b=a.before,c=a.after,[x,p]=devVersion(b),[y,q]=devVersion(c),n=devCmp(b,c),i=x.findIndex((v,j)=>v!==y[j]);
 return {direction:n<0?"UPGRADE":n>0?"DOWNGRADE":"SAME_PRECEDENCE",core_change:i<0?"none":["major","minor","patch"][i],prerelease_changed:JSON.stringify(p)!==JSON.stringify(q),before_prerelease:p.length>0,after_prerelease:q.length>0,build_changed:(b.split("+")[1]??null)!==(c.split("+")[1]??null),exact_identity:b===c,compatibility_proven:false};
}

Object.assign(DEV_ROUTES,{"dev.checksum_list_parse":"Parse a supplied bounded GNU SHA-256 or SHA-512 checksum listing with strict normalized relative ASCII paths. No file access or digest verification.","dev.lock_version_inventory":"Group supplied package occurrences by exact name and SemVer across normalized relative locations, including multiple versions and same-version integrity disagreements. Metadata only."});
function devChecksumList(a){
 const alg=a.algorithm;devCheck(["sha256","sha512"].includes(alg),"Unsupported checksum algorithm");
 const width=alg==="sha256"?64:128,records=new Map();
 const pattern=new RegExp("^([A-Fa-f0-9]{"+width+"}) ([ *])(.+)$");
 for(const raw of devSeq(a.lines)){
  devLines([raw]);const m=pattern.exec(raw);devCheck(m&&m[0]===raw,"Malformed GNU checksum record");
  const path=devPath(m[3]);devCheck(!records.has(path),"Duplicate path");
  records.set(path,{path,digest:m[1].toLowerCase(),mode:m[2]==="*"?"binary":"text"});
 }
 return {algorithm:alg,entries:[...records.keys()].sort().map(k=>records.get(k)),count:records.size,bytes_verified:false};
}
function devLockInventory(a){
 const locations=new Set(),groups=new Map();
 for(const row of devSeq(a.entries)){
  devCheck(Array.isArray(row)&&row.length===4,"Expected location/name/version/integrity tuple");
  const l=devPath(row[0]),p=devName(row[1]),v=devString(row[2]),h=devString(row[3],512);devVersion(v);
  devCheck(!locations.has(l),"Duplicate package location");locations.add(l);
  if(!groups.has(p))groups.set(p,new Map());const vs=groups.get(p);if(!vs.has(v))vs.set(v,[]);vs.get(v).push([l,h]);
 }
 const packages=[],disagreements=[];
 for(const p of [...groups.keys()].sort()){
  const vs=groups.get(p),versions=[];
  for(const v of [...vs.keys()].sort((x,y)=>devCmp(x,y)||devSign(x,y))){
   const occ=vs.get(v),integrities=[...new Set(occ.map(x=>x[1]))].sort();
   versions.push({version:v,locations:occ.map(x=>x[0]).sort(),integrities});
   if(integrities.length>1)disagreements.push({name:p,version:v,integrities});
  }
  packages.push({name:p,versions});
 }
 return {occurrences:locations.size,packages,multiple_exact_versions:packages.filter(x=>x.versions.length>1).map(x=>x.name),same_version_integrity_disagreements:disagreements,bytes_verified:false};
}

Object.assign(DEV_ROUTES,{"dev.openapi_skeleton":"Generate a bounded OpenAPI 3.1 JSON skeleton from supplied HTTP endpoint contracts, parameter and object field declarations; no server, network, auth implementation or code execution."});
const DEV_API_METHODS=new Set(["GET","POST","PUT","PATCH","DELETE","HEAD","OPTIONS"]),DEV_API_TYPES=new Set(["string","integer","number","boolean"]),DEV_API_BODY=new Set(["POST","PUT","PATCH"]);
function devApiId(v){v=devString(v,64);devCheck(/^[A-Za-z][A-Za-z0-9_]{0,63}$/.test(v)&&!["__proto__","constructor","prototype"].includes(v.toLowerCase()),"Invalid API identifier");return v}
function devApiText(v,n){v=devString(v,n);devCheck(v.trim().length>0,"Empty documentation text");return v}
function devApiPath(v){v=devString(v,256);devCheck(v.startsWith("/")&&(v==="/"||!v.endsWith("/")),"Expected normalized absolute URL path");
 if(v==="/")return [v,[],v];const vars=[],shape=[];
 for(const seg of v.slice(1).split("/")){
  const m=/^\{([A-Za-z][A-Za-z0-9_]{0,63})\}$/.exec(seg);
  if(m){const n=devApiId(m[1]);devCheck(!vars.includes(n),"Repeated path variable");vars.push(n);shape.push("{}");}
  else {devCheck(/^[A-Za-z0-9._~-]{1,100}$/.test(seg)&&seg!=="."&&seg!=="..","Invalid literal path segment");shape.push(seg);}
 }return [v,vars,"/"+shape.join("/")];}
function devApiFields(rows){const props=new Map(),required=[];
 for(const f of devSeq(rows,24)){execFields(f,["name","type","required"]);const n=devApiId(f.name),t=f.type;
  devCheck(DEV_API_TYPES.has(t)&&typeof f.required==="boolean"&&!props.has(n),"Invalid field declaration");props.set(n,{type:t});if(f.required)required.push(n);
 }return {type:"object",properties:Object.fromEntries([...props.keys()].sort().map(n=>[n,props.get(n)])),required:required.sort(),additionalProperties:false};}
function devOpenApiSkeleton(a){
 const title=devApiText(a.title,120),v=devApiText(a.version,64);devVersion(v);
 const paths=new Map(),shapes=new Map(),opids=new Set();let count=0;
 for(const row of devSeq(a.endpoints,32)){
  execFields(row,["method","path","operation_id","summary","parameters","request_fields","response_status","response_fields"]);
  const method=row.method;devCheck(DEV_API_METHODS.has(method),"Invalid HTTP method");
  const [path,vars,shape]=devApiPath(row.path),oid=devApiId(row.operation_id),summary=devApiText(row.summary,160);
  devCheck(!opids.has(oid),"Duplicate operation identity");opids.add(oid);
  devCheck(!shapes.has(shape)||shapes.get(shape)===path,"Ambiguous templated path names");shapes.set(shape,path);
  if(!paths.has(path))paths.set(path,new Map());const bucket=paths.get(path);devCheck(!bucket.has(method.toLowerCase()),"Duplicate method/path");
  const params=[],seen=new Set(),actual=[];
  for(const f of devSeq(row.parameters,16)){
   execFields(f,["name","in","type","required"]);const n=devApiId(f.name),where=f.in,t=f.type,req=f.required,key=where+":"+n;
   devCheck(["path","query"].includes(where)&&DEV_API_TYPES.has(t)&&typeof req==="boolean"&&!seen.has(key),"Invalid parameter declaration");
   seen.add(key);if(where==="path"){devCheck(req===true,"Path parameters required");actual.push(n);}
   params.push({name:n,in:where,required:req,schema:{type:t}});
  }
  devCheck(JSON.stringify(actual.sort())===JSON.stringify(vars.slice().sort()),"Path variables and parameter declarations differ");
  const request=devApiFields(row.request_fields),response=devApiFields(row.response_fields);
  devCheck(!Object.keys(request.properties).length||DEV_API_BODY.has(method),"Request body unsupported for this skeleton method");
  const code=row.response_status;devCheck(Number.isInteger(code)&&[200,201,202,204].includes(code),"Unsupported response status");
  devCheck(!Object.keys(response.properties).length||code!==204&&method!=="HEAD","No-content response cannot have fields");
  const operation={operationId:oid,summary,parameters:params.sort((x,y)=>devSign(x.in,y.in)||devSign(x.name,y.name)),responses:{[code]:{description:{200:"OK",201:"Created",202:"Accepted",204:"No Content"}[code]}}};
  if(Object.keys(request.properties).length)operation.requestBody={required:request.required.length>0,content:{"application/json":{schema:request}}};
  if(Object.keys(response.properties).length)operation.responses[code].content={"application/json":{schema:response}};
  bucket.set(method.toLowerCase(),operation);count++;
 }
 devCheck(count>0,"At least one endpoint required");
 const doc={openapi:"3.1.0",info:{title,version:v},paths:Object.fromEntries([...paths.keys()].sort().map(p=>[p,Object.fromEntries([...paths.get(p).keys()].sort().map(m=>[m,paths.get(p).get(m)]))]))};
 return {document:doc,operation_count:count,path_count:paths.size,scope:"STATIC_CONTRACT_SKELETON",server_started:false,authentication_implemented:false};
}

Object.assign(DEV_ROUTES,{"dev.openapi_contract_diff":"Compare two Pocket OpenAPI skeleton documents by operations, parameters, typed request/response fields and status; conservative review flags, no compatibility guarantee.","dev.openapi_request_validate":"Validate supplied in-memory path/query/body values against an exact Pocket OpenAPI skeleton operation; no HTTP request or server execution."});
function devApiSchemaFields(v){
 execFields(v,["type","properties","required","additionalProperties"]);devCheck(v.type==="object"&&v.additionalProperties===false);
 const props=execObject(v.properties),req=devSeq(v.required,24);devCheck(req.every(x=>typeof x==="string"&&Object.hasOwn(props,x))&&new Set(req).size===req.length,"Invalid required fields");
 const out=Object.keys(props).sort().map(n=>{execFields(props[n],["type"]);return {name:n,type:props[n].type,required:req.includes(n)}});devCheck(out.length<=24);return out;
}
function devApiContent(v){execFields(v,["application/json"]);execFields(v["application/json"],["schema"]);return devApiSchemaFields(v["application/json"].schema);}
function devApiDocument(v){
 execFields(v,["openapi","info","paths"]);devCheck(v.openapi==="3.1.0");execFields(v.info,["title","version"]);
 const paths=execObject(v.paths),rows=[];devCheck(Object.keys(paths).length>=1&&Object.keys(paths).length<=32);
 for(const path of Object.keys(paths).sort()){
  const methods=execObject(paths[path]);devCheck(Object.keys(methods).length>=1&&Object.keys(methods).length<=7);
  for(const method of Object.keys(methods).sort()){
   devCheck(method===method.toLowerCase()&&DEV_API_METHODS.has(method.toUpperCase()));
   const op=execFields(methods[method],["operationId","summary","parameters","responses"],["requestBody"]),params=[];
   for(const x of devSeq(op.parameters,16)){execFields(x,["name","in","required","schema"]);execFields(x.schema,["type"]);params.push({name:x.name,in:x.in,required:x.required,type:x.schema.type});}
   let req=[];if(Object.hasOwn(op,"requestBody")){const b=execFields(op.requestBody,["required","content"]);req=devApiContent(b.content);}
   const res=execObject(op.responses),codes=Object.keys(res);devCheck(codes.length===1&&["200","201","202","204"].includes(codes[0]));const code=codes[0],body=execFields(res[code],["description"],["content"]),resp=Object.hasOwn(body,"content")?devApiContent(body.content):[];
   rows.push({method:method.toUpperCase(),path,operation_id:op.operationId,summary:op.summary,parameters:params,request_fields:req,response_status:Number(code),response_fields:resp});
  }
 }
 const doc=devOpenApiSkeleton({title:v.info.title,version:v.info.version,endpoints:rows}).document;
 devCheck(execCanonical(doc)===execCanonical(v),"Document outside exact supported skeleton");
 return new Map(rows.map(r=>[r.path+" "+r.method,r]));
}
function devApiKey(row){return {path:row.path,method:row.method}}
function devApiFieldMap(row,kind){return new Map(row[kind].map(f=>[kind==="parameters"?f.in+":"+f.name:f.name,{type:f.type,required:f.required}]));}
function devApiContractDiff(a){
 const l=devApiDocument(a.before),r=devApiDocument(a.after),changes=[],docs=[];
 for(const k of [...l.keys()].filter(k=>r.has(k)).sort()){
  const x=l.get(k),y=r.get(k),delta=[];
  for(const n of ["operation_id","response_status"])if(x[n]!==y[n])delta.push({field:n,before:x[n],after:y[n]});
  for(const kind of ["parameters","request_fields","response_fields"]){
   const u=devApiFieldMap(x,kind),v=devApiFieldMap(y,kind);
   for(const key of [...new Set([...u.keys(),...v.keys()])].sort()){
    const before=u.get(key)??null,after=v.get(key)??null;if(execCanonical(before)!==execCanonical(after))delta.push({field:kind,name:key,before,after});
   }
  }
  if(delta.length)changes.push({...devApiKey(x),changes:delta});if(x.summary!==y.summary)docs.push(devApiKey(x));
 }
 const removed=[...l.keys()].filter(k=>!r.has(k)).sort().map(k=>devApiKey(l.get(k))),added=[...r.keys()].filter(k=>!l.has(k)).sort().map(k=>devApiKey(r.get(k)));
 return {added_operations:added,removed_operations:removed,changed_operations:changes,documentation_changed:docs,review_required:removed.length>0||changes.length>0,compatibility_proven:false,scope:"EXACT_SKELETON_CONTRACT_ONLY"};
}
Object.assign(DEV_ROUTES,{"dev.openapi_request_fixtures":"Generate deterministic synthetic positive and one-fault negative request fixtures for an exact Pocket OpenAPI skeleton operation, not HTTP calls.","dev.openapi_fixture_regression":"Replay bounded synthetic request fixtures against a supplied exact Pocket OpenAPI skeleton and report changed validity expectations without HTTP calls."});
function devRequestFixtures(a){
 const rows=devApiDocument(a.document),method=a.method,[path]=devApiPath(a.path);devCheck(DEV_API_METHODS.has(method));const row=rows.get(path+" "+method);devCheck(row,"Unknown operation");
 const groups={path_parameters:row.parameters.filter(p=>p.in==="path"),query_parameters:row.parameters.filter(p=>p.in==="query"),body:row.request_fields},values={string:"example",integer:7,number:1.5,boolean:true},wrong={string:7,integer:"bad",number:"bad",boolean:"bad"},base={method,path},clone=x=>JSON.parse(JSON.stringify(x)),fixtures=[];
 for(const [g,defs] of Object.entries(groups))base[g]=g==="body"&&!defs.length?null:Object.fromEntries(defs.map(f=>[f.name,values[f.type]]));
 const add=(name,valid,request)=>fixtures.push({name,expected_valid:valid,request});add("baseline",true,clone(base));const minimal=clone(base);
 for(const [g,defs] of Object.entries(groups)){
  for(const f of [...defs].sort((a,b)=>devSign(a.name,b.name))){const n=f.name,bad=clone(base);bad[g][n]=wrong[f.type];add(g+"_wrong_type_"+n,false,bad);if(f.required){const missing=clone(base);delete missing[g][n];add(g+"_missing_"+n,false,missing)}else delete minimal[g][n]}
  const bad=clone(base);if(bad[g]===null)bad[g]={};else{let n="pocketUnexpected";while(Object.hasOwn(bad[g],n))n+="X";bad[g][n]="unexpected"}add(g+"_unexpected",false,bad)
 }
 if(JSON.stringify(minimal)!==JSON.stringify(base))add("minimal",true,minimal);devCheck(fixtures.length<=96);
 return {fixtures,count:fixtures.length,operation_id:row.operation_id,request_dispatched:false,scope:"SYNTHETIC_SINGLE_FAULT_REQUEST_FIXTURES"}
}
function devFixtureRegression(a){
 devApiDocument(a.document);const fixtures=devSeq(a.fixtures,96),seen=new Set(),results=[];devCheck(fixtures.length>0);
 for(const f of fixtures){execFields(f,["name","expected_valid","request"]);const n=devString(f.name,100);devCheck(!seen.has(n)&&typeof f.expected_valid==="boolean");seen.add(n);execFields(f.request,["method","path","path_parameters","query_parameters","body"]);const v=devApiRequestValidate({document:a.document,...f.request});results.push({name:n,expected_valid:f.expected_valid,observed_valid:v.valid,matched:v.valid===f.expected_valid,issues:v.issues})}
 const failures=results.filter(r=>!r.matched).map(r=>r.name);return {checked:results.length,matched:results.length-failures.length,changed_expectations:failures,results,all_matched:!failures.length,request_dispatched:false,scope:"IN_MEMORY_SYNTHETIC_FIXTURE_REGRESSION"}
}
function devApiValueMatches(v,t){if(t==="string")return typeof v==="string";if(t==="boolean")return typeof v==="boolean";if(t==="integer")return Number.isSafeInteger(v);return typeof v==="number"&&Number.isFinite(v)&&Math.abs(v)<=1e100;}
function devApiRequestValidate(a){
 const rows=devApiDocument(a.document),method=a.method,[path]=devApiPath(a.path);devCheck(DEV_API_METHODS.has(method));
 for(const name of ["path_parameters","query_parameters"]){const o=execObject(a[name]);devCheck(Object.keys(o).length<=32);Object.keys(o).forEach(devApiId);}
 const body=a.body;if(body!==null){execObject(body);devCheck(Object.keys(body).length<=48);Object.keys(body).forEach(devApiId);}
 const row=rows.get(path+" "+method),issues=[];
 if(!row)issues.push({location:"operation",name:null,code:"UNKNOWN_OPERATION"});
 else for(const [location,actual_,defs] of [["path",a.path_parameters,row.parameters.filter(p=>p.in==="path")],["query",a.query_parameters,row.parameters.filter(p=>p.in==="query")],["body",body,row.request_fields]]){
  if(location==="body"&&!defs.length){if(actual_!==null)issues.push({location,name:null,code:"UNEXPECTED_BODY"});continue;}
  const actual=actual_??{},mapping=new Map(defs.map(f=>[f.name,f]));
  for(const k of [...new Set([...mapping.keys(),...Object.keys(actual)])].sort()){
   const code=!mapping.has(k)?"EXTRA":!Object.hasOwn(actual,k)?(mapping.get(k).required?"MISSING":null):devApiValueMatches(actual[k],mapping.get(k).type)?null:"TYPE";
   if(code)issues.push({location,name:k,code});
  }
 }
 return {valid:issues.length===0,operation_found:!!row,operation_id:row?.operation_id??null,issues,request_dispatched:false,scope:"IN_MEMORY_SKELETON_REQUEST_VALIDATION"};
}

Object.assign(DEV_ROUTES,{"dev.config_profile_merge":"Merge supplied nonsecret flat scalar configuration layers in explicit order, preserving provenance and overwrite history; no filesystem or deployment.","dev.config_contract_validate":"Validate supplied nonsecret flat scalar config against strict type/range/enum and conditional allowed-value requirements; no execution."});
const devConfigKey=v=>{v=devApiId(v);const c=v.toLowerCase().replaceAll("_","");devCheck(!["password","secret","credential","apikey","accesstoken","refreshtoken","privatekey","authorization"].some(x=>c.includes(x))&&c!=="token","Nonsecret configuration only");return v};
const devConfigScalar=v=>{devCheck(typeof v==="boolean"||typeof v==="string"&&v.length<=128&&!/[^ -~]/.test(v)||typeof v==="number"&&Number.isFinite(v)&&Math.abs(v)<=1e12);return v};
function devConfigMap(v){execObject(v);devCheck(Object.keys(v).length<=64);return Object.fromEntries(Object.entries(v).map(([k,x])=>[devConfigKey(k),devConfigScalar(x)]))}
function devConfigMerge(a){
 const layers=devSeq(a.layers,16),merged={},origins={},overrides=[],seen=new Set();devCheck(layers.length>0);
 for(const layer of layers){execFields(layer,["name","values"]);const n=devApiId(layer.name);devCheck(!seen.has(n),"Duplicate layer name");seen.add(n);const vals=devConfigMap(layer.values);for(const k of Object.keys(vals).sort()){if(Object.hasOwn(merged,k))overrides.push({key:k,from:origins[k],to:n,changed:merged[k]!==vals[k]});merged[k]=vals[k];origins[k]=n}devCheck(Object.keys(merged).length<=64)}
 return {merged,origins,overrides,layers:layers.map(x=>x.name),applied:false,scope:"IN_MEMORY_NONSECRET_CONFIG"}
}
function devConfigContract(a){
 const vals=devConfigMap(a.config),defs=new Map(),issues=[],typed=devApiValueMatches;
 const listValues=(v,t,nonempty=false)=>{v=devSeq(v,32);devCheck(!nonempty||v.length>0);v.forEach((x,i)=>{devConfigScalar(x);devCheck(typed(x,t)&&!v.slice(0,i).includes(x))});return v};
 const bound=(v,t)=>v===null||["integer","number"].includes(t)&&typeof v==="number"&&Number.isFinite(v)&&Math.abs(v)<=1e12;
 for(const f of devSeq(a.fields,64)){execFields(f,["name","type","required","min","max","allowed"]);const n=devConfigKey(f.name),t=f.type;devCheck(!defs.has(n)&&DEV_API_TYPES.has(t)&&typeof f.required==="boolean"&&bound(f.min,t)&&bound(f.max,t)&&(f.min===null||f.max===null||f.min<=f.max));listValues(f.allowed,t);defs.set(n,f)}devCheck(defs.size>0);
 const issue=(key,code,rule_index=null)=>issues.push({key,code,rule_index});
 for(const k of [...new Set([...Object.keys(vals),...defs.keys()])].sort()){if(!defs.has(k))issue(k,"UNKNOWN");else{const f=defs.get(k);if(!Object.hasOwn(vals,k)){if(f.required)issue(k,"MISSING")}else if(!typed(vals[k],f.type))issue(k,"TYPE");else{const v=vals[k];if(f.min!==null&&v<f.min||f.max!==null&&v>f.max)issue(k,"RANGE");if(f.allowed.length&&!f.allowed.includes(v))issue(k,"ENUM")}}}
 devSeq(a.rules,64).forEach((r,i)=>{execFields(r,["when_key","when_value","require_key","allowed_values"]);const k=devConfigKey(r.when_key),q=devConfigKey(r.require_key);devCheck(defs.has(k)&&defs.has(q)&&k!==q);devConfigScalar(r.when_value);devCheck(typed(r.when_value,defs.get(k).type));const allowed=listValues(r.allowed_values,defs.get(q).type,true);if(Object.hasOwn(vals,k)&&vals[k]===r.when_value&&(!Object.hasOwn(vals,q)||!allowed.includes(vals[q])))issue(q,"CONDITIONAL",i)});
 return {valid:issues.length===0,issues,checked_fields:defs.size,checked_rules:a.rules.length,applied:false,scope:"IN_MEMORY_CONFIG_CONTRACT"}
}

Object.assign(DEV_ROUTES,{"dev.sqlite_table_ddl":"Generate quoted strict SQLite CREATE TABLE text from bounded supplied scalar columns; no SQL execution or connection.","dev.sqlite_additive_migration":"Review supplied strict SQLite schemas and produce only additive nullable-column ALTER text when otherwise unchanged, no execution.","dev.sqlite_insert_template":"Generate a parameterized strict SQLite INSERT template and bounded synthetic row parameter arrays; no execution or database connection."});
function devSqlSchema(s){execFields(s,["table","columns","primary_key"]);const table=devApiId(s.table);devCheck(!table.toLowerCase().startsWith("sqlite_"));const cols=devSeq(s.columns,32),seen=new Set(),byname=new Map();devCheck(cols.length>0);for(const c of cols){execFields(c,["name","type","nullable"]);const n=devApiId(c.name);devCheck(!seen.has(n.toLowerCase())&&["INTEGER","REAL","TEXT"].includes(c.type)&&typeof c.nullable==="boolean");seen.add(n.toLowerCase());byname.set(n,c)}const pk=s.primary_key;devCheck(pk===null||typeof pk==="string"&&byname.has(pk)&&!byname.get(pk).nullable);return [table,cols,pk]}
const devSqlQuote=n=>'"'+n+'"',devSqlColumn=c=>devSqlQuote(c.name)+" "+c.type+(c.nullable?"":" NOT NULL");
function devSqlDDL(a){const[t,cols,pk]=devSqlSchema(a.schema),parts=cols.map(devSqlColumn);if(pk!==null)parts.push("PRIMARY KEY ("+devSqlQuote(pk)+")");return {statements:["CREATE TABLE "+devSqlQuote(t)+" ("+parts.join(", ")+") STRICT;"],schema:a.schema,executed:false,scope:"SQLITE_STRICT_DDL_TEXT"}}
function devSqlMigrate(a){const[t,x,pk]=devSqlSchema(a.before),[u,y,q]=devSqlSchema(a.after),block=[];if(t!==u)block.push("TABLE_CHANGED");if(pk!==q)block.push("PRIMARY_KEY_CHANGED");if(y.length<x.length||x.some((c,i)=>c.name!==y[i]?.name))block.push("COLUMN_REMOVED_OR_REORDERED");if(x.slice(0,y.length).some((c,i)=>c.name!==y[i].name||c.type!==y[i].type||c.nullable!==y[i].nullable))block.push("COLUMN_CONTRACT_CHANGED");const added=y.slice(x.length);if(added.some(c=>!c.nullable))block.push("NON_NULL_COLUMN_ADDED");return {additive_only:!block.length,blocking_reasons:block,added_columns:block.length?[]:added.map(c=>c.name),statements:block.length?[]:added.map(c=>"ALTER TABLE "+devSqlQuote(t)+" ADD COLUMN "+devSqlColumn(c)+";"),executed:false,scope:"SQLITE_STRICT_ADDITIVE_MIGRATION_TEXT"}}
function devSqlInsert(a){const[t,cols,pk]=devSqlSchema(a.schema),rr=devSeq(a.rows,64),names=cols.map(c=>c.name),params=[],seen=new Set();devCheck(rr.length>0);for(const row of rr){execObject(row);devCheck(Object.keys(row).every(k=>names.includes(k)));const values=[];for(const c of cols){const n=c.name,typ=c.type,v=Object.hasOwn(row,n)?row[n]:null;if(v===null)devCheck(c.nullable);else if(typ==="TEXT")devCheck(typeof v==="string"&&v.length<=512&&!/[^ -~]/.test(v));else if(typ==="INTEGER")devCheck(Number.isSafeInteger(v));else devCheck(typeof v==="number"&&Number.isFinite(v)&&Math.abs(v)<=1e12);if(pk===n){devCheck(!seen.has(v),"Duplicate supplied primary key");seen.add(v)}values.push(v)}params.push(values)}return {statement:"INSERT INTO "+devSqlQuote(t)+" ("+names.map(devSqlQuote).join(", ")+") VALUES ("+names.map(()=>"?").join(", ")+");",parameters:params,row_count:params.length,executed:false,scope:"SQLITE_PARAMETERIZED_INSERT_TEXT"}}

Object.assign(DEV_ROUTES,{"dev.sqlite_select_template":"Generate bounded parameterized read-only SELECT text with typed scalar/null/IN predicates, ordering and pagination; no database access.","dev.sqlite_join_template":"Generate bounded read-only two-table INNER/LEFT equijoin projection text with validated typed join columns, explicit output aliases and limit; no database access.","dev.sqlite_index_ddl":"Generate quoted SQLite non-unique index DDL text for supplied schema and ordered columns; no database access, performance or index-use guarantee."});
function devSqlScalar(v,t){if(t==="TEXT")devCheck(typeof v==="string"&&v.length<=512&&!/[^ -~]/.test(v));else if(t==="INTEGER")devCheck(Number.isSafeInteger(v));else devCheck(typeof v==="number"&&Number.isFinite(v)&&Math.abs(v)<=1e12);return v}
function devSqlOrder(rows,available,nonempty=false){rows=devSeq(rows,16);devCheck(!nonempty||rows.length>0);const seen=new Set(),parts=[];for(const r of rows){execFields(r,["column","direction"]);const n=devApiId(r.column);devCheck(available.includes(n)&&!seen.has(n)&&["ASC","DESC"].includes(r.direction));seen.add(n);parts.push(devSqlQuote(n)+" "+r.direction)}return [parts,seen]}
function devSqlLimit(v,lo,hi){devCheck(Number.isInteger(v)&&v>=lo&&v<=hi);return v}
function devSqlSelect(a){const[t,cols,pk]=devSqlSchema(a.schema),types=new Map(cols.map(c=>[c.name,c.type])),columns=devSeq(a.columns,32),nms=columns.map(devApiId);devCheck(nms.length>0&&new Set(nms).size===nms.length&&nms.every(n=>types.has(n)));const predicates=[],params=[],ops={EQ:"=",NE:"<>",LT:"<",LE:"<=",GT:">",GE:">="};
 for(const row of devSeq(a.filters,32)){execFields(row,["column","operator","value"]);const n=devApiId(row.column),op=row.operator,v=row.value;devCheck(types.has(n)&&typeof op==="string"&&(Object.hasOwn(ops,op)||["IN","IS_NULL","NOT_NULL"].includes(op)));const q=devSqlQuote(n);if(op==="IS_NULL"||op==="NOT_NULL"){devCheck(v===null);predicates.push(q+(op==="IS_NULL"?" IS NULL":" IS NOT NULL"))}else if(op==="IN"){const items=devSeq(v,16);devCheck(items.length>0);params.push(...items.map(x=>devSqlScalar(x,types.get(n))));predicates.push(q+" IN ("+items.map(()=>"?").join(", ")+")")}else{params.push(devSqlScalar(v,types.get(n)));predicates.push(q+" "+ops[op]+" ?")}}
 const[order,seen]=devSqlOrder(a.order_by,[...types.keys()]),limit=devSqlLimit(a.limit,1,256),offset=devSqlLimit(a.offset,0,1000000),stable=pk!==null&&seen.has(pk);devCheck(offset===0||stable,"Offset requires explicit ordering including declared primary key");
 return {statement:"SELECT "+nms.map(devSqlQuote).join(", ")+" FROM "+devSqlQuote(t)+(predicates.length?" WHERE "+predicates.join(" AND "):"")+(order.length?" ORDER BY "+order.join(", "):"")+" LIMIT ? OFFSET ?;",parameters:[...params,limit,offset],stable_order_by_declared_key:stable,executed:false,scope:"SQLITE_PARAMETERIZED_SELECT_TEXT"}
}
function devSqlJoin(a){const[l,lc,lp]=devSqlSchema(a.left_schema),[r,rc,rp]=devSqlSchema(a.right_schema),kind=a.join_type;devCheck(["INNER","LEFT"].includes(kind));const maps={left:new Map(lc.map(c=>[c.name,c.type])),right:new Map(rc.map(c=>[c.name,c.type]))},aliases={left:"l",right:"r"},parts=[],seen=new Set();
 for(const pair of devSeq(a.join_on,8)){execFields(pair,["left","right"]);const x=devApiId(pair.left),y=devApiId(pair.right),key=x+"|"+y;devCheck(maps.left.has(x)&&maps.right.has(y)&&maps.left.get(x)===maps.right.get(y)&&!seen.has(key));seen.add(key);parts.push("l."+devSqlQuote(x)+" = r."+devSqlQuote(y))}devCheck(parts.length>0);
 const projection=[],names=new Set(),output=[];for(const row of devSeq(a.projection,32)){execFields(row,["side","column","alias"]);const side=row.side,n=devApiId(row.column),al=devApiId(row.alias);devCheck(Object.hasOwn(aliases,side)&&maps[side].has(n)&&!names.has(al.toLowerCase()));names.add(al.toLowerCase());output.push(al);projection.push(aliases[side]+"."+devSqlQuote(n)+" AS "+devSqlQuote(al))}devCheck(projection.length>0);const[order]=devSqlOrder(a.order_by,output),limit=devSqlLimit(a.limit,1,256);
 return {statement:"SELECT "+projection.join(", ")+" FROM "+devSqlQuote(l)+" AS l "+kind+" JOIN "+devSqlQuote(r)+" AS r ON "+parts.join(" AND ")+(order.length?" ORDER BY "+order.join(", "):"")+" LIMIT ?;",parameters:[limit],output_columns:output,executed:false,scope:"SQLITE_PARAMETERIZED_EQUIJOIN_TEXT"}
}
function devSqlIndex(a){const[t,cols]=devSqlSchema(a.schema),name=devApiId(a.index_name);devCheck(!name.toLowerCase().startsWith("sqlite_")&&name.toLowerCase()!==t.toLowerCase());const[order]=devSqlOrder(a.columns,cols.map(c=>c.name),true);return {statements:["CREATE INDEX "+devSqlQuote(name)+" ON "+devSqlQuote(t)+" ("+order.join(", ")+");"],executed:false,index_use_proven:false,scope:"SQLITE_NONUNIQUE_INDEX_TEXT"}}

Object.assign(DEV_ROUTES,{"dev.sqlite_group_report":"Generate parameterized grouped SQLite report with bounded typed aggregates and minimum group size; no database access.","dev.sqlite_top_per_group":"Generate deterministic read-only SQLite top-N-per-group template using declared primary-key tie-breaker; no database access."});
function devSqlGroupKeys(v,types){const names=devSeq(v,8).map(devApiId);devCheck(names.length>0&&new Set(names).size===names.length&&names.every(n=>types.includes(n)));return names}
function devSqlGroupReport(a){const[t,cols]=devSqlSchema(a.schema),types=new Map(cols.map(c=>[c.name,c.type])),group=devSqlGroupKeys(a.group_by,[...types.keys()]),names=new Set(group.map(n=>n.toLowerCase())),parts=[],out=[...group];for(const r of devSeq(a.aggregates,16)){execFields(r,["function","column","alias"]);const f=r.function,al=devApiId(r.alias);let c=r.column,arg;devCheck(["COUNT","SUM","AVG","MIN","MAX"].includes(f)&&!names.has(al.toLowerCase()));if(c===null){devCheck(f==="COUNT");arg="*"}else{c=devApiId(c);devCheck(types.has(c)&&(!["SUM","AVG"].includes(f)||["INTEGER","REAL"].includes(types.get(c))));arg=devSqlQuote(c)}names.add(al.toLowerCase());out.push(al);parts.push(f+"("+arg+") AS "+devSqlQuote(al))}devCheck(parts.length>0);const keys=group.map(devSqlQuote).join(", "),minimum=devSqlLimit(a.minimum_count,1,1000000),limit=devSqlLimit(a.limit,1,256);return {statement:"SELECT "+keys+", "+parts.join(", ")+" FROM "+devSqlQuote(t)+" GROUP BY "+keys+" HAVING COUNT(*) >= ? ORDER BY "+keys+" LIMIT ?;",parameters:[minimum,limit],output_columns:out,null_policy:"SQLITE_AGGREGATE_NULL_SEMANTICS",limit_may_truncate:true,executed:false,scope:"SQLITE_GROUP_REPORT_TEXT"}}
function devSqlTopGroup(a){const[t,cols,pk]=devSqlSchema(a.schema),names=cols.map(c=>c.name);devCheck(pk!==null,"Declared primary key required for deterministic row ordering");const group=devSqlGroupKeys(a.partition_by,names),[order,seen]=devSqlOrder(a.order_by,names,true),alias=devApiId(a.rank_alias);devCheck(!names.some(n=>n.toLowerCase()===alias.toLowerCase()));if(!seen.has(pk))order.push(devSqlQuote(pk)+" ASC");const selected=names.map(devSqlQuote).join(", "),keys=group.map(devSqlQuote).join(", "),top=devSqlLimit(a.top_n,1,256),limit=devSqlLimit(a.limit,1,256),q=devSqlQuote(alias),cte=t.toLowerCase()!=="pocket_ranked"?'"pocket_ranked"':'"pocket_ranked_rows"';return {statement:"WITH "+cte+" AS (SELECT "+selected+", ROW_NUMBER() OVER (PARTITION BY "+keys+" ORDER BY "+order.join(", ")+") AS "+q+" FROM "+devSqlQuote(t)+") SELECT "+selected+", "+q+" FROM "+cte+" WHERE "+q+" <= ? ORDER BY "+keys+", "+q+" LIMIT ?;",parameters:[top,limit],output_columns:[...names,alias],ties:"DECLARED_PRIMARY_KEY_ORDER",limit_may_truncate:true,executed:false,scope:"SQLITE_TOP_PER_GROUP_TEXT"}}

Object.assign(DEV_ROUTES,{"dev.openapi_response_validate":"Validate supplied synthetic response status, normalized media type and object body against an exact Pocket OpenAPI skeleton operation; no HTTP response retrieval.","dev.openapi_response_fixtures":"Generate deterministic positive and single-fault synthetic response fixtures for a supported exact OpenAPI skeleton operation; no HTTP.","dev.openapi_response_regression":"Replay supplied synthetic response fixtures against a changed exact Pocket OpenAPI skeleton; report changed validity, no HTTP."});
function devResponseValidate(a){
 const rows=devApiDocument(a.document),method=a.method,[path]=devApiPath(a.path);devCheck(DEV_API_METHODS.has(method));const status=a.status,media=a.content_type,body=a.body;devCheck(Number.isInteger(status)&&status>=100&&status<=599);
 devCheck(media===null||typeof media==="string"&&media.length<=128&&!/[^ -~]/.test(media));
 if(body!==null){execObject(body);devCheck(Object.keys(body).length<=48);Object.keys(body).forEach(devApiId)}
 const row=rows.get(path+" "+method),issues=[],issue=(location,code,name=null)=>issues.push({location,name,code});
 if(!row)issue("operation","UNKNOWN_OPERATION");else{
  if(status!==row.response_status)issue("status","STATUS_MISMATCH");
  const defs=row.response_fields;
  if(!defs.length){if(media!==null)issue("content_type","UNEXPECTED_CONTENT_TYPE");if(body!==null)issue("body","UNEXPECTED_BODY")}
  else{if(media!=="application/json")issue("content_type","CONTENT_TYPE_MISMATCH");if(body===null)issue("body","MISSING_BODY");else{
   const mapping=new Map(defs.map(f=>[f.name,f]));for(const k of [...new Set([...mapping.keys(),...Object.keys(body)])].sort()){
    const code=!mapping.has(k)?"EXTRA":!Object.hasOwn(body,k)?(mapping.get(k).required?"MISSING":null):devApiValueMatches(body[k],mapping.get(k).type)?null:"TYPE";if(code)issue("body",code,k)
   }
  }}
 }
 return {valid:!issues.length,operation_found:!!row,operation_id:row?row.operation_id:null,issues,response_received:false,scope:"IN_MEMORY_SKELETON_RESPONSE_VALIDATION"}
}
function devResponseFixtures(a){
 const rows=devApiDocument(a.document),method=a.method,[path]=devApiPath(a.path);devCheck(DEV_API_METHODS.has(method));const row=rows.get(path+" "+method);devCheck(row,"Unknown operation");
 const defs=row.response_fields,values={string:"example",integer:7,number:1.5,boolean:true},wrong={string:7,integer:"bad",number:"bad",boolean:"bad"},clone=v=>JSON.parse(JSON.stringify(v));
 const baseline={method,path,status:row.response_status,content_type:defs.length?"application/json":null,body:defs.length?Object.fromEntries(defs.map(f=>[f.name,values[f.type]])):null},fixtures=[];
 const add=(name,expected_valid,response)=>fixtures.push({name,expected_valid,response});add("baseline",true,clone(baseline));add("wrong_status",false,{...clone(baseline),status:404});
 if(!defs.length){add("unexpected_content_type",false,{...baseline,content_type:"application/json"});add("unexpected_body",false,{...baseline,body:{}})}
 else{
  add("wrong_content_type",false,{...clone(baseline),content_type:"text/plain"});add("missing_body",false,{...baseline,body:null});
  const minimal=clone(baseline);let changed=false;
  for(const f of [...defs].sort((x,y)=>x.name<y.name?-1:x.name>y.name?1:0)){
   const n=f.name,bad=clone(baseline);bad.body[n]=wrong[f.type];add("wrong_type_"+n,false,bad);
   if(f.required){const missing=clone(baseline);delete missing.body[n];add("missing_"+n,false,missing)}else{delete minimal.body[n];changed=true}
  }const extra=clone(baseline);let n="pocketUnexpected";while(Object.hasOwn(extra.body,n))n+="X";extra.body[n]="unexpected";add("extra_field",false,extra);if(changed)add("minimal",true,minimal)
 }
 devCheck(fixtures.length<=64);return {fixtures,count:fixtures.length,operation_id:row.operation_id,response_received:false,scope:"SYNTHETIC_SINGLE_FAULT_RESPONSE_FIXTURES"}
}
function devResponseRegression(a){
 devApiDocument(a.document);const fixtures=devSeq(a.fixtures,64),seen=new Set(),results=[];devCheck(fixtures.length>0);
 for(const f of fixtures){execFields(f,["name","expected_valid","response"]);const n=devString(f.name,100);devCheck(!seen.has(n)&&typeof f.expected_valid==="boolean");seen.add(n);execFields(f.response,["method","path","status","content_type","body"]);
  const out=devResponseValidate({document:a.document,...f.response});results.push({name:n,expected_valid:f.expected_valid,observed_valid:out.valid,matched:out.valid===f.expected_valid,issues:out.issues})
 }
 const failures=results.filter(x=>!x.matched).map(x=>x.name);return {checked:results.length,matched:results.length-failures.length,changed_expectations:failures,results,all_matched:!failures.length,response_received:false,scope:"IN_MEMORY_SYNTHETIC_RESPONSE_REGRESSION"}
}

function devCompute(route,a){
 const keys={
 "dev.semver_compare":["left","right"],"dev.semver_select":["versions","constraints","include_prerelease"],
 "dev.dependency_audit":["installed","requirements"],"dev.license_policy":["expression","allowed","denied"],
 "dev.lock_diff":["before","after"],"dev.manifest_verify":["expected","observed"],"dev.patch_lines":["source","hunks"],"dev.declaration_diff":["before","after"],"dev.api_contract_diff":["before","after"]
 };
 Object.assign(keys,{"dev.pep440_select":["versions","constraints","include_prerelease"],"dev.dependency_impact":["packages","dependencies","changed","scopes"],"dev.patch_verify":["source","hunks","expected"]});
 Object.assign(keys,{"dev.pep440_compare": ["left", "right"], "dev.pinned_requirements_parse": ["lines"], "dev.semver_conflict_core": ["versions", "requirements", "include_prerelease"], "dev.unified_hunk_parse": ["lines"], "dev.path_portability_audit": ["paths"]});
 keys["dev.npm_range_select"]=["versions","range"];
 keys["dev.lock_closure"]=["packages","roots","dependencies","scopes"];keys["dev.semver_change"]=["before","after"];
 keys["dev.checksum_list_parse"]=["algorithm","lines"];keys["dev.lock_version_inventory"]=["entries"];
 keys["dev.openapi_skeleton"]=["title","version","endpoints"];
 keys["dev.openapi_response_validate"]=["document","method","path","status","content_type","body"];keys["dev.openapi_response_fixtures"]=["document","method","path"];keys["dev.openapi_response_regression"]=["document","fixtures"];
 keys["dev.openapi_contract_diff"]=["before","after"];keys["dev.openapi_request_validate"]=["document","method","path","path_parameters","query_parameters","body"];
 keys["dev.openapi_request_fixtures"]=["document","method","path"];keys["dev.openapi_fixture_regression"]=["document","fixtures"];
 keys["dev.config_profile_merge"]=["layers"];keys["dev.config_contract_validate"]=["config","fields","rules"];
 keys["dev.sqlite_table_ddl"]=["schema"];keys["dev.sqlite_additive_migration"]=["before","after"];keys["dev.sqlite_insert_template"]=["schema","rows"];
 keys["dev.sqlite_group_report"]=["schema","group_by","aggregates","minimum_count","limit"];keys["dev.sqlite_top_per_group"]=["schema","partition_by","order_by","rank_alias","top_n","limit"];
 keys["dev.sqlite_select_template"]=["schema","columns","filters","order_by","limit","offset"];keys["dev.sqlite_join_template"]=["left_schema","right_schema","join_type","join_on","projection","order_by","limit"];keys["dev.sqlite_index_ddl"]=["schema","index_name","columns"];
 devCheck(Object.hasOwn(keys,route));execFields(a,keys[route]);
 if(route==="dev.sqlite_group_report")return devSqlGroupReport(a);
 if(route==="dev.sqlite_top_per_group")return devSqlTopGroup(a);
 if(route==="dev.sqlite_select_template")return devSqlSelect(a);
 if(route==="dev.sqlite_join_template")return devSqlJoin(a);
 if(route==="dev.sqlite_index_ddl")return devSqlIndex(a);
 if(route==="dev.sqlite_table_ddl")return devSqlDDL(a);
 if(route==="dev.sqlite_additive_migration")return devSqlMigrate(a);
 if(route==="dev.sqlite_insert_template")return devSqlInsert(a);
 if(route==="dev.config_profile_merge")return devConfigMerge(a);
 if(route==="dev.config_contract_validate")return devConfigContract(a);
 if(route==="dev.openapi_response_validate")return devResponseValidate(a);
 if(route==="dev.openapi_response_fixtures")return devResponseFixtures(a);
 if(route==="dev.openapi_response_regression")return devResponseRegression(a);
 if(route==="dev.openapi_request_fixtures")return devRequestFixtures(a);
 if(route==="dev.openapi_fixture_regression")return devFixtureRegression(a);
 if(route==="dev.openapi_contract_diff")return devApiContractDiff(a);
 if(route==="dev.openapi_request_validate")return devApiRequestValidate(a);
 if(route==="dev.openapi_skeleton")return devOpenApiSkeleton(a);
 if(route==="dev.checksum_list_parse")return devChecksumList(a);
 if(route==="dev.lock_version_inventory")return devLockInventory(a);
 if(route==="dev.lock_closure")return devLockClosure(a);
 if(route==="dev.semver_change")return devSemverChange(a);
 if(route==="dev.npm_range_select")return devNpmSelect(a);
 if(route==="dev.pep440_select")return devPepSelect(a);
 if(route==="dev.dependency_impact")return devDependencyImpact(a);
 if(route==="dev.patch_verify")return devPatchVerify(a);
 if(route==="dev.pep440_compare")return {order:devPepCmp(a.left,a.right)};
 if(route==="dev.pinned_requirements_parse")return devPins(a);
 if(route==="dev.semver_conflict_core")return devConflict(a);
 if(route==="dev.unified_hunk_parse")return devHunks(a);
 if(route==="dev.path_portability_audit")return devPortable(a);
 if(route==="dev.patch_lines")return devPatch(a);
 if(route==="dev.declaration_diff"){
  let b=devDeclarations(a.before),c=devDeclarations(a.after),both=[...b.keys()].filter(k=>c.has(k)).sort(),row=(k,v)=>[...k.split("\0"),v];
  return {added:[...c.keys()].filter(k=>!b.has(k)).sort().map(k=>row(k,c.get(k))),removed:[...b.keys()].filter(k=>!c.has(k)).sort().map(k=>row(k,b.get(k))),changed:both.filter(k=>b.get(k)!==c.get(k)).map(k=>[...row(k,b.get(k)),c.get(k)]),unchanged:both.filter(k=>b.get(k)===c.get(k)).map(k=>row(k,b.get(k)))}
 }
 if(route==="dev.api_contract_diff"){
  let b=devRows(a.before,3),c=devRows(a.after,3);for(const [kind,sig] of [...b.values(),...c.values()]){devCheck(["function","type","class","constant","method"].includes(kind));devString(sig,512)}
  let both=[...b.keys()].filter(k=>c.has(k)).sort(),removed=[...b.keys()].filter(k=>!c.has(k)).sort(),changed=both.filter(k=>JSON.stringify(b.get(k))!==JSON.stringify(c.get(k)));
  return {added:[...c.keys()].filter(k=>!b.has(k)).sort(),removed,changed,unchanged:both.filter(k=>!changed.includes(k)),compatibility:removed.length||changed.length?"REVIEW_REQUIRED":"NO_REMOVAL_OR_CHANGE_OBSERVED"}
 }
 if(route==="dev.semver_compare")return {order:devCmp(a.left,a.right)};
 if(route==="dev.semver_select"){
  let vs=devSeq(a.versions),cs=devSeq(a.constraints,32);devCheck(typeof a.include_prerelease==="boolean");
  cs.forEach(devConstraint);vs.forEach(devVersion);devCheck(new Set(vs).size===vs.length,"Duplicate version");
  let matching=vs.filter(v=>(a.include_prerelease||!devVersion(v)[1].length)&&cs.every(c=>devPasses(v,c))).sort((x,y)=>devCmp(y,x)||devSign(x,y));
  return {selected:matching[0]??null,matching}
 }
 if(route==="dev.dependency_audit"){
  let ins=devRows(a.installed,2);for(const v of ins.values())devVersion(v[0]);
  let req=devSeq(a.requirements),findings=[],n=0,seen=new Set();
  for(const r of req){
    devCheck(Array.isArray(r)&&r.length===3);
    let [f,d,c]=[devName(r[0]),devName(r[1]),r[2]];devConstraint(c);
    devCheck(ins.has(f),"Requirement source missing");let k=JSON.stringify([f,d,c]);devCheck(!seen.has(k),"Duplicate requirement");seen.add(k);
    let v=ins.get(d)?.[0]??null;
    if(v!==null&&devPasses(v,c))n++;else findings.push({from:f,dependency:d,constraint:c,status:v===null?"MISSING":"VERSION_CONFLICT",installed:v})
  }
  return {checked:req.length,satisfied:n,findings}
 }
 if(route==="dev.license_policy")return devLicense(a);
 if(route==="dev.lock_diff"){
  let b=devRows(a.before,3),c=devRows(a.after,3);
  for(const row of [...b.values(),...c.values()]){devVersion(row[0]);devString(row[1],512)}
  let both=[...b.keys()].filter(k=>c.has(k));
  let vc=both.filter(k=>b.get(k)[0]!==c.get(k)[0]).sort(),ic=both.filter(k=>b.get(k)[1]!==c.get(k)[1]).sort();
  return {added:[...c.keys()].filter(k=>!b.has(k)).sort(),removed:[...b.keys()].filter(k=>!c.has(k)).sort(),version_changed:vc,integrity_changed:ic,same_version_integrity_changed:ic.filter(k=>!vc.includes(k)),unchanged:both.filter(k=>JSON.stringify(b.get(k))===JSON.stringify(c.get(k))).sort()}
 }
 if(route==="dev.manifest_verify"){
  let b=devRows(a.expected,2,devPath),c=devRows(a.observed,2,devPath);
  for(const row of [...b.values(),...c.values()])devCheck(typeof row[0]==="string"&&/^[0-9a-f]{64}$/.test(row[0]));
  let both=[...b.keys()].filter(k=>c.has(k)),m=both.filter(k=>b.get(k)[0]!==c.get(k)[0]).sort(),missing=[...b.keys()].filter(k=>!c.has(k)).sort(),extra=[...c.keys()].filter(k=>!b.has(k)).sort();
  return {valid:!(m.length||missing.length||extra.length),matched:both.filter(k=>!m.includes(k)).sort(),missing,unexpected:extra,mismatched:m}
 }
 throw new ExecRefused("Unknown developer route")
}
Object.assign(EXEC_ROUTE_DESCRIPTIONS,DEV_ROUTES);

// BEGIN P10 STRUCTURED DATA
const P10_ROUTES={
 "data.schema_infer":"Infer observed scalar column types, missing counts and null counts.",
 "data.schema_validate":"Validate scalar rows against explicit required, nullable and type rules; report row-level errors.",
 "data.cast_columns":"Strictly cast decimal and boolean strings to typed columns; reject ambiguous coercions.",
 "data.missing_matrix":"Count pairwise unavailable columns and distinguish missing values from explicit null.",
 "data.reconcile_keys":"Reconcile two unique-key tables, detecting missing keys and changed fields.",
 "data.lookup_join":"Bounded many-to-one lookup join with unique right-side keys and nested collision-free rows.",
 "data.group_robust":"Compute grouped quartiles, median and median absolute deviation.",
 "data.columnarize":"Convert scalar rows into column arrays while preserving absent-vs-null information."
};
const P10_REQUIRED={
 "data.schema_infer":["rows"],"data.schema_validate":["rows","schema","allow_extra"],"data.cast_columns":["rows","types"],"data.missing_matrix":["rows","columns"],"data.reconcile_keys":["left","right","key"],"data.lookup_join":["left","right","key"],"data.group_robust":["rows","group","value"],"data.columnarize":["rows","columns"]
};
Object.assign(P10_ROUTES,{"data.composite_unique": "Audit strict typed composite uniqueness; report duplicate index groups and missing/null key rows.", "data.foreign_key_check": "Audit composite child/parent referential integrity, including ambiguity and missing parent keys.", "data.functional_dependency": "Check observed functional dependency of typed determinant and dependent tuples, returning conflicting row groups.", "data.schema_compatibility": "Check whether every value allowed by a scalar writer schema is accepted by a reader schema.", "data.decolumnarize": "Reconstruct scalar rows from column arrays without conflating absent cells with explicit null.", "data.interval_overlap_audit": "Audit grouped half-open numeric intervals with exact overlapping index pairs; touching boundaries do not overlap."});
Object.assign(P10_REQUIRED,{"data.composite_unique": ["rows", "keys"], "data.foreign_key_check": ["child", "parent", "child_keys", "parent_keys"], "data.functional_dependency": ["rows", "determinants", "dependents"], "data.schema_compatibility": ["writer", "reader", "writer_allow_extra", "reader_allow_extra"], "data.decolumnarize": ["row_count", "columns"], "data.interval_overlap_audit": ["rows", "group_keys", "start", "end"]});
Object.assign(P10_ROUTES,{
 "data.asof_lookup":"Backward grouped as-of lookup on numeric times; no future matches, exact tolerance and unambiguous right timestamp; returns input indices.",
 "data.group_lag":"Grouped ordered lag on unique numeric order; preserve original row order and distinguish missing prior cells from explicit null.",
 "data.interval_coverage":"Compute grouped union and interior gaps of half-open numeric intervals, merging touching coverage without double counting."});
Object.assign(P10_REQUIRED,{"data.asof_lookup":["left","right","group_keys","left_time","right_time","tolerance"],"data.group_lag":["rows","group_keys","order","value","offset"],"data.interval_coverage":["rows","group_keys","start","end"]});
Object.assign(P10_ROUTES,{"data.join_cardinality": "Size composite typed many-to-many joins without materializing rows; missing/null never match; report expansion and pair budget.", "data.row_delta_apply": "Apply bounded atomic exact before-image row inserts, updates and deletes to a supplied scalar table; key changes and stale images refused.", "data.coalesce_columns": "Coalesce ordered scalar source fields into a new field with provenance and conflict row indices, preserving missing vs null.", "data.missing_runs": "Audit consecutive grouped ordered observations of absent vs explicit null values without inferring unobserved times.", "data.rename_columns": "Simultaneous one-to-one scalar column rename including swaps; refuse overwriting unmapped fields; preserve absence and explicit null."});
Object.assign(P10_REQUIRED,{"data.join_cardinality": ["left", "right", "left_keys", "right_keys", "pair_budget"], "data.row_delta_apply": ["rows", "keys", "changes"], "data.coalesce_columns": ["rows", "source_columns", "destination"], "data.missing_runs": ["rows", "group_keys", "order", "value"], "data.rename_columns": ["rows", "mapping"]});
Object.assign(P10_ROUTES,{"data.multiset_delta": "Reconcile scalar row multisets without requiring keys; strict typed equality, stable first-match indices, preserve missing vs null.", "data.group_rank": "Within strict typed groups, numeric competition and dense ranking with explicit missing/null states, stable input order.", "data.forward_fill": "Forward-fill bounded grouped ordered missing observations with source-index provenance and maximum age; optional null filling.", "data.sessionize": "Split grouped ordered numeric observations into sessions at gaps above a specified threshold, preserving original index assignments."});
Object.assign(P10_REQUIRED,{"data.multiset_delta": ["left", "right"], "data.group_rank": ["rows", "group_keys", "value", "descending"], "data.forward_fill": ["rows", "group_keys", "order", "value", "max_age", "fill_null"], "data.sessionize": ["rows", "group_keys", "order", "max_gap"]});
Object.assign(P10_ROUTES,{"data.interval_lookup": "Effective-dated typed key lookup over nonoverlapping half-open right intervals; exact gaps and input index matches.", "data.key_partition": "Partition left keys by right-key membership without multiplicative join; retain invalid missing/null key indices on both sides.", "data.group_topk": "Select top-k numeric rows per strict typed group, stable by input index and optional cutoff ties, explicit unavailable indices.", "data.group_weighted_summary": "Grouped weighted mean and weighted sums with nonnegative weights, compensated summation, explicit missing/null and zero-weight counts."});
Object.assign(P10_REQUIRED,{"data.interval_lookup": ["left", "right", "left_keys", "right_keys", "left_time", "start", "end"], "data.key_partition": ["left", "right", "left_keys", "right_keys"], "data.group_topk": ["rows", "group_keys", "value", "descending", "k", "include_ties"], "data.group_weighted_summary": ["rows", "group_keys", "value", "weight"]});
Object.assign(P10_ROUTES,{"data.group_transition_counts": "Count transitions between typed scalar states, absent and explicit null in grouped strict order; stable first-occurrence pairs.", "data.column_value_counts": "Profile per-column typed values with bounded top frequencies, exact distinct cardinality and separate absent/null counts.", "data.stack_tables": "Vertically stack bounded scalar tables, strict/evolving column union and row source-index lineage; preserve absent vs null.", "data.rolling_missingness": "Past-only inclusive numeric time-window grouped missing/null/observed counts and earliest retained input index."});
Object.assign(P10_REQUIRED,{"data.group_transition_counts": ["rows", "group_keys", "order", "value"], "data.column_value_counts": ["rows", "columns", "top_limit"], "data.stack_tables": ["tables", "strict"], "data.rolling_missingness": ["rows", "group_keys", "order", "value", "window"]});
Object.assign(P10_ROUTES,{"data.group_distinct_count": "Count distinct typed composite value tuples per strict group; separate absent, null and observed rows.", "data.group_cumulative_sum": "Compute grouped past-only ordered cumulative numeric sum with explicit absent/null states and original row indices.", "data.bucket_rows": "Assign numeric scalar rows to ordered half-open bins; preserve missing/null states and original indices.", "data.row_presence_profile": "Profile row-level selected-field presence, null and observed counts with stable field-state pattern groups."});
Object.assign(P10_REQUIRED,{"data.group_distinct_count": ["rows", "group_keys", "value_columns"], "data.group_cumulative_sum": ["rows", "group_keys", "order", "value"], "data.bucket_rows": ["rows", "value", "boundaries"], "data.row_presence_profile": ["rows", "columns"]});
Object.assign(P10_ROUTES,{"data.completeness_partition": "Partition scalar rows by required field presence and explicit null policy, with original row indices and exclusion reasons.", "data.group_numeric_report": "Produce flat long-form grouped numeric report rows across multiple measures, with observed/missing/null counts and descriptive totals.", "data.cross_tab_counts": "Produce sparse typed two-column contingency counts, preserving missing vs null and stable first-observed cell order."});
Object.assign(P10_REQUIRED,{"data.completeness_partition": ["rows", "columns", "allow_null"], "data.group_numeric_report": ["rows", "group_keys", "value_columns"], "data.cross_tab_counts": ["rows", "row", "column"]});
Object.assign(P10_ROUTES,{"data.row_delta_plan": "Produce exact before/after row deltas from two unique composite-key scalar tables for later explicit local application.", "data.key_cell_changes": "Produce flat before/after selected-field change records for two unique composite-key tables, with missing/null/absent-row states."});
Object.assign(P10_REQUIRED,{"data.row_delta_plan": ["left", "right", "keys"], "data.key_cell_changes": ["left", "right", "keys", "columns"]});
const P10_TYPES=["boolean","integer","number","string"];
Object.assign(P10_ROUTES,{"data.recode_values": "Simultaneously recode explicitly mapped typed scalar values by column; preserve absent cells and unmapped values, report per-rule matches.", "data.domain_check": "Check declared finite scalar domains by column; report flat row/field violations, preserve absent and explicit null distinctions."});
Object.assign(P10_REQUIRED,{"data.recode_values": ["rows", "rules"], "data.domain_check": ["rows", "domains", "allow_missing"]});
Object.assign(P10_ROUTES,{"data.derive_numeric": "Derive a new numeric column using a fixed add, subtract, multiply or divide operation on two input fields; distinguish missing, null and zero denominator.", "data.group_share": "Add a row share of its typed composite group total for nonnegative numeric inputs; preserve absent/null and flag zero totals."});
Object.assign(P10_REQUIRED,{"data.derive_numeric": ["rows", "left_column", "right_column", "operation", "destination"], "data.group_share": ["rows", "group_keys", "value", "destination"]});
Object.assign(P10_ROUTES,{"data.numeric_bounds_check": "Audit inclusive scalar numeric bounds with explicit missing and null policies; return accepted rows and flat violations.", "data.group_total_check": "Reconcile line-row sums against one declared total per typed composite group, with explicit incomplete, unexpected and missing group states."});
Object.assign(P10_REQUIRED,{"data.numeric_bounds_check": ["rows", "bounds"], "data.group_total_check": ["rows", "expected_rows", "group_keys", "value", "expected_value", "tolerance"]});
Object.assign(P10_ROUTES,{"data.normalize_text_columns": "Normalize selected string columns with explicit ordered ASCII trim, whitespace collapse and case operations; preserve absent and null, report per-column changes.", "data.dedupe_latest": "Resolve latest scalar record per strict typed composite key using a unique numeric revision; quarantine missing keys, unresolved ordering and tied newest revisions without guessing."});
Object.assign(P10_REQUIRED,{"data.normalize_text_columns": ["rows", "text_rules"], "data.dedupe_latest": ["rows", "keys", "order"]});
Object.assign(P10_ROUTES,{"data.conditional_required": "Audit required fields when a strict typed selector matches a declared scalar; report unknown selectors and absent/null required fields.", "data.field_compare": "Audit numeric row-field relationships using fixed comparison operators and absolute tolerance; distinguish unavailable and wrong-type cells."});
Object.assign(P10_REQUIRED,{"data.conditional_required": ["rows", "selector", "match", "columns"], "data.field_compare": ["rows", "left_column", "right_column", "comparison", "tolerance"]});
Object.assign(P10_ROUTES,{"data.explode_delimited": "Expand a literal-delimited string field into ordered scalar rows with exact input-row and token positions; preserve empty, absent and null distinctly.", "data.group_concat_distinct": "Build a flat grouped distinct string list joined by a literal separator, stable first occurrence with observed/missing/null/duplicate counts."});
Object.assign(P10_REQUIRED,{"data.explode_delimited": ["rows", "value", "destination", "delimiter"], "data.group_concat_distinct": ["rows", "group_keys", "value", "delimiter"]});
function p10Compute(route,args){
 const a=execFields(args,P10_REQUIRED[route]);
 const require=(ok,message="Invalid structured-data arguments")=>{if(!ok)throw new ExecRefused(message)};
 const own=Object.hasOwn;
 const object=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
 const name=k=>{require(typeof k==="string"&&/^[A-Za-z0-9_][A-Za-z0-9_. -]{0,99}$/.test(k)&&!/[\r\n]/.test(k)&&!["__proto__","prototype","constructor"].includes(k),"Invalid column name");return k};
 const kind=x=>{
  if(x===null)return "null";
  if(typeof x==="boolean")return "boolean";
  if(typeof x==="number"){require(Number.isFinite(x)&&Math.abs(x)<=1e12,"Numeric value out of range");return Number.isInteger(x)?"integer":"number"}
  if(typeof x==="string"){require([...x].length<=4000&&![...x].some(c=>c.length===1&&c.charCodeAt(0)>=0xD800&&c.charCodeAt(0)<=0xDFFF),"Cell text invalid or exceeds bound");return "string"}
  throw new ExecRefused("Only scalar JSON cells are allowed");
 };
 const rows=x=>{require(Array.isArray(x)&&x.length<=1000,"Row count exceeds bound");for(const r of x){require(object(r)&&Object.keys(r).length<=64,"Row width exceeds bound");for(const [k,v] of Object.entries(r)){name(k);kind(v)}}return x};
 const cols=x=>{require(Array.isArray(x)&&x.length>=1&&x.length<=64,"Column count exceeds bound");x.forEach(name);require(new Set(x).size===x.length,"Duplicate column");return x};
 const typedKey=v=>{const t=kind(v);require(t!=="null","Null key refused");return JSON.stringify([t==="integer"||t==="number"?"number":t,v])};
 const equal=(x,y)=>x===null||y===null?x===y:typedKey(x)===typedKey(y);
 const keyFor=(r,k)=>{require(own(r,k),"Missing key");return typedKey(r[k])};
 const index=(table,k)=>{const out=new Map();for(const r of table){let key=keyFor(r,k);require(!out.has(key),"Duplicate unique key");out.set(key,r)}return out};
 const conforms=(v,t)=>{const k=kind(v);return k===t||(t==="number"&&k==="integer")};
 const cast=(v,t)=>{
  if(v===null||conforms(v,t))return v;
  require(typeof v==="string","Only explicit string casts are supported");
  if(t==="boolean"){require(["true","false"].includes(v),"Ambiguous boolean");return v==="true"}
  if(t==="integer"||t==="number"){
   require(v.length<=64&&!/[\r\n]/.test(v)&&(t==="integer"?/^-?(?:0|[1-9][0-9]*)$/:/^-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?$/).test(v),"Invalid numeric text");
   const x=Number(v);kind(x);require(x!==0||!/[1-9]/.test(v.toLowerCase().split("e")[0]),"Numeric cast underflow");return x
  }
  throw new ExecRefused("Unsupported cast")
 };
 const quantile=(v,f)=>{const x=(v.length-1)*f,i=Math.floor(x),j=Math.min(i+1,v.length-1);return v[i]+(x-i)*(v[j]-v[i])};
 const result=(()=>{
  if(route==="data.schema_infer"){
   const rr=rows(a.rows),names=[...new Set(rr.flatMap(r=>Object.keys(r)))].sort();require(names.length<=64,"Combined width exceeds bound");
   return {row_count:rr.length,columns:names.map(k=>({name:k,types:[...new Set(rr.filter(r=>own(r,k)&&r[k]!==null).map(r=>kind(r[k])))].sort(),missing:rr.filter(r=>!own(r,k)).length,nulls:rr.filter(r=>own(r,k)&&r[k]===null).length}))}
  }
  if(route==="data.schema_validate"){
   const rr=rows(a.rows),spec=a.schema;require(object(spec)&&Object.keys(spec).length>=1&&Object.keys(spec).length<=64&&typeof a.allow_extra==="boolean");
   for(const [k,s] of Object.entries(spec)){name(k);require(object(s)&&Object.keys(s).length===3&&own(s,"type")&&own(s,"required")&&own(s,"nullable")&&P10_TYPES.includes(s.type)&&typeof s.required==="boolean"&&typeof s.nullable==="boolean","Invalid schema")}
   const errors=[];const add=(i,k,code)=>{require(errors.length<2000,"Validation error output exceeds bound");errors.push({row:i,field:k,code})};
   rr.forEach((r,i)=>{for(const k of Object.keys(spec).sort()){const s=spec[k];if(!own(r,k)){if(s.required)add(i,k,"MISSING")}else if(r[k]===null){if(!s.nullable)add(i,k,"NULL")}else if(!conforms(r[k],s.type))add(i,k,"TYPE")}if(!a.allow_extra)for(const k of Object.keys(r).filter(k=>!own(spec,k)).sort())add(i,k,"EXTRA")});
   return {valid:errors.length===0,row_count:rr.length,error_count:errors.length,errors}
  }
  if(route==="data.cast_columns"){
   const rr=rows(a.rows),spec=a.types;require(object(spec)&&Object.keys(spec).length>=1&&Object.keys(spec).length<=64);
   for(const [k,t] of Object.entries(spec)){name(k);require(P10_TYPES.includes(t),"Invalid cast type")}
   let count=0;const out=rr.map(r=>{const q={...r};for(const [k,t] of Object.entries(spec))if(own(q,k)){const v=cast(q[k],t);if(!equal(v,q[k]))count++;q[k]=v}return q});return {rows:out,cast_count:count}
  }
  if(route==="data.missing_matrix"||route==="data.columnarize"){
   const rr=rows(a.rows),kk=cols(a.columns);
   const missing=kk.map(k=>rr.flatMap((r,i)=>own(r,k)?[]:[i]));
   if(route==="data.columnarize")return {row_count:rr.length,columns:kk.map((k,j)=>({name:k,values:rr.map(r=>own(r,k)?r[k]:null),missing_indices:missing[j]}))};
   const nulls=kk.map(k=>rr.flatMap((r,i)=>own(r,k)&&r[k]===null?[i]:[]));
   const unavailable=missing.map((m,j)=>new Set([...m,...nulls[j]]));
   return {rows:rr.length,columns:kk,missing,nulls,pair_unavailable:unavailable.map(u=>unavailable.map(v=>[...u].filter(i=>v.has(i)).length)),complete_rows:rr.length-new Set(unavailable.flatMap(u=>[...u])).size}
  }
  if(route==="data.lookup_join"||route==="data.reconcile_keys"){
   const left=rows(a.left),right=rows(a.right),k=name(a.key),R=index(right,k);
   if(route==="data.lookup_join"){let matched=0,size=32;const out=left.map(r=>{const q=R.get(keyFor(r,k))??null;if(q!==null)matched++;const item={left:r,right:q};size+=new TextEncoder().encode(JSON.stringify(item)).byteLength+1;require(size<=999900,"Lookup join result exceeds bound");return item});return {rows:out,matched,unmatched:left.length-matched}}
   const L=index(left,k),changed=[];let same=0;
   for(const [key,r] of L)if(R.has(key)){const q=R.get(key);const fields=[...new Set([...Object.keys(r),...Object.keys(q)])].sort().filter(f=>!own(r,f)||!own(q,f)||!equal(r[f],q[f]));if(fields.length)changed.push({key:r[k],fields});else same++}
   const only=(x,y)=>Array.from(x).filter(([key])=>!y.has(key)).map(([,r])=>r[k]);return {left_only:only(L,R),right_only:only(R,L),unchanged:same,changed}
  }
  if(route==="data.group_robust"){
   const rr=rows(a.rows),g=name(a.group),k=name(a.value),groups=new Map();
   for(const r of rr){const key=keyFor(r,g);require(own(r,k)&&["integer","number"].includes(kind(r[k])),"Numeric group value required");if(!groups.has(key))groups.set(key,[r[g],[]]);groups.get(key)[1].push(r[k])}
   return {groups:[...groups.values()].map(([key,v])=>{v.sort((x,y)=>x-y);const median=quantile(v,.5);return {key,count:v.length,median,q1:quantile(v,.25),q3:quantile(v,.75),mad:quantile(v.map(x=>Math.abs(x-median)).sort((x,y)=>x-y),.5)}})}
  }
  const tupleKey=(r,ks)=>ks.some(k=>!own(r,k))?[null,"MISSING"]:ks.some(k=>r[k]===null)?[null,"NULL"]:[JSON.stringify(ks.map(k=>typedKey(r[k]))),null];
  const invalid=(row,code)=>({row,code});
  const add=(m,k,v)=>{if(!m.has(k))m.set(k,[]);m.get(k).push(v)};
  const temporalGroup=(r,g)=>{const [k,err]=tupleKey(r,g);require(!err,"Invalid temporal group key");return k};
  const numeric=(r,k)=>{require(own(r,k)&&["integer","number"].includes(kind(r[k])),"Numeric temporal key required");return r[k]};
  const orderedGroups=(table,g,t)=>{const m=new Map();table.forEach((r,i)=>add(m,temporalGroup(r,g),[numeric(r,t),i]));for(const seq of m.values()){seq.sort((x,y)=>x[0]-y[0]||x[1]-y[1]);require(seq.every((x,i)=>i===0||x[0]!==seq[i-1][0]),"Duplicate order timestamp")}return m};
  if(route==="data.asof_lookup"){
   const left=rows(a.left),right=rows(a.right),g=cols(a.group_keys),lt=name(a.left_time),rt=name(a.right_time),tol=a.tolerance;require(!g.includes(lt)&&!g.includes(rt)&&["integer","number"].includes(kind(tol))&&tol>=0,"Invalid as-of fields or tolerance");
   const groups=orderedGroups(right,g,rt);let matched=0;const matches=left.map((r,i)=>{const seq=groups.get(temporalGroup(r,g))||[],t=numeric(r,lt);let lo=0,hi=seq.length;while(lo<hi){const mid=Math.floor((lo+hi)/2);if(seq[mid][0]<=t)lo=mid+1;else hi=mid}let j=null,d=null;if(lo>0){const [time,index]=seq[lo-1],dist=t-time;if(dist<=tol){j=index;d=dist;matched++}}return {left_index:i,right_index:j,distance:d}});return {matches,matched,unmatched:left.length-matched};
  }
  if(route==="data.group_lag"){
   const table=rows(a.rows),g=cols(a.group_keys),t=name(a.order),v=name(a.value),n=a.offset;require(!g.includes(t)&&!g.includes(v)&&t!==v&&Number.isSafeInteger(n)&&n>=1&&n<=1000,"Invalid lag fields or offset");const groups=orderedGroups(table,g,t),out=Array(table.length);
   for(const seq of groups.values())seq.forEach(([,i],pos)=>{const j=pos>=n?seq[pos-n][1]:null,missing=j===null||!own(table[j],v);out[i]={row:i,prior_index:j,prior_value:missing?null:table[j][v],prior_missing:missing}});return {rows:out};
  }
  if(route==="data.interval_coverage"){
   const table=rows(a.rows),g=cols(a.group_keys),s=name(a.start),e=name(a.end);require(s!==e&&!g.includes(s)&&!g.includes(e),"Interval fields overlap");const groups=new Map();
   for(const r of table){const k=temporalGroup(r,g),lo=numeric(r,s),hi=numeric(r,e);require(lo<hi,"Invalid half-open interval");if(!groups.has(k))groups.set(k,[g.map(x=>r[x]),[]]);groups.get(k)[1].push([lo,hi])}
   const result=[];for(const [group,seq] of groups.values()){const covered=[];for(const [lo,hi] of seq.sort((x,y)=>x[0]-y[0]||x[1]-y[1])){if(covered.length&&lo<=covered.at(-1)[1])covered.at(-1)[1]=Math.max(covered.at(-1)[1],hi);else covered.push([lo,hi])}const gaps=covered.slice(1).map((x,i)=>[covered[i][1],x[0]]),duration=s=>s.reduce((n,[lo,hi])=>n+(hi-lo),0);result.push({group,covered,gaps,covered_duration:duration(covered),gap_duration:duration(gaps)})}return {groups:result,boundary:"half_open"};
  }
  if(route==="data.composite_unique"){
    const table=rows(a.rows),keys=cols(a.keys),groups=new Map(),bad=[];
    table.forEach((r,i)=>{const [k,err]=tupleKey(r,keys);if(err)bad.push(invalid(i,err));else add(groups,k,i)});
    const dup=[...groups.values()].filter(g=>g.length>1);
    return {valid:!dup.length&&!bad.length,duplicate_groups:dup,invalid_rows:bad,distinct_valid_keys:groups.size};
  }
  if(route==="data.foreign_key_check"){
    const left=rows(a.child),right=rows(a.parent),ck=cols(a.child_keys),pk=cols(a.parent_keys);require(ck.length===pk.length,"Key arities differ");
    const target=new Map(),invalid_parent=[],matches=[],orphan_rows=[],ambiguous_rows=[],invalid_child=[];
    right.forEach((r,i)=>{const [k,err]=tupleKey(r,pk);if(err)invalid_parent.push(invalid(i,err));else add(target,k,i)});
    const duplicate_parent_groups=[...target.values()].filter(g=>g.length>1);
    left.forEach((r,i)=>{const [k,err]=tupleKey(r,ck);if(err)invalid_child.push(invalid(i,err));else if(!target.has(k))orphan_rows.push(i);else if(target.get(k).length!==1)ambiguous_rows.push(i);else matches.push([i,target.get(k)[0]])});
    return {valid:![duplicate_parent_groups,invalid_parent,orphan_rows,ambiguous_rows,invalid_child].some(x=>x.length),matches,orphan_rows,ambiguous_rows,invalid_child,invalid_parent,duplicate_parent_groups};
  }
  if(route==="data.functional_dependency"){
    const table=rows(a.rows),det=cols(a.determinants),dep=cols(a.dependents);require(!det.some(k=>dep.includes(k)),"Determinant and dependent columns overlap");
    const groups=new Map(),invalid_rows=[];
    table.forEach((r,i)=>{const [k,err]=tupleKey(r,det),[v,err2]=tupleKey(r,dep);if(err||err2)invalid_rows.push(invalid(i,err||err2));else{if(!groups.has(k))groups.set(k,new Map());add(groups.get(k),v,i)}});
    const conflicting_groups=[...groups.values()].filter(g=>g.size>1).map(g=>[...g.values()]);
    return {holds:!conflicting_groups.length&&!invalid_rows.length,conflicting_groups,invalid_rows,distinct_determinants:groups.size};
  }
  if(route==="data.schema_compatibility"){
    const schema=x=>{require(object(x)&&Object.keys(x).length>=1&&Object.keys(x).length<=64,"Invalid schema");for(const [k,s] of Object.entries(x)){name(k);require(object(s)&&Object.keys(s).sort().join(",")==="nullable,required,type"&&P10_TYPES.includes(s.type)&&typeof s.required==="boolean"&&typeof s.nullable==="boolean","Invalid schema")}return x};
    const w=schema(a.writer),r=schema(a.reader),wa=a.writer_allow_extra,ra=a.reader_allow_extra;
    require(typeof wa==="boolean"&&typeof ra==="boolean","Invalid extra-column policy");
    const reasons=[],addReason=(field,code)=>reasons.push({field,code});
    for(const k of Object.keys(r).sort()){
      const s=r[k],t=own(w,k)?w[k]:null;
      if(t===null){if(s.required)addReason(k,"REQUIRED_NOT_GUARANTEED");if(wa)addReason(k,"UNCONSTRAINED_WRITER_FIELD");continue;}
      if(s.required&&!t.required)addReason(k,"REQUIRED_NOT_GUARANTEED");
      if(t.nullable&&!s.nullable)addReason(k,"NULL_NOT_ACCEPTED");
      if(t.type!==s.type&&!(t.type==="integer"&&s.type==="number"))addReason(k,"TYPE_NOT_ACCEPTED");
    }
    if(!ra){for(const k of Object.keys(w).sort())if(!own(r,k))addReason(k,"WRITER_FIELD_NOT_ACCEPTED");if(wa)addReason(null,"UNCONSTRAINED_WRITER_EXTRAS")}
    return {compatible:!reasons.length,direction:"writer_to_reader",reasons};
  }
  if(route==="data.decolumnarize"){
    const n=a.row_count,c=a.columns;require(Number.isSafeInteger(n)&&n>=0&&n<=1000&&Array.isArray(c)&&c.length>=1&&c.length<=64,"Invalid column table");
    const names=new Set(),out=Array.from({length:n},()=>({}));
    for(const col of c){
      require(object(col)&&Object.keys(col).sort().join(",")==="missing_indices,name,values","Invalid column descriptor");
      const k=name(col.name);require(!names.has(k),"Duplicate column");names.add(k);
      const v=col.values,m=col.missing_indices;require(Array.isArray(v)&&v.length===n&&Array.isArray(m)&&m.length<=n,"Invalid column length");
      require(m.every(i=>Number.isSafeInteger(i)&&i>=0&&i<n)&&new Set(m).size===m.length,"Invalid missing indices");const ms=new Set(m);
      v.forEach((x,i)=>{kind(x);if(ms.has(i))require(x===null,"Missing index has non-null value");else out[i][k]=x});
    }
    return {rows:out};
  }
  if(route==="data.interval_overlap_audit"){
    const table=rows(a.rows),g=cols(a.group_keys),s=name(a.start),e=name(a.end);require(s!==e&&!g.includes(s)&&!g.includes(e),"Interval fields overlap");
    const groups=new Map();
    table.forEach((r,i)=>{const [k,err]=tupleKey(r,g);require(!err,"Invalid interval group key");require(own(r,s)&&own(r,e)&&["number","integer"].includes(kind(r[s]))&&["number","integer"].includes(kind(r[e]))&&r[s]<r[e],"Invalid half-open interval");add(groups,k,[r[s],r[e],i])});
    const pairs=[];
    for(const seq of groups.values()){
      let active=[];
      for(const [start,end,i] of seq.sort((a,b)=>a[0]-b[0]||a[1]-b[1]||a[2]-b[2])){
        active=active.filter(([y])=>y>start);
        for(const [y,j] of active){require(pairs.length<5000,"Too many overlapping interval pairs");pairs.push([Math.min(i,j),Math.max(i,j)])}
        active.push([end,i]);
      }
    }
    return {valid:!pairs.length,overlapping_pairs:pairs.sort((a,b)=>a[0]-b[0]||a[1]-b[1]),interval_count:table.length,boundary:"half_open"};
  }
  if(route==="data.join_cardinality"){
    const left=rows(a.left),right=rows(a.right),lk=cols(a.left_keys),rk=cols(a.right_keys),budget=a.pair_budget;
    require(lk.length===rk.length&&Number.isSafeInteger(budget)&&budget>=0&&budget<=2000000,"Invalid join arity or pair budget");
    const keycounts=(table,keys)=>{const groups=new Map(),bad=[];table.forEach((r,i)=>{const [k,err]=tupleKey(r,keys);if(err)bad.push({row:i,code:err});else{if(!groups.has(k))groups.set(k,{label:keys.map(x=>r[x]),n:0});groups.get(k).n++}});return [groups,bad]};
    const [l,lb]=keycounts(left,lk),[r,rb]=keycounts(right,rk);let inner=0,ln=lb.length,rn=rb.length;const multi=[];
    for(const [k,{label,n}] of l){const m=r.get(k)?.n??0;inner+=n*m;if(m===0)ln+=n;if(n>1&&m>1)multi.push({key:label,left_count:n,right_count:m,pairs:n*m})}
    for(const [k,{n}] of r)if(!l.has(k))rn+=n;
    const full=inner+ln+rn;
    return {inner_pairs:inner,left_pairs:inner+ln,right_pairs:inner+rn,full_pairs:full,left_unmatched:ln,right_unmatched:rn,many_to_many:multi,invalid_left:lb,invalid_right:rb,full_within_budget:full<=budget};
  }
  if(route==="data.row_delta_apply"){
    const original=rows(a.rows),ks=cols(a.keys),changes=a.changes;
    require(Array.isArray(changes)&&changes.length<=256,"Invalid change set");
    const strictKey=r=>{const [k,err]=tupleKey(r,ks);require(!err,"Missing or null change key");return k};
    const current=new Map();for(const r of original){const k=strictKey(r);require(!current.has(k),"Duplicate starting key");current.set(k,r)}
    const plan=new Map(),newRows=[],counts={inserted:0,updated:0,deleted:0};
    const same=(a,b)=>Object.keys(a).length===Object.keys(b).length&&Object.entries(a).every(([k,v])=>own(b,k)&&equal(v,b[k]));
    for(const change of changes){
      require(object(change)&&Object.keys(change).sort().join(",")==="after,before","Invalid change descriptor");
      const {before:b,after:c}=change;require(b!==null||c!==null,"Empty change");
      if(b!==null)rows([b]);if(c!==null)rows([c]);const k=strictKey(b!==null?b:c);
      require(!plan.has(k),"Duplicate change key");
      if(b===null){require(!current.has(k),"Insert key already exists");newRows.push(c);counts.inserted++}
      else{require(current.has(k)&&same(current.get(k),b),"Stale or mismatched before image");if(c!==null){require(strictKey(c)===k&&!same(b,c),"Update must change row without changing key");counts.updated++}else counts.deleted++}
      plan.set(k,c)
    }
    const out=[];for(const [k,r] of current){const q=plan.has(k)?plan.get(k):r;if(q!==null)out.push(q)}out.push(...newRows);require(out.length<=1000,"Output row cap");
    return {rows:out,...counts};
  }
  if(route==="data.coalesce_columns"){
    const table=rows(a.rows),source=cols(a.source_columns),dest=name(a.destination);require(!source.includes(dest)&&table.every(r=>!own(r,dest)),"Destination column already exists");
    const output=[],selected=[],conflicts=[];
    table.forEach((r,i)=>{
      require(Object.keys(r).length<64||!source.some(k=>own(r,k)),"Output width exceeds bound");
      const q={...r},present=source.filter(k=>own(r,k)),nn=present.filter(k=>r[k]!==null);
      if(nn.length){const k=nn[0];q[dest]=r[k];selected.push(k);if(nn.slice(1).some(x=>!equal(r[x],r[k])))conflicts.push(i)}
      else if(present.length){q[dest]=null;selected.push(present[0])}
      else selected.push(null);
      output.push(q)
    });return {rows:output,selected_sources:selected,conflict_rows:conflicts};
  }
  if(route==="data.missing_runs"){
    const table=rows(a.rows),g=cols(a.group_keys),t=name(a.order),v=name(a.value);require(!g.includes(t)&&!g.includes(v)&&t!==v,"Invalid observation fields");
    const groups=orderedGroups(table,g,t),out=[];
    for(const seq of groups.values()){
      let current=null;
      for(const [time,i] of seq){const r=table[i],status=!own(r,v)?"MISSING":r[v]===null?"NULL":null;
        if(status===null){current=null;continue}
        if(current===null||current.status!==status){current={group:g.map(k=>r[k]),status,first_order:time,last_order:time,row_indices:[]};out.push(current)}
        current.last_order=time;current.row_indices.push(i)
      }
    }
    return {runs:out,missing_rows:out.filter(x=>x.status==="MISSING").reduce((n,x)=>n+x.row_indices.length,0),null_rows:out.filter(x=>x.status==="NULL").reduce((n,x)=>n+x.row_indices.length,0)};
  }
  if(route==="data.rename_columns"){
    const table=rows(a.rows),mapping=a.mapping;require(object(mapping)&&Object.keys(mapping).length>=1&&Object.keys(mapping).length<=64,"Invalid rename map");
    for(const [k,v] of Object.entries(mapping)){name(k);name(v)}require(new Set(Object.values(mapping)).size===Object.keys(mapping).length,"Duplicate rename destination");
    let total=0;const result=table.map(r=>{const q={};for(const [k,v] of Object.entries(r)){const target=own(mapping,k)?mapping[k]:k;require(!own(q,target),"Rename would overwrite unmapped field");q[target]=v;total+=target!==k}return q});
    return {rows:result,renamed_cells:total};
  }
  if(route==="data.multiset_delta"){
    const left=rows(a.left),right=rows(a.right),sig=r=>JSON.stringify(Object.keys(r).sort().map(k=>[k,r[k]===null?["null",null]:JSON.parse(typedKey(r[k]))]));
    const queues=new Map(),used=new Set(),pairs=[],left_only=[];
    right.forEach((r,j)=>{const k=sig(r);if(!queues.has(k))queues.set(k,{indices:[],pos:0});queues.get(k).indices.push(j)});
    left.forEach((r,i)=>{const q=queues.get(sig(r));if(q&&q.pos<q.indices.length){const j=q.indices[q.pos++];pairs.push([i,j]);used.add(j)}else left_only.push(i)});
    return {pairs,left_only,right_only:right.map((_,j)=>j).filter(j=>!used.has(j))};
  }
  if(route==="data.group_rank"){
    const table=rows(a.rows),g=cols(a.group_keys),v=name(a.value),descending=a.descending;require(!g.includes(v)&&typeof descending==="boolean","Invalid rank arguments");
    const groups=new Map(),out=Array(table.length).fill(null);
    table.forEach((r,i)=>{const k=temporalGroup(r,g);if(!own(r,v)||r[v]===null)out[i]={row:i,status:!own(r,v)?"MISSING":"NULL",rank:null,dense_rank:null};else{if(!groups.has(k))groups.set(k,[]);groups.get(k).push([numeric(r,v),i])}});
    for(const seq of groups.values()){seq.sort((a,b)=>(descending?b[0]-a[0]:a[0]-b[0])||a[1]-b[1]);let last=null,dense=0,rank=0;seq.forEach(([value,i],pos)=>{if(last===null||value!==last){dense++;rank=pos+1;last=value}out[i]={row:i,status:"RANKED",rank,dense_rank:dense}})}
    return {rows:out};
  }
  if(route==="data.forward_fill"){
    const table=rows(a.rows),g=cols(a.group_keys),t=name(a.order),v=name(a.value),age=a.max_age,fill=a.fill_null;
    require(!g.includes(t)&&!g.includes(v)&&t!==v&&["integer","number"].includes(kind(age))&&age>=0&&typeof fill==="boolean","Invalid fill arguments");
    const out=table.map(r=>({...r})),fills=[];
    for(const seq of orderedGroups(table,g,t).values()){let source=null;for(const [time,i] of seq){const r=table[i],status=!own(r,v)?"MISSING":r[v]===null?"NULL":"OBSERVED";
      if(status==="OBSERVED"){source=[time,i];continue}
      if(status==="NULL"&&!fill){source=null;continue}
      if(source!==null&&time-source[0]<=age){require(status!=="MISSING"||Object.keys(r).length<64,"Output width exceeds bound");out[i][v]=table[source[1]][v];fills.push({row:i,source_index:source[1],age:time-source[0],original_status:status})}
    }}return {rows:out,fills:fills.sort((a,b)=>a.row-b.row)};
  }
  if(route==="data.sessionize"){
    const table=rows(a.rows),g=cols(a.group_keys),t=name(a.order),gap=a.max_gap;require(!g.includes(t)&&["integer","number"].includes(kind(gap))&&gap>=0,"Invalid session arguments");
    const assignments=Array(table.length).fill(null),sessions=[];
    for(const seq of orderedGroups(table,g,t).values()){let current=null;for(const [time,i] of seq){if(current===null||time-current.end>gap){current={id:sessions.length,group:g.map(k=>table[i][k]),start:time,end:time,row_indices:[]};sessions.push(current)}current.end=time;current.row_indices.push(i);assignments[i]=current.id}}
    return {assignments,sessions};
  }
  if(route==="data.interval_lookup"){
    const left=rows(a.left),right=rows(a.right),lk=cols(a.left_keys),rk=cols(a.right_keys),t=name(a.left_time),s=name(a.start),e=name(a.end);
    require(lk.length===rk.length&&!lk.includes(t)&&!rk.includes(s)&&!rk.includes(e)&&s!==e,"Invalid interval lookup fields");
    const groups=new Map();right.forEach((r,j)=>{const k=temporalGroup(r,rk),start=numeric(r,s),end=numeric(r,e);require(start<end,"Invalid half-open interval");add(groups,k,[start,end,j])});
    for(const seq of groups.values()){seq.sort((a,b)=>a[0]-b[0]||a[1]-b[1]||a[2]-b[2]);require(seq.every((x,i)=>!i||seq[i-1][1]<=x[0]),"Ambiguous overlapping effective intervals")}
    const matches=left.map((r,i)=>{const [k,err]=tupleKey(r,lk);let j=null,status;
      if(err)status=err+"_KEY";else if(!own(r,t))status="MISSING_TIME";else if(r[t]===null)status="NULL_TIME";
      else{const time=numeric(r,t),seq=groups.get(k)||[];let lo=0,hi=seq.length;while(lo<hi){const mid=Math.floor((lo+hi)/2);if(seq[mid][0]<=time)lo=mid+1;else hi=mid}if(lo>0&&time<seq[lo-1][1])j=seq[lo-1][2];status=j===null?"NO_INTERVAL":"MATCHED"}
      return {left_index:i,right_index:j,status}});
    return {matches,matched:matches.filter(x=>x.status==="MATCHED").length,boundary:"half_open"};
  }
  if(route==="data.key_partition"){
    const left=rows(a.left),right=rows(a.right),lk=cols(a.left_keys),rk=cols(a.right_keys);require(lk.length===rk.length,"Key arity mismatch");
    const target=new Set(),invalid_right=[],invalid_left=[],present=[],absent=[];
    right.forEach((r,j)=>{const [k,err]=tupleKey(r,rk);if(err)invalid_right.push(invalid(j,err));else target.add(k)});
    left.forEach((r,i)=>{const [k,err]=tupleKey(r,lk);if(err)invalid_left.push(invalid(i,err));else (target.has(k)?present:absent).push(i)});
    return {present,absent,invalid_left,invalid_right,distinct_right_keys:target.size};
  }
  if(route==="data.group_topk"){
    const table=rows(a.rows),g=cols(a.group_keys),v=name(a.value),desc=a.descending,limit=a.k,ties=a.include_ties;
    require(!g.includes(v)&&typeof desc==="boolean"&&typeof ties==="boolean"&&Number.isSafeInteger(limit)&&limit>=1&&limit<=100,"Invalid top-k arguments");
    const groups=new Map();table.forEach((r,i)=>{const k=temporalGroup(r,g);if(!groups.has(k))groups.set(k,{group:g.map(x=>r[x]),items:[],missing:[],nulls:[]});const z=groups.get(k);if(!own(r,v))z.missing.push(i);else if(r[v]===null)z.nulls.push(i);else z.items.push([numeric(r,v),i])});
    const result=[];for(const z of groups.values()){const seq=z.items.sort((a,b)=>(desc?b[0]-a[0]:a[0]-b[0])||a[1]-b[1]),chosen=seq.slice(0,limit);if(ties&&chosen.length){const cutoff=chosen.at(-1)[0];chosen.push(...seq.slice(limit).filter(x=>x[0]===cutoff))}result.push({group:z.group,selected_indices:chosen.map(x=>x[1]),missing:z.missing,nulls:z.nulls})}
    return {groups:result};
  }
  if(route==="data.group_weighted_summary"){
    const table=rows(a.rows),g=cols(a.group_keys),v=name(a.value),w=name(a.weight);require(v!==w&&!g.includes(v)&&!g.includes(w),"Invalid weighted summary fields");
    const groups=new Map(),compensated=vals=>{let total=0,correction=0;for(const x of vals){const t=total+x;correction+=Math.abs(total)>=Math.abs(x)?(total-t)+x:(x-t)+total;total=t}return total+correction};
    table.forEach((r,i)=>{const k=temporalGroup(r,g);if(!groups.has(k))groups.set(k,{group:g.map(x=>r[x]),weights:[],products:[],missing:[],nulls:[],zero_weight:0,used:0});const z=groups.get(k);
      if(own(r,v)&&r[v]!==null)numeric(r,v);if(own(r,w)&&r[w]!==null)require(numeric(r,w)>=0,"Negative weight");
      if(!own(r,v)||!own(r,w))z.missing.push(i);else if(r[v]===null||r[w]===null)z.nulls.push(i);else if(r[w]===0)z.zero_weight++;else{z.used++;z.weights.push(r[w]);z.products.push(r[w]*r[v])}
    });
    return {groups:[...groups.values()].map(z=>{const weighted=compensated(z.products),weight=compensated(z.weights);return {group:z.group,used:z.used,zero_weight:z.zero_weight,missing:z.missing,nulls:z.nulls,weight_sum:weight,weighted_sum:weighted,weighted_mean:weight?weighted/weight:null}})};
  }
  if(route==="data.group_transition_counts"){
    const table=rows(a.rows),g=cols(a.group_keys),t=name(a.order),v=name(a.value);require(!g.includes(t)&&!g.includes(v)&&t!==v,"Invalid transition fields");
    const state=r=>!own(r,v)?["MISSING",{status:"MISSING"}]:r[v]===null?["NULL",{status:"NULL"}]:[JSON.stringify(["VALUE",typedKey(r[v])]),{status:"VALUE",value:r[v]}];
    const result=[];for(const seq of orderedGroups(table,g,t).values()){const trans=new Map();let previous=null;for(const [,i] of seq){const [key,label]=state(table[i]);if(previous!==null){const [pk,pl]=previous,k=JSON.stringify([pk,key]);if(!trans.has(k))trans.set(k,{from:pl,to:label,count:0});trans.get(k).count++}previous=[key,label]}result.push({group:g.map(k=>table[seq[0][1]][k]),transitions:[...trans.values()],observation_count:seq.length})}
    return {groups:result};
  }
  if(route==="data.column_value_counts"){
    const table=rows(a.rows),columns=cols(a.columns),limit=a.top_limit;require(Number.isSafeInteger(limit)&&limit>=1&&limit<=20,"Invalid top-limit");
    const output=[];for(const c of columns){let missing=0,nulls=0;const counts=new Map();table.forEach((r,i)=>{if(!own(r,c))missing++;else if(r[c]===null)nulls++;else{const k=typedKey(r[c]);if(!counts.has(k))counts.set(k,{value:r[c],count:0,first_index:i});counts.get(k).count++}});const top=[...counts.values()].sort((a,b)=>b.count-a.count||a.first_index-b.first_index).slice(0,limit);output.push({column:c,missing,nulls,distinct:counts.size,top,other_observed_count:table.length-missing-nulls-top.reduce((n,x)=>n+x.count,0)})}
    return {row_count:table.length,columns:output};
  }
  if(route==="data.stack_tables"){
    const tables=a.tables,strict=a.strict;require(Array.isArray(tables)&&tables.length>=1&&tables.length<=16&&typeof strict==="boolean","Invalid stack arguments");
    const output=[],lineage=[],union=new Set();let baseline=null;
    tables.forEach((table,i)=>{const rr=rows(table),current=new Set(rr.flatMap(r=>Object.keys(r)));if(rr.length){if(strict&&baseline!==null)require(current.size===baseline.size&&[...current].every(k=>baseline.has(k)),"Strict stack schema mismatch");if(baseline===null)baseline=current}for(const k of current)union.add(k);require(union.size<=64&&output.length+rr.length<=1000,"Stack bound exceeded");rr.forEach((r,j)=>{output.push({...r});lineage.push([i,j])})});
    return {rows:output,columns:[...union].sort(),source_indices:lineage};
  }
  if(route==="data.rolling_missingness"){
    const table=rows(a.rows),g=cols(a.group_keys),t=name(a.order),v=name(a.value),window=a.window;require(!g.includes(t)&&!g.includes(v)&&t!==v&&["integer","number"].includes(kind(window))&&window>=0,"Invalid rolling window");
    const out=Array(table.length).fill(null),state=i=>!own(table[i],v)?"missing":table[i][v]===null?"nulls":"observed";
    for(const seq of orderedGroups(table,g,t).values()){let start=0;const counts={missing:0,nulls:0,observed:0};seq.forEach(([time,i],end)=>{counts[state(i)]++;while(time-seq[start][0]>window){counts[state(seq[start][1])]--;start++}out[i]={row:i,earliest_index:seq[start][1],count:end-start+1,...counts}})}
    return {rows:out,boundary:"inclusive_past"};
  }
  if(route==="data.group_distinct_count"){
    const table=rows(a.rows),g=cols(a.group_keys),v=cols(a.value_columns);require(!v.some(c=>g.includes(c)),"Group and value fields overlap");
    const groups=new Map();table.forEach((r,i)=>{const k=temporalGroup(r,g);if(!groups.has(k))groups.set(k,{group:g.map(c=>r[c]),seen:new Set(),observed:0,missing:[],nulls:[]});const z=groups.get(k);
      if(v.some(c=>!own(r,c)))z.missing.push(i);else if(v.some(c=>r[c]===null))z.nulls.push(i);else{z.observed++;z.seen.add(JSON.stringify(v.map(c=>typedKey(r[c]))))}});
    return {groups:[...groups.values()].map(z=>({group:z.group,observed:z.observed,distinct:z.seen.size,duplicates:z.observed-z.seen.size,missing:z.missing,nulls:z.nulls}))};
  }
  if(route==="data.group_cumulative_sum"){
    const table=rows(a.rows),g=cols(a.group_keys),t=name(a.order),v=name(a.value);require(t!==v&&!g.includes(t)&&!g.includes(v),"Invalid ordered sum fields");
    const out=Array(table.length).fill(null);for(const seq of orderedGroups(table,g,t).values()){let total=0,used=0;for(const [,i] of seq){const r=table[i];let status=!own(r,v)?"MISSING":r[v]===null?"NULL":"VALUE";if(status==="VALUE"){total+=numeric(r,v);used++}out[i]={row:i,status,observed_count:used,cumulative_sum:used?total:null}}}
    return {rows:out,boundary:"inclusive_past"};
  }
  if(route==="data.bucket_rows"){
    const table=rows(a.rows),v=name(a.value),b=a.boundaries;require(Array.isArray(b)&&b.length>=1&&b.length<=64,"Invalid bucket boundaries");
    require(b.every((x,i)=>["integer","number"].includes(kind(x))&&(i===0||b[i-1]<x)),"Boundaries must be strictly increasing numeric values");
    const bins=Array.from({length:b.length+1},(_,i)=>({index:i,lower:i?b[i-1]:null,upper:i<b.length?b[i]:null,indices:[]})),missing=[],nulls=[];
    table.forEach((r,i)=>{if(!own(r,v))missing.push(i);else if(r[v]===null)nulls.push(i);else{const value=numeric(r,v);let lo=0,hi=b.length;while(lo<hi){const m=(lo+hi)>>>1;if(value<b[m])hi=m;else lo=m+1}bins[lo].indices.push(i)}});
    return {bins,missing,nulls,boundary:"lower_inclusive_upper_exclusive"};
  }
  if(route==="data.row_presence_profile"){
    const table=rows(a.rows),columns=cols(a.columns),patterns=new Map(),out=[];
    table.forEach((r,i)=>{const states=columns.map(c=>!own(r,c)?"M":r[c]===null?"N":"V").join("");out.push({row:i,missing:[...states].filter(x=>x==="M").length,nulls:[...states].filter(x=>x==="N").length,observed:[...states].filter(x=>x==="V").length});if(!patterns.has(states))patterns.set(states,[]);patterns.get(states).push(i)});
    return {columns,rows:out,patterns:[...patterns].map(([states,indices])=>({states,indices})),legend:{M:"missing",N:"null",V:"observed"}};
  }
  if(route==="data.completeness_partition"){
    const table=rows(a.rows),columns=cols(a.columns),allow=a.allow_null;require(typeof allow==="boolean","Invalid null policy");
    const accepted_rows=[],accepted_indices=[],excluded=[];table.forEach((r,i)=>{const missing=columns.filter(c=>!own(r,c)),nulls=columns.filter(c=>own(r,c)&&r[c]===null);if(missing.length||nulls.length&&!allow)excluded.push({row:i,missing,nulls});else{accepted_rows.push({...r});accepted_indices.push(i)}});
    return {accepted_rows,accepted_indices,excluded,row_count:table.length};
  }
  if(route==="data.group_numeric_report"){
    const table=rows(a.rows),g=cols(a.group_keys),v=cols(a.value_columns);require(g.length<=16&&v.length<=16&&!v.some(c=>g.includes(c)),"Invalid report fields");
    const groups=new Map();for(const r of table){const k=temporalGroup(r,g);if(!groups.has(k))groups.set(k,{group:g.map(c=>r[c]),measure:v.map(()=>({values:[],missing:0,nulls:0}))});require(groups.size*v.length<=1000,"Report row bound exceeded");const z=groups.get(k);v.forEach((c,j)=>{const q=z.measure[j];if(!own(r,c))q.missing++;else if(r[c]===null)q.nulls++;else q.values.push(numeric(r,c))})}
    const group_columns=g.map((_,i)=>"group_"+(i+1)),output=[];for(const z of groups.values()){v.forEach((c,j)=>{const q=z.measure[j],x=q.values,total=x.reduce((n,y)=>n+y,0);output.push({...Object.fromEntries(group_columns.map((k,i)=>[k,z.group[i]])),measure:c,observed:x.length,missing:q.missing,nulls:q.nulls,sum:x.length?total:null,min:x.length?Math.min(...x):null,max:x.length?Math.max(...x):null,mean:x.length?total/x.length:null})})}
    return {group_columns:Object.fromEntries(group_columns.map((k,i)=>[k,g[i]])),rows:output};
  }
  if(route==="data.cross_tab_counts"){
    const table=rows(a.rows),rk=name(a.row),ck=name(a.column);require(rk!==ck,"Contingency fields must differ");
    const state=(r,c)=>!own(r,c)?["MISSING",null,null]:r[c]===null?["NULL",null,null]:["VALUE",typedKey(r[c]),r[c]];
    const cells=new Map();for(const r of table){const [as,ak,av]=state(r,rk),[bs,bk,bv]=state(r,ck),key=JSON.stringify([as,ak,bs,bk]);if(!cells.has(key))cells.set(key,{row_state:as,row_value:av,column_state:bs,column_value:bv,count:0});cells.get(key).count++}
    return {row_column:rk,column_column:ck,rows:[...cells.values()],row_count:table.length};
  }
  if(route==="data.row_delta_plan"||route==="data.key_cell_changes"){
    const left=rows(a.left),right=rows(a.right),ks=cols(a.keys),unique=table=>{const m=new Map();table.forEach((r,i)=>{const [k,err]=tupleKey(r,ks);require(!err&&!m.has(k),"Missing, null or duplicate reconciliation key");m.set(k,[i,r])});return m},L=unique(left),R=unique(right);
    if(route==="data.row_delta_plan"){
      const changes=[],counts={inserted:0,updated:0,deleted:0},same=(x,y)=>Object.keys(x).length===Object.keys(y).length&&Object.keys(x).every(k=>own(y,k)&&equal(x[k],y[k]));
      for(const [k,[,r]] of L){const q=R.has(k)?R.get(k)[1]:null;if(q===null){changes.push({before:r,after:null});counts.deleted++}else if(!same(r,q)){changes.push({before:r,after:q});counts.updated++}require(changes.length<=256,"Delta plan exceeds apply-compatible change bound")}
      for(const [k,[,r]] of R){if(!L.has(k)){changes.push({before:null,after:r});counts.inserted++}require(changes.length<=256,"Delta plan exceeds apply-compatible change bound")}
      return {changes,...counts};
    }
    const columns=cols(a.columns);require(ks.length<=16&&columns.length<=16&&!columns.some(c=>ks.includes(c)),"Invalid reconciliation report fields");
    const names=ks.map((_,i)=>"key_"+(i+1)),out=[],state=(r,c)=>r===null?["ABSENT_ROW",null]:!own(r,c)?["MISSING",null]:r[c]===null?["NULL",null]:["VALUE",r[c]];
    for(const k of [...L.keys(),...[...R.keys()].filter(k=>!L.has(k))]){const [li,l]=L.get(k)??[null,null],[ri,r]=R.get(k)??[null,null],keys=Object.fromEntries(names.map((n,i)=>[n,(l??r)[ks[i]]]));
      if(l===null||r===null)out.push({...keys,field:null,left_index:li,right_index:ri,left_state:l===null?"ABSENT_ROW":"PRESENT_ROW",right_state:r===null?"ABSENT_ROW":"PRESENT_ROW",left_value:null,right_value:null});
      else for(const c of columns){const [ls,lv]=state(l,c),[rs,rv]=state(r,c);if(ls!==rs||!equal(lv,rv))out.push({...keys,field:c,left_index:li,right_index:ri,left_state:ls,right_state:rs,left_value:lv,right_value:rv});require(out.length<=1000,"Cell-change report exceeds bound")}
      require(out.length<=1000,"Cell-change report exceeds bound");
    }
    return {key_columns:Object.fromEntries(names.map((n,i)=>[n,ks[i]])),rows:out};
  }
  if(route==="data.recode_values"||route==="data.domain_check"){
    const rr=rows(a.rows),key=v=>kind(v)==="null"?"null":typedKey(v);
    if(route==="data.recode_values"){
      const rules=a.rules;require(Array.isArray(rules)&&rules.length>=1&&rules.length<=256,"Invalid recode rules");
      const lookup=new Map(),counts=rules.map((_,i)=>({rule:i,matched:0,changed:0}));
      rules.forEach((r,i)=>{require(object(r)&&Object.keys(r).length===3&&["column","from","to"].every(k=>own(r,k)),"Invalid recode rule");
        const c=name(r.column),k=JSON.stringify([c,key(r.from)]);kind(r.to);require(!lookup.has(k),"Duplicate recode rule");lookup.set(k,[i,r.to])});
      const out=rr.map(r=>{const q={...r};for(const [c,v] of Object.entries(r)){const hit=lookup.get(JSON.stringify([c,key(v)]));if(hit){const [i,w]=hit;counts[i].matched++;counts[i].changed+=Number(!equal(v,w));q[c]=w}}return q});
      return {rows:out,rules:counts};
    }
    const domains=a.domains,allow=a.allow_missing;
    require(object(domains)&&Object.keys(domains).length>=1&&Object.keys(domains).length<=64&&typeof allow==="boolean","Invalid domains");
    const accepted=new Map();for(const [c,values] of Object.entries(domains)){name(c);require(Array.isArray(values)&&values.length>=1&&values.length<=256,"Invalid domain");const keys=values.map(key);require(new Set(keys).size===keys.length,"Duplicate domain value");accepted.set(c,new Set(keys))}
    const violations=[],columns=[];
    for(const c of [...accepted.keys()].sort()){const keys=accepted.get(c);let missing=0,nulls=0,outside=0;
      rr.forEach((r,i)=>{let reason=null;if(!own(r,c)){missing++;if(!allow)reason="MISSING"}else{const v=r[c];nulls+=Number(v===null);if(!keys.has(key(v))){outside++;reason="OUTSIDE_DOMAIN"}}
        if(reason){violations.push({row:i,column:c,reason,value:r[c]??null});require(violations.length<=1000,"Domain report exceeds bound")}});columns.push({column:c,missing,nulls,outside});
    }
    const invalid=new Set(violations.map(v=>v.row)),accepted_indices=rr.map((_,i)=>i).filter(i=>!invalid.has(i));
    return {valid:violations.length===0,row_count:rr.length,columns,violations,accepted_indices,accepted_rows:accepted_indices.map(i=>rr[i])};
  }
  if(route==="data.derive_numeric"||route==="data.group_share"){
    const rr=rows(a.rows),dest=name(a.destination);require(rr.every(r=>!own(r,dest)&&Object.keys(r).length<64),"Destination collision or row width");
    const out=rr.map(r=>({...r})),states=[];
    if(route==="data.derive_numeric"){
      const l=name(a.left_column),r=name(a.right_column),op=a.operation;require(dest!==l&&dest!==r&&["add","subtract","multiply","divide"].includes(op),"Invalid derivation");
      rr.forEach((q,i)=>{require([l,r].every(c=>!own(q,c)||q[c]===null||["integer","number"].includes(kind(q[c]))),"Non-numeric input");
        let state;if(!own(q,l)||!own(q,r))state="MISSING";else if(q[l]===null||q[r]===null){state="NULL";out[i][dest]=null}
        else if(op==="divide"&&q[r]===0){state="ZERO_DENOMINATOR";out[i][dest]=null}
        else{const x=q[l],y=q[r],v=op==="add"?x+y:op==="subtract"?x-y:op==="multiply"?x*y:x/y;kind(v);out[i][dest]=v;state="VALUE"}states.push(state);
      });return {rows:out,states};
    }
    const g=cols(a.group_keys),v=name(a.value);require(!g.includes(v)&&!g.includes(dest)&&dest!==v,"Invalid share fields");
    const groups=new Map(),index=[];for(const q of rr){const k=temporalGroup(q,g);index.push(k);if(!groups.has(k))groups.set(k,{group:g.map(c=>q[c]),total:0,observed:0,missing:0,nulls:0});const z=groups.get(k);
      if(!own(q,v))z.missing++;else if(q[v]===null)z.nulls++;else{const x=numeric(q,v);require(x>=0,"Negative share input");z.total+=x;z.observed++}}
    rr.forEach((q,i)=>{const z=groups.get(index[i]);let state;if(!own(q,v))state="MISSING";else if(q[v]===null){state="NULL";out[i][dest]=null}else if(z.total===0){state="ZERO_TOTAL";out[i][dest]=null}else{state="VALUE";out[i][dest]=q[v]/z.total}states.push(state)});
    return {rows:out,states,groups:[...groups.values()]};
  }
  if(route==="data.numeric_bounds_check"){
    const table=rows(a.rows),bounds=a.bounds;require(object(bounds)&&Object.keys(bounds).length>=1&&Object.keys(bounds).length<=64,"Invalid bounds");
    for(const [c,s] of Object.entries(bounds)){name(c);require(object(s)&&Object.keys(s).length===4&&["min","max","allow_missing","allow_null"].every(k=>own(s,k)),"Invalid bound rule");
      require(["integer","number"].includes(kind(s.min))&&["integer","number"].includes(kind(s.max))&&s.min<=s.max&&typeof s.allow_missing==="boolean"&&typeof s.allow_null==="boolean","Invalid numeric bounds")}
    const violations=[],bad=new Set();for(const c of Object.keys(bounds).sort()){const s=bounds[c];table.forEach((r,i)=>{let reason=null;if(!own(r,c)){if(!s.allow_missing)reason="MISSING"}else if(r[c]===null){if(!s.allow_null)reason="NULL"}else if(!["integer","number"].includes(kind(r[c])))reason="TYPE";else if(r[c]<s.min)reason="BELOW_MIN";else if(r[c]>s.max)reason="ABOVE_MAX";
      if(reason){violations.push({row:i,column:c,reason,value:r[c]??null});require(violations.length<=1000,"Bounds report exceeds limit");bad.add(i)}})}
    const accepted_indices=table.map((_,i)=>i).filter(i=>!bad.has(i));return {valid:!violations.length,row_count:table.length,accepted_indices,accepted_rows:accepted_indices.map(i=>table[i]),violations};
  }
  if(route==="data.group_total_check"){
    const table=rows(a.rows),targets=rows(a.expected_rows),g=cols(a.group_keys),v=name(a.value),ev=name(a.expected_value),tol=a.tolerance;
    require(g.length<=16&&!g.includes(v)&&!g.includes(ev)&&["integer","number"].includes(kind(tol))&&tol>=0,"Invalid total check fields");
    const by=new Map(),group=(r)=>{const k=temporalGroup(r,g);if(!by.has(k))by.set(k,{group:g.map(c=>r[c]),sum:0,row_count:0,observed:0,missing:0,nulls:0,expected:null});return by.get(k)};
    for(const r of table){const z=group(r);z.row_count++;if(!own(r,v))z.missing++;else if(r[v]===null)z.nulls++;else{z.sum+=numeric(r,v);z.observed++}}
    for(const r of targets){const z=group(r);require(z.expected===null,"Duplicate expected group");z.expected=numeric(r,ev)}
    require(by.size<=1000,"Total report exceeds bound");const names=g.map((_,i)=>"group_"+(i+1)),out=[];
    for(const z of by.values()){const total=z.observed?z.sum:null,exp=z.expected;let delta=null,state;if(total!==null)kind(total);
      if(exp===null)state="UNEXPECTED_GROUP";else if(!z.row_count)state="NO_ROWS";else if(z.missing||z.nulls)state="INCOMPLETE";else{delta=total-exp;kind(delta);state=Math.abs(delta)<=tol?"BALANCED":"MISMATCH"}
      out.push({...Object.fromEntries(names.map((k,i)=>[k,z.group[i]])),row_count:z.row_count,observed:z.observed,missing:z.missing,nulls:z.nulls,observed_sum:total,expected:exp,delta,status:state})}
    return {balanced:out.length>0&&out.every(r=>r.status==="BALANCED"),group_columns:Object.fromEntries(names.map((k,i)=>[k,g[i]])),rows:out};
  }
  if(route==="data.normalize_text_columns"){
    const table=rows(a.rows),rulebook=a.text_rules,allowed=["trim_ascii","collapse_ascii_whitespace","lower_ascii","upper_ascii"];
    require(object(rulebook)&&Object.keys(rulebook).length>=1&&Object.keys(rulebook).length<=64,"Invalid text rules");
    for(const [c,ops] of Object.entries(rulebook)){name(c);require(Array.isArray(ops)&&ops.length>=1&&ops.length<=4&&ops.every(x=>typeof x==="string"&&allowed.includes(x))&&new Set(ops).size===ops.length&&!(ops.includes("lower_ascii")&&ops.includes("upper_ascii")),"Invalid ordered text rule")}
    const out=table.map(r=>({...r})),stats=[];
    for(const c of Object.keys(rulebook).sort()){let observed=0,missing=0,nulls=0,changed=0;
      table.forEach((r,i)=>{if(!own(r,c)){missing++;return}if(r[c]===null){nulls++;return}require(typeof r[c]==="string","Text normalization does not cast nonstrings");const old=r[c];let v=old;observed++;
        for(const op of rulebook[c]){if(op==="trim_ascii")v=v.replace(/^[ \t\r\n\v\f]+|[ \t\r\n\v\f]+$/g,"");else if(op==="collapse_ascii_whitespace")v=v.replace(/[ \t\r\n\v\f]+/g," ");else if(op==="lower_ascii")v=v.replace(/[A-Z]/g,x=>x.toLowerCase());else v=v.replace(/[a-z]/g,x=>x.toUpperCase())}
        changed+=Number(v!==old);out[i][c]=v});
      stats.push({column:c,observed,missing,nulls,changed});
    }return {rows:out,columns:stats};
  }
  if(route==="data.dedupe_latest"){
    const table=rows(a.rows),keys=cols(a.keys),revision=name(a.order);require(!keys.includes(revision),"Revision overlaps key");
    const by=new Map(),issues=[],accepted_indices=[],superseded_indices=[];
    table.forEach((r,i)=>{const [k,err]=tupleKey(r,keys);if(err){issues.push({row:i,reason:"KEY_"+err});return}if(!by.has(k))by.set(k,[]);by.get(k).push(i)});
    for(const ids of by.values()){
      if(ids.some(i=>!own(table[i],revision)||table[i][revision]===null||!["integer","number"].includes(kind(table[i][revision])))){ids.forEach(i=>issues.push({row:i,reason:"ORDER_UNDEFINED"}));continue}
      const m=Math.max(...ids.map(i=>table[i][revision])),winners=ids.filter(i=>table[i][revision]===m);
      if(winners.length!==1){ids.forEach(i=>issues.push({row:i,reason:"AMBIGUOUS_LATEST"}));continue}
      const winner=winners[0];accepted_indices.push(winner);superseded_indices.push(...ids.filter(i=>i!==winner));
    }
    accepted_indices.sort((a,b)=>a-b);superseded_indices.sort((a,b)=>a-b);issues.sort((a,b)=>a.row-b.row);
    return {rows:accepted_indices.map(i=>table[i]),accepted_indices,superseded_indices,issues,row_count:table.length,resolved_count:accepted_indices.length};
  }
  if(route==="data.conditional_required"){
    const table=rows(a.rows),selector=name(a.selector),target=a.match,required=cols(a.columns);kind(target);
    require(!required.includes(selector),"Selector overlaps required fields");
    const issues=[],accepted=[],matched=[],skipped=[];
    table.forEach((r,i)=>{
      if(!own(r,selector)){issues.push({row:i,column:selector,reason:"SELECTOR_MISSING"});require(issues.length<=2000,"Conditional report exceeds limit");return}
      if(!equal(r[selector],target)){skipped.push(i);accepted.push(i);return}
      matched.push(i);let bad=false;
      for(const c of required){const reason=!own(r,c)?"MISSING":r[c]===null?"NULL":null;
        if(reason){issues.push({row:i,column:c,reason});bad=true;require(issues.length<=2000,"Conditional report exceeds limit")}}
      if(!bad)accepted.push(i);
    });
    return {valid:!issues.length,row_count:table.length,matched_indices:matched,skipped_indices:skipped,accepted_rows:accepted.map(i=>table[i]),accepted_indices:accepted,issues};
  }
  if(route==="data.field_compare"){
    const table=rows(a.rows),left=name(a.left_column),right=name(a.right_column),op=a.comparison,tol=a.tolerance;
    require(left!==right&&["equal","less_equal","greater_equal"].includes(op)&&["integer","number"].includes(kind(tol))&&tol>=0,"Invalid comparison");
    const issues=[],accepted=[];
    table.forEach((r,i)=>{
      let bad=false;
      for(const c of [left,right]){const reason=!own(r,c)?"MISSING":r[c]===null?"NULL":!["integer","number"].includes(kind(r[c]))?"TYPE":null;
        if(reason){issues.push({row:i,column:c,reason});bad=true}}
      if(bad)return;
      const x=r[left],y=r[right],ok=op==="equal"?Math.abs(x-y)<=tol:op==="less_equal"?x-y<=tol:y-x<=tol;
      if(ok)accepted.push(i);else issues.push({row:i,column:left,reason:"COMPARISON_FAILED"});
    });
    return {valid:!issues.length,row_count:table.length,accepted_indices:accepted,accepted_rows:accepted.map(i=>table[i]),issues};
  }
  if(route==="data.explode_delimited"){
    const table=rows(a.rows),v=name(a.value),dest=name(a.destination),sep=a.delimiter;
    require(typeof sep==="string"&&[...sep].length>=1&&[...sep].length<=8&&kind(sep)==="string","Invalid literal delimiter");
    require(v!==dest&&table.every(r=>!own(r,dest)),"Destination field already exists");
    const out=[],lineage=[];let missing=0,nulls=0,empty=0;
    table.forEach((r,i)=>{
      if(!own(r,v)){missing++;out.push({...r});lineage.push({row:i,token:null,state:"MISSING"})}
      else if(r[v]===null){nulls++;out.push({...r,[dest]:null});lineage.push({row:i,token:null,state:"NULL"})}
      else{
        require(typeof r[v]==="string","Delimited value must be string");
        const parts=r[v].split(sep);require(out.length+parts.length<=1000,"Delimited expansion exceeds row limit");
        parts.forEach((t,j)=>{empty+=Number(t==="");out.push({...r,[dest]:t});lineage.push({row:i,token:j,state:"VALUE"})});
      }require(out.length<=1000,"Delimited expansion exceeds row limit");
    });
    rows(out);return {rows:out,lineage,input_rows:table.length,output_rows:out.length,missing_rows:missing,null_rows:nulls,empty_tokens:empty};
  }
  if(route==="data.group_concat_distinct"){
    const table=rows(a.rows),g=cols(a.group_keys),v=name(a.value),sep=a.delimiter;
    require(typeof sep==="string"&&[...sep].length>=1&&[...sep].length<=8&&kind(sep)==="string","Invalid literal delimiter");
    require(g.length<=16&&!g.includes(v),"Invalid grouped concatenation columns");
    const groups=new Map();
    for(const r of table){const k=temporalGroup(r,g);if(!groups.has(k))groups.set(k,{group:g.map(c=>r[c]),seen:new Set(),observed:0,missing:0,nulls:0});const z=groups.get(k);
      if(!own(r,v))z.missing++;else if(r[v]===null)z.nulls++;else{const t=r[v];require(typeof t==="string"&&!t.includes(sep),"Value must be string without delimiter");z.observed++;z.seen.add(t)}
    }
    const names=g.map((_,i)=>"group_"+(i+1)),out=[];
    for(const z of groups.values()){const text=z.seen.size?[...z.seen].join(sep):null;if(text!==null)kind(text);
      const n=z.seen.size;out.push({...Object.fromEntries(names.map((k,i)=>[k,z.group[i]])),text,distinct:n,observed:z.observed,duplicates:z.observed-n,missing:z.missing,nulls:z.nulls});
    }
    return {group_columns:Object.fromEntries(names.map((k,i)=>[k,g[i]])),rows:out};
  }
  throw new ExecRefused("Unknown structured-data route")
 })();
 require(new TextEncoder().encode(JSON.stringify(result)).byteLength<=1000000,"Result exceeds bound");
 return result
}
Object.assign(EXEC_ROUTE_DESCRIPTIONS,P10_ROUTES);
// END P10 STRUCTURED DATA

/* BEGIN P11 GRAPH: no network, shell or external dependencies. */
const P11_ROUTES={
 "graph.scc":"Find strongly connected components of a directed graph and its condensation DAG.",
 "graph.transitive_reduction":"Remove redundant edges of a directed acyclic graph while preserving reachability.",
 "graph.minimum_cut":"Compute maximum integral flow and minimum directed source/sink cut, including a cut certificate.",
 "graph.articulation":"Find articulation vertices and bridges of a simple undirected graph.",
 "graph.euler_trail":"Find an Euler trail in a directed multigraph, or report no trail.",
 "graph.greedy_coloring":"Deterministic DSATUR greedy coloring of a simple undirected graph (not an optimality claim).",
 "optimize.assignment":"Solve the minimum-cost square assignment problem exactly with the Hungarian algorithm.",
 "optimize.interval_partition":"Allocate half-open time intervals to the minimum number of concurrent resources."
};
function p11Compute(route,a){
 const req=(ok,msg="Invalid graph or optimization input")=>{if(!ok)throw new ExecRefused(msg)};
 const int=(x,lo,hi)=>{req(Number.isInteger(x)&&x>=lo&&x<=hi);return x};
 const rows=(x,w,cap=256)=>{req(Array.isArray(x)&&x.length<=cap&&x.every(r=>Array.isArray(r)&&r.length===w));return x};
 const range=n=>Array.from({length:n},(_,i)=>i), fill=(n,v)=>Array(n).fill(v), cmp=(a,b)=>a-b;
 const paircmp=(a,b)=>a[0]-b[0]||a[1]-b[1];
 const reach=(adj,s,skip=null)=>{const seen=new Set([s]),q=[s];for(const u of q)for(const v of adj[u])if(!(skip&&skip[0]===u&&skip[1]===v)&&!seen.has(v)){seen.add(v);q.push(v)}return seen};
 if(route==="optimize.assignment"){
  execFields(a,["costs"]);req(Array.isArray(a.costs)&&a.costs.length>=1&&a.costs.length<=40);
  const n=a.costs.length,c=rows(a.costs,n,40).map(r=>r.map(x=>int(x,-1e6,1e6)));
  const u=fill(n+1,0),v=fill(n+1,0),p=fill(n+1,0),way=fill(n+1,0);
  for(let i=1;i<=n;i++){
   p[0]=i;let j0=0;const best=fill(n+1,Infinity),used=fill(n+1,false);
   while(true){used[j0]=true;const i0=p[j0];let delta=Infinity,j1=0;
    for(let j=1;j<=n;j++){if(used[j])continue;const cur=c[i0-1][j-1]-u[i0]-v[j];if(cur<best[j]){best[j]=cur;way[j]=j0}if(best[j]<delta){delta=best[j];j1=j}}
    for(let j=0;j<=n;j++){if(used[j]){u[p[j]]+=delta;v[j]-=delta}else best[j]-=delta}j0=j1;if(p[j0]===0)break;
   }
   while(j0){const j1=way[j0];p[j0]=p[j1];j0=j1}
  }
  const assignment=fill(n,0);for(let j=1;j<=n;j++)assignment[p[j]-1]=j-1;
  return {cost:assignment.reduce((s,j,i)=>s+c[i][j],0),assignment};
 }
 if(route==="optimize.interval_partition"){
  execFields(a,["intervals"]);const t=rows(a.intervals,2).map(([x,y],i)=>[int(x,-1e9,1e9),int(y,-1e9,1e9),i]);
  req(t.every(([x,y])=>x<y),"Intervals must have positive duration");
  const end=[],allocations=fill(t.length,0);
  for(const [x,y,i] of t.sort((a,b)=>paircmp(a,b)||a[2]-b[2])){let j=end.findIndex(z=>z<=x);if(j<0){j=end.length;end.push(y)}else end[j]=y;allocations[i]=j}
  return {resource_count:end.length,allocations};
 }
 const cut=route==="graph.minimum_cut";execFields(a,cut?["nodes","edges","source","sink"]:["nodes","edges"]);
 const n=int(a.nodes,1,128),edges=rows(a.edges,cut?3:2).map(e=>[int(e[0],0,n-1),int(e[1],0,n-1),...(cut?[int(e[2],0,1e6)]:[])]);
 const undirected=["graph.articulation","graph.greedy_coloring"].includes(route);
 if(undirected)req(edges.every(([i,j])=>i!==j),"Self-loops refused");
 let adj=range(n).map(()=>new Set());for(const [i,j]of edges){adj[i].add(j);if(undirected)adj[j].add(i)}adj=adj.map(s=>[...s].sort(cmp));
 if(cut){
  const s=int(a.source,0,n-1),t=int(a.sink,0,n-1);req(s!==t);
  const cap=range(n).map(()=>fill(n,0));for(const [i,j,k]of edges)if(i!==j)cap[i][j]+=k;
  const res=cap.map(row=>row.slice());let value=0;
  while(true){const parent=fill(n,-1),q=[s];parent[s]=s;
   for(const u of q){if(parent[t]>=0)break;for(let w=0;w<n;w++){if(res[u][w]>0&&parent[w]<0){parent[w]=u;q.push(w)}}}
   if(parent[t]<0)break;
   let d=1e12;for(let i=t;i!==s;){const w=parent[i];d=Math.min(d,res[w][i]);i=w}
   for(let i=t;i!==s;){const w=parent[i];res[w][i]-=d;res[i][w]+=d;i=w}value+=d;
  }
  const ss=reach(res.map(row=>row.flatMap((z,j)=>z>0?[j]:[])),s),source_side=[...ss].sort(cmp),sink_side=range(n).filter(j=>!ss.has(j));
  const cut_edges=[];for(const i of source_side)for(const j of sink_side)if(cap[i][j])cut_edges.push([i,j,cap[i][j]]);
  return {flow:value,source_side,sink_side,cut_edges};
 }
 if(route==="graph.scc"){
  const closure=range(n).map(i=>reach(adj,i)),components=[],component_of=fill(n,-1);
  for(let i=0;i<n;i++){if(component_of[i]>=0)continue;const group=range(n).filter(j=>j>=i&&closure[i].has(j)&&closure[j].has(i));for(const j of group)component_of[j]=components.length;components.push(group)}
  const seen=new Set(),condensation_edges=[];for(const [i,j]of edges){const u=component_of[i],v=component_of[j],key=u+":"+v;if(u!==v&&!seen.has(key)){seen.add(key);condensation_edges.push([u,v])}}
  return {components,component_of,condensation_edges:condensation_edges.sort(paircmp)};
 }
 if(route==="graph.transitive_reduction"){
  req(edges.every(([i,j])=>!reach(adj,j).has(i)),"Graph must be acyclic");
  const out=[];for(let i=0;i<n;i++)for(const j of adj[i])if(!reach(adj,i,[i,j]).has(j))out.push([i,j]);return {edges:out};
 }
 if(route==="graph.articulation"){
  const disc=fill(n,-1),low=fill(n,-1),points=new Set(),bridges=[];let time=0;
  function visit(i,parent){disc[i]=low[i]=time++;let children=0;for(const j of adj[i]){if(disc[j]<0){children++;visit(j,i);low[i]=Math.min(low[i],low[j]);if(parent!==-1&&low[j]>=disc[i])points.add(i);if(low[j]>disc[i])bridges.push([i,j].sort(cmp))}else if(j!==parent)low[i]=Math.min(low[i],disc[j])}if(parent===-1&&children>1)points.add(i)}
  for(let i=0;i<n;i++)if(disc[i]<0)visit(i,-1);
  return {articulation_points:[...points].sort(cmp),bridges:bridges.sort(paircmp)};
 }
 if(route==="graph.euler_trail"){
  const incoming=fill(n,0),outgoing=range(n).map(()=>[]);for(const [i,j]of edges){outgoing[i].push(j);incoming[j]++}
  const delta=range(n).map(i=>outgoing[i].length-incoming[i]),a1=range(n).filter(i=>delta[i]===1),a2=range(n).filter(i=>delta[i]===-1);
  if(!delta.every(d=>Math.abs(d)<=1)||a1.length!==a2.length||a1.length>1)return {exists:false,trail:[]};
  let start=a1.length?a1[0]:outgoing.findIndex(e=>e.length);if(start<0)start=0;
  for(const e of outgoing)e.sort((a,b)=>b-a);
  const path=[],stack=[start];while(stack.length){const i=stack.at(-1);if(outgoing[i].length)stack.push(outgoing[i].pop());else path.push(stack.pop())}
  return path.length===edges.length+1?{exists:true,trail:path.reverse()}:{exists:false,trail:[]};
 }
 if(route==="graph.greedy_coloring"){
  const colors=fill(n,-1),sat=i=>new Set(adj[i].map(j=>colors[j]).filter(c=>c>=0));
  for(let k=0;k<n;k++){let i=-1,best=-1,degree=-1;for(let j=0;j<n;j++){if(colors[j]>=0)continue;const s=sat(j).size,d=adj[j].length;if(s>best||s===best&&d>degree){best=s;degree=d;i=j}}const used=sat(i);let c=0;while(used.has(c))c++;colors[i]=c}
  return {colors,colors_used:Math.max(...colors)+1,optimality_proven:false};
 }
 throw new ExecRefused("Unknown P11 computation");
}
Object.assign(GALAXY_ROUTES,P11_ROUTES);
/* END P11 GRAPH */
const P11_GRAPH2_ROUTES={
 "graph.all_pairs_distance":"All-pairs directed shortest distances with signed integer weights; rejects negative cycles.",
 "graph.dag_path_counts":"Count distinct directed DAG paths from one source exactly, as decimal strings.",
 "optimize.coin_change":"Find exact minimum number of unlimited coins for a bounded integer target."
};
function p11Graph2(route,a){
 const req=(v,msg="Invalid graph or optimization input")=>{if(!v)throw new ExecRefused(msg)};
 const int=(x,l,h)=>{req(Number.isInteger(x)&&x>=l&&x<=h);return x};
 const rows=(x,w,c)=>{req(Array.isArray(x)&&x.length<=c&&x.every(r=>Array.isArray(r)&&r.length===w));return x};
 const range=n=>Array.from({length:n},(_,i)=>i);
 if(route==="graph.all_pairs_distance"){
  execFields(a,["nodes","edges"]);const n=int(a.nodes,1,80),d=range(n).map(i=>range(n).map(j=>i===j?0:null));
  for(let [i,j,w] of rows(a.edges,3,512)){i=int(i,0,n-1);j=int(j,0,n-1);w=int(w,-1000000,1000000);if(d[i][j]===null||w<d[i][j])d[i][j]=w}
  for(let k=0;k<n;k++){req(d[k][k]>=0,"Negative cycle");for(let i=0;i<n;i++){if(d[i][k]===null)continue;for(let j=0;j<n;j++){if(d[k][j]===null)continue;const v=d[i][k]+d[k][j];if(d[i][j]===null||v<d[i][j])d[i][j]=v}}req(d.every((row,i)=>row[i]>=0),"Negative cycle")}
  return {distances:d}
 }
 if(route==="graph.dag_path_counts"){
  execFields(a,["nodes","edges","source"]);const n=int(a.nodes,1,128),s=int(a.source,0,n-1),adj=range(n).map(()=>new Set()),degree=Array(n).fill(0);
  for(let [i,j] of rows(a.edges,2,1024)){i=int(i,0,n-1);j=int(j,0,n-1);if(!adj[i].has(j)){adj[i].add(j);degree[j]++}}
  const q=range(n).filter(i=>degree[i]===0),cnt=Array(n).fill(0n);cnt[s]=1n;
  for(const i of q)for(const j of [...adj[i]].sort((x,y)=>x-y)){cnt[j]+=cnt[i];if(--degree[j]===0)q.push(j)}
  req(q.length===n,"Graph must be acyclic");return {source:s,path_counts:cnt.map(String)}
 }
 if(route==="optimize.coin_change"){
  execFields(a,["coins","target"]);const t=int(a.target,0,10000);req(Array.isArray(a.coins)&&a.coins.length>=1&&a.coins.length<=64);
  const coins=[...new Set(a.coins.map(x=>int(x,1,10000)))].sort((x,y)=>x-y),dp=Array(t+1).fill(t+1),pick=Array(t+1).fill(0);dp[0]=0;
  for(let j=1;j<=t;j++)for(const x of coins){if(x>j)break;if(dp[j-x]+1<dp[j]){dp[j]=dp[j-x]+1;pick[j]=x}}
  if(dp[t]>t)return {possible:false,count:null,coins:[]};
  const result=[];for(let j=t;j>0;j-=pick[j])result.push(pick[j]);return {possible:true,count:dp[t],coins:result.sort((x,y)=>x-y)}
 }
 throw new ExecRefused("Unknown P11 graph computation")
}
Object.assign(GALAXY_ROUTES,P11_GRAPH2_ROUTES);
Object.assign(GALAXY_FIELDS,{"graph.all_pairs_distance":["nodes","edges"],"graph.dag_path_counts":["nodes","edges","source"],"optimize.coin_change":["coins","target"]});


// P12 statistics and forecast evaluation, deterministic and read-only.
const P12_STAT_ROUTES = {"stats.robust_location":{"description":"Median, median absolute deviation, normal-scaled MAD and IQR; no distribution assumption for raw statistics.","example":{"values":[1,2,3,4,100]}},"stats.winsorized_mean":{"description":"Winsorize by floor(n*fraction) observations in each tail, then report the mean; robust descriptive estimate.","example":{"values":[1,2,3,4,100],"fraction":0.2}},"stats.kendall_tau_b":{"description":"Kendall tau-b rank correlation with joint and marginal ties handled; no p-value.","example":{"x":[1,2,2,3],"y":[1,3,2,4]}},"stats.theil_sen":{"description":"Median of nonvertical pair slopes, separate median intercepts (median(y)-slope*median(x)); descriptive robust linear fit.","example":{"x":[0,1,2],"y":[1,3,5]}},"stats.bootstrap_mean_ci":{"description":"Seeded IID percentile-bootstrap mean interval; approximate, requires exchangeable observations.","example":{"values":[3,3,3],"alpha":0.1,"replicates":100,"seed":13}},"stats.permutation_mean":{"description":"Seeded two-sided Monte Carlo permutation test of mean difference; exchangeability required, plus-one correction.","example":{"x":[3,3],"y":[3,3],"replicates":100,"seed":17}},"stats.hodges_lehmann":{"description":"One-sample Hodges-Lehmann pseudomedian of Walsh averages, including diagonal pairs.","example":{"values":[1,3,5]}},"forecast.conformal_radius":{"description":"Split-conformal absolute-error radius using ceil((n+1)*(1-alpha)) order statistic; assumes exchangeable held-out residuals.","example":{"actual":[1,2,3,4],"predicted":[1,2,4,2],"alpha":0.25}},"forecast.interval_score":{"description":"Mean proper interval score (penalizes width and missed observations), empirical coverage and mean width.","example":{"actual":[2,7],"lower":[1,3],"upper":[3,5],"alpha":0.5}},"forecast.rolling_origin_naive":{"description":"Causal last-observation forecast over complete rolling-origin horizons; report per-horizon MAE and RMSE.","example":{"values":[1,2,3,4,5],"min_train":2,"horizon":2}},"forecast.mase":{"description":"Mean absolute scaled error using training-only seasonal naive error denominator; refuses zero scale.","example":{"values":[1,2,3,4],"actual":[5,6],"predicted":[4,4],"period":1}},"forecast.damped_holt":{"description":"Holt additive trend with damping phi, initialized by first difference; not an optimized model.","example":{"values":[3,3,3],"alpha":0.5,"beta":0.3,"phi":0.9,"horizon":2}},"stats.cohen_d":{"description":"Pooled-sample-standard-deviation standardized mean difference (Cohen d); descriptive, equal variance assumption.","example":{"x":[1,3],"y":[3,5]}},"stats.binary_calibration":{"description":"Brier score and equal-width reliability bins for binary outcome probabilities; ECE is bin-dependent.","example":{"actual":[0,1],"predicted":[0.2,0.8],"bins":2}}};
Object.assign(GALAXY_ROUTES,Object.fromEntries(Object.entries(P12_STAT_ROUTES).map(([k,v])=>[k,v.description])));
Object.assign(GALAXY_FIELDS,Object.fromEntries(Object.entries(P12_STAT_ROUTES).map(([k,v])=>[k,Object.keys(v.example)])));
function p12Statistics(route,a) {
  const check=(ok,msg="Invalid or degenerate statistical input")=>{if(!ok)throw new Error(msg)};
  const schema=P12_STAT_ROUTES[route];
  check(a&&typeof a==="object"&&!Array.isArray(a)&&Object.keys(a).length===Object.keys(schema.example).length&&Object.keys(schema.example).every(k=>Object.hasOwn(a,k)),"Use exactly the required P12 fields");
  check(new TextEncoder().encode(JSON.stringify(a)).byteLength<=32768,"Input exceeds bound");
  const num=n=>typeof n==="number"&&Number.isFinite(n)&&Math.abs(n)<=1e12;
  for(const [k,sample] of Object.entries(schema.example)){
    const v=a[k];check(Array.isArray(sample)?Array.isArray(v)&&v.length>=1&&v.length<=256&&v.every(num):num(v));
  }
  const sum=v=>v.reduce((s,x)=>s+x,0),avg=v=>sum(v)/v.length,span=n=>Array.from({length:n},(_,i)=>i);
  const q=(v,p)=>{const s=[...v].sort((a,b)=>a-b),b=p*(s.length-1),i=Math.floor(b);return s[i]+(b-i)*(s[Math.min(i+1,s.length-1)]-s[i]);};
  const bound=(k,l,h)=>{const n=a[k];check(Number.isInteger(n)&&l<=n&&n<=h);return n};
  const alpha=()=>{check(a.alpha>0&&a.alpha<1);return a.alpha};
  const same=(minimum,...arrays)=>check(arrays[0].length>=minimum&&arrays.every(x=>x.length===arrays[0].length));
  function rng(seed){return ()=>{seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296;}}
  const {values:v,x,y,actual,predicted:pred}=a;
  let result;
  switch(route){
    case "stats.robust_location": {
      const med=q(v,.5),mad=q(v.map(n=>Math.abs(n-med)),.5);
      result={median:med,mad,scaled_mad:1.4826*mad,iqr:q(v,.75)-q(v,.25)};break;
    }
    case "stats.winsorized_mean": {
      const f=a.fraction;check(f>=0&&f<.5);const s=[...v].sort((a,b)=>a-b),k=Math.floor(v.length*f),lo=s[k],hi=s[s.length-1-k];
      result={mean:avg(v.map(n=>Math.max(lo,Math.min(hi,n)))),tail_count:k,lower:lo,upper:hi};break;
    }
    case "stats.kendall_tau_b": {
      same(2,x,y);let c=0,d=0,tx=0,ty=0;
      for(let i=0;i<x.length;i++)for(let j=i+1;j<x.length;j++){const dx=x[j]-x[i],dy=y[j]-y[i];if(!dx&&!dy)continue;if(!dx)tx++;else if(!dy)ty++;else if((dx>0)===(dy>0))c++;else d++;}
      const denom=Math.sqrt((c+d+tx)*(c+d+ty));check(denom>0,"Undefined tau for constant ranks");
      result={tau:(c-d)/denom,concordant:c,discordant:d,x_only_ties:tx,y_only_ties:ty};break;
    }
    case "stats.theil_sen": {
      same(2,x,y);const slopes=[];
      for(let i=0;i<x.length;i++)for(let j=i+1;j<x.length;j++)if(x[j]!==x[i])slopes.push((y[j]-y[i])/(x[j]-x[i]));
      check(slopes.length,"No nonvertical point pairs");const slope=q(slopes,.5);
      result={slope,intercept:q(y,.5)-slope*q(x,.5),nonvertical_pairs:slopes.length};break;
    }
    case "stats.bootstrap_mean_ci": {
      check(v.length>=2);const p=alpha(),n=bound("replicates",100,2000),random=rng(bound("seed",0,0xffffffff));
      const means=span(n).map(()=>avg(span(v.length).map(()=>v[Math.floor(random()*v.length)])));
      result={mean:avg(v),lower:q(means,p/2),upper:q(means,1-p/2),replicates:n};break;
    }
    case "stats.permutation_mean": {
      check(x.length>=2&&y.length>=2&&x.length+y.length<=256);
      const n=bound("replicates",100,2000),random=rng(bound("seed",0,0xffffffff)),d=avg(x)-avg(y),pool=x.concat(y);let extreme=0;
      for(let k=0;k<n;k++){const z=pool.slice();for(let i=z.length-1;i>0;i--){const j=Math.floor(random()*(i+1));[z[i],z[j]]=[z[j],z[i]]}
        if(Math.abs(avg(z.slice(0,x.length))-avg(z.slice(x.length)))+1e-12*Math.max(1,Math.abs(d))>=Math.abs(d))extreme++;}
      result={observed_difference:d,p_value:(extreme+1)/(n+1),extreme,replicates:n};break;
    }
    case "stats.hodges_lehmann": {
      const w=[];for(let i=0;i<v.length;i++)for(let j=i;j<v.length;j++)w.push((v[i]+v[j])/2);
      result={pseudomedian:q(w,.5),walsh_pairs:w.length};break;
    }
    case "forecast.conformal_radius": {
      same(1,actual,pred);const n=actual.length,rank=Math.ceil((n+1)*(1-alpha()));
      check(rank>=1&&rank<=n,"Calibration sample too small for requested coverage");
      const errors=actual.map((z,i)=>Math.abs(z-pred[i])).sort((a,b)=>a-b);
      result={radius:errors[rank-1],rank,calibration_count:n};break;
    }
    case "forecast.interval_score": {
      const {lower,upper}=a;same(1,actual,lower,upper);const p=alpha();
      check(lower.every((l,i)=>l<=upper[i]),"Reversed prediction interval");
      const widths=lower.map((l,i)=>upper[i]-l),scores=actual.map((z,i)=>widths[i]+2/p*(Math.max(lower[i]-z,0)+Math.max(z-upper[i],0)));
      result={score:avg(scores),coverage:avg(actual.map((z,i)=>Number(lower[i]<=z&&z<=upper[i]))),mean_width:avg(widths),count:actual.length};break;
    }
    case "forecast.rolling_origin_naive": {
      const m=bound("min_train",2,v.length),h=bound("horizon",1,128),n=v.length-h-m+1;check(n>=1);
      const errs=span(h).map(i=>span(n).map(t=>v[m+t+i]-v[m+t-1]));
      result={origins:n,mae:errs.map(r=>avg(r.map(Math.abs))),rmse:errs.map(r=>Math.sqrt(avg(r.map(e=>e*e))))};break;
    }
    case "forecast.mase": {
      same(1,actual,pred);const p=bound("period",1,v.length-1),scale=avg(v.slice(p).map((z,i)=>Math.abs(z-v[i])));
      check(scale>0,"Undefined MASE for zero training error");const mae=avg(actual.map((z,i)=>Math.abs(z-pred[i])));
      result={mase:mae/scale,mae,scale};break;
    }
    case "forecast.damped_holt": {
      check(v.length>=2);const h=bound("horizon",1,128),{alpha:a1,beta,phi}=a;check(0<a1&&a1<=1&&0<=beta&&beta<=1&&0<phi&&phi<=1);
      let level=v[0],trend=v[1]-v[0];for(const z of v.slice(1)){const old=level;level=a1*z+(1-a1)*(level+phi*trend);trend=beta*(level-old)+(1-beta)*phi*trend;}
      let s=0;result={level,trend,forecast:span(h).map(i=>{s+=phi**(i+1);return level+s*trend})};break;
    }
    case "stats.cohen_d": {
      check(x.length>=2&&y.length>=2);const mx=avg(x),my=avg(y),pooled=Math.sqrt((sum(x.map(z=>(z-mx)**2))+sum(y.map(z=>(z-my)**2)))/(x.length+y.length-2));
      check(pooled>0,"Undefined d for zero pooled variance");result={effect:(mx-my)/pooled,pooled_sd:pooled,mean_difference:mx-my};break;
    }
    case "stats.binary_calibration": {
      same(1,actual,pred);const n=bound("bins",2,32);check(actual.every(z=>z===0||z===1)&&pred.every(z=>z>=0&&z<=1));
      const bins=span(n).map(()=>[]);actual.forEach((z,i)=>bins[Math.min(n-1,Math.floor(pred[i]*n))].push([z,pred[i]]));
      let ece=0;const resultBins=bins.map(b=>{if(!b.length)return {count:0,mean_predicted:null,observed_rate:null};const r=avg(b.map(z=>z[0])),p=avg(b.map(z=>z[1]));ece+=b.length/actual.length*Math.abs(r-p);return {count:b.length,mean_predicted:p,observed_rate:r};});
      result={brier:avg(actual.map((z,i)=>(z-pred[i])**2)),ece,bins:resultBins};break;
    }
    default:throw new Error("Unknown P12 computation");
  }
  JSON.stringify(result,(_,v)=>{check(typeof v!=="number"||Number.isFinite(v),"Result exceeds numeric range");return v;});
  return result;
}

// P12b: separately reviewed deterministic statistics.
const P12B_ROUTES={"stats.mann_whitney":{"description":"Mann-Whitney U and tie-adjusted probability of superiority; no p-value.","example":{"x":[1,2,2,5],"y":[2,3,4]}},"stats.welch_t":{"description":"Welch independent-sample t statistic and Satterthwaite degrees of freedom; no p-value; independent observations and finite sample variances.","example":{"x":[1,2,3,4,5],"y":[10,11,12]}},"stats.paired_t":{"description":"Paired-sample t statistic and degrees of freedom; paired independent differences; no p-value.","example":{"x":[1,3,4,8],"y":[0,2,1,4]}},"stats.fisher_exact":{"description":"Two-sided Fisher exact test for bounded 2x2 counts, fixed margins under the null; null odds ratio when infinite or undefined.","example":{"counts":[1,9,11,3]}},"stats.ljung_box":{"description":"Ljung-Box Q and sample autocorrelations; no p-value; equally spaced series, interpret with fitted model degrees of freedom.","example":{"values":[1,4,2,3,1,4,2,3],"lags":3}},"forecast.pinball":{"description":"Mean pinball quantile forecast loss with asymmetric penalties; paired actual and forecast arrays.","example":{"actual":[1,4,6],"predicted":[2,2,8],"quantile":0.75}},"forecast.ensemble_crps":{"description":"Empirical ensemble continuous ranked probability score for one observation; equal member weights.","example":{"values":[1,2,4,5],"observation":3}},"forecast.rolling_seasonal":{"description":"Causal seasonal-naive rolling-origin errors; forecast repeats final training cycle, never future observations.","example":{"values":[1,4,2,5,3,6,4,7,5,8],"period":2,"min_train":4,"horizon":3}}};
Object.assign(GALAXY_ROUTES,Object.fromEntries(Object.entries(P12B_ROUTES).map(([k,v])=>[k,v.description])));
Object.assign(GALAXY_FIELDS,Object.fromEntries(Object.entries(P12B_ROUTES).map(([k,v])=>[k,Object.keys(v.example)])));
function p12bStatistics(route,a){
 const check=(ok,msg="Invalid or degenerate statistical input")=>{if(!ok)throw new Error(msg)};
 const spec=P12B_ROUTES[route].example;
 check(a&&typeof a==="object"&&!Array.isArray(a)&&Object.keys(a).length===Object.keys(spec).length&&Object.keys(spec).every(k=>Object.hasOwn(a,k)));
 const num=n=>typeof n==="number"&&Number.isFinite(n)&&Math.abs(n)<=1e12;
 for(const [k,s]of Object.entries(spec))check(Array.isArray(s)?Array.isArray(a[k])&&a[k].length>=1&&a[k].length<=256&&a[k].every(num):num(a[k]));
 const bound=(k,lo,hi)=>{let n=a[k];check(Number.isSafeInteger(n)&&lo<=n&&n<=hi);return n};
 const sum=v=>v.reduce((s,x)=>s+x,0),avg=v=>sum(v)/v.length,variance=v=>{const m=avg(v);return sum(v.map(z=>(z-m)**2))/(v.length-1)};
 const span=n=>Array.from({length:n},(_,i)=>i),{x,y,values:v}=a;let r;
 switch(route){
 case "stats.mann_whitney":{let u=0;for(const i of x)for(const j of y)u+=Number(i>j)+.5*Number(i===j);const n=x.length*y.length;r={u,probability:u/n,cliff_delta:2*u/n-1};break;}
 case "stats.welch_t":{check(x.length>=2&&y.length>=2);const s=variance(x)/x.length,t=variance(y)/y.length;check(s+t>0,"Undefined Welch statistic for zero variance");const p=s/(s+t),q=t/(s+t);r={t:(avg(x)-avg(y))/Math.sqrt(s+t),df:1/(p*p/(x.length-1)+q*q/(y.length-1))};break;}
 case "stats.paired_t":{check(x.length===y.length&&x.length>=2);const d=x.map((v,i)=>v-y[i]),s=variance(d);check(s>0,"Undefined paired t for constant differences");r={t:avg(d)/Math.sqrt(s/d.length),df:d.length-1};break;}
 case "stats.fisher_exact":{const c=a.counts;check(c.length===4&&c.every(z=>z>=0&&Number.isSafeInteger(z))&&sum(c)>0&&sum(c)<=10000);const [w,x1,y1,z]=c,n=sum(c),r1=w+x1,c1=w+y1;check(r1>0&&r1<n&&c1>0&&c1<n,"Degenerate fixed margins");const lo=Math.max(0,r1+c1-n),hi=Math.min(r1,c1),logs=[0];for(let k=lo;k<hi;k++)logs.push(logs.at(-1)+Math.log(c1-k)+Math.log(r1-k)-Math.log(k+1)-Math.log(n-c1-r1+k+1));const m=Math.max(...logs),weights=logs.map(t=>Math.exp(t-m)),obs=logs[w-lo],p=sum(weights.filter((_,i)=>logs[i]<=obs+1e-10))/sum(weights);r={p_value:Math.min(1,p),odds_ratio:x1*y1?w*z/(x1*y1):null};break;}
 case "stats.ljung_box":{const n=v.length,h=bound("lags",1,Math.min(n-1,64)),m=avg(v),d=v.map(z=>z-m),den=sum(d.map(z=>z*z));check(den>0,"Undefined autocorrelation for constant input");const ac=span(h).map(i=>sum(d.slice(i+1).map((z,j)=>z*d[j]))/den);r={q:n*(n+2)*sum(ac.map((z,i)=>z*z/(n-i-1))),acf:ac,lags:h};break;}
 case "forecast.pinball":{const {actual:act,predicted:pred,quantile:q}=a;check(act.length===pred.length&&q>0&&q<1);r={loss:avg(act.map((z,i)=>Math.max(q*(z-pred[i]),(q-1)*(z-pred[i])))),coverage:avg(act.map((z,i)=>Number(z<=pred[i]))),count:act.length};break;}
 case "forecast.ensemble_crps":{const z=a.observation,s=[...v].sort((a,b)=>a-b),n=s.length,err=avg(s.map(t=>Math.abs(t-z))),spread=sum(s.map((t,i)=>(2*i-n+1)*t))/(n*n);r={crps:Math.max(0,err-spread),observation_error:err,spread_term:Math.max(0,spread),members:n};break;}
 case "forecast.rolling_seasonal":{const m=bound("min_train",2,v.length),p=bound("period",1,m),h=bound("horizon",1,128),n=v.length-h-m+1;check(n>=1);const errs=span(h).map(i=>span(n).map(k=>v[m+k+i]-v[m+k-p+i%p]));r={origins:n,mae:errs.map(z=>avg(z.map(Math.abs))),rmse:errs.map(z=>Math.sqrt(avg(z.map(e=>e*e))))};break;}
 default:throw new Error("Unknown P12b computation");
 }
 JSON.stringify(r,(_,v)=>{check(typeof v!=="number"||Number.isFinite(v),"Nonfinite result");return v});return r;
}


// P12c: bounded statistical/forecast validation on supplied data.
const P12C_ROUTES={"stats.roc_auc":{"description":"Binary ROC AUC, pair-order probability with half credit for ties; both classes required.","example":{"actual":[0,1,0,1,1,0],"predicted":[0.1,0.7,0.5,0.5,0.9,0.8]}},"stats.average_precision":{"description":"Binary average precision; tie groups processed together; no positive labels is undefined.","example":{"actual":[0,1,0,1,1,0],"predicted":[0.1,0.7,0.5,0.5,0.9,0.8]}},"stats.binary_log_loss":{"description":"Mean natural-log binary predictive loss; no hidden clipping, impossible observed events refused.","example":{"actual":[0,1,0,1,1,0],"predicted":[0.1,0.7,0.5,0.5,0.9,0.8]}},"stats.beta_binomial":{"description":"Beta-binomial conjugate posterior and exact finite-horizon predictive mass; IID exchangeable Bernoulli trials conditional on p.","example":{"alpha":2.0,"beta":3.0,"trials":12,"successes":7,"future_trials":8}},"stats.ks_distance":{"description":"Two-sample empirical Kolmogorov-Smirnov distance; tied observations allowed, no p-value.","example":{"x":[1,2,2,3,5],"y":[2,4,6,7]}},"stats.brown_forsythe":{"description":"Median-centered Levene/Brown-Forsythe two-group F statistic, independent observations; no p-value.","example":{"x":[1,2,2,3,5],"y":[2,4,6,7]}},"stats.bh_adjust":{"description":"Benjamini-Hochberg adjusted p-values; FDR control requires independence or suitable positive dependence.","example":{"values":[0.03,0.002,0.9,0.03,0.08,0]}},"forecast.rolling_drift":{"description":"Causal rolling-origin drift baseline; slope from first and last training points only, per-horizon error.","example":{"values":[1,2,5,6,9,11,15,19,20],"min_train":3,"horizon":2}},"forecast.rmsse":{"description":"Root mean squared scaled error with training-only seasonal-naive squared error denominator; refuses zero scale.","example":{"values":[1,3,2,6,8],"actual":[9,10],"predicted":[8,12],"period":2}}};
Object.assign(GALAXY_ROUTES,Object.fromEntries(Object.entries(P12C_ROUTES).map(([k,v])=>[k,v.description])));
Object.assign(GALAXY_FIELDS,Object.fromEntries(Object.entries(P12C_ROUTES).map(([k,v])=>[k,Object.keys(v.example)])));
function p12cStatistics(route,a){
 const check=(ok,msg="Invalid or degenerate statistical input")=>{if(!ok)throw new Error(msg)};
 const spec=P12C_ROUTES[route].example;check(a&&typeof a==="object"&&!Array.isArray(a)&&Object.keys(a).length===Object.keys(spec).length&&Object.keys(spec).every(k=>Object.hasOwn(a,k)));
 const num=n=>typeof n==="number"&&Number.isFinite(n)&&Math.abs(n)<=1e12;
 for(const [k,s] of Object.entries(spec))check(Array.isArray(s)?Array.isArray(a[k])&&a[k].length>=1&&a[k].length<=256&&a[k].every(num):num(a[k]));
 const bound=(k,l,h)=>{const n=a[k];check(Number.isSafeInteger(n)&&l<=n&&n<=h);return n},sum=v=>v.reduce((s,z)=>s+z,0),avg=v=>sum(v)/v.length,span=n=>Array.from({length:n},(_,i)=>i);
 const med=v=>{const s=[...v].sort((a,b)=>a-b),i=Math.floor(s.length/2);return s.length%2?s[i]:(s[i]+s[i-1])/2};
 let r;const {actual:y,predicted:p,values:v,x}=a;
 if(["stats.roc_auc","stats.average_precision","stats.binary_log_loss"].includes(route)){
  check(y.length===p.length&&y.every(z=>z===0||z===1));const pos=sum(y),neg=y.length-pos;
  if(route==="stats.roc_auc"){check(pos>0&&neg>0,"Both classes required");let u=0;for(let i=0;i<y.length;i++)if(y[i]===1)for(let j=0;j<y.length;j++)if(y[j]===0)u+=Number(p[i]>p[j])+.5*Number(p[i]===p[j]);r={auc:u/(pos*neg),positives:pos,negatives:neg};}
  else if(route==="stats.average_precision"){check(pos>0,"Positive labels required");const pairs=p.map((s,i)=>[s,y[i]]).sort((a,b)=>b[0]-a[0]);let tp=0,fp=0,k=0,ap=0,thresholds=0;while(k<pairs.length){const score=pairs[k][0],n0=tp;while(k<pairs.length&&pairs[k][0]===score){tp+=pairs[k][1];fp+=1-pairs[k][1];k++}ap+=(tp-n0)/pos*tp/(tp+fp);thresholds++}r={average_precision:ap,positives:pos,thresholds};}
  else{check(p.every((z,i)=>z>=0&&z<=1&&(y[i]===1?z>0:z<1)),"Impossible event or invalid probability");r={log_loss:avg(p.map((z,i)=>y[i]?-Math.log(z):-Math.log1p(-z))),count:y.length};}
 }else switch(route){
 case "stats.beta_binomial":{let al=a.alpha,be=a.beta;check(al>=.001&&al<=10000&&be>=.001&&be<=10000);const n=bound("trials",0,10000),k=bound("successes",0,n),m=bound("future_trials",0,256);al+=k;be+=n-k;const logs=[0];for(let j=0;j<m;j++)logs.push(logs.at(-1)+Math.log(m-j)-Math.log(j+1)+Math.log(al+j)-Math.log(be+m-j-1));const high=Math.max(...logs),w=logs.map(z=>Math.exp(z-high)),den=sum(w),s=al+be;r={posterior_alpha:al,posterior_beta:be,posterior_mean:al/s,posterior_variance:al*be/(s*s*(s+1)),predictive_pmf:w.map(z=>z/den)};break;}
 case "stats.ks_distance":{const z=a.y;let d=0;for(const t of new Set([...x,...z]))d=Math.max(d,Math.abs(x.filter(q=>q<=t).length/x.length-z.filter(q=>q<=t).length/z.length));r={distance:d,count_x:x.length,count_y:z.length};break;}
 case "stats.brown_forsythe":{const z=a.y;check(x.length>=2&&z.length>=2);const mx0=med(x),my0=med(z),u=x.map(q=>Math.abs(q-mx0)),w=z.map(q=>Math.abs(q-my0)),mx=avg(u),my=avg(w),grand=avg(u.concat(w)),df=u.length+w.length-2,den=sum(u.map(q=>(q-mx)**2))+sum(w.map(q=>(q-my)**2));check(den>0,"Zero within-group deviation variance");r={f:df*(u.length*(mx-grand)**2+w.length*(my-grand)**2)/den,df_num:1,df_den:df};break;}
 case "stats.bh_adjust":{check(v.every(q=>q>=0&&q<=1));const n=v.length,order=span(n).sort((a,b)=>v[a]-v[b]),out=span(n);let prev=1;for(let rank=n;rank>=1;rank--){const j=order[rank-1];prev=Math.min(prev,v[j]*n/rank);out[j]=prev}r={adjusted:out,count:n};break;}
 case "forecast.rolling_drift":{const m=bound("min_train",2,v.length),h=bound("horizon",1,128),n=v.length-h-m+1;check(n>=1);const errs=span(h).map(i=>span(n).map(j=>{const t=m+j;return v[t+i]-(v[t-1]+(i+1)*(v[t-1]-v[0])/(t-1))}));r={origins:n,mae:errs.map(z=>avg(z.map(Math.abs))),rmse:errs.map(z=>Math.sqrt(avg(z.map(q=>q*q))))};break;}
 case "forecast.rmsse":{check(y.length===p.length);const period=bound("period",1,v.length-1),scale=avg(v.slice(period).map((z,i)=>(z-v[i])**2));check(scale>0,"Zero training scale");const mse=avg(y.map((z,i)=>(z-p[i])**2));r={rmsse:Math.sqrt(mse/scale),mse,scale};break;}
 default:throw new Error("Unknown P12c computation");
 }
 JSON.stringify(r,(_,z)=>{check(typeof z!=="number"||Number.isFinite(z),"Nonfinite result");return z});return r;
}

const P11_GRAPH10_ROUTES={'optimize.maintenance_windows':'Exact earliest completion of bounded nonpreemptive jobs with release/deadline and sequence-dependent setup.','optimize.room_booking_assignment':'Exact feasible assignment of fixed bookings to available heterogeneous rooms, minimizing unused capacity.','optimize.delivery_time_windows':'Exact abstract closed delivery tour with service durations, time windows and waiting.','graph.minimum_feedback_edges':'Exact minimum directed dependency-edge removal set, returning a stable acyclic remaining order.'};
const P11_GRAPH10_FIELDS={'optimize.maintenance_windows':['jobs','setup'],'optimize.room_booking_assignment':['bookings','rooms'],'optimize.delivery_time_windows':['travel','windows','service','depot'],'graph.minimum_feedback_edges':['nodes','edges']};
Object.assign(GALAXY_ROUTES,P11_GRAPH10_ROUTES);Object.assign(GALAXY_FIELDS,P11_GRAPH10_FIELDS);
function p11Graph10(route,a){
 const req=(ok,m='Invalid scheduling constraint')=>{if(!ok)throw new ExecRefused(m)},int=(v,l,h)=>{req(Number.isSafeInteger(v)&&v>=l&&v<=h);return v},rows=(x,w,c)=>{req(Array.isArray(x)&&x.length<=c&&x.every(r=>Array.isArray(r)&&r.length===w));return x},range=n=>Array.from({length:n},(_,i)=>i),lex=(a,b)=>{for(let i=0;i<Math.min(a.length,b.length);i++)if(a[i]!==b[i])return a[i]-b[i];return a.length-b.length},mat=(a,n,cap,hi)=>rows(a,n,cap).map(row=>row.map(x=>int(x,0,hi)));
 execFields(a,P11_GRAPH10_FIELDS[route]);
 if(route==='optimize.maintenance_windows'){const jobs=rows(a.jobs,3,8).map(([r,d,p])=>[int(r,0,4095),int(d,1,4096),int(p,1,4096)]),n=jobs.length;req(n>=1&&jobs.every(([r,d])=>r<d));const setup=mat(a.setup,n,8,4096);req(setup.length===n);let best=null;
 function visit(mask,order,finish,schedule){if(best!==null&&finish>=best[0])return;if(order.length===n){best=[finish,order,schedule];return}for(let i=0;i<n;i++){if(mask&(1<<i))continue;const[r,d,p]=jobs[i],change=order.length?setup[order.at(-1)][i]:0,start=Math.max(r,finish+change),end=start+p;if(end<=d)visit(mask|(1<<i),order.concat(i),end,schedule.concat([[i,start,end,change]]))}}
 visit(0,[],0,[]);return {feasible:best!==null,finish:best?.[0]??null,order:best?.[1]??[],schedule:best?.[2]??[]}}
 if(route==='optimize.room_booking_assignment'){const b=rows(a.bookings,3,8).map(([s,e,k])=>[int(s,0,4095),int(e,1,4096),int(k,1,10000)]),rooms=rows(a.rooms,3,5).map(([s,e,k])=>[int(s,0,4095),int(e,1,4096),int(k,1,10000)]);req(b.length&&rooms.length&&b.concat(rooms).every(([s,e])=>s<e));const n=b.length,allowed=b.map(([x,y,k])=>range(rooms.length).filter(j=>rooms[j][0]<=x&&y<=rooms[j][1]&&k<=rooms[j][2])),order=range(n).sort((i,j)=>allowed[i].length-allowed[j].length||b[i][0]-b[j][0]||i-j),assigned=Array(n).fill(-1),used=rooms.map(()=>[]);let best=null;
 if(allowed.some(x=>!x.length))return {feasible:false,unused_capacity:null,room_by_booking:[]};
 const suffix=Array(n+1).fill(0);
 for(let pos=n-1;pos>=0;pos--){const i=order[pos];suffix[pos]=suffix[pos+1]+Math.min(...allowed[i].map(j=>rooms[j][2]-b[i][2]))}
 function visit(pos,cost){if(best!==null){const lower=cost+suffix[pos];if(lower>best[0]||lower===best[0]&&lex(assigned.map((r,i)=>r>=0?r:allowed[i][0]),best[1])>=0)return}if(pos===n){if(best===null||cost<best[0]||cost===best[0]&&lex(assigned,best[1])<0)best=[cost,assigned.slice()];return}const i=order[pos],[s,e,k]=b[i];for(const j of allowed[i]){if(used[j].some(x=>s<b[x][1]&&b[x][0]<e))continue;assigned[i]=j;used[j].push(i);visit(pos+1,cost+rooms[j][2]-k);used[j].pop();assigned[i]=-1}}
 visit(0,0);return {feasible:best!==null,unused_capacity:best?.[0]??null,room_by_booking:best?.[1]??[]}}
 if(route==='optimize.delivery_time_windows'){req(Array.isArray(a.travel)&&a.travel.length>=2&&a.travel.length<=9);const n=a.travel.length,m=mat(a.travel,n,9,4096),w=rows(a.windows,2,9).map(([x,y])=>[int(x,0,4096),int(y,0,4096)]);req(w.length===n&&w.every(([x,y])=>x<=y)&&Array.isArray(a.service)&&a.service.length===n);const s=a.service.map(v=>int(v,0,4096)),depot=int(a.depot,0,n-1);req(s[depot]===0);let best=null;
 function visit(mask,order,finish,travel,stops){if(best!==null&&travel>best[0])return;const i=order.at(-1);if(order.length===n){const arr=finish+m[i][depot],total=travel+m[i][depot],tour=order.concat(depot);if(arr>w[depot][1])return;if(best===null||total<best[0]||total===best[0]&&(arr<best[1]||arr===best[1]&&lex(tour,best[2])<0))best=[total,arr,tour,stops.concat([[depot,arr,arr]])];return}for(let j=0;j<n;j++){if(mask&(1<<j))continue;const arr=finish+m[i][j],start=Math.max(arr,w[j][0]);if(start>w[j][1])continue;visit(mask|(1<<j),order.concat(j),start+s[j],travel+m[i][j],stops.concat([[j,start,start+s[j]]]))}}
 visit(1<<depot,[depot],w[depot][0],0,[[depot,w[depot][0],w[depot][0]]]);return {feasible:best!==null,travel_time:best?.[0]??null,return_time:best?.[1]??null,tour:best?.[2]??[],schedule:best?.[3]??[]}}
 if(route==='graph.minimum_feedback_edges'){const n=int(a.nodes,1,14),edges=[...new Set(rows(a.edges,2,196).map(([i,j])=>int(i,0,n-1)+','+int(j,0,n-1)))].map(x=>x.split(',').map(Number)).sort((a,b)=>a[0]-b[0]||a[1]-b[1]),incoming=Array(n).fill(0);for(const[i,j]of edges)if(i!==j)incoming[j]|=1<<i;const N=1<<n,dp=Array(N).fill(0),last=Array(N).fill(-1),pop=x=>{let c=0;while(x){x&=x-1;c++}return c};for(let mask=1;mask<N;mask++){let best=-1,r=mask;while(r){const bit=r&-r,i=Math.log2(bit);r^=bit;const v=dp[mask^bit]+pop(incoming[i]&(mask^bit));if(v>best){best=v;last[mask]=i}}dp[mask]=best}const order=[];let mask=N-1;while(mask){const i=last[mask];order.push(i);mask^=1<<i}order.reverse();const pos=Array(n);order.forEach((i,j)=>pos[i]=j);const kept=edges.filter(([i,j])=>pos[i]<pos[j]),removed=edges.filter(([i,j])=>pos[i]>=pos[j]);return {count:removed.length,removed_edges:removed,kept_edges:kept,order}}
 throw new ExecRefused('Unknown constraint operation');
}

const P11_GRAPH9_ROUTES={'optimize.project_time_windows':'Earliest/latest feasible task starts, finishes, slack and conflicts for a DAG with releases and deadlines.','optimize.project_crash_deadline':'Choose least-cost discrete task durations meeting a precedence-only project deadline.','optimize.project_resource_schedule':'Exact bounded nonpreemptive precedence schedule with one renewable integer resource and makespan.','optimize.delivery_tour':'Exact minimum-cost abstract closed visiting tour on bounded supplied asymmetric matrix, starting at designated depot.','optimize.parallel_machine_schedule':'Exact minimum makespan on bounded identical parallel machines without release or precedence constraints.'};
const P11_GRAPH9_FIELDS={'optimize.project_time_windows':['durations','edges','releases','deadlines'],'optimize.project_crash_deadline':['options','edges','deadline'],'optimize.project_resource_schedule':['durations','demands','capacity','edges'],'optimize.delivery_tour':['costs','depot'],'optimize.parallel_machine_schedule':['durations','machines']};
Object.assign(GALAXY_ROUTES,P11_GRAPH9_ROUTES);Object.assign(GALAXY_FIELDS,P11_GRAPH9_FIELDS);
function p11Graph9(route,a){
 const req=(ok,m='Invalid project or logistics input')=>{if(!ok)throw new ExecRefused(m)},int=(v,l,h)=>{req(Number.isSafeInteger(v)&&v>=l&&v<=h);return v},rows=(x,w,c)=>{req(Array.isArray(x)&&x.length<=c&&x.every(r=>Array.isArray(r)&&r.length===w));return x},range=n=>Array.from({length:n},(_,i)=>i),cmp=(a,b)=>a-b,lex=(a,b)=>{for(let i=0;i<Math.min(a.length,b.length);i++)if(a[i]!==b[i])return a[i]-b[i];return a.length-b.length},sum=v=>v.reduce((s,x)=>s+x,0),vals=(v,l,h,c)=>{req(Array.isArray(v)&&v.length>=1&&v.length<=c);return v.map(x=>int(x,l,h))};
 execFields(a,P11_GRAPH9_FIELDS[route]);
 function dag(n,edges){const pred=range(n).map(()=>new Set()),succ=range(n).map(()=>new Set());for(let[i,j]of rows(edges,2,Math.min(n*n,256))){i=int(i,0,n-1);j=int(j,0,n-1);pred[j].add(i);succ[i].add(j)}const d=pred.map(x=>x.size),q=range(n).filter(i=>d[i]===0);for(const i of q)for(const j of [...succ[i]].sort(cmp))if(--d[j]===0)q.push(j);req(q.length===n,'Acyclic precedence required');return [pred,succ,q]}
 function earliest(d,pred,q,r){const s=Array(d.length).fill(0),e=Array(d.length).fill(0);for(const i of q){s[i]=Math.max(r[i],...[...pred[i]].map(j=>e[j]));e[i]=s[i]+d[i]}return [s,e]}
 if(route==='optimize.project_time_windows'){const d=vals(a.durations,1,4096,64),n=d.length,r=vals(a.releases,0,4096,64),dead=vals(a.deadlines,1,4096,64);req(r.length===n&&dead.length===n);const[pred,succ,q]=dag(n,a.edges),[s,e]=earliest(d,pred,q,r),late=Array(n).fill(0);for(const i of [...q].reverse())late[i]=Math.min(dead[i],...[...succ[i]].map(j=>late[j]))-d[i];const slack=late.map((x,i)=>x-s[i]),conflicts=range(n).filter(i=>slack[i]<0);return {feasible:!conflicts.length,earliest_start:s,earliest_finish:e,latest_start:late,slack,conflicts,makespan:Math.max(...e)}}
 if(route==='optimize.project_crash_deadline'){req(Array.isArray(a.options)&&a.options.length>=1&&a.options.length<=8);const opts=a.options.map(v=>rows(v,2,3).map(([d,c])=>[int(d,1,32),int(c,0,1000000)])),n=opts.length;req(opts.every(x=>x.length));const[pred,_,q]=dag(n,a.edges),deadline=int(a.deadline,1,256);let best=null;
 function visit(indices){if(indices.length<n){for(let i=0;i<opts[indices.length].length;i++)visit(indices.concat(i));return}const d=indices.map((j,i)=>opts[i][j][0]),cost=sum(indices.map((j,i)=>opts[i][j][1])),[s,e]=earliest(d,pred,q,Array(n).fill(0)),f=Math.max(...e);if(f<=deadline&&(best===null||cost<best.cost||cost===best.cost&&(f<best.makespan||f===best.makespan&&lex(indices,best.choices)<0)))best={feasible:true,cost,makespan:f,choices:indices,durations:d,starts:s,finishes:e}}
 visit([]);return best??{feasible:false,cost:null,makespan:null,choices:[],durations:[],starts:[],finishes:[]}}
 if(route==='optimize.project_resource_schedule'){const d=vals(a.durations,1,16,8),n=d.length,cap=int(a.capacity,1,16),w=vals(a.demands,1,cap,8);req(w.length===n);const[pred,_,order]=dag(n,a.edges),h=sum(d),usage=Array(h).fill(0),s=Array(n).fill(0),e=Array(n).fill(0);let best=h,best_s=Array(n).fill(0),best_e=Array(n).fill(0),clock=0;for(const i of order){best_s[i]=clock;clock+=d[i];best_e[i]=clock}
 function search(done,peak){if(done.size===n){if(peak<best){best=peak;best_s=s.slice();best_e=e.slice()}return}if(peak>=best)return;for(let i=0;i<n;i++){if(done.has(i)||[...pred[i]].some(j=>!done.has(j)))continue;let st=Math.max(0,...[...pred[i]].map(j=>e[j]));while(st+d[i]<=best&&usage.slice(st,st+d[i]).some(v=>v+w[i]>cap))st++;if(st+d[i]>best)continue;s[i]=st;e[i]=st+d[i];for(let t=st;t<e[i];t++)usage[t]+=w[i];const next=new Set(done);next.add(i);search(next,Math.max(peak,e[i]));for(let t=st;t<e[i];t++)usage[t]-=w[i]}}
 search(new Set(),0);const load=Array(best).fill(0);for(let i=0;i<n;i++)for(let t=best_s[i];t<best_e[i];t++)load[t]+=w[i];return {makespan:best,starts:best_s,finishes:best_e,resource_load:load}}
 if(route==='optimize.delivery_tour'){req(Array.isArray(a.costs)&&a.costs.length>=2&&a.costs.length<=12);const n=a.costs.length,m=rows(a.costs,n,12).map(r=>r.map(v=>int(v,0,1000000))),depot=int(a.depot,0,n-1),nodes=range(n).filter(i=>i!==depot),N=1<<nodes.length,dp=range(N).map(()=>new Map());for(let i=0;i<nodes.length;i++)dp[1<<i].set(i,[m[depot][nodes[i]],[depot,nodes[i]]]);const less=(x,y)=>x[0]<y[0]||x[0]===y[0]&&lex(x[1],y[1])<0;
 for(let mask=1;mask<N;mask++)for(const[i,[cost,path]]of dp[mask])for(let j=0;j<nodes.length;j++)if(!(mask&(1<<j))){const z=[cost+m[nodes[i]][nodes[j]],path.concat(nodes[j])],next=dp[mask|(1<<j)];if(!next.has(j)||less(z,next.get(j)))next.set(j,z)}let best=null;for(const[i,[v,p]]of dp[N-1]){const z=[v+m[nodes[i]][depot],p.concat(depot)];if(best===null||less(z,best))best=z}return {cost:best[0],tour:best[1]}}
 if(route==='optimize.parallel_machine_schedule'){const d=vals(a.durations,1,100000,14),n=d.length,m=int(a.machines,1,4),order=range(n).sort((i,j)=>d[j]-d[i]||i-j);let loads=Array(m).fill(0),groups=range(m).map(()=>[]);for(const i of order){const j=range(m).sort((i,j)=>loads[i]-loads[j]||i-j)[0];loads[j]+=d[i];groups[j].push(i)}let best=Math.max(...loads),best_groups=groups.map(x=>x.slice()),best_loads=loads.slice();loads=Array(m).fill(0);groups=range(m).map(()=>[]);const lower=Math.max(Math.max(...d),Math.ceil(sum(d)/m));
 function search(k){if(best===lower)return;if(k===n){const v=Math.max(...loads);if(v<best){best=v;best_groups=groups.map(g=>g.slice());best_loads=loads.slice()}return}const i=order[k],seen=new Set();for(const j of range(m).sort((i,j)=>loads[i]-loads[j]||i-j)){const old=loads[j];if(seen.has(old)||old+d[i]>=best)continue;seen.add(old);loads[j]+=d[i];groups[j].push(i);search(k+1);groups[j].pop();loads[j]=old}}
 search(0);return {makespan:best,machines:best_groups,loads:best_loads}}
 throw new ExecRefused('Unknown project optimization');
}

const P11_GRAPH8_ROUTES={'graph.shortest_directed_cycle':'Shortest nonempty directed cycle, with lexicographically stable canonical vertex sequence.','graph.feedback_vertex_set':'Exact smallest set of vertices whose removal makes a bounded directed graph acyclic.','graph.maximum_weight_clique':'Exact maximum total nonnegative vertex weight clique in a bounded undirected graph.','optimize.interval_stabbing':'Minimum integer points intersecting all supplied closed integer intervals.','optimize.edf_feasibility':'Exact feasibility of bounded preemptive single-machine integer-time jobs with releases and deadlines, using earliest deadline first.'};
const P11_GRAPH8_FIELDS={'graph.shortest_directed_cycle':['nodes','edges'],'graph.feedback_vertex_set':['nodes','edges'],'graph.maximum_weight_clique':['weights','edges'],'optimize.interval_stabbing':['intervals'],'optimize.edf_feasibility':['jobs']};
Object.assign(GALAXY_ROUTES,P11_GRAPH8_ROUTES);Object.assign(GALAXY_FIELDS,P11_GRAPH8_FIELDS);
function p11Graph8(route,a){
 const req=(ok,m='Invalid graph or optimization input')=>{if(!ok)throw new ExecRefused(m)},int=(v,l,h)=>{req(Number.isSafeInteger(v)&&v>=l&&v<=h);return v},rows=(x,w,c)=>{req(Array.isArray(x)&&x.length<=c&&x.every(r=>Array.isArray(r)&&r.length===w));return x},range=n=>Array.from({length:n},(_,i)=>i),cmp=(a,b)=>a-b,lex=(a,b)=>{for(let i=0;i<Math.min(a.length,b.length);i++)if(a[i]!==b[i])return a[i]-b[i];return a.length-b.length};
 execFields(a,P11_GRAPH8_FIELDS[route]);
 if(route==='graph.shortest_directed_cycle'){const n=int(a.nodes,1,128),adj=range(n).map(()=>new Set());for(let[i,j]of rows(a.edges,2,1024))adj[int(i,0,n-1)].add(int(j,0,n-1));const edge=adj.map(x=>[...x].sort(cmp));let best=null;for(let s=0;s<n;s++){const paths=new Map([[s,[s]]]),q=[s];for(const i of q){const p=paths.get(i);if(adj[i].has(s)&&(best===null||p.length<best.length||p.length===best.length&&lex(p,best)<0))best=p;if(best!==null&&p.length>=best.length)continue;for(const j of edge[i])if(j>=s&&!paths.has(j)){paths.set(j,p.concat(j));q.push(j)}}}return {exists:best!==null,length:best===null?null:best.length,cycle:best===null?[]:best.concat(best[0])}}
 if(route==='graph.feedback_vertex_set'){const n=int(a.nodes,1,14),adj=range(n).map(()=>new Set());for(let[i,j]of rows(a.edges,2,196))adj[int(i,0,n-1)].add(int(j,0,n-1));const edge=adj.map(x=>[...x].sort(cmp));
 function acyclic(rem){const removed=new Set(rem),d=Array(n).fill(0);for(let i=0;i<n;i++)if(!removed.has(i))for(const j of adj[i])if(!removed.has(j))d[j]++;const q=range(n).filter(i=>!removed.has(i)&&d[i]===0);for(const i of q)for(const j of edge[i])if(!removed.has(j)&&--d[j]===0)q.push(j);return q.length===n-rem.length?q:null}
 function choose(k,start,rem){if(rem.length===k){const q=acyclic(rem);return q===null?null:{size:k,removed:rem,topological_order:q}}for(let i=start;i<=n-(k-rem.length);i++){const r=choose(k,i+1,rem.concat(i));if(r!==null)return r}return null}
 for(let k=0;k<=n;k++){const r=choose(k,0,[]);if(r!==null)return r}}
 if(route==='graph.maximum_weight_clique'){req(Array.isArray(a.weights)&&a.weights.length>=1&&a.weights.length<=18);const w=a.weights.map(x=>int(x,0,1000000)),n=w.length,adj=Array(n).fill(0);for(let[i,j]of rows(a.edges,2,153)){i=int(i,0,n-1);j=int(j,0,n-1);req(i!==j);adj[i]|=1<<j;adj[j]|=1<<i}let best=[],score=0;
 function visit(mask,selected,value){if(value>score||value===score&&lex(selected,best)<0){score=value;best=selected}let bound=value;for(let i=0;i<n;i++)if(mask&(1<<i))bound+=w[i];if(bound<score)return;while(mask){const b=mask&-mask,i=Math.log2(b);mask^=b;visit(mask&adj[i],selected.concat(i),value+w[i])}}
 visit((1<<n)-1,[],0);return {weight:score,vertices:best}}
 if(route==='optimize.interval_stabbing'){const v=rows(a.intervals,2,256).map(([x,y])=>[int(x,-1000000,1000000),int(y,-1000000,1000000)]);req(v.every(([x,y])=>x<=y));const p=[];for(const[x,y]of [...v].sort((a,b)=>a[1]-b[1]||a[0]-b[0]))if(!p.length||p.at(-1)<x)p.push(y);return {points:p,count:p.length,assignment:v.map(([x,y])=>p.findIndex(z=>x<=z&&z<=y))}}
 if(route==='optimize.edf_feasibility'){const jobs=rows(a.jobs,3,64).map(([r,d,p])=>[int(r,0,4095),int(d,1,4096),int(p,1,4096)]);req(jobs.length>0&&jobs.every(([r,d])=>r<d));const remaining=jobs.map(x=>x[2]),schedule=[],done=Array(jobs.length).fill(null);let missed=[];const end=Math.max(...jobs.map(x=>x[1]));for(let t=0;t<=end;t++){missed=range(jobs.length).filter(i=>jobs[i][1]<=t&&remaining[i]>0);if(missed.length||!remaining.some(Boolean))break;const avail=range(jobs.length).filter(i=>jobs[i][0]<=t&&remaining[i]>0);if(!avail.length)continue;const i=avail.sort((i,j)=>jobs[i][1]-jobs[j][1]||i-j)[0];remaining[i]--;if(schedule.length&&schedule.at(-1)[0]===i&&schedule.at(-1)[2]===t)schedule.at(-1)[2]=t+1;else schedule.push([i,t,t+1]);if(!remaining[i])done[i]=t+1}return {feasible:!remaining.some(Boolean),schedule,completion:done,unfinished:remaining,missed}}
 throw new ExecRefused('Unknown graph method');
}

const P11_GRAPH7_ROUTES={'graph.topological_order_count':'Count all valid topological orders for a small directed graph; cyclic graphs have zero.','graph.k_shortest_simple_paths':'Enumerate the first k distinct simple paths in a small directed graph, ordered by weight and lexicographic vertex sequence.','optimize.optimal_bst':'Construct the optimal ordered binary search tree for supplied nonnegative successful-search frequencies.','optimize.smith_order':'Optimal single-machine job order minimizing total weighted completion time without release times.','optimize.bottleneck_assignment':'Exact square assignment minimizing the largest assigned cost, with deterministic matching.'};
const P11_GRAPH7_FIELDS={'graph.topological_order_count':['nodes','edges'],'graph.k_shortest_simple_paths':['nodes','edges','source','sink','k'],'optimize.optimal_bst':['frequencies'],'optimize.smith_order':['jobs'],'optimize.bottleneck_assignment':['costs']};
Object.assign(GALAXY_ROUTES,P11_GRAPH7_ROUTES);Object.assign(GALAXY_FIELDS,P11_GRAPH7_FIELDS);
function p11Graph7(route,a){
 const req=(ok,m='Invalid graph or optimization input')=>{if(!ok)throw new ExecRefused(m)},int=(v,l,h)=>{req(Number.isSafeInteger(v)&&v>=l&&v<=h);return v},rows=(x,w,c)=>{req(Array.isArray(x)&&x.length<=c&&x.every(r=>Array.isArray(r)&&r.length===w));return x},range=n=>Array.from({length:n},(_,i)=>i),cmp=(a,b)=>a-b;
 execFields(a,P11_GRAPH7_FIELDS[route]);
 if(route==='graph.topological_order_count'){
  const n=int(a.nodes,1,18),pred=Array(n).fill(0),parent=Array.from({length:n},(_,i)=>i);
  const root=i=>{while(parent[i]!==i)i=parent[i];return i};
  for(let[i,j]of rows(a.edges,2,324)){i=int(i,0,n-1);j=int(j,0,n-1);pred[j]|=1<<i;parent[root(i)]=root(j)}
  const components=new Map();for(let i=0;i<n;i++){const r=root(i);if(!components.has(r))components.set(r,[]);components.get(r).push(i)}
  const comb=(n,k)=>{let r=1;for(let i=1;i<=k;i++)r=r*(n-k+i)/i;return r};let total=1,processed=0;
  // Exact interleavings across distinct weak components preserve labeled orders.
  for(const nodes of components.values()){
   const m=nodes.length,local=nodes.map(i=>nodes.reduce((v,j,k)=>v|((pred[i]&(1<<j))?1<<k:0),0)),N=1<<m,dp=Array(N).fill(0);dp[0]=1;
   for(let mask=0;mask<N;mask++)if(dp[mask])for(let i=0;i<m;i++){const bit=1<<i;if(!(mask&bit)&&(local[i]&mask)===local[i])dp[mask|bit]+=dp[mask]}
   if(!dp.at(-1))return {count:0,acyclic:false};
   total*=dp.at(-1)*comb(processed+m,m);processed+=m;
  }return {count:total,acyclic:true}
 }
 if(route==='graph.k_shortest_simple_paths'){const n=int(a.nodes,2,8),s=int(a.source,0,n-1),t=int(a.sink,0,n-1),k=int(a.k,1,20),adj=range(n).map(()=>new Map());req(s!==t);for(let[i,j,c]of rows(a.edges,3,128)){i=int(i,0,n-1);j=int(j,0,n-1);c=int(c,0,1000000);req(i!==j);adj[i].set(j,Math.min(c,adj[i].get(j)??c))}
 const best=[];let count=0;const order=(a,b)=>{if(a[0]!==b[0])return a[0]-b[0];for(let i=0;i<Math.min(a[1].length,b[1].length);i++)if(a[1][i]!==b[1][i])return a[1][i]-b[1][i];return a[1].length-b[1].length};
 function visit(i,mask,path,cost){if(i===t){count++;best.push([cost,path]);best.sort(order);if(best.length>k)best.pop();return}for(const[j,c]of [...adj[i]].sort((a,b)=>a[0]-b[0]))if(!(mask&(1<<j)))visit(j,mask|(1<<j),path.concat(j),cost+c)}
 visit(s,1<<s,[s],0);return {paths:best.map(([cost,vertices])=>({vertices,cost})),total_simple_paths:count}}
 if(route==='optimize.optimal_bst'){req(Array.isArray(a.frequencies)&&a.frequencies.length>=1&&a.frequencies.length<=48);const f=a.frequencies.map(v=>int(v,0,1000000)),n=f.length,prefix=[0];for(const v of f)prefix.push(prefix.at(-1)+v);const cost=range(n+1).map(()=>Array(n+1).fill(0)),roots=range(n+1).map(()=>Array(n+1).fill(-1));
 for(let span=1;span<=n;span++)for(let i=0;i+span<=n;i++){const j=i+span;let best=Infinity;for(let k=i;k<j;k++){const v=cost[i][k]+cost[k+1][j];if(v<best){best=v;roots[i][j]=k}}cost[i][j]=best+prefix[j]-prefix[i]}
 const parent=Array(n).fill(null),depth=Array(n).fill(0);function build(i,j,p,d){if(i===j)return;const k=roots[i][j];parent[k]=p;depth[k]=d;build(i,k,k,d+1);build(k+1,j,k,d+1)}build(0,n,null,1);return {root:roots[0][n],parent,depth,weighted_comparisons:cost[0][n]}}
 if(route==='optimize.smith_order'){const jobs=rows(a.jobs,2,256).map(([p,w])=>[int(p,1,100000),int(w,0,100000)]);req(jobs.length>=1);const order=range(jobs.length).sort((i,j)=>jobs[i][0]*jobs[j][1]-jobs[j][0]*jobs[i][1]||i-j),completion=Array(jobs.length).fill(0);let finish=0,cost=0;for(const i of order){const[p,w]=jobs[i];finish+=p;completion[i]=finish;cost+=finish*w}return {order,completion,weighted_completion:cost}}
 if(route==='optimize.bottleneck_assignment'){req(Array.isArray(a.costs)&&a.costs.length>=1&&a.costs.length<=40);const n=a.costs.length,m=rows(a.costs,n,40).map(r=>r.map(v=>int(v,-1000000,1000000))),levels=[...new Set(m.flat())].sort(cmp);
 function match(limit){const mate=Array(n).fill(-1);function aug(i,seen){for(let j=0;j<n;j++){if(m[i][j]>limit||seen.has(j))continue;seen.add(j);if(mate[j]<0||aug(mate[j],seen)){mate[j]=i;return true}}return false}for(let i=0;i<n;i++)if(!aug(i,new Set()))return null;return mate.map((i,j)=>[i,j]).sort((a,b)=>a[0]-b[0])}
 let lo=0,hi=levels.length-1;while(lo<hi){const k=Math.floor((lo+hi)/2);if(match(levels[k])!==null)hi=k;else lo=k+1}return {bottleneck:levels[lo],assignment:match(levels[lo])}}
 throw new ExecRefused('Unknown graph operation');
}

const P11_GRAPH6_ROUTES={
'graph.transitive_closure':'Reachability of directed vertices by nonempty paths, including cycles and self-loops.',
'graph.minimum_cost_flow':'Minimum-cost fixed-quantity integral flow, nonnegative original costs; reports partial feasible quantity if insufficient.',
'graph.exact_coloring':'Find exact chromatic number and valid deterministic coloring of a bounded simple undirected graph.',
'optimize.bin_packing_exact':'Exact minimum number of equal-capacity bins for bounded positive integer item sizes.',
'optimize.exact_cover':'Find a disjoint exact cover of bounded universe by candidate subsets, minimizing number of rows with stable ties.'};
const P11_GRAPH6_FIELDS={'graph.transitive_closure':['nodes','edges'],'graph.minimum_cost_flow':['nodes','edges','source','sink','quantity'],'graph.exact_coloring':['nodes','edges'],'optimize.bin_packing_exact':['capacity','items'],'optimize.exact_cover':['universe','sets']};
Object.assign(GALAXY_ROUTES,P11_GRAPH6_ROUTES);Object.assign(GALAXY_FIELDS,P11_GRAPH6_FIELDS);
function p11Graph6(route,a){
 const req=(ok,m='Invalid graph or optimization input')=>{if(!ok)throw new ExecRefused(m)},int=(v,l,h)=>{req(Number.isSafeInteger(v)&&v>=l&&v<=h);return v},rows=(x,w,c)=>{req(Array.isArray(x)&&x.length<=c&&x.every(r=>Array.isArray(r)&&r.length===w));return x},range=n=>Array.from({length:n},(_,i)=>i),cmp=(a,b)=>a-b;
 execFields(a,P11_GRAPH6_FIELDS[route]);
 if(route==='graph.transitive_closure'){const n=int(a.nodes,1,128),adj=range(n).map(()=>new Set());for(let[i,j]of rows(a.edges,2,1024))adj[int(i,0,n-1)].add(int(j,0,n-1));return {reachable:adj.map(set=>{const seen=new Set(set),q=[...set].sort(cmp);for(const i of q)for(const j of [...adj[i]].sort(cmp))if(!seen.has(j)){seen.add(j);q.push(j)}return [...seen].sort(cmp)})}}
 if(route==='graph.minimum_cost_flow'){const n=int(a.nodes,2,24),s=int(a.source,0,n-1),t=int(a.sink,0,n-1),target=int(a.quantity,0,64);req(s!==t);const adj=range(n).map(()=>[]),orig=[];
 for(let[i,j,cap,c]of rows(a.edges,4,128)){i=int(i,0,n-1);j=int(j,0,n-1);req(i!==j);cap=int(cap,0,64);c=int(c,0,1000000);orig.push([i,adj[i].length,cap]);adj[i].push([j,adj[j].length,cap,c]);adj[j].push([i,adj[i].length-1,0,-c])}
 let flow=0,total=0;while(flow<target){const d=Array(n).fill(null),parent=Array(n).fill(null);d[s]=0;for(let step=0;step<n-1;step++){let change=false;for(let i=0;i<n;i++)if(d[i]!==null)for(let k=0;k<adj[i].length;k++){const[j,rev,cap,c]=adj[i][k];if(cap&&(d[j]===null||d[i]+c<d[j])){d[j]=d[i]+c;parent[j]=[i,k];change=true}}if(!change)break}
 if(d[t]===null)break;let path=[],j=t;while(j!==s){req(parent[j]!==null&&path.length<n,'Residual predecessor inconsistent');const[i,k]=parent[j];path.push([i,k]);j=i}
 const send=Math.min(target-flow,...path.map(([i,k])=>adj[i][k][2]));for(const[i,k]of path){const[j,rev,cap,c]=adj[i][k];adj[i][k][2]-=send;adj[j][rev][2]+=send;total+=send*c}flow+=send}
 return {requested:target,delivered:flow,complete:flow===target,cost:total,edge_flows:orig.map(([i,k,cap])=>cap-adj[i][k][2])}}
 if(route==='graph.exact_coloring'){const n=int(a.nodes,1,14),adj=range(n).map(()=>new Set());for(let[i,j]of rows(a.edges,2,91)){i=int(i,0,n-1);j=int(j,0,n-1);req(i!==j);adj[i].add(j);adj[j].add(i)}const colors=Array(n).fill(-1),sat=i=>new Set([...adj[i]].map(j=>colors[j]).filter(x=>x>=0)).size;
 function search(used,k,left){if(!left.length)return true;const i=[...left].sort((i,j)=>sat(j)-sat(i)||adj[j].size-adj[i].size||i-j)[0],bad=new Set([...adj[i]].map(j=>colors[j])),rem=left.filter(j=>j!==i);for(let c=0;c<Math.min(k,used+1);c++){if(bad.has(c))continue;colors[i]=c;if(search(Math.max(used,c+1),k,rem))return true}colors[i]=-1;return false}
 for(let k=1;k<=n;k++){colors.fill(-1);if(search(0,k,range(n)))return {chromatic_number:k,colors}}}
 if(route==='optimize.bin_packing_exact'){const cap=int(a.capacity,1,1000000);req(Array.isArray(a.items)&&a.items.length>=1&&a.items.length<=14);const items=a.items.map(x=>int(x,1,cap)),order=range(items.length).sort((i,j)=>items[j]-items[i]||i-j);let best=order.map(i=>[i]);const bins=[],loads=[];
 function search(k){if(k===order.length){if(bins.length<best.length)best=bins.map(x=>x.slice());return}if(bins.length>=best.length)return;const i=order[k],x=items[i],seen=new Set();for(let j=0;j<loads.length;j++){const load=loads[j];if(seen.has(load)||load+x>cap)continue;seen.add(load);loads[j]+=x;bins[j].push(i);search(k+1);bins[j].pop();loads[j]-=x}bins.push([i]);loads.push(x);search(k+1);bins.pop();loads.pop()}
 search(0);return {count:best.length,bins:best,loads:best.map(b=>b.reduce((s,i)=>s+items[i],0))}}
 if(route==='optimize.exact_cover'){const n=int(a.universe,1,64);req(Array.isArray(a.sets)&&a.sets.length<=18&&a.sets.every(x=>Array.isArray(x)&&x.length>=1&&x.length<=64));const masks=a.sets.map(g=>g.reduce((m,x)=>m|(1n<<BigInt(int(x,0,n-1))),0n)),full=(1n<<BigInt(n))-1n;let best=null;
 const less=(a,b)=>{if(a.length!==b.length)return a.length<b.length;for(let i=0;i<a.length;i++)if(a[i]!==b[i])return a[i]<b[i];return false};
 function visit(i,mask,chosen){if(mask===full){if(best===null||less(chosen,best))best=chosen;return}if(i===masks.length||best!==null&&chosen.length>=best.length)return;if((mask&masks[i])===0n)visit(i+1,mask|masks[i],chosen.concat(i));visit(i+1,mask,chosen)}
 visit(0,0n,[]);return {possible:best!==null,count:best===null?null:best.length,selected:best??[]}}
 throw new ExecRefused('Unknown graph operation');
}

const P11_GRAPH5_ROUTES={
 "graph.dag_path_cover":"Minimum vertex-disjoint path cover of a DAG, with matching-size certificate.",
 "graph.maximum_independent_set":"Exact largest independent vertex subset of a small undirected graph, deterministic ties.",
 "optimize.matrix_chain":"Minimum scalar multiplication count and parenthesization for a compatible matrix chain.",
 "optimize.johnson_flowshop":"Optimal two-machine flow-shop makespan with Johnson's rule."
};
const P11_GRAPH5_FIELDS={"graph.dag_path_cover":["nodes","edges"],"graph.maximum_independent_set":["nodes","edges"],"optimize.matrix_chain":["dimensions"],"optimize.johnson_flowshop":["jobs"]};
Object.assign(GALAXY_ROUTES,P11_GRAPH5_ROUTES);Object.assign(GALAXY_FIELDS,P11_GRAPH5_FIELDS);
function p11Graph5(route,a){
 const req=(ok,msg="Invalid graph or optimization input")=>{if(!ok)throw new ExecRefused(msg)};
 const int=(x,l,h)=>{req(Number.isSafeInteger(x)&&x>=l&&x<=h);return x};
 const rows=(x,c)=>{req(Array.isArray(x)&&x.length<=c&&x.every(r=>Array.isArray(r)&&r.length===2));return x};
 const range=n=>Array.from({length:n},(_,i)=>i),cmp=(a,b)=>a-b;
 execFields(a,P11_GRAPH5_FIELDS[route]);
 if(route==="graph.dag_path_cover"){
  const n=int(a.nodes,1,128),adj=range(n).map(()=>new Set()),deg=Array(n).fill(0);
  for(let [i,j] of rows(a.edges,1024)){i=int(i,0,n-1);j=int(j,0,n-1);if(!adj[i].has(j)){adj[i].add(j);deg[j]++}}
  const sorted=adj.map(v=>[...v].sort(cmp)),q=range(n).filter(i=>deg[i]===0);
  for(const i of q)for(const j of sorted[i])if(--deg[j]===0)q.push(j);
  req(q.length===n,"Acyclic directed graph required");const mate=Array(n).fill(-1);
  function aug(i,seen){for(const j of sorted[i]){if(seen.has(j))continue;seen.add(j);if(mate[j]<0||aug(mate[j],seen)){mate[j]=i;return true}}return false}
  for(let i=0;i<n;i++)aug(i,new Set());
  const next=new Map(mate.flatMap((i,j)=>i<0?[]:[[i,j]])),paths=[];
  for(let i=0;i<n;i++)if(mate[i]<0){const path=[i];let k=i;while(next.has(k)){k=next.get(k);path.push(k)}paths.push(path)}
  return {paths,count:paths.length,matching_size:next.size};
 }
 if(route==="graph.maximum_independent_set"){
  const n=int(a.nodes,1,22),adj=Array(n).fill(0);
  for(let [i,j] of rows(a.edges,231)){i=int(i,0,n-1);j=int(j,0,n-1);req(i!==j);adj[i]|=1<<j;adj[j]|=1<<i}
  const pop=m=>{let c=0;while(m){m&=m-1;c++}return c},less=(x,y)=>{for(let i=0;i<x.length;i++)if(x[i]!==y[i])return x[i]<y[i];return false};let best=[];
  function visit(mask,chosen){if(chosen.length+pop(mask)<best.length)return;if(!mask){if(chosen.length>best.length||chosen.length===best.length&&less(chosen,best))best=chosen;return}const bit=mask&-mask,i=Math.log2(bit);visit(mask&~bit&~adj[i],chosen.concat(i));visit(mask&~bit,chosen)}
  visit((1<<n)-1,[]);return {vertices:best,size:best.length};
 }
 if(route==="optimize.matrix_chain"){
  req(Array.isArray(a.dimensions)&&a.dimensions.length>=2&&a.dimensions.length<=129);const d=a.dimensions.map(x=>int(x,1,10000)),n=d.length-1,cost=range(n).map(()=>Array(n).fill(0)),cut=range(n).map(()=>Array(n).fill(0));
  for(let span=2;span<=n;span++)for(let i=0;i+span<=n;i++){const j=i+span-1;cost[i][j]=Infinity;for(let k=i;k<j;k++){const v=cost[i][k]+cost[k+1][j]+d[i]*d[k+1]*d[j+1];if(v<cost[i][j]){cost[i][j]=v;cut[i][j]=k}}}
  function fmt(i,j){if(i===j)return String(i);const k=cut[i][j];return "("+fmt(i,k)+" × "+fmt(k+1,j)+")"}
  return {scalar_multiplications:cost[0][n-1],parenthesization:fmt(0,n-1)};
 }
 if(route==="optimize.johnson_flowshop"){
  const jobs=rows(a.jobs,256).map(([x,y])=>[int(x,0,1000000),int(y,0,1000000)]);req(jobs.length>=1);
  const front=range(jobs.length).filter(i=>jobs[i][0]<=jobs[i][1]).sort((i,j)=>jobs[i][0]-jobs[j][0]||i-j),back=range(jobs.length).filter(i=>jobs[i][0]>jobs[i][1]).sort((i,j)=>jobs[j][1]-jobs[i][1]||i-j),order=front.concat(back);let f1=0,f2=0;const schedule=[];
  for(const i of order){const [x,y]=jobs[i],s1=f1;f1+=x;const s2=Math.max(f1,f2);f2=s2+y;schedule.push([i,s1,f1,s2,f2])}
  return {order,makespan:f2,schedule};
 }
 throw new ExecRefused("Unknown graph computation");
}

const P11_GRAPH4_ROUTES={
 "graph.bipartite_cover":"Minimum vertex cover of a bipartite graph with maximum matching certificate.",
 "graph.widest_path":"Maximum bottleneck directed path with nonnegative integer edge capacities.",
 "optimize.set_cover":"Exact minimum-cardinality set cover over a bounded universe, retaining stable ties.",
 "optimize.tardiness_order":"Exact single-machine order minimizing total weighted tardiness for bounded jobs."
};
const P11_GRAPH4_FIELDS={"graph.bipartite_cover":["left","right","edges"],"graph.widest_path":["nodes","edges","source","sink"],"optimize.set_cover":["universe","sets"],"optimize.tardiness_order":["jobs"]};
Object.assign(GALAXY_ROUTES,P11_GRAPH4_ROUTES);Object.assign(GALAXY_FIELDS,P11_GRAPH4_FIELDS);
function p11Graph4(route,a){
 const req=(ok)=>{if(!ok)throw new ExecRefused("Invalid graph or optimization input")};
 const int=(x,l,h)=>{req(Number.isInteger(x)&&x>=l&&x<=h);return x};
 const rows=(x,w,c)=>{req(Array.isArray(x)&&x.length<=c&&x.every(r=>Array.isArray(r)&&r.length===w));return x};
 const range=n=>Array.from({length:n},(_,i)=>i),cmp=(a,b)=>a-b;
 execFields(a,P11_GRAPH4_FIELDS[route]);
 if(route==="graph.bipartite_cover"){
  const n=int(a.left,1,128),m=int(a.right,1,128),sets=range(n).map(()=>new Set());
  for(const [i,j]of rows(a.edges,2,1024))sets[int(i,0,n-1)].add(int(j,0,m-1));
  const adj=sets.map(x=>[...x].sort(cmp)),matched=Array(m).fill(-1);
  function augment(i,seen){for(const j of adj[i]){if(seen.has(j))continue;seen.add(j);if(matched[j]<0||augment(matched[j],seen)){matched[j]=i;return true}}return false}
  for(let i=0;i<n;i++)augment(i,new Set());
  const matching=matched.flatMap((i,j)=>i>=0?[[i,j]]:[]).sort((a,b)=>a[0]-b[0]||a[1]-b[1]),lm=new Map(matching),zl=new Set(range(n).filter(i=>!lm.has(i))),zr=new Set(),q=[...zl];
  for(const i of q)for(const j of adj[i]){if(lm.get(i)===j||zr.has(j))continue;zr.add(j);if(matched[j]>=0&&!zl.has(matched[j])){zl.add(matched[j]);q.push(matched[j])}}
  return {matching,minimum_cover:{left:range(n).filter(i=>!zl.has(i)),right:[...zr].sort(cmp)},size:matching.length};
 }
 if(route==="graph.widest_path"){
  const n=int(a.nodes,2,128),s=int(a.source,0,n-1),t=int(a.sink,0,n-1);req(s!==t);const adj=range(n).map(()=>new Map());
  for(let [i,j,c]of rows(a.edges,3,1024)){i=int(i,0,n-1);j=int(j,0,n-1);c=int(c,0,1000000);adj[i].set(j,Math.max(adj[i].get(j)??-1,c))}
  const best=Array(n).fill(-1),parent=Array(n).fill(-1),done=new Set();best[s]=1000000;
  for(let k=0;k<n;k++){let i=-1;for(let v=0;v<n;v++)if(!done.has(v)&&(i<0||best[v]>best[i]))i=v;if(best[i]<0)break;done.add(i);if(i===t)break;
   for(const [j,c] of [...adj[i].entries()].sort((x,y)=>x[0]-y[0])){const v=Math.min(best[i],c);if(!done.has(j)&&v>best[j]){best[j]=v;parent[j]=i}}}
  if(best[t]<0)return {exists:false,capacity:null,path:[]};const path=[];for(let i=t;i!==-1;i=parent[i])path.push(i);return {exists:true,capacity:best[t],path:path.reverse()};
 }
 if(route==="optimize.set_cover"){
  const n=int(a.universe,1,64);req(Array.isArray(a.sets)&&a.sets.length<=18&&a.sets.every(g=>Array.isArray(g)&&g.length<=64));
  const masks=a.sets.map(g=>g.reduce((m,v)=>m|(1n<<BigInt(int(v,0,n-1))),0n)),target=(1n<<BigInt(n))-1n;let best=null;
  function less(a,b){if(a.length!==b.length)return a.length<b.length;for(let i=0;i<a.length;i++)if(a[i]!==b[i])return a[i]<b[i];return false}
  function search(i,mask,chosen){if(mask===target){if(best===null||less(chosen,best))best=chosen.slice();return}if(i===masks.length||best!==null&&chosen.length>=best.length)return;if((masks[i]&~mask)!==0n)search(i+1,mask|masks[i],chosen.concat(i));search(i+1,mask,chosen)}
  search(0,0n,[]);return {possible:best!==null,count:best===null?null:best.length,selected:best??[]};
 }
 if(route==="optimize.tardiness_order"){
  const jobs=rows(a.jobs,3,15).map(([p,d,w])=>[int(p,1,100000),int(d,0,1000000),int(w,0,1000)]);req(jobs.length>=1);
  const n=jobs.length,N=1<<n,times=Array(N).fill(0),cost=Array(N).fill(0),last=Array(N).fill(-1);
  for(let mask=1;mask<N;mask++){const bit=mask&-mask,j=Math.log2(bit);times[mask]=times[mask^bit]+jobs[j][0];let best=Infinity;
   for(let i=0;i<n;i++)if(mask&(1<<i)){const [p,d,w]=jobs[i],v=cost[mask^(1<<i)]+w*Math.max(0,times[mask]-d);if(v<best){best=v;last[mask]=i}}cost[mask]=best}
  const order=[];for(let mask=N-1;mask;){const i=last[mask];order.push(i);mask^=1<<i}order.reverse();let finish=0;const tardiness=Array(n).fill(0);
  for(const i of order){const [p,d,w]=jobs[i];finish+=p;tardiness[i]=Math.max(0,finish-d)}
  return {order,weighted_tardiness:cost[N-1],tardiness};
 }
 throw new ExecRefused("Unknown P11 graph computation");
}

const P11_GRAPH11_ROUTES={"optimize.staffing_pattern_cover":"Exact minimum-cost choice of one preapproved staffing pattern per worker to cover supplied per-slot headcount demand; bounded local planning.","optimize.inventory_lot_plan":"Exact bounded multi-period stock replenishment plan with deterministic demand, capacity, setup, unit and holding costs; no orders or purchases."};
const P11_GRAPH11_FIELDS={"optimize.staffing_pattern_cover":["demand","workers"],"optimize.inventory_lot_plan":["demand","initial_stock","max_stock","terminal_stock","order_capacity","unit_cost","setup_cost","holding_cost"]};
Object.assign(GALAXY_ROUTES,P11_GRAPH11_ROUTES);Object.assign(GALAXY_FIELDS,P11_GRAPH11_FIELDS);
function p11Graph11(route,a){
 const req=(v,m="Invalid operations constraint")=>{if(!v)throw new ExecRefused(m)},int=(v,l,h)=>{req(Number.isSafeInteger(v)&&v>=l&&v<=h);return v},lst=(v,l,h)=>{req(Array.isArray(v)&&v.length>=l&&v.length<=h);return v},ints=(v,l,h,lo,hi)=>lst(v,l,h).map(x=>int(x,lo,hi));
 const lex=(a,b)=>{for(let i=0;i<Math.min(a.length,b.length);i++)if(a[i]!==b[i])return a[i]-b[i];return a.length-b.length},better=(candidate,old)=>!old||candidate[0]<old[0]||candidate[0]===old[0]&&lex(candidate[1],old[1])<0;
 execFields(a,P11_GRAPH11_FIELDS[route]);
 if(route==="optimize.staffing_pattern_cover"){
  const d=ints(a.demand,1,8,0,4),m=d.length,workers=lst(a.workers,1,12).map(raw=>lst(raw,1,8).map(p=>{execFields(p,["coverage","cost"]);return [ints(p.coverage,m,m,0,1),int(p.cost,0,1000000)]}));
  const states=d.reduce((a,x)=>a*(x+1),1);req(states<=8192&&states*workers.reduce((a,x)=>a+x.length,0)<=500000,"Staffing state-space bound exceeded");
  let dp=new Map([[Array(m).fill(0).join(","),[0,[]]]]);
  for(const patterns of workers){
   const nxt=new Map();
   for(const [key,[cost,selection]]of dp){const cover=key.split(",").map(Number);patterns.forEach(([coverage,price],j)=>{
    const k=cover.map((x,i)=>Math.min(d[i],x+coverage[i])).join(","),candidate=[cost+price,selection.concat(j)];
    if(better(candidate,nxt.get(k)))nxt.set(k,candidate);
   });}dp=nxt;
  }
  const target=dp.get(d.join(","));if(!target)return {feasible:false,total_cost:null,assignments:[],coverage:[],scope:"EXACT_SUPPLIED_PATTERN_SET"};
  const[cost,choices]=target,coverage=Array(m).fill(0),assignments=choices.map((j,i)=>{const[c,p]=workers[i][j];c.forEach((x,k)=>coverage[k]+=x);return {worker:i,pattern:j,cost:p}});
  return {feasible:true,total_cost:cost,assignments,coverage,scope:"EXACT_SUPPLIED_PATTERN_SET"};
 }
 if(route==="optimize.inventory_lot_plan"){
  const demand=ints(a.demand,1,24,0,100),n=demand.length,cap=int(a.max_stock,0,100),initial=int(a.initial_stock,0,cap),terminal=int(a.terminal_stock,0,cap),orderCap=ints(a.order_capacity,n,n,0,100),unit=ints(a.unit_cost,n,n,0,1000000),setup=ints(a.setup_cost,n,n,0,1000000),holding=ints(a.holding_cost,n,n,0,1000000);
  let dp=new Map([[initial,[0,[]]]]);
  for(let t=0;t<n;t++){
   const nxt=new Map();
   const window=[];let head=0;const put=i=>{if(!dp.has(i))return;const[cost,orders]=dp.get(i),key=[cost-i*unit[t],orders];while(window.length>head&&better(key,window[window.length-1][1]))window.pop();window.push([i,key])};
   for(let i=Math.max(0,demand[t]-orderCap[t]);i<Math.max(0,demand[t]-1);i++)put(i);
   for(let end=0;end<=cap-demand[t];end++){
    const y=end+demand[t],lo=Math.max(0,y-orderCap[t]),hi=y-1;
    if(hi>=0)put(hi);
    while(head<window.length&&window[head][0]<lo)head++;
    if(dp.has(y)){const[cost,orders]=dp.get(y);nxt.set(end,[cost+end*holding[t],orders.concat(0)])}
    if(head<window.length){const[i,[adjusted,orders]]=window[head],candidate=[adjusted+y*unit[t]+setup[t]+end*holding[t],orders.concat(y-i)];if(better(candidate,nxt.get(end)))nxt.set(end,candidate)}
   }dp=nxt;
  }
  const target=dp.get(terminal);if(!target)return {feasible:false,total_cost:null,schedule:[],scope:"DETERMINISTIC_SUPPLIED_INVENTORY"};
  const[cost,orders]=target;let stock=initial;const schedule=orders.map((q,t)=>{const end=stock+q-demand[t],row={period:t,starting_stock:stock,order:q,demand:demand[t],ending_stock:end,unit_cost:q*unit[t],setup_cost:q?setup[t]:0,holding_cost:end*holding[t]};stock=end;return row});
  return {feasible:true,total_cost:cost,schedule,scope:"DETERMINISTIC_SUPPLIED_INVENTORY"};
 }
 throw new ExecRefused("Unknown operations route");
}

const P11_GRAPH12_ROUTES={"optimize.workstream_option_plan":"Exact maximum benefit choice of one supplied option per workstream under up to three independent resource capacity bounds.","optimize.ordered_batch_plan":"Exact minimum handling and waiting cost consolidation of ordered supplied items with capacity, readiness and deadline bounds; no dispatch."};
const P11_GRAPH12_FIELDS={"optimize.workstream_option_plan":["capacities","groups"],"optimize.ordered_batch_plan":["items","capacity","setup_cost"]};
Object.assign(GALAXY_ROUTES,P11_GRAPH12_ROUTES);Object.assign(GALAXY_FIELDS,P11_GRAPH12_FIELDS);
function p11Graph12(route,a){
 const req=(ok,m="Invalid operations constraint")=>{if(!ok)throw new ExecRefused(m)},int=(v,l,h)=>{req(Number.isSafeInteger(v)&&v>=l&&v<=h);return v},lst=(v,l,h)=>{req(Array.isArray(v)&&v.length>=l&&v.length<=h);return v},ints=(v,l,h,lo,hi)=>lst(v,l,h).map(x=>int(x,lo,hi));
 const lex=(a,b)=>{for(let i=0;i<Math.min(a.length,b.length);i++)if(a[i]!==b[i])return a[i]-b[i];return a.length-b.length};
 execFields(a,P11_GRAPH12_FIELDS[route]);
 if(route==="optimize.workstream_option_plan"){
  const caps=ints(a.capacities,1,3,0,100),m=caps.length,groups=lst(a.groups,1,20).map(raw=>lst(raw,1,12).map(r=>{execFields(r,["usage","benefit"]);return [ints(r.usage,m,m,0,100),int(r.benefit,0,1000000)]}));
  const states=caps.reduce((a,x)=>a*(x+1),1);req(states<=20000&&states*groups.reduce((a,x)=>a+x.length,0)<=500000,"Workstream state-space bound exceeded");
  const better=(c,o)=>!o||c[0]>o[0]||c[0]===o[0]&&lex(c[1],o[1])<0;let dp=new Map([[Array(m).fill(0).join(","),[0,[]]]]);
  for(const options of groups){const nxt=new Map();for(const[key,[benefit,choices]]of dp){const used=key.split(",").map(Number);options.forEach(([usage,value],j)=>{
   const k=used.map((x,i)=>x+usage[i]);if(k.some((x,i)=>x>caps[i]))return;const id=k.join(","),candidate=[benefit+value,choices.concat(j)];if(better(candidate,nxt.get(id)))nxt.set(id,candidate);
  });}dp=nxt;}
  if(!dp.size)return {feasible:false,total_benefit:null,selection:[],used_resources:[],remaining_resources:[],scope:"EXACT_SUPPLIED_OPTION_SET"};
  let best=null,used=null;for(const[key,c]of dp)if(better(c,best)){best=c;used=key.split(",").map(Number)}
  const[benefit,choices]=best,selection=choices.map((j,i)=>({workstream:i,option:j,benefit:groups[i][j][1]}));
  return {feasible:true,total_benefit:benefit,selection,used_resources:used,remaining_resources:caps.map((x,i)=>x-used[i]),scope:"EXACT_SUPPLIED_OPTION_SET"};
 }
 if(route==="optimize.ordered_batch_plan"){
  const cap=int(a.capacity,1,10000),setup=int(a.setup_cost,0,1000000),items=[];
  for(const r of lst(a.items,1,200)){execFields(r,["weight","ready","due","wait_cost"]);const w=int(r.weight,1,1000),ready=int(r.ready,0,10000),due=int(r.due,0,10000),cost=int(r.wait_cost,0,1000000);
   req(ready<=due&&(!items.length||items.at(-1)[1]<=ready),"Items must have nondecreasing readiness and valid deadlines");items.push([w,ready,due,cost]);}
  const n=items.length,dp=new Map([[0,[0,0,[]]]]),better=(c,o)=>!o||c[0]<o[0]||c[0]===o[0]&&(c[1]<o[1]||c[1]===o[1]&&lex(c[2],o[2])<0);
  for(let i=0;i<n;i++){
   if(!dp.has(i))continue;const[cost,count,cuts]=dp.get(i);let weight=0,minDue=10000,rate=0,weightedReady=0;
   for(let j=i;j<n;j++){const[w,ready,due,wait]=items[j];weight+=w;minDue=Math.min(minDue,due);rate+=wait;weightedReady+=ready*wait;if(weight>cap||ready>minDue)break;
    const price=setup+ready*rate-weightedReady,c=[cost+price,count+1,cuts.concat(j+1)];if(better(c,dp.get(j+1)))dp.set(j+1,c);}
  }
  if(!dp.has(n))return {feasible:false,total_cost:null,batches:[],scope:"ORDERED_SUPPLIED_ITEM_PLAN"};
  const[cost,,cuts]=dp.get(n);let start=0;const batches=cuts.map(end=>{const dispatch=items[end-1][1],group=items.slice(start,end),wait=group.reduce((a,r)=>a+(dispatch-r[1])*r[3],0),row={start_index:start,end_exclusive:end,dispatch_time:dispatch,total_weight:group.reduce((a,r)=>a+r[0],0),setup_cost:setup,waiting_cost:wait,batch_cost:setup+wait};start=end;return row});
  return {feasible:true,total_cost:cost,batches,scope:"ORDERED_SUPPLIED_ITEM_PLAN"};
 }
 throw new ExecRefused("Unknown operations route");
}

const P11_GRAPH13_ROUTES={"optimize.budgeted_test_selection":"Exact maximum unique requirement-weight coverage from supplied test candidates, under duration budget. Estimates only; no actual tests executed.","optimize.dependency_closed_selection":"Exact maximum supplied project benefit within cost budget with all transitive prerequisites included, including cyclic all-or-none groups."};
const P11_GRAPH13_FIELDS={"optimize.budgeted_test_selection":["requirement_weights","tests","budget"],"optimize.dependency_closed_selection":["projects","prerequisites","budget"]};
Object.assign(GALAXY_ROUTES,P11_GRAPH13_ROUTES);Object.assign(GALAXY_FIELDS,P11_GRAPH13_FIELDS);
function p11Graph13(route,a){
 const req=(x)=>{if(!x)throw new ExecRefused("Invalid bounded selection input")},int=(v,l,h)=>{req(Number.isSafeInteger(v)&&v>=l&&v<=h);return v},lst=(v,l,h)=>{req(Array.isArray(v)&&v.length>=l&&v.length<=h);return v};
 const lex=(a,b)=>{for(let i=0;i<Math.min(a.length,b.length);i++)if(a[i]!==b[i])return a[i]-b[i];return a.length-b.length};
 execFields(a,P11_GRAPH13_FIELDS[route]);const budget=int(a.budget,0,1000000);let best=[0,0,[]],winner=0;
 const choose=(benefit,cost,chosen)=>benefit>best[0]||benefit===best[0]&&(cost<best[1]||cost===best[1]&&lex(chosen,best[2])<0);
 if(route==="optimize.budgeted_test_selection"){
  const w=lst(a.requirement_weights,1,20).map(x=>int(x,0,1000000)),tests=lst(a.tests,1,16).map(t=>{execFields(t,["duration","covers"]);const c=[...new Set(lst(t.covers,0,20).map(x=>int(x,0,w.length-1)))].sort((a,b)=>a-b);return [int(t.duration,0,1000000),c,c.reduce((m,j)=>m|1<<j,0)]});
  function visit(i,duration,mask,benefit,chosen){if(i===tests.length){if(choose(benefit,duration,chosen)){best=[benefit,duration,chosen];winner=mask}return}
   visit(i+1,duration,mask,benefit,chosen);const[d,c,m]=tests[i];if(duration+d<=budget){let gain=0;for(const j of c)if(!(mask&1<<j))gain+=w[j];visit(i+1,duration+d,mask|m,benefit+gain,chosen.concat(i))}}
  visit(0,0,0,0,[]);return {total_weight:best[0],total_duration:best[1],remaining_duration:budget-best[1],covered_requirements:w.map((x,i)=>i).filter(i=>winner&1<<i),uncovered_requirements:w.map((x,i)=>i).filter(i=>!(winner&1<<i)),selection:best[2].map(i=>({test:i,duration:tests[i][0]})),scope:"DECLARED_COVERAGE_NOT_TEST_EXECUTION"};
 }
 const projects=lst(a.projects,1,16).map(p=>{execFields(p,["cost","benefit"]);return [int(p.cost,0,1000000),int(p.benefit,0,1000000)]}),n=projects.length,required=Array(n).fill(0);
 for(const v of lst(a.prerequisites,0,256)){const[i,j]=lst(v,2,2).map(x=>int(x,0,n-1));required[i]|=1<<j}
 function visit(i,cost,benefit,mask,need,chosen){if(i===n){if(!(need&~mask)&&choose(benefit,cost,chosen))best=[benefit,cost,chosen];return}
  visit(i+1,cost,benefit,mask,need,chosen);const[c,b]=projects[i];if(cost+c<=budget)visit(i+1,cost+c,benefit+b,mask|1<<i,need|required[i],chosen.concat(i))}
 visit(0,0,0,0,0,[]);return {total_benefit:best[0],total_cost:best[1],remaining_budget:budget-best[1],selection:best[2].map(i=>({project:i,cost:projects[i][0],benefit:projects[i][1]})),scope:"DECLARED_PROJECTS_AND_PREREQUISITES_ONLY"};
}

const P11_GRAPH14_ROUTES={"graph.service_dependency_availability":"Resolve supplied service availability under AND-of-OR dependency groups by least fixed point, with activation waves and unavailable witness groups; no actual monitoring.","optimize.service_recovery_selection":"Exact maximum weighted reachable service availability from supplied hypothetical repair options under budget; no actual recovery action."};
const P11_GRAPH14_FIELDS={"graph.service_dependency_availability":["services"],"optimize.service_recovery_selection":["services","weights","repairs","budget"]};
Object.assign(GALAXY_ROUTES,P11_GRAPH14_ROUTES);Object.assign(GALAXY_FIELDS,P11_GRAPH14_FIELDS);
function p11Graph14(route,a){
 const req=x=>{if(!x)throw new ExecRefused("Invalid service dependency model")},int=(v,l,h)=>{req(Number.isSafeInteger(v)&&v>=l&&v<=h);return v},lst=(v,l,h)=>{req(Array.isArray(v)&&v.length>=l&&v.length<=h);return v};
 execFields(a,P11_GRAPH14_FIELDS[route]);const n=lst(a.services,1,24).length,ids=Array.from({length:n},(_,i)=>i),nodes=a.services.map(x=>{execFields(x,["available","requirements"]);req(typeof x.available==="boolean");return [x.available,lst(x.requirements,0,8).map(g=>[...new Set(lst(g,1,24).map(i=>int(i,0,n-1)))].sort((a,b)=>a-b))]});
 const resolve=(repaired=new Set())=>{const active=new Set(),waves=[];while(true){const wave=ids.filter(i=>!active.has(i)&&(nodes[i][0]||repaired.has(i))&&nodes[i][1].every(g=>g.some(j=>active.has(j))));if(!wave.length)break;wave.forEach(i=>active.add(i));waves.push(wave)}return [active,waves]};
 const report=(active,waves,repaired=new Set())=>{const level=new Map();waves.forEach((w,k)=>w.forEach(i=>level.set(i,k)));return {active:ids.filter(i=>active.has(i)),inactive:ids.filter(i=>!active.has(i)),activation_waves:waves,services:nodes.map(([avail,groups],i)=>({service:i,available:avail||repaired.has(i),active:active.has(i),activation_wave:level.get(i)??null,unsatisfied_groups:groups.map((g,k)=>k).filter(k=>!groups[k].some(j=>active.has(j)))})),scope:"SUPPLIED_DEPENDENCY_MODEL_ONLY"}};
 if(route==="graph.service_dependency_availability"){const [active,waves]=resolve();return report(active,waves)}
 const weights=lst(a.weights,n,n).map(v=>int(v,0,1000000)),budget=int(a.budget,0,1000000),seen=new Set(),repairs=lst(a.repairs,0,12).map(r=>{execFields(r,["service","cost"]);const i=int(r.service,0,n-1);req(!seen.has(i)&&!nodes[i][0]);seen.add(i);return [i,int(r.cost,0,1000000)]}),[baseline]=resolve(),value=set=>[...set].reduce((s,i)=>s+weights[i],0),base=value(baseline);
 const lex=(a,b)=>{for(let i=0;i<Math.min(a.length,b.length);i++)if(a[i]!==b[i])return a[i]-b[i];return a.length-b.length};
 let best=null;
 for(let mask=0;mask<1<<repairs.length;mask++){const selected=repairs.map((x,i)=>i).filter(i=>mask&1<<i),cost=selected.reduce((s,i)=>s+repairs[i][1],0);if(cost>budget)continue;const repaired=new Set(selected.map(i=>repairs[i][0])),[active,waves]=resolve(repaired),v=value(active);if(best===null||v>best.v||v===best.v&&(cost<best.cost||cost===best.cost&&lex(selected,best.selected)<0))best={v,cost,selected,active,waves,repaired}}
 return {baseline_weight:base,total_weight:best.v,added_weight:best.v-base,total_cost:best.cost,remaining_budget:budget-best.cost,selected:best.selected.map(i=>({repair:i,service:repairs[i][0],cost:repairs[i][1]})),newly_active:ids.filter(i=>best.active.has(i)&&!baseline.has(i)),post_repair:report(best.active,best.waves,best.repaired),scope:"HYPOTHETICAL_REPAIR_PLAN_ONLY"};
}

const P11_GRAPH15_ROUTES={"graph.tree_path_queries":"Answer supplied weighted-tree path, lowest common ancestor and distance queries under an explicit root; no external graph retrieval.","optimize.mutual_pairing_plan":"Exact maximum-value disjoint pairing over supplied undirected compatibility edges, optional unmatched items and stable ties."};
const P11_GRAPH15_FIELDS={"graph.tree_path_queries":["nodes","root","edges","queries"],"optimize.mutual_pairing_plan":["items","edges"]};
Object.assign(GALAXY_ROUTES,P11_GRAPH15_ROUTES);Object.assign(GALAXY_FIELDS,P11_GRAPH15_FIELDS);
function p11Graph15(route,a){
 const req=x=>{if(!x)throw new ExecRefused("Invalid bounded graph input")},int=(v,l,h)=>{req(Number.isSafeInteger(v)&&v>=l&&v<=h);return v},lst=(v,l,h)=>{req(Array.isArray(v)&&v.length>=l&&v.length<=h);return v};
 execFields(a,P11_GRAPH15_FIELDS[route]);
 if(route==="graph.tree_path_queries"){
  const n=int(a.nodes,1,128),root=int(a.root,0,n-1),adj=Array.from({length:n},()=>[]),seen=new Set();
  for(const v of lst(a.edges,n-1,n-1)){let [i,j,w]=lst(v,3,3);i=int(i,0,n-1);j=int(j,0,n-1);w=int(w,0,1000000);const edge=[Math.min(i,j),Math.max(i,j)].join(",");req(i!==j&&!seen.has(edge));seen.add(edge);adj[i].push([j,w]);adj[j].push([i,w])}
  const parent=Array(n).fill(-1),dep=Array(n).fill(0),dist=Array(n).fill(0),queue=[root];parent[root]=root;
  for(const i of queue)for(const[j,w]of adj[i]){if(j===parent[i])continue;req(parent[j]===-1);parent[j]=i;dep[j]=dep[i]+1;dist[j]=dist[i]+w;queue.push(j)}
  req(queue.length===n);const ancestors=i=>{const out=[i];while(i!==root){i=parent[i];out.push(i)}return out};
  const queries=lst(a.queries,1,256).map(q=>{const[l,r]=lst(q,2,2).map(x=>int(x,0,n-1)),la=ancestors(l),ra=ancestors(r),rs=new Set(ra),common=la.find(x=>rs.has(x)),path=la.slice(0,la.indexOf(common)+1).concat(ra.slice(0,ra.indexOf(common)).reverse());return {left:l,right:r,ancestor:common,edge_distance:dep[l]+dep[r]-2*dep[common],weighted_distance:dist[l]+dist[r]-2*dist[common],path,left_is_ancestor:common===l,right_is_ancestor:common===r}});
  return {root,queries,scope:"SUPPLIED_WEIGHTED_TREE_ONLY"};
 }
 const n=int(a.items,1,16),edges=new Map();
 for(const v of lst(a.edges,0,n*(n-1)/2)){let[i,j,w]=lst(v,3,3);i=int(i,0,n-1);j=int(j,0,n-1);w=int(w,0,1000000);const k=[Math.min(i,j),Math.max(i,j)].join(",");req(i!==j&&!edges.has(k));edges.set(k,w)}
 const cmp=(a,b)=>{if(a[0]!==b[0])return a[0]-b[0];if(a[1]!==b[1])return a[1]-b[1];for(let i=0;i<a[2].length;i++){for(let j=0;j<2;j++)if(a[2][i][j]!==b[2][i][j])return a[2][i][j]-b[2][i][j]}return 0};
 const memo=new Map([[0,[0,0,[]]]]);function dp(mask){if(memo.has(mask))return memo.get(mask);const bit=mask&-mask,i=Math.log2(bit),rest=mask^bit;let best=dp(rest);for(let j=i+1;j<n;j++){const k=i+","+j;if(rest&1<<j&&edges.has(k)){const[v,c,p]=dp(rest^1<<j),candidate=[v-edges.get(k),c-1,[[i,j],...p]];if(cmp(candidate,best)<0)best=candidate}}memo.set(mask,best);return best}
 const[v,c,pairs]=dp((1<<n)-1),used=new Set(pairs.flat());return {total_value:-v,pair_count:-c,pairs:pairs.map(([i,j])=>({left:i,right:j,value:edges.get(i+","+j)})),unmatched:Array.from({length:n},(_,i)=>i).filter(i=>!used.has(i)),scope:"SUPPLIED_COMPATIBILITY_ONLY"};
}

const P11_GRAPH16_ROUTES={"graph.tree_subtree_rollup":"Aggregate supplied own weights and counts into every subtree of one rooted hierarchy, including depth and leaf witnesses.","optimize.precedence_weighted_completion":"Exact single-resource nonpreemptive job order minimizing sum of supplied weights times completion times, respecting precedence constraints."};
const P11_GRAPH16_FIELDS={"graph.tree_subtree_rollup":["parents","weights"],"optimize.precedence_weighted_completion":["jobs","precedence"]};
Object.assign(GALAXY_ROUTES,P11_GRAPH16_ROUTES);Object.assign(GALAXY_FIELDS,P11_GRAPH16_FIELDS);
function p11Graph16(route,a){
 const req=(x,m="Invalid bounded graph input")=>{if(!x)throw new ExecRefused(m)},int=(v,l,h)=>{req(Number.isSafeInteger(v)&&v>=l&&v<=h);return v},lst=(v,l,h)=>{req(Array.isArray(v)&&v.length>=l&&v.length<=h);return v};
 execFields(a,P11_GRAPH16_FIELDS[route]);
 if(route==="graph.tree_subtree_rollup"){
  const n=lst(a.parents,1,128).length,ids=Array.from({length:n},(_,i)=>i),p=a.parents.map(i=>int(i,-1,n-1)),w=lst(a.weights,n,n).map(i=>int(i,0,1000000)),roots=ids.filter(i=>p[i]===-1),children=ids.map(()=>[]);req(roots.length===1,"One hierarchy root required");const root=roots[0];
  for(let i=0;i<n;i++)if(p[i]>=0){req(i!==p[i],"Self parent refused");children[p[i]].push(i)}
  const order=[root],depth=Array(n).fill(0),path=w.slice(),seen=new Set([root]);for(const i of order)for(const j of children[i]){req(!seen.has(j),"Cyclic hierarchy");seen.add(j);depth[j]=depth[i]+1;path[j]=path[i]+w[j];order.push(j)}req(order.length===n,"Disconnected or cyclic hierarchy");
  const counts=Array(n).fill(1),sums=w.slice(),leaves=children.map(c=>Number(!c.length));for(const i of order.slice().reverse()){const j=p[i];if(j>=0){counts[j]+=counts[i];sums[j]+=sums[i];leaves[j]+=leaves[i]}}
  return {root,total_weight:sums[root],leaf_count:leaves[root],rows:ids.map(i=>({node:i,parent:p[i]<0?null:p[i],depth:depth[i],own_weight:w[i],subtree_weight:sums[i],subtree_count:counts[i],subtree_leaves:leaves[i],root_path_weight:path[i]})),scope:"SUPPLIED_HIERARCHY_ONLY"};
 }
 const jobs=lst(a.jobs,1,16).map(v=>{execFields(v,["duration","weight"]);return [int(v.duration,1,10000),int(v.weight,0,1000000)]}),n=jobs.length,need=Array(n).fill(0);
 for(const v of lst(a.precedence,0,256)){const[i,j]=lst(v,2,2).map(i=>int(i,0,n-1));need[j]|=1<<i}
 const N=1<<n,tot=Array(N).fill(0),dp=Array(N).fill(null);dp[0]=[0,[]];for(let mask=1;mask<N;mask++){const bit=mask&-mask;tot[mask]=tot[mask^bit]+jobs[Math.log2(bit)][0]}
 const lex=(a,b)=>{for(let i=0;i<a.length;i++)if(a[i]!==b[i])return a[i]-b[i];return 0};
 for(let mask=0;mask<N;mask++){if(!dp[mask])continue;const[cost,order]=dp[mask];for(let j=0;j<n;j++){const bit=1<<j;if(mask&bit||need[j]&~mask)continue;const next=mask|bit,z=[cost+jobs[j][1]*tot[next],order.concat(j)],old=dp[next];if(!old||z[0]<old[0]||z[0]===old[0]&&lex(z[1],old[1])<0)dp[next]=z}}
 if(!dp[N-1])return {feasible:false,total_weighted_completion:null,order:[],schedule:[],scope:"SUPPLIED_PRECEDENCE_ONLY"};const[cost,order]=dp[N-1];let t=0;const schedule=order.map(j=>{const[d,w]=jobs[j],start=t; t+=d;return {job:j,start,finish:t,weight:w,weighted_completion:w*t}});
 return {feasible:true,total_weighted_completion:cost,order,schedule,scope:"SUPPLIED_PRECEDENCE_ONLY"};
}

const VECTOR_ARTIFACT_ROUTES={"design.chart":"Generate a standalone SVG line, area, bar or scatter chart from supplied numeric samples, including zero in the domain and labeling exact sample extrema.","design.drawing":"Generate a standalone SVG layered drawing from bounded normalized point sequences and explicit stroke colors; no supplied markup."};
const VECTOR_ARTIFACT_FIELDS={"design.chart":["kind","values","title","width","height","base_color"],"design.drawing":["width","height","background_color","title","strokes"]};
Object.assign(GALAXY_ROUTES,VECTOR_ARTIFACT_ROUTES);Object.assign(GALAXY_FIELDS,VECTOR_ARTIFACT_FIELDS);
function vectorArtifact(route,a){
 const need=v=>{if(!v)throw new ExecRefused('Invalid bounded vector artifact input')},num=(v,l,h)=>{need(typeof v==='number'&&Number.isFinite(v)&&l<=v&&v<=h);return v},integer=(v,l,h)=>{num(v,l,h);need(Number.isInteger(v));return v},seq=(v,l,h)=>{need(Array.isArray(v)&&l<=v.length&&v.length<=h);return v},text=v=>{need(typeof v==='string'&&Array.from(v).length>=1&&Array.from(v).length<=64&&Array.from(v).every(c=>{const n=c.codePointAt(0);return n>=32&&!(n>=0x7f&&n<=0x9f||n>=0xd800&&n<=0xdfff||(n&0xffff)===0xfffe||(n&0xffff)===0xffff)}));return v},esc=v=>v.replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'}[c])),color=v=>{need(typeof v==='string'&&/^#[0-9a-fA-F]{6}$/.test(v));return v.toLowerCase()},f=n=>{let q=Math.floor(n*1000+0.5),sgn=q<0?'-':'';q=Math.abs(q);return sgn+Math.floor(q/1000)+(q%1000?'.'+String(q%1000).padStart(3,'0').replace(/0+$/,''):'')};
 const art=(name,w,h,title,body,bg,extra)=>{title=esc(title);const svg=`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" role="img" aria-label="${title}"><title>${title}</title><rect width="100%" height="100%" fill="${bg}"/>${body}</svg>`,b=new TextEncoder().encode(svg);need(b.length<=100000);let raw='';for(const byte of b)raw+=String.fromCharCode(byte);return {file:{name,mime:'image/svg+xml',base64:btoa(raw)},bytes:b.length,...extra,scope:'SUPPLIED_DATA_STATIC_SVG_ONLY'}};
 execFields(a,VECTOR_ARTIFACT_FIELDS[route]);
 if(route==='design.chart'){
  const k=a.kind;need(['line','area','bar','scatter'].includes(k));const v=seq(a.values,2,120).map(x=>num(x,-1e9,1e9)),w=integer(a.width,480,1400),h=integer(a.height,320,1000),t=text(a.title),c=color(a.base_color),n=v.length,lo=Math.min(0,...v)===Math.max(0,...v)?-1:Math.min(0,...v),hi=Math.min(0,...v)===Math.max(0,...v)?1:Math.max(0,...v),span=hi-lo,W=w-104,H=h-132,x=i=>k==='bar'?74+(i+.5)*W/n:74+i*W/(n-1),y=z=>70+H-(z-lo)*H/span,pts=v.map((z,i)=>[x(i),y(z)]),line=pts.map(([X,Y])=>`${f(X)},${f(Y)}`).join(' ');
  let b=`<text x="74" y="36" fill="#eef2ff" font-family="sans-serif" font-size="24">${esc(t)}</text><text x="74" y="56" fill="#aab7ce" font-family="sans-serif" font-size="12">${k.toUpperCase()} · ${n} samples · zero baseline</text>`;
  for(let i=0;i<5;i++){const Y=70+i*H/4,val=hi!==lo?hi-i*(hi-lo)/4:0;b+=`<line x1="74" x2="${w-30}" y1="${f(Y)}" y2="${f(Y)}" stroke="#35415d"/><text x="69" y="${f(Y+4)}" text-anchor="end" fill="#aab7ce" font-size="10">${f(val)}</text>`}
  b+=`<line x1="74" x2="${w-30}" y1="${f(y(0))}" y2="${f(y(0))}" stroke="#c9d7e9"/>`;
  if(k==='area')b+=`<polygon points="${f(pts[0][0])},${f(y(0))} ${line} ${f(pts[n-1][0])},${f(y(0))}" fill="${c}" fill-opacity="0.25"/>`;
  if(['area','line'].includes(k))b+=`<polyline points="${line}" stroke="${c}" stroke-width="3" fill="none" stroke-linecap="round" stroke-linejoin="round"/>`;
  if(k==='scatter')for(const[X,Y]of pts)b+=`<circle cx="${f(X)}" cy="${f(Y)}" r="4" fill="${c}"/>`;
  if(k==='bar'){const bw=W/n*.65;for(const[X,Y]of pts)b+=`<rect x="${f(X-bw/2)}" y="${f(Math.min(Y,y(0)))}" width="${f(bw)}" height="${f(Math.abs(Y-y(0)))}" fill="${c}"/>`}
  return art('chart.svg',w,h,t,b,'#10172a',{kind:k,samples:n,minimum:Math.min(...v),maximum:Math.max(...v),interpolation:'LINEAR'});
 }
 const w=integer(a.width,320,1600),h=integer(a.height,320,1600),t=text(a.title),bg=color(a.background_color),st=seq(a.strokes,1,12);let b=`<text x="30" y="42" fill="#eef2ff" font-family="sans-serif" font-size="20">${esc(t)}</text>`;
 for(const s of st){need(s&&typeof s==='object'&&!Array.isArray(s)&&Object.keys(s).every(k=>['points','color','weight','closed'].includes(k))&&['points','color','weight'].every(k=>Object.hasOwn(s,k)));const closed=Object.hasOwn(s,'closed')?s.closed:false;need(typeof closed==='boolean');const c=color(s.color),weight=num(s.weight,1,24),pts=seq(s.points,2,80).map(p=>{execFields(p,['x','y']);return `${f(num(p.x,0,1000)*w/1000)},${f(num(p.y,0,1000)*h/1000)}`}),tag=closed?'polygon':'polyline',fill=closed?c:'none';b+=`<${tag} points="${pts.join(' ')}" fill="${fill}" fill-opacity="0.14" stroke="${c}" stroke-width="${f(weight)}" stroke-linecap="round" stroke-linejoin="round"/>`}
 return art('drawing.svg',w,h,t,b,bg,{strokes:st.length,interpolation:'LINEAR'});
}

// END GALAXY COMPUTE
Object.assign(EXEC_ROUTE_DESCRIPTIONS, GALAXY_ROUTES);

// P05: deterministic, bounded recommendation only. Never dispatches a provider.
const ROUTE_INTENT_ALIASES={"math.summary":["descriptive statistics","average numbers","mean median","sample summary","standard deviation"],"math.returns":["percent change","percentage returns","log return"],"math.quantile":["sample percentile","percentile","quartile"],"math.correlation":["pearson correlation","linear association"],"stats.spearman":["rank correlation","monotone association","spearman"],"math.linear_fit":["linear regression","least squares"],"math.moving_average":["moving average","rolling mean"],"math.ema":["exponential moving average","ema"],"math.sha256":["hash text","sha256","checksum text"],"math.drawdown":["maximum drawdown","peak to trough"],"data.csv_parse":["parse csv","read csv","csv to rows"],"data.csv_render":["write csv text","rows to csv","render csv"],"data.json_pointer":["json pointer","extract json path"],"data.json_diff":["compare json","json changes"],"data.join":["join tables","merge tables","inner join","left join"],"data.deduplicate":["remove duplicate records","deduplicate rows"],"graph.shortest_path":["shortest path","least cost path","dijkstra"],"graph.toposort":["topological sort","dependency order"],"graph.critical_path":["critical path","project scheduling"],"graph.components":["connected components","graph clusters"],"optimize.knapsack":["knapsack","capacity selection"],"optimize.schedule":["weighted interval scheduling","maximum value schedule"],"forecast.holt":["trend forecast","holt smoothing"],"forecast.errors":["forecast evaluation","forecast error","rmse mae"],"forecast.seasonal_naive":["seasonal naive forecast","seasonal baseline"],"numerics.solve":["solve linear system","linear equations"],"numerics.integrate":["trapezoid integration","integrate samples"],"signal.spectrum":["frequency spectrum","discrete fourier transform","frequency analysis"],"geometry.convex_hull":["convex hull"],"geometry.polygon":["polygon area","polygon perimeter"],"geo.great_circle":["great circle","distance between coordinates","geographic distance"],"github.repository":["github repository metadata","public repo information"],"github.pull_request":["pull request state","pull request metadata","github pr"],"github.workflow_runs":["github actions runs","github ci runs"],"github.check_runs":["github check runs","commit checks"],"pypi.project":["python package metadata","pypi package information"],"pypi.version":["python package release","pypi version"],"npm.latest":["npm latest version","javascript package latest"],"huggingface.model":["hugging face model metadata","model information"],"huggingface.dataset":["hugging face dataset metadata","dataset information"],"crossref.work":["doi metadata","crossref work"],"crossref.search":["search crossref","academic paper search"],"europepmc.search":["europe pmc","biomedical paper search"],"usgs.earthquake_query":["earthquake search","earthquake events"],"worldbank.series":["world bank time series","world bank indicator series"],"openai.search_docs":["search openai documentation","openai docs"],"microsoft.search_docs":["search microsoft docs","microsoft documentation"],"aws.search_docs":["search aws docs","aws documentation"],"context7.query_docs":["library documentation","context7 docs"],"deepwiki.ask":["ask repository documentation","deepwiki question"],"pocket.search":["search pocket catalog","find capability record"]};

Object.assign(ROUTE_INTENT_ALIASES,{"math.normalize":["min max normalization","scale sample range"],"graph.scc":["strongly connected components","directed cyclic components"],"graph.transitive_reduction":["transitive reduction","minimal dag reachability"],"graph.minimum_cut":["maximum flow minimum cut","network cut certificate"],"graph.articulation":["articulation vertices","bridge edges"],"graph.euler_trail":["euler trail","directed euler walk"],"graph.greedy_coloring":["dsatur coloring","greedy graph coloring"],"optimize.assignment":["hungarian assignment","minimum cost assignment"],"optimize.interval_partition":["interval partition","minimum concurrent resources"],"linear.cholesky":["cholesky factorization"],"linear.qr_factor":["qr factorization"],"linear.symmetric_eigen":["symmetric eigen decomposition"],"numerics.cubic_spline":["cubic spline interpolation"],"numerics.simpson":["simpson integration"],"units.convert":["dimension aware conversion","convert physical units"],"uncertainty.linear_covariance":["covariance propagation"],"stats.kendall_tau_b":["kendall tau b"],"stats.cohen_d":["cohen d effect size"],"stats.theil_sen":["theil sen slope"],"stats.bootstrap_mean_ci":["bootstrap mean confidence interval"],"stats.winsorized_mean":["winsorized mean"],"forecast.conformal_radius":["conformal prediction radius"],"data.schema_infer":["infer table schema"],"data.schema_validate":["validate table schema"],"data.reconcile_keys":["reconcile record keys"],"dev.semver_compare":["semantic version comparison"],"dev.license_policy":["license policy classification"],"research.citation_links":["citation link extraction"],"research.revision_diff":["compare source revisions"]});
Object.assign(ROUTE_INTENT_ALIASES,{"graph.all_pairs_distance":["all pairs shortest distances","signed graph distance matrix","floyd warshall"],"graph.dag_path_counts":["exact dag path counts","count paths in acyclic graph"],"optimize.coin_change":["minimum coin change","fewest coins for target"],"linear.pivot_rank":["matrix pivot rank","rank by elimination"],"linear.slogdet":["signed log determinant","log absolute determinant"],"linear.tridiagonal_solve":["tridiagonal linear solve","thomas algorithm"],"linear.conjugate_gradient":["conjugate gradient solve"],"numerics.polynomial_calculus":["polynomial derivative integral"],"numerics.barycentric":["barycentric interpolation"],"numerics.richardson":["richardson extrapolation"],"signal.cross_correlation":["lagged cross correlation"],"research.identifiers":["extract scholarly identifiers"],"research.bibliography_collision":["bibliography identity collision"],"research.publication_interval":["publication uncertainty interval"],"research.attestation_history":["attestation revision history"],"research.citation_coverage":["citation evidence coverage"],"data.composite_unique":["composite key uniqueness"],"data.functional_dependency":["functional dependency audit"],"data.foreign_key_check":["foreign key integrity"],"data.decolumnarize":["columnar table to rows"],"data.interval_overlap_audit":["interval overlap audit"],"data.schema_compatibility":["schema compatibility audit"],"stats.mann_whitney":["mann whitney u test"],"stats.welch_t":["welch unequal variance t test"],"stats.paired_t":["paired samples t test"],"stats.fisher_exact":["fisher exact test"],"stats.ljung_box":["ljung box portmanteau test"],"forecast.pinball":["quantile pinball loss"],"forecast.ensemble_crps":["ensemble crps score"],"forecast.rolling_seasonal":["rolling seasonal baseline"],"dev.patch_lines":["patch line count"],"dev.declaration_diff":["declaration change diff"],"dev.api_contract_diff":["api contract change diff"],"federalregister.document":["federal register document number"],"federalregister.search":["search federal register"],"federalregister.agency":["federal register agency metadata"],"datacite.doi":["datacite doi metadata"]});
for(const [route,phrases] of Object.entries({"data.schema_validate":["required table schema","records that fail schema"],"dev.lock_diff":["lockfile integrity drift","dependency lockfile comparison","same version checksum changes"],"dev.api_contract_diff":["api signature changes","public api changes"],"dev.semver_conflict_core":["dependency version requirements","dependency version conflicts"],"dev.path_portability_audit":["windows portability issues","windows filename portability"],"research.publication_interval":["paper dates straddle","research cutoff date uncertainty"],"research.citation_coverage":["unresolved bibliography references","unresolved bibliography identifiers"],"research.query_overlap":["scholarly search result lists","scholarly search result overlap"],"text.metrics":["count words and characters","word count and characters"]}))(ROUTE_INTENT_ALIASES[route]??=[]).push(...phrases);
const ROUTE_INTENT_CONCEPTS={"dev.path_portability_audit":[["windows"],["path","paths","filename","filenames","file names"],["archive","bundle","package","packaging","portability","collision","collisions","trouble","conflict"],["check","audit","trouble","collision","collisions","conflict","conflicts","portability","portable","issues","problem","problems"]],"data.join_cardinality":[["table","tables","rows","records"],["join","joined","joining","match","matched","matching"],["pairs","pair count","cardinality","cartesian","multiplicity"],["too many","blow up","count","budget","estimate","predict","expected","potential"]],"data.interval_coverage":[["interval","intervals","shift","shifts","time slots","time windows","meeting slots"],["gap","gaps","downtime","uncovered","uncovered time"],["between","coverage","downtime","covered","remaining","union"]],"dev.checksum_list_parse":[["checksum","checksums","sha256","sha 256","sha512","sha 512"],["listing","list","manifest","records"],["read","parse","extract","normalize","normalized"]],"dev.lock_version_inventory":[["package","packages","dependency","dependencies"],["version","versions"],["location","locations","tree","occurrence","occurrences","paths"],["duplicate","duplicates","multiple","repeated","different"]],"research.source_agreement":[["source","sources","source labels","indexes"],["agree","agreement","disagree","disagreement","compare","matching"],["hash","hashes","digest","digests"],["cutoff","observed","recorded","timestamp"]],"text.edit_distance":[["edit","edits","insertions","deletions","substitutions"],["letter","letters","character","characters","single letter"],["typo","typos","word","words","string","strings"],["how many","count","distance","minimum","needed","number","steps"]]};
const ROUTING_CONTRACTS=__ROUTING_CONTRACTS__;
Object.assign(ROUTE_INTENT_ALIASES,{"data.asof_lookup":["backward as of lookup","asof lookup","backward timestamp lookup"],"data.group_lag":["grouped ordered lag","ordered group lag"],"data.interval_coverage":["interval coverage gaps","interval union coverage"]});
const ROUTE_INTENT_STOP=new Set("a an and are as at be by can could do for from how i in is it me of on or please the to use using want what which with would you".split(" "));
const ROUTE_INTENT_DENIED=/\b(?:private\s+(?:repository|repo|account|data|files)|(?:place|submit|execute)\s+(?:a\s+)?(?:live\s+)?(?:trade|order)|(?:delete|push|merge)\s+(?:a\s+)?(?:github\s+)?(?:repository|repo|branch|pull request)|run\s+(?:a\s+)?(?:shell|terminal)\s+(?:command|script)|send\s+(?:an?\s+)?(?:email|message)|extract\s+(?:a\s+)?(?:password|secret|credential))\b/i;
const ROUTE_INTENT_PRIVATE=/(?:password|authorization|cookie|api[_-]?key|access[_-]?token|client[_-]?secret|credential)/i;
const routeIntentNorm=s=>(s.toLowerCase().match(/[a-z0-9]+/g)||[]).join(" ");
const routeIntentTerms=s=>new Set(routeIntentNorm(s).split(" ").filter(w=>w&&!ROUTE_INTENT_STOP.has(w)));
const routeIntentHas=(q,p)=>(" "+routeIntentNorm(q)+" ").includes(" "+routeIntentNorm(p)+" ");
function execSchemaDiscovery(options,semanticCandidates){
 const args=options.route_arguments,keys=Object.keys(args),limit=options.limit??5;
 const hasRef=v=>v!==null&&typeof v==="object"&&(Object.hasOwn(v,"$ref")||Object.values(v).some(hasRef));
 const out=(status,candidates,eligible,validated,attempted)=>({status,attempted:false,selected:null,candidates:candidates.slice(0,limit),requires_explicit_execute:true,
  schema_discovery:{basis:"VALIDATED_INPUT_SHAPE_NOT_TASK_INTENT",requires_explicit_route_selection:true,eligible_count:eligible,validated_count:validated,plan_validations:attempted,validation_cap:16,truncated:candidates.length>limit}});
 if(!keys.length||hasRef(args))return out("SCHEMA_DISCOVERY_NEEDS_INPUT",[],0,0,0);
 const scores=new Map(semanticCandidates.map(c=>[c.route,c.score])),eligible=[];
 for(const route of Object.keys(EXEC_ROUTE_DESCRIPTIONS)){
  if(EXEC_EXTERNAL.has(route)||Object.hasOwn(UPSTREAM_PINS,route)||Object.hasOwn(UNIVERSE_REST,route)||route.startsWith("pocket."))continue;
  const c=ROUTING_CONTRACTS[route];if(c?.closed===true&&c.required.every(k=>Object.hasOwn(args,k))&&keys.every(k=>Object.hasOwn(c.fields,k)))eligible.push([route,c]);
 }
 if(eligible.length>16)return out("SCHEMA_DISCOVERY_TOO_BROAD",[],eligible.length,0,0);
 eligible.sort((a,b)=>(scores.get(b[0])??0)-(scores.get(a[0])??0)||(a[0]<b[0]?-1:a[0]>b[0]?1:0));const valid=[];
 for(const [route,c] of eligible){
  try{execValidate(route,args)}catch{continue}
  const hints=routingArgumentHints(c,args);hints.schema_review.validator_state="VALIDATED";hints.schema_review.disagrees_with_success=!!hints.schema_review.issues.length;
  valid.push({route,score:scores.get(route)??0,reasons:["validated input shape; intent unconfirmed"],availability:"AVAILABLE_TO_PLAN",arguments_state:"VALIDATED",required_fields:hints.required_fields,argument_hints:hints,explicit_selector:"route:"+route});
 }
 return out(valid.length?"SCHEMA_CANDIDATES_NEED_SELECTION":"SCHEMA_NO_VALIDATED_CANDIDATES",valid,eligible.length,valid.length,eligible.length);
}
function execRecommend(query,options){
  function out(status,candidates=[],selected=null){return {status,attempted:false,selected,candidates,requires_explicit_execute:true}}
  try{
    if(typeof query!=="string"||!query.trim()||query.trim().length>512||new TextEncoder().encode(query).byteLength>2048)throw Error("intent");
    execFields(options,[],["route_arguments","allow_public","limit","resolve_by_schema","discover_by_schema"]);
    if(Object.hasOwn(options,"route_arguments"))execObject(options.route_arguments);
    if((Object.hasOwn(options,"allow_public")&&typeof options.allow_public!=="boolean")||(Object.hasOwn(options,"resolve_by_schema")&&typeof options.resolve_by_schema!=="boolean")||(Object.hasOwn(options,"discover_by_schema")&&typeof options.discover_by_schema!=="boolean"))throw Error("availability");
    if(options.discover_by_schema&&(!Object.hasOwn(options,"route_arguments")||options.resolve_by_schema))throw Error("schema discovery");
    if(Object.hasOwn(options,"limit")&&(!Number.isSafeInteger(options.limit)||options.limit<1||options.limit>8))throw Error("limit");
    function secret(v,depth=0){if(depth>24)throw Error("depth");if(v&&typeof v==="object"){if(!Array.isArray(v)&&Object.keys(v).some(k=>ROUTE_INTENT_PRIVATE.test(k)))throw Error("secret");Object.values(v).forEach(x=>secret(x,depth+1))}}
    secret(options);
  }catch(e){return out("REFUSED")}
  if(ROUTE_INTENT_DENIED.test(query))return out("OUT_OF_SCOPE");
  if(/\b(?:not|never|avoid|exclude|without|don.t|except|rather than|instead of)\b/i.test(query))return out("AMBIGUOUS");
  const selector=query.trim().match(/^(route|catalog)\s*:([\s\S]*)$/i);
  if(selector){
    if(options.discover_by_schema)return out("REFUSED");
    const mode=selector[1].toLowerCase();let payload=selector[2].trim();if(!payload)return out("REFUSED");
    if(mode==="catalog"){
      if(Object.hasOwn(options,"route_arguments")||options.resolve_by_schema)return out("REFUSED");
      const kinds=new Set(["any","tool","skill","repository","plugin","mcp","ecosystem","model","space","dataset","workflow","adapter","frontier","recipe","plugin_lead"]);
      let kind="any";const colon=payload.indexOf(":");
      if(colon>=0){kind=payload.slice(0,colon).trim().toLowerCase();payload=payload.slice(colon+1).trim()}
      if(!kinds.has(kind)||!payload||Array.from(payload).length>512||/[\x00-\x1f]/.test(payload))return out("REFUSED");
      return {...out("REFERENCE_LOOKUP_REQUIRED"),reference_lookup:{existence_verified:false,execution_binding_verified:false,host_tool:"pocket_to_infinity",host_arguments:{operation:"search",query:payload,kind,limit:options.limit??5},portable_route:"pocket.search",portable_arguments:{query:payload,kind,limit:options.limit??5}}};
    }
    if(/\b(?:and|then|also|or|versus|vs|but)\b/i.test(payload))return out("AMBIGUOUS");
    const route=payload.toLowerCase();if(!/^[a-z][a-z0-9_-]*(?:\.[a-z][a-z0-9_-]*)+$/.test(route))return out("REFUSED");
    if(!Object.hasOwn(EXEC_ROUTE_DESCRIPTIONS,route))return out("NO_MATCH");
    const rec=execRecommend(route,options);rec.candidates=rec.candidates.filter(c=>c.route===route);return rec;
  }
  const ts=routeIntentTerms(query);if(!ts.size)return out("NO_MATCH");
  const exact=query.trim().toLowerCase(),candidates=[],matches=[];
  const namespaces=new Set(Object.keys(EXEC_ROUTE_DESCRIPTIONS).map(n=>n.split(".")[0]));
  const mentioned=new Set((query.toLowerCase().match(/(?<![a-z0-9_.-])[a-z][a-z0-9_-]*(?:\.[a-z][a-z0-9_-]*)+(?![a-z0-9_-])/g)||[]).filter(x=>namespaces.has(x.split(".")[0])&&(Object.hasOwn(EXEC_ROUTE_DESCRIPTIONS,x)||!["com","org","net","io","gov","edu"].includes(x.split(".").at(-1)))));
  if(mentioned.size>1)return out("AMBIGUOUS");
  const explicit=[...mentioned][0];
  if(explicit&&!Object.hasOwn(EXEC_ROUTE_DESCRIPTIONS,explicit))return out("NO_MATCH");
  for(const [route,desc] of Object.entries(EXEC_ROUTE_DESCRIPTIONS)){
    const names=routeIntentTerms(route),dt=routeIntentTerms(desc);
    const common=[...ts].filter(w=>names.has(w)||dt.has(w)).length,matching=[...ts].filter(w=>names.has(w)).length;
    const phrases=(ROUTE_INTENT_ALIASES[route]||[]).filter(p=>routeIntentHas(query,p)).map(routeIntentTerms).sort((a,b)=>b.size-a.size);
    const groups=ROUTE_INTENT_CONCEPTS[route],hits=groups?.map(g=>g.find(p=>routeIntentHas(query,p))),concept=hits?.every(Boolean)?new Set(hits.flatMap(p=>[...routeIntentTerms(p)])):null;
    const alias=phrases[0]?.size??0;if(alias||concept)matches.push([route,new Set([...(alias?phrases[0]:[]),...(concept||[])])]);
    let score,why;
    if(explicit===route){score=100;why=[exact===route?"exact route":"explicit route identifier"]}else if((ROUTE_INTENT_ALIASES[route]||[]).some(p=>routeIntentNorm(query)===routeIntentNorm(p))){score=80;why=["exact intent phrase"]}else if(concept){score=42+concept.size+common;why=["conjunctive local intent anchors"]}else if(alias){score=15+3*alias+3*matching+common;why=["intent phrase"]}else if(common>=2){score=3*matching+common;why=["shared intent terms"]}else continue;
    candidates.push({route,score,reasons:why});
  }
  candidates.sort((a,b)=>b.score-a.score||(a.route<b.route?-1:a.route>b.route?1:0));
  if(!candidates.length){if(options.discover_by_schema&&!explicit&&!/\b(?:then|also|or|versus|vs|but)\b/i.test(query))return execSchemaDiscovery(options,candidates);return out("NO_MATCH");}
  const multi=Object.values(ROUTE_INTENT_CONCEPTS).filter(groups=>groups.every(g=>g.some(p=>routeIntentHas(query,p)))).length>1||matches.some(([r,a],i)=>matches.slice(i+1).some(([s,b])=>s!==r&&![...a].some(x=>b.has(x))));
  const explicitMulti=!!(explicit&&/\b(?:and|then|also|or|versus|vs|but)\b/i.test(query)&&matches.some(([r])=>r!==explicit));
  const hasRef=v=>v!==null&&typeof v==="object"&&(Object.hasOwn(v,"$ref")||Object.values(v).some(hasRef));
  const annotate=r=>{
     const route=r.route,local=!EXEC_EXTERNAL.has(route)&&!Object.hasOwn(UPSTREAM_PINS,route)&&!Object.hasOwn(UNIVERSE_REST,route);
     const availability=local||options.allow_public?"AVAILABLE_TO_PLAN":"PUBLIC_READ_NOT_SELECTED";
     let state="NOT_PROVIDED";
     if(Object.hasOwn(options,"route_arguments")&&availability==="AVAILABLE_TO_PLAN"){if(hasRef(options.route_arguments))state="UNRESOLVED_REFERENCE";else try{execValidate(route,options.route_arguments);state="VALIDATED"}catch{state="INVALID_INPUT"}}
     const hints=routingArgumentHints(ROUTING_CONTRACTS[route],options.route_arguments);
     if(hints){hints.schema_review.validator_state=state;hints.schema_review.disagrees_with_success=state==="VALIDATED"&&hints.schema_review.issues.length>0}
     return {...r,availability,arguments_state:state,required_fields:hints?.required_fields??null,argument_hints:hints};
  };
  const limit=options.limit??5,shown=candidates.slice(0,limit).map(annotate),top=shown[0];
  if(options.resolve_by_schema&&Object.hasOwn(options,"route_arguments")&&!explicit&&!multi&&!/\b(?:and|then|also|or|versus|vs|but)\b/i.test(query)&&!hasRef(options.route_arguments)&&top.score>=8){
    const near=candidates.filter(c=>top.score-c.score<4);
    if(near.length>=2&&near.length<=8&&near.every(c=>!EXEC_EXTERNAL.has(c.route)&&!Object.hasOwn(UPSTREAM_PINS,c.route)&&!Object.hasOwn(UNIVERSE_REST,c.route)&&!c.route.startsWith("pocket.")&&ROUTING_CONTRACTS[c.route]?.closed===true)){
      const valid=near.map(annotate).filter(c=>c.arguments_state==="VALIDATED");
      if(valid.length===1){const winner={...valid[0],reasons:[...valid[0].reasons,"schema disambiguation"]};return out("MATCH_READY",[winner,...shown.filter(r=>r.route!==winner.route)].slice(0,limit),winner.route)}
    }
  }
  if(explicitMulti||candidates[0].score!==100&&(multi||top.score<12||(candidates.length>1&&top.score-candidates[1].score<4))){if(options.discover_by_schema&&!explicit&&!multi&&!/\b(?:then|also|or|versus|vs|but)\b/i.test(query))return execSchemaDiscovery(options,candidates);return out("AMBIGUOUS",shown);}
  if(top.availability!=="AVAILABLE_TO_PLAN")return out("PUBLIC_READ_NOT_SELECTED",shown);
  if(top.arguments_state!=="VALIDATED")return out("NEEDS_INPUT",shown);
  return out("MATCH_READY",shown,top.route);
}
// P05v2 argument hints and explicit intent composition. Reuses existing workflow planner only.

function routingSchemaReview(shape,supplied,isType){
 const issues=[];let visited=0,truncated=false;
 const order=(a,b)=>{const x=Array.from(a,c=>c.codePointAt(0)),y=Array.from(b,c=>c.codePointAt(0));for(let i=0;i<Math.min(x.length,y.length);i++)if(x[i]!==y[i])return x[i]-y[i];return x.length-y.length};
 const esc=k=>String(k).replace(/~/g,"~0").replace(/\//g,"~1"),add=(path,rule)=>{if(issues.length>=24){truncated=true;return}issues.push({path,rule})};
 function walk(s,v,path,depth=0){
  if(!s||!Object.keys(s).length)return;
  if(visited>=256||issues.length>=24||depth>8){truncated=true;return}visited++;
  if(v!==null&&typeof v==="object"&&!Array.isArray(v)&&Object.hasOwn(v,"$ref"))return;
  if(s.types?.length&&!s.types.some(t=>isType(v,t))){add(path,"type");return}
  for(const rule of ["minimum","maximum","exclusiveMinimum","exclusiveMaximum","minItems","maxItems","minLength","maxLength"]){
   if(!Object.hasOwn(s,rule))continue;const n=s[rule];let bad=false;
   if(rule==="minimum")bad=typeof v==="number"&&v<n;
   else if(rule==="maximum")bad=typeof v==="number"&&v>n;
   else if(rule==="exclusiveMinimum")bad=typeof v==="number"&&v<=n;
   else if(rule==="exclusiveMaximum")bad=typeof v==="number"&&v>=n;
   else if(rule==="minItems")bad=Array.isArray(v)&&v.length<n;
   else if(rule==="maxItems")bad=Array.isArray(v)&&v.length>n;
   else if(rule==="minLength")bad=typeof v==="string"&&Array.from(v).length<n;
   else if(rule==="maxLength")bad=typeof v==="string"&&Array.from(v).length>n;
   if(bad)add(path,rule)
  }
  if(v!==null&&typeof v==="object"&&!Array.isArray(v)&&s.properties){
   const props=s.properties;for(const k of s.required??[])if(!Object.hasOwn(v,k))add(path+"/"+esc(k),"required");
   if(s.closed)for(const k of Object.keys(v).filter(k=>!Object.hasOwn(props,k)).sort(order))add(path+"/"+esc(k),"additionalProperties");
   for(const k of Object.keys(v).filter(k=>Object.hasOwn(props,k)).sort(order)){if(visited>=256||issues.length>=24){truncated=true;break}walk(props[k],v[k],path+"/"+esc(k),depth+1)}
  }
  if(Array.isArray(v)&&s.items&&Object.keys(s.items).length)for(let i=0;i<v.length;i++){if(visited>=256||issues.length>=24){truncated=true;break}walk(s.items,v[i],path+"/"+i,depth+1)}
 }
 walk(shape,supplied,"");return {authoritative:false,issues,truncated,visited_nodes:visited}
}

function routingArgumentHints(c,args){
 if(!c)return null;
 const supplied=args&&typeof args==="object"&&!Array.isArray(args)?args:{},keys=Object.keys(supplied),fields=Object.keys(c.fields).sort();
 function isType(v,t){
  if(t==="null")return v===null;
  if(t==="boolean")return typeof v==="boolean";
  if(t==="string")return typeof v==="string";
  if(t==="array")return Array.isArray(v);
  if(t==="object")return v!==null&&typeof v==="object"&&!Array.isArray(v);
  if(t==="number")return typeof v==="number"&&Number.isFinite(v);
  if(t==="integer")return Number.isInteger(v);
  return true;
 }
 const constraints=c.constraints||{},mismatches=[];
 for(const k of keys.filter(k=>Object.hasOwn(constraints,k)).sort()){
  const v=supplied[k],spec=constraints[k];if(!c.fields[k].some(t=>isType(v,t)))continue;
  for(const rule of Object.keys(spec).sort()){
   const bound=spec[rule];let bad=false;
   if(rule==="minimum")bad=typeof v==="number"&&v<bound;
   else if(rule==="maximum")bad=typeof v==="number"&&v>bound;
   else if(rule==="enum")bad=!bound.includes(v);
   else if(rule==="minItems")bad=Array.isArray(v)&&v.length<bound;
   else if(rule==="maxItems")bad=Array.isArray(v)&&v.length>bound;
   else if(rule==="minLength")bad=typeof v==="string"&&Array.from(v).length<bound;
   else if(rule==="maxLength")bad=typeof v==="string"&&Array.from(v).length>bound;
   else if(rule==="nonblank")bad=typeof v==="string"&&!v.trim();
   else continue;
   if(bad)mismatches.push({field:k,rule});
  }
 }
 return {source:c.source,required_fields:c.required,fields:fields.map(k=>({name:k,types:c.fields[k],required:c.required.includes(k),constraints:constraints[k]||{}})),
  constraint_mismatches:mismatches,
  schema_review:args&&typeof args==="object"&&!Array.isArray(args)?routingSchemaReview(c.review_shape||{},supplied,isType):{authoritative:false,issues:[],truncated:false,visited_nodes:0},
  missing_required:c.required.filter(k=>!Object.hasOwn(supplied,k)).sort(),
  unexpected_fields:c.closed?keys.filter(k=>!Object.hasOwn(c.fields,k)).sort():[],
  type_mismatches:keys.filter(k=>Object.hasOwn(c.fields,k)&&c.fields[k].length&&!c.fields[k].some(t=>isType(supplied[k],t))).sort()};
}
const TASK_RECIPES=__TASK_RECIPES__;
async function execTaskRecipePlan(query,options,data,request,env,fetcher){
 const summary=id=>{const r=TASK_RECIPES[id];return {id,title:r.title,description:r.description,inputs:r.inputs,routes:r.steps.map(s=>s.route),output_names:r.outputs.map(x=>x.name)}};
 const out=(status,candidates=[],recipe_id=null,missing_fields=[],invalid_fields=[],steps=[],controls=null,plan=null)=>({status,attempted:false,requires_explicit_execute:true,recipe_id,recipe_candidates:candidates.map(summary),missing_fields,invalid_fields,steps,controls,plan,scope:"REVIEWED_LOCAL_TEMPLATE_ONLY"});
 try{
  execFields(options,["task_recipe"]);
  if(typeof query!=="string"||!query.trim()||query.trim().length>512||new TextEncoder().encode(query).byteLength>2048)throw Error("intent");
  function secret(v,depth=0){if(depth>24)throw Error("depth");if(v&&typeof v==="object"){if(!Array.isArray(v)&&Object.keys(v).some(k=>ROUTE_INTENT_PRIVATE.test(k)))throw Error("secret");Object.values(v).forEach(x=>secret(x,depth+1))}}
  secret(options);
 }catch{return out("REFUSED")}
 if(ROUTE_INTENT_DENIED.test(query))return out("OUT_OF_SCOPE");
 if(/\b(?:not|never|avoid|exclude|without|don.t|except|rather than|instead of)\b/i.test(query))return out("AMBIGUOUS");
 if(/^(route|catalog)\s*:/i.test(query.trim()))return out("REFUSED");
 const spec=options.task_recipe,injection=v=>v!==null&&typeof v==="object"&&(Object.hasOwn(v,"$ref")||Object.hasOwn(v,"$input")||Object.values(v).some(injection));
 try{execFields(spec,["inputs"],["recipe_id"]);execObject(spec.inputs);if(injection(spec.inputs))throw Error("injection")}catch{return out("TASK_RECIPE_REFUSED")}
 const inputs=spec.inputs;let rid=spec.recipe_id;
 if(Object.hasOwn(spec,"recipe_id")&&(typeof rid!=="string"||!Object.hasOwn(TASK_RECIPES,rid)))return out("TASK_RECIPE_NO_MATCH");
 if(!Object.hasOwn(spec,"recipe_id")){
  const matches=Object.entries(TASK_RECIPES).filter(([k,r])=>r.anchors.every(g=>g.some(p=>routeIntentHas(query,p)))).map(x=>x[0]);
  if(matches.length>1||matches.length&&/\b(?:or|versus|vs|but)\b/i.test(query))return out("TASK_RECIPE_AMBIGUOUS",matches);
  if(!matches.length)return out("TASK_RECIPE_NO_MATCH",Object.keys(TASK_RECIPES).sort());
  rid=matches[0];
 }
 const r=TASK_RECIPES[rid],expected=r.inputs,keys=Object.keys(inputs);
 async function repair(boundSteps=null){
  const input_bindings=[],step_checks=[];
  const hasref=v=>v!==null&&typeof v==="object"&&(Object.hasOwn(v,"$ref")||Object.values(v).some(hasref));
  for(const t of r.steps){
   const route=t.route;if(!Object.hasOwn(EXEC_ROUTE_DESCRIPTIONS,route)||EXEC_EXTERNAL.has(route)||Object.hasOwn(UPSTREAM_PINS,route)||Object.hasOwn(UNIVERSE_REST,route)||route.startsWith("pocket."))continue;
   const c=ROUTING_CONTRACTS[route];if(!c)continue;const shape=c.review_shape||{},args=t.arguments,direct=[];
   if(Object.keys(args).length===1&&Object.hasOwn(args,"$input"))direct.push([args.$input,"",shape]);
   else for(const[k,v]of Object.entries(args))if(v!==null&&typeof v==="object"&&!Array.isArray(v)&&Object.keys(v).length===1&&Object.hasOwn(v,"$input"))direct.push([v.$input,"/"+k,shape.properties?.[k]||{}]);
   for(const[name,path,review]of direct)input_bindings.push({input:name,step:t.id,route,argument_path:path,review_shape:review,source:c.source});
   if(boundSteps){const bound=boundSteps.find(x=>x.id===t.id);
    if(!hasref(bound.arguments)){
     let status="LITERAL_VALIDATED";try{execValidate(route,bound.arguments)}catch{status="LITERAL_REFUSED"}
     const h=routingArgumentHints(c,bound.arguments);step_checks.push({step:t.id,route,status,review_issues:h.schema_review.issues,review_truncated:h.schema_review.truncated});
    }else step_checks.push({step:t.id,route,status:"DERIVED_NOT_EXECUTED",review_issues:[],review_truncated:false});
   }
  }
  return {validation:"INPUT_REPAIR_ADVISORY_ONLY",input_bindings,step_checks,authoritative:false};
 }
 const missing=Object.keys(expected).filter(k=>!Object.hasOwn(inputs,k)).sort(),invalid=keys.filter(k=>!Object.hasOwn(expected,k)).sort();
 const correct=(v,t)=>t==="number"&&typeof v==="number"&&Number.isFinite(v)||t==="boolean"&&typeof v==="boolean"||t==="integer"&&Number.isSafeInteger(v)||t==="string"&&typeof v==="string"||t==="object"&&v!==null&&typeof v==="object"&&!Array.isArray(v)||t==="array"&&Array.isArray(v)||t==="object|null"&&(v===null||typeof v==="object"&&!Array.isArray(v));
 invalid.push(...keys.filter(k=>Object.hasOwn(expected,k)&&!correct(inputs[k],expected[k])).sort());
 if(missing.length||invalid.length)return out("TASK_RECIPE_NEEDS_INPUT",[rid],rid,missing,invalid,[],null,await repair());
 function bind(v){if(v!==null&&typeof v==="object"){if(Array.isArray(v))return v.map(bind);if(Object.keys(v).length===1&&Object.hasOwn(v,"$input"))return inputs[v.$input];return Object.fromEntries(Object.entries(v).map(([k,x])=>[k,bind(x)]))}return v}
 const steps=bind(r.steps),controls={outputs:r.outputs};
 if(steps.some(s=>!Object.hasOwn(EXEC_ROUTE_DESCRIPTIONS,s.route)||EXEC_EXTERNAL.has(s.route)||Object.hasOwn(UPSTREAM_PINS,s.route)||Object.hasOwn(UNIVERSE_REST,s.route)||s.route.startsWith("pocket.")))return out("TASK_RECIPE_UNAVAILABLE",[rid],rid);
 const p=await execWorkflow(steps,"plan",data,request,env,fetcher,controls);
 if(p.status!=="WORKFLOW_PLANNED"||p.attempted!==false)return out("TASK_RECIPE_PLAN_REFUSED",[rid],rid,[],[],[],null,await repair(steps));
 return out("TASK_RECIPE_PLANNED",[rid],rid,[],[],steps,controls,{order:p.order,levels:p.levels,dependencies:p.dependencies,output_plan:p.output_plan,validation:"STRUCTURAL_PLAN_ONLY; execute explicitly; derived values validated on execution"});
}

async function execRecommendRequest(query,options,data,request,env,fetcher){
 if(options&&Object.hasOwn(options,"task_recipe"))return execTaskRecipePlan(query,options,data,request,env,fetcher);
 if(!options||!Object.hasOwn(options,"workflow_intents"))return execRecommend(query,options);
 const out=(status,diagnostics=[],steps=[],plan=null)=>({status,attempted:false,requires_explicit_execute:true,diagnostics,steps,plan});
 try{
  execFields(options,["workflow_intents"],["allow_public","limit","resolve_by_schema"]);
  if((Object.hasOwn(options,"allow_public")&&typeof options.allow_public!=="boolean")||(Object.hasOwn(options,"resolve_by_schema")&&typeof options.resolve_by_schema!=="boolean"))throw Error("public");
  if(Object.hasOwn(options,"limit")&&(!Number.isSafeInteger(options.limit)||options.limit<1||options.limit>8))throw Error("limit");
  function secret(v,depth=0){if(depth>24)throw Error("depth");if(v&&typeof v==="object"){if(!Array.isArray(v)&&Object.keys(v).some(k=>ROUTE_INTENT_PRIVATE.test(k)))throw Error("secret");Object.values(v).forEach(x=>secret(x,depth+1))}}
  secret(options);
  if(typeof query!=="string"||!query.trim()||query.trim().length>512||new TextEncoder().encode(query).byteLength>2048)throw Error("intent");
 }catch{return out("REFUSED")}
 if(ROUTE_INTENT_DENIED.test(query))return out("OUT_OF_SCOPE");
 if(/\b(?:not|never|avoid|exclude|without|don.t|except|rather than|instead of)\b/i.test(query))return out("AMBIGUOUS");
 if(/^(route|catalog)\s*:/i.test(query.trim()))return out("REFUSED");
 const entries=options.workflow_intents;
 if(!Array.isArray(entries)||entries.length<1||entries.length>12)return out("REFUSED");
 const seen=new Set(),diagnostics=[],steps=[];
 const hasRef=v=>v!==null&&typeof v==="object"&&(Object.hasOwn(v,"$ref")||Object.values(v).some(hasRef));
 for(const item of entries){
  if(!item||typeof item!=="object"||Array.isArray(item)||Object.keys(item).sort().join(",")!=="arguments,id,intent"||typeof item.id!=="string"||!/^[A-Za-z][A-Za-z0-9_-]{0,31}$/.test(item.id)||seen.has(item.id)||typeof item.intent!=="string"||!item.arguments||typeof item.arguments!=="object"||Array.isArray(item.arguments))return out("REFUSED");
  seen.add(item.id);
  const args=item.arguments,derived=hasRef(args),opt={allow_public:options.allow_public??false,limit:options.limit??5};
  if(!derived){opt.route_arguments=args;opt.resolve_by_schema=options.resolve_by_schema??false;}
  const rec=execRecommend(item.intent,opt);let route=rec.selected,state=rec.status,literalConstraints=[];
  if(derived&&state==="NEEDS_INPUT"){
   const proposed=rec.candidates[0].route,c=ROUTING_CONTRACTS[proposed],h=routingArgumentHints(c,args);
   literalConstraints=h?.constraint_mismatches||[];
   const local=!EXEC_EXTERNAL.has(proposed)&&!Object.hasOwn(UPSTREAM_PINS,proposed)&&!Object.hasOwn(UNIVERSE_REST,proposed)&&!proposed.startsWith("pocket.");
   if(!local)state="DERIVED_PUBLIC_REFUSED";
   else if(!h||h.missing_required.length||h.unexpected_fields.length||h.type_mismatches.some(k=>!hasRef(args[k]))||h.constraint_mismatches.length)state="NEEDS_INPUT";
   else{route=proposed;state="DEFERRED_REFERENCE_VALIDATION"}
  }
  diagnostics.push({id:item.id,status:state,selected:route??null,arguments_state:derived&&route?"DEFERRED_TO_EXECUTION":rec.candidates?.[0]?.arguments_state??null,...(literalConstraints.length?{constraint_mismatches:literalConstraints}:{})});
  if(route)steps.push({id:item.id,route,arguments:args});
 }
 if(steps.length!==entries.length)return out("INTENT_WORKFLOW_NEEDS_INPUT",diagnostics);
 const plan=await execWorkflow(steps,"plan",data,request,env,fetcher);
 if(plan.status!=="WORKFLOW_PLANNED"||plan.attempted!==false)return out("INTENT_WORKFLOW_REFUSED",diagnostics);
 return out("INTENT_WORKFLOW_PLANNED",diagnostics,steps,{order:plan.order,dependencies:plan.dependencies,validation:"STRUCTURAL_PLAN_ONLY; references and provider results are checked at explicit execution"});
}
