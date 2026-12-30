// Declarative, reviewed public REST endpoint registry. Fixed origins and GET routes only.
const UNIVERSE_REST = __UNIVERSE_REST_JSON__;
for(const [route,p] of Object.entries(UNIVERSE_REST)){EXEC_ROUTE_DESCRIPTIONS[route]=p.description||("Public data operation "+route+" at "+new URL(p.origin).hostname);EXEC_EXTERNAL.add(route);}
const REST_ORIGINS=new Map();let restActive=0;
function rorIDValid(value){
 if(typeof value!=="string"||!/^0[0-9a-hj-km-np-tv-z]{6}[0-9]{2}$/.test(value))return false;
 const alphabet="0123456789abcdefghjkmnpqrstvwxyz";let n=0;
 for(const c of value.slice(0,7))n=n*32+alphabet.indexOf(c);
 return Number(value.slice(-2))===98-(n*100)%97;
}
function universeRestValidate(route,args){
 const s=UNIVERSE_REST[route],required=Object.keys(s.fields).filter(k=>!Object.hasOwn(s.fields[k],"default")),a=execFields(args,required,Object.keys(s.fields).filter(k=>!required.includes(k))),out={};
 for(const [k,f] of Object.entries(s.fields)){
  const v=Object.hasOwn(a,k)?a[k]:f.default;
  if(f.type==="integer"){if(!Number.isSafeInteger(v)||v<f.min||v>f.max)throw new ExecRefused("Invalid bounded integer");out[k]=v;}
  else if(f.type==="string"){const t=execText(v,f.max);if(f.pattern&&!new RegExp("^(?:"+f.pattern+")$").test(t))throw new ExecRefused("Invalid public query identifier");if(t==="."||t===".."||t.split("/").some(x=>x==="."||x===".."))throw new ExecRefused("Invalid path component");out[k]=t;}
  else throw new ExecRefused("Unsupported reviewed field");
 }
 if(route==="crossref.journal"){const d=out.issn.replace("-",""),check=d.at(-1)==="X"?10:Number(d.at(-1));if(([...d.slice(0,7)].reduce((s,v,i)=>s+Number(v)*(8-i),0)+check)%11)throw new ExecRefused("Invalid ISSN checksum")}
 if(route==="ror.organization"&&!rorIDValid(out.id))throw new ExecRefused("Invalid ROR checksum");
 if(route==="bankcanada.series_historical"){const start=bankDate(out.start),end=bankDate(out.end);if(start===null||end===null||end<start||end-start>13*86400000)throw new ExecRefused("Invalid bounded history date range");}
 if(route==="statcan.changed_tables"&&bankDate(out.date)===null)throw new ExecRefused("Invalid calendar date");
 return out;
}
function hackernewsResponse(route,args,val){
 if(!route.startsWith("hackernews."))return val;
 const require=ok=>{if(!ok)throw new ExecProviderError("Incomplete or mismatched Hacker News public metadata")};
 const id=x=>Number.isSafeInteger(x)&&x>=1&&x<=1000000000;
 if(route==="hackernews.feed_ids"){
  const max=["askstories","showstories","jobstories"].includes(args.feed)?200:500;
  require(Array.isArray(val)&&val.length<=max&&val.every(id)&&new Set(val).size===val.length);
  return {items:val.map((n,i)=>({id:n,feed:args.feed,rank:i+1}))};
 }
 require(val&&typeof val==="object"&&!Array.isArray(val)&&id(val.id)&&val.id===args.id&&["story","job"].includes(val.type)&&typeof val.title==="string"&&val.title.trim().length>0&&[...val.title].length<=300&&Number.isSafeInteger(val.time)&&val.time>0&&val.time<=4102444800);
 require((!Object.hasOwn(val,"dead")||val.dead===false)&&(!Object.hasOwn(val,"deleted")||val.deleted===false));
 const item={id:val.id,type:val.type,title:val.title,time:val.time,discussion_url:"https://news.ycombinator.com/item?id="+val.id};
 for(const c of ["score","descendants"])if(Object.hasOwn(val,c)){require(Number.isSafeInteger(val[c])&&val[c]>=0);item[c]=val[c]}
 return {item};
}
function statcanResponse(route,args,val){
 if(!route.startsWith("statcan."))return val;
 const require=ok=>{if(!ok)throw new ExecProviderError("Incomplete or mismatched Statistics Canada metadata")};
 require(val&&val.status==="SUCCESS"&&Object.hasOwn(val,"object"));
 if(route==="statcan.table_csv_locator"){
  const language=args.language==="en"?"eng":"fra",expected="https://www150.statcan.gc.ca/n1/tbl/csv/"+args.product_id+"-"+language+".zip";
  require(val.object===expected);return {object:{productId:args.product_id,language:args.language,download_url:val.object}};
 }
 if(route==="statcan.changed_tables"){
  let rr=val.object;if(Array.isArray(rr)&&rr.length===1&&Array.isArray(rr[0]))rr=rr[0];
  require(Array.isArray(rr));for(const r of rr){require(r&&r.responseStatusCode===0&&Number.isSafeInteger(r.productId)&&r.productId>=10000000&&r.productId<=99999999&&typeof r.releaseTime==="string"&&r.releaseTime.slice(0,10)===args.date&&/^\d{4}-\d{2}-\d{2}T(?:[01][0-9]|2[0-3]):[0-5][0-9]$/.test(r.releaseTime));}
  return {object:rr};
 }
 throw new ExecProviderError("Unknown Statistics Canada operation");
}
function bankDate(x){if(typeof x!=="string"||!/^\d{4}-\d{2}-\d{2}$/.test(x)||x<"1900-01-01"||x>"2099-12-31")return null;const n=Date.parse(x+"T00:00:00Z");return Number.isFinite(n)&&new Date(n).toISOString().slice(0,10)===x?n:null;}
function bankCanadaResponse(route,args,val){
 const text=x=>typeof x==="string"&&x.trim().length>0&&x.length<=4000;
 const require=ok=>{if(!ok)throw new ExecProviderError("Incomplete or mismatched Bank of Canada source metadata")};
 if(route==="bankcanada.series_metadata"){
  const r=val?.seriesDetails;require(r&&r.name===args.series&&text(r.label)&&text(r.description));return val;
 }
 if(route!=="bankcanada.series_historical")return val;
 const detail=val?.seriesDetail?.[args.series],rr=val?.observations;
 require(detail&&text(detail.label)&&text(detail.description)&&Array.isArray(rr)&&rr.length<=14);
 const seen=new Set(),out=[];
 for(const r of rr){const d=r?.d,v=r?.[args.series];require(bankDate(d)!==null&&d>=args.start&&d<=args.end&&!seen.has(d)&&v&&Object.hasOwn(v,"v")&&(v.v===null||typeof v.v==="string"&&v.v.length<=80&&/^-?(?:[0-9]+)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?$/.test(v.v)&&Number.isFinite(Number(v.v))));seen.add(d);out.push({date:d,series:args.series,source_value:v.v,label:detail.label,description:detail.description});}
 return {observations:out};
}
function universeGet(v,path){
 for(const p of path.split(".")){if(!p)continue;if(!v||typeof v!=="object"||!Object.hasOwn(v,p))return undefined;v=v[p];}
 return v;
}
function universeProject(row,pick){
 if(!row||typeof row!=="object"||Array.isArray(row))throw new ExecProviderError("Unexpected public record");
 if(!pick.length){const entries=Object.entries(row);if(entries.length>100||entries.some(([k,v])=>k.length>100||typeof v!=="string"||v.length>100))throw new ExecProviderError("Unexpected public tag data");return Object.fromEntries(entries);}
 const out={};for(const field of pick){const v=universeGet(row,field);if(v!==undefined)out[field]=v;}if(!Object.keys(out).length)throw new ExecProviderError("Public data record lacks expected fields");return out;
}
function crossrefIdentity(route,args,result){
 const check=ok=>{if(!ok)throw new ExecProviderError("Unexpected Crossref requested identity")};
 if(["crossref.work","crossref.agency","datacite.doi"].includes(route)){
  const doi=route==="datacite.doi"?result.doi:result.DOI;
  const format=route==="datacite.doi"?/^10\.[0-9]{4,9}\/[A-Za-z0-9._-]{1,120}$/:/^10\.[0-9]{4,9}\/[A-Za-z0-9._;()/:+%-]+$/;
  if(typeof doi!=="string"||doi.includes("\n")||doi.includes("\r")||!format.test(doi)||doi.toLowerCase()!==args.doi.toLowerCase())throw new ExecProviderError("Unexpected requested DOI identity");
  if(route==="crossref.agency"){const a=result.agency;if(!a||typeof a!=="object"||Array.isArray(a)||!["id","label"].every(k=>typeof a[k]==="string"&&!!a[k].trim()))throw new ExecProviderError("Incomplete DOI registration agency metadata");}
 }
 else if(route==="crossref.member"){
  const id=result.id,valid=(Number.isSafeInteger(id)&&id>=1&&id<=999999999999)||(typeof id==="string"&&/^[0-9]{1,12}$/.test(id)&&!/[\r\n]/.test(id)&&Number(id)>0);
  check(valid&&Number(id)===Number(args.id)&&typeof result["primary-name"]==="string"&&!!result["primary-name"].trim());
 }
 else if(route==="crossref.funder")check(String(result.id)===args.id&&result.uri==="https://doi.org/10.13039/"+args.id);
 else if(route==="crossref.journal")check(Array.isArray(result.ISSN)&&result.ISSN.includes(args.issn));
 else if(route==="crossref.prefix")check([args.prefix,"https://id.crossref.org/prefix/"+args.prefix,"http://id.crossref.org/prefix/"+args.prefix].includes(result.prefix));
 else if(route==="crossref.funder_works")for(const row of result)check(typeof row.DOI==="string"&&/^10\.[0-9]{4,9}\/[A-Za-z0-9._;()/:+%-]+$/.test(row.DOI)&&Array.isArray(row.funder)&&row.funder.some(f=>f&&typeof f==="object"&&f.DOI==="10.13039/"+args.id));
 else if(route==="ror.organization"||route==="ror.search"){
  const seen=new Set();for(const row of Array.isArray(result)?result:[result]){
   const id=row.id,status=row.status;
   if(typeof id!=="string"||!id.startsWith("https://ror.org/")||!rorIDValid(id.slice(16))||seen.has(id)||!["active","inactive","withdrawn"].includes(status)||!Array.isArray(row.names)||!row.names.length)throw new ExecProviderError("Unexpected ROR metadata identity");
   if(route==="ror.organization"&&id!=="https://ror.org/"+args.id||route==="ror.search"&&status!=="active")throw new ExecProviderError("Unexpected ROR requested identity or status");
   seen.add(id);
  }
 }
 return result;
}
function worldbankMetadata(route,args,result){
 const check=ok=>{if(!ok)throw new ExecProviderError("Incomplete or mismatched World Bank source metadata")};
 if(route==="worldbank.country"){
  const requested=args.country.toUpperCase(),seen=new Set();
  check(Array.isArray(result)&&result.length>0&&(requested==="ALL"||result.length===1));
  for(const r of result){const id=r.id,iso=r.iso2Code;
   check(typeof id==="string"&&id.length===3&&/^[A-Za-z0-9]{3}$/.test(id)&&typeof iso==="string"&&iso.length===2&&/^[A-Za-z0-9]{2}$/.test(iso));
   check(typeof r.name==="string"&&!!r.name.trim()&&!seen.has(id.toUpperCase()));
   check(requested==="ALL"||requested===(requested.length===2?iso:id).toUpperCase());seen.add(id.toUpperCase());
  }
 }
 else if(route==="worldbank.indicator")for(const row of result)check(row.id===args.indicator&&typeof row.name==="string"&&!!row.name.trim());
 else if(route==="worldbank.series"){
  const requested=args.country.toUpperCase();
  for(const row of result){
   const i=row.indicator,c=row.country;check(i&&typeof i==="object"&&!Array.isArray(i)&&i.id===args.indicator);
   check(c&&typeof c==="object"&&!Array.isArray(c)&&typeof c.id==="string"&&!!c.id.trim());
   const code=c.id.toUpperCase(),iso=row.countryiso3code;
   check(requested==="ALL"||requested.length===2&&code===requested||requested.length===3&&(code===requested||typeof iso==="string"&&iso.toUpperCase()===requested));
   check(typeof row.date==="string"&&!!row.date.trim());
   check(Object.hasOwn(row,"value")&&(row.value===null||typeof row.value==="number"&&Number.isFinite(row.value)));
  }
 }
 else if(route==="gbif.dataset_metadata"){
  const publisher=result.publishingOrganizationKey;
  if(result.key!==args.key||typeof publisher!=="string"||!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(publisher)||["title","type"].some(k=>typeof result[k]!=="string"||!result[k].trim()))throw new ExecProviderError("Unexpected GBIF dataset registry identity");
 }
 else if(route==="openlibrary.work_editions"){
  const seen=new Set();
  for(const r of result){
   if(typeof r.key!=="string"||!/^\/books\/OL[1-9][0-9]{0,13}M$/.test(r.key)||seen.has(r.key)||typeof r.title!=="string"||!r.title.trim()||!Array.isArray(r.works)||!r.works.length||r.works.some(w=>!w||typeof w.key!=="string"||!/^\/works\/OL[1-9][0-9]{0,13}W$/.test(w.key))||!r.works.some(w=>w.key==="/works/"+args.id))throw new ExecProviderError("Unexpected Open Library edition or linked work identity");
   seen.add(r.key);
  }
 }
 else if(route==="openlibrary.author"){
  if(result.key!=="/authors/"+args.id||typeof result.name!=="string"||!result.name.trim())throw new ExecProviderError("Unexpected Open Library author identity");
 }
 else if(route==="openlibrary.work"||route==="openlibrary.edition"){
  const path=route==="openlibrary.work"?"/works/":"/books/";
  if(result.key!==path+args.id||typeof result.title!=="string"||!result.title)throw new ExecProviderError("Unexpected Open Library requested identity");
  if(route==="openlibrary.edition"&&(!Array.isArray(result.works)||!result.works.length||result.works.some(w=>!w||typeof w.key!=="string"||!/^\/works\/OL[1-9][0-9]{0,13}W$/.test(w.key))))throw new ExecProviderError("Unexpected Open Library linked work identity");
 }
 return result;
}
function clinicaltrialsIdentity(route,args,result){
 if(route==="clinicaltrials.study"){
  const id=result["protocolSection.identificationModule.nctId"],title=result["protocolSection.identificationModule.briefTitle"];
  if(typeof id!=="string"||id!==args.nct_id||typeof title!=="string"||!title.trim())throw new ExecProviderError("Incomplete or mismatched ClinicalTrials.gov registration metadata");
 }return result;
}
function govukMetadata(route,args,result){
 if(route==="govuk.content_metadata"&&(result.base_path!=="/"+args.slug||["title","document_type"].some(k=>typeof result[k]!=="string"||!result[k].trim())))throw new ExecProviderError("Incomplete or mismatched GOV.UK page metadata");
 return result;
}
function nhtsaMetadata(route,args,result){
 const require=ok=>{if(!ok)throw new ExecProviderError("Incomplete or mismatched NHTSA public metadata")};
 const text=x=>typeof x==="string"&&!!x.trim(),positive=x=>Number.isSafeInteger(x)&&x>0;
 if(route==="nhtsa_vpic.make_types")for(const r of result)require(positive(r.VehicleTypeId)&&text(r.VehicleTypeName));
 else if(route==="nhtsa_vpic.make_year_models")for(const r of result)require(Number.isSafeInteger(r.Make_ID)&&r.Make_ID===args.make_id&&text(r.Make_Name)&&positive(r.Model_ID)&&text(r.Model_Name));
 else if(route==="nhtsa.recall_vehicle_metadata"||route==="nhtsa.recall_campaign_metadata")for(const r of result){
  require(text(r.NHTSACampaignNumber)&&/^[0-9]{2}[A-Z][0-9]{6}$/.test(r.NHTSACampaignNumber)&&["Manufacturer","ReportReceivedDate","Component","Make","Model"].every(k=>text(r[k]))&&(Number.isSafeInteger(r.ModelYear)||typeof r.ModelYear==="string"&&/^[0-9]{4}$/.test(r.ModelYear)));
  if(route==="nhtsa.recall_vehicle_metadata")require(r.Make.toLowerCase()===args.make.toLowerCase()&&r.Model.toLowerCase()===args.model.toLowerCase()&&String(r.ModelYear)===String(args.year));
  else require(r.NHTSACampaignNumber===args.campaign);
 }
 return result;
}
function nwsMetadata(route,args,result,raw){
 const check=ok=>{if(!ok)throw new ExecProviderError("Incomplete or mismatched NWS forecast zone metadata")};
 if(route==="nws.zone_metadata"){
  check(result.id===args.zone&&result.type==="forecast"&&typeof result.name==="string"&&!!result.name.trim());
 }else if(route==="nws.zone_forecast"){
  const props=raw?.properties;
  if(props&&Object.hasOwn(props,"zone"))check(props.zone==="https://api.weather.gov/zones/forecast/"+args.zone);
  check(result.length>0);const seen=new Set();
  for(const row of result){check(Number.isSafeInteger(row.number)&&row.number>0&&!seen.has(row.number));check(["name","detailedForecast"].every(k=>typeof row[k]==="string"&&!!row[k].trim()));seen.add(row.number)}
 }
 return result;
}
function zenodoMetadata(route,args,result){
 if(route==="zenodo.record"&&(!Number.isSafeInteger(result.id)||result.id!==args.id||typeof result["metadata.title"]!=="string"||!result["metadata.title"].trim()))throw new ExecProviderError("Incomplete or mismatched Zenodo record metadata");
 return result;
}
function rubygemsIdentity(route,args,result){
 if(!["rubygems.package","rubygems.version","rubygems.latest"].includes(route))return result;
 const version=result.version;if(typeof version!=="string"||!/^[A-Za-z0-9_.+-]{1,60}$(?![\s\S])/.test(version))throw new ExecProviderError("Incomplete RubyGems version metadata");
 if(route!=="rubygems.latest"&&result.name!==args.name)throw new ExecProviderError("Unexpected RubyGems package identity");
 if(route==="rubygems.version"&&version!==args.version)throw new ExecProviderError("Unexpected RubyGems version identity");
 return result;
}
function gitlabMetadata(route,args,result){
 if(route==="gitlab.project"){
  const id=result.id,path=result.path_with_namespace,name=result.name,requested=args.id;
  if(!Number.isSafeInteger(id)||id<=0||typeof path!=="string"||!path.trim()||typeof name!=="string"||!name.trim()||(/^[0-9]+$/.test(requested)?String(id)!==requested.replace(/^0+(?=[0-9])/,""):path.toLowerCase()!==requested.toLowerCase()))throw new ExecProviderError("Incomplete or mismatched GitLab project metadata");
 }else if(route==="gitlab.branch"){
  const commit=result["commit.id"];
  if(result.name!==args.branch||typeof commit!=="string"||!/^(?:[0-9a-fA-F]{40}|[0-9a-fA-F]{64})$/.test(commit))throw new ExecProviderError("Incomplete or mismatched GitLab branch metadata");
 }
 return result;
}
function reviewedJsonMediaType(value,required=null){
 if(typeof value!=="string")return false;const mime=value.split(";",1)[0].trim().toLowerCase();return required!==null?mime===required:mime==="application/json"||/^application\/[a-z0-9!#$&^_.+-]+\+json$/.test(mime);
}
function cancelUnusedRestResponse(r){
 // Response headers may be rejected before a reader is acquired. Do not drain
 // the body or wait on an untrusted cancellation promise.
 if(r?.body&&!r.bodyUsed&&!r.body.locked)try{void Promise.resolve(r.body.cancel()).catch(()=>{})}catch{}
}
async function universeRestCall(route,args,fetcher){
 const s=UNIVERSE_REST[route],host=new URL(s.origin).hostname;let state=REST_ORIGINS.get(host);
 if(!state){state={busy:false,until:0};REST_ORIGINS.set(host,state);}
 if(state.busy||restActive>=3||state.until>Date.now())throw new ExecProviderError("Public endpoint busy or cooling down",false);
 state.busy=true;restActive++;
 const fdaStream=route==="openfda.drug_label_metadata",npmStream=route==="npm.release_index",topLevel=route==="pypi.index"||npmStream,streamRoute=fdaStream||topLevel||route==="pypi.project"||route==="pypi.version",deadline=Date.now()+(streamRoute?30000:18000);
 const ctrl=new AbortController(),timer=setTimeout(()=>ctrl.abort(),streamRoute?30000:18000);let r;
 try{
  const path=s.path.replace(/\{([a-z_]+)\}/g,(_,k)=>encodeURIComponent(args[k]));
  const u=new URL(s.origin+path);
  for(const [k,v] of Object.entries(s.query))u.searchParams.set(k,v.startsWith("$")?String(args[v.slice(1)]):v);
  if(u.origin!==s.origin||u.protocol!=="https:"||u.username||u.password||u.hash)throw new ExecRefused("Invalid reviewed data origin");
  try{r=await fetcher(u.href,{method:"GET",headers:{Accept:s.accept,"User-Agent":"Pocket-Public-Read/0.9"},redirect:"error",signal:ctrl.signal})}catch{throw new ExecProviderError("Public data transport failed; no retry")}
  if(r.status===429){const a=Number(r.headers.get("retry-after"));state.until=Date.now()+Math.min(Math.max(Number.isFinite(a)&&a>0?a:60,30),600)*1000;throw new ExecProviderError("Public endpoint rate limited; no retry")}
  if(r.status!==200)throw new ExecProviderError("Public endpoint HTTP "+r.status);
  if(!reviewedJsonMediaType(r.headers.get("content-type"))) throw new ExecProviderError("Public endpoint returned non-JSON");
  let val;try{
   if(fdaStream){
    if(s.pointer!=="/results"||s.kind!=="list"||!s.pick.length)throw new ExecProviderError("Reviewed FDA projection contract changed");
    const projected=await readPyPIInfo(r,s.pick,{deadline,maxRetained:EXEC_MAX,listLimit:args.limit});val={results:projected.result};
   }else if(npmStream){
    if(s.pointer!==""||s.kind!=="object"||[...new Set(s.pick)].sort().join(",")!=="dist-tags,modified,name,versions"||s.accept!=="application/vnd.npm.install-v1+json")throw new ExecProviderError("Reviewed npm index contract changed");
    if(!reviewedJsonMediaType(r.headers.get("content-type"),"application/vnd.npm.install-v1+json"))throw new ExecProviderError("Expected abbreviated npm metadata");
    const projected=await readPyPIInfo(r,s.pick,{deadline,maxRetained:EXEC_MAX,npmIndex:true});val=projected.result;
   }else if(streamRoute){
    if(s.pointer!==(topLevel?"":"/info")||s.kind!=="object"||!s.pick.length||s.pick.some(k=>k.includes(".")))throw new ExecProviderError("Reviewed PyPI projection contract changed");
    const projected=await readPyPIInfo(r,s.pick,{deadline,maxRetained:EXEC_MAX,topLevel});val=topLevel?projected.result:{info:projected.result};
   }else val=strictProviderJSON(await readReviewedRestJSON(r,deadline,EXEC_MAX));
  }catch(e){throw new ExecProviderError(e instanceof PyPIProjectionError||e instanceof ExecProviderError?e.message:"Public endpoint response invalid or too large")}
  val=hackernewsResponse(route,args,statcanResponse(route,args,bankCanadaResponse(route,args,val)));
  let b;try{b=s.pointer?execPointer(val,s.pointer):val;}catch{throw new ExecProviderError("Public response path missing")}
  let result;
  if(s.kind==="list"){if(!Array.isArray(b))throw new ExecProviderError("Public records absent");result=b.slice(0,Math.min(args.limit??20,20)).map(x=>universeProject(x,s.pick));}
  else{
   if(npmStream){try{b=npmIndexResult(b)}catch(e){throw new ExecProviderError(e.message)}if(b.name!==args.package)throw new ExecProviderError("Unexpected npm package identity")}
   result=universeProject(b,s.pick);
  }
  result=gitlabMetadata(route,args,zenodoMetadata(route,args,nwsMetadata(route,args,nhtsaMetadata(route,args,govukMetadata(route,args,worldbankMetadata(route,args,crossrefIdentity(route,args,result)))),val)));
  result=clinicaltrialsIdentity(route,args,result);
  result=rubygemsIdentity(route,args,result);
  return {source_url:u.href,source_provider:host,records:result,returned_count:Array.isArray(result)?result.length:1,...(route.startsWith("statcan.")?{source_attribution:"Statistics Canada",source_license:"https://www.statcan.gc.ca/en/terms-conditions/open-licence"}:{})};
 }finally{cancelUnusedRestResponse(r);clearTimeout(timer);if(s.minimum_interval_ms)state.until=Math.max(state.until,Date.now()+s.minimum_interval_ms);state.busy=false;restActive--;}
}
