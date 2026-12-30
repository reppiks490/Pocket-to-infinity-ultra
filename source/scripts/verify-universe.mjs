import assert from "node:assert/strict";
import {readFile,writeFile} from "node:fs/promises";
import worker from "../dist/server/index.js";
const mcp=JSON.parse(await readFile(new URL("../worker/upstream-pins.json",import.meta.url))),rest=JSON.parse(await readFile(new URL("../worker/universe-rest-pins.json",import.meta.url)));
const cases={
 "deepwiki.structure":{repoName:"pallets/flask"},"deepwiki.contents":{repoName:"pallets/flask"},"deepwiki.ask":{repoName:"pallets/flask",question:"How are routes registered?"},
 "aws.list_regions":{},"aws.search_docs":{search_phrase:"AWS Lambda Python handler",limit:2},"aws.read_docs":{requests:[{url:"https://docs.aws.amazon.com/lambda/latest/dg/python-handler.html",max_length:3000}]},"aws.regional_availability":{regions:["us-east-1"],resource_type:"product",filters:["AWS Lambda"]},"aws.retrieve_skill":{skill_name:"aws-lambda-web-functions"},
 "microsoft.roadmap_search":{search:"Copilot"},"microsoft.azure_updates":{search:"Azure Functions"},"microsoft.roadmap_get":{id:"325948"},"microsoft.azure_update_get":{id:"467290"},
 "cloudflare.agent_docs":{query:"agent durable state",k:2},
 "huggingface.mcp_repo_details":{repo_ids:["Qwen/Qwen3-0.6B"],repo_type:"model",operations:["overview"]},"huggingface.mcp_files":{operations:[{cmd:"ls",args:["hf://models/Qwen/Qwen3-0.6B"]}]},
 ...Object.fromEntries(Object.entries(rest).map(([k,v])=>[k,v.sample]))
};
const env={POCKET_EXECUTION_ENABLED:"true",POCKET_EXECUTION_OWNER_EMAIL:"owner@example.test"};let id=0;const original=globalThis.fetch;
async function call(args,owner=true){
 const r=await worker.fetch(new Request("https://pocket.test/mcp",{method:"POST",headers:{"content-type":"application/json","oai-authenticated-user-email":owner?"owner@example.test":"other@example.test","oai-authenticated-user-id":"verified-local-test"},body:JSON.stringify({jsonrpc:"2.0",id:++id,method:"tools/call",params:{name:"pocket_execution",arguments:args}})}),env,{});
 return JSON.parse((await r.json()).result.content[0].text);
}
const realNow=Date.now;let fakeNow=realNow();Date.now=()=>fakeNow;
let pass=0;
for(const [route,args] of Object.entries(cases)){
 fakeNow+=Math.max(6000,(rest[route]?.minimum_interval_ms??0)+100);
 let touched=0,invocations=0;
 globalThis.fetch=async(url,opts)=>{
  touched++;assert.equal(opts.redirect,"error");assert.ok(!opts.headers.Authorization);
  if(mcp[route]){
   const s=mcp[route];assert.equal(url,s.endpoint);assert.equal(opts.method,"POST");const q=JSON.parse(opts.body);let result;
   if(q.method==="notifications/initialized")return new Response(null,{status:202});
   if(q.method==="initialize")result={protocolVersion:"2025-11-25",capabilities:{tools:{}}};
   else if(q.method==="tools/list")result={tools:[{name:s.name,inputSchema:s.schema,annotations:s.reviewedMissingHint?{}:{readOnlyHint:true}}]};
   else if(q.method==="tools/call"){assert.equal(q.params.name,s.name);invocations++;result={content:[{type:"text",text:"actual fixture response"}]};}
   else throw Error("Unexpected method");
   return new Response(JSON.stringify({jsonrpc:"2.0",id:q.id,result}),{headers:{"content-type":"application/json"}});
  }
  const s=rest[route],u=new URL(url);assert.equal(u.origin,s.origin);assert.equal(opts.method,"GET");invocations++;
  if(route==="hackernews.feed_ids")return new Response(JSON.stringify([123]),{headers:{"content-type":s.accept}});
  if(route==="hackernews.story_metadata")return new Response(JSON.stringify({id:args.id,type:"story",title:"Fixture title",time:1200000000,score:1}),{headers:{"content-type":s.accept}});
  if(route==="statcan.changed_tables")return new Response(JSON.stringify({status:"SUCCESS",object:[{responseStatusCode:0,productId:14100287,releaseTime:args.date+"T08:30"}]}),{headers:{"content-type":s.accept}});
  if(route==="statcan.table_csv_locator")return new Response(JSON.stringify({status:"SUCCESS",object:"https://www150.statcan.gc.ca/n1/tbl/csv/"+args.product_id+"-"+(args.language==="en"?"eng":"fra")+".zip"}),{headers:{"content-type":s.accept}});
  if(route==="bankcanada.series_metadata")return new Response(JSON.stringify({seriesDetails:{name:args.series,label:"Source label",description:"Source description"}}),{headers:{"content-type":s.accept}});
  if(route==="bankcanada.series_historical")return new Response(JSON.stringify({seriesDetail:{[args.series]:{label:"Source label",description:"Source description"}},observations:[{d:args.start,[args.series]:{v:"1.25"}}]}),{headers:{"content-type":s.accept}});
  if(route==="npm.release_index")return new Response(JSON.stringify({name:args.package,"dist-tags":{latest:"1.0.0"},versions:{"1.0.0":{}}}),{headers:{"content-type":s.accept}});
  let obj={};function set(o,parts,v){let z=o;for(let i=0;i<parts.length-1;i++){z[parts[i]]??={};z=z[parts[i]];}z[parts.at(-1)]=v}
  for(const p of s.pick)set(obj,p.split("."),"fixture");if(!s.pick.length)obj.latest="1.0.0";
  if(route==="clinicaltrials.study")obj.protocolSection.identificationModule.nctId=args.nct_id;
  if(["rubygems.package","rubygems.version","rubygems.latest"].includes(route))Object.assign(obj,{version:args.version??"13.2.1"},route==="rubygems.latest"?{}:{name:args.name});
  if(["crossref.work","crossref.agency"].includes(route))obj.DOI=args.doi;
  if(route==="crossref.agency")obj.agency={id:"crossref",label:"Crossref"};
  if(route==="datacite.doi")obj.doi=args.doi;
  if(route==="crossref.member")Object.assign(obj,{id:Number(args.id),"primary-name":"Fixture member"});
  if(route==="worldbank.country")Object.assign(obj,{id:"USA",iso2Code:"US",name:"United States"});
  if(route==="crossref.funder"){obj.id=args.id;obj.uri="https://doi.org/10.13039/"+args.id}
  if(route==="crossref.journal")obj.ISSN=[args.issn];
  if(route==="crossref.prefix")obj.prefix=args.prefix;
  if(route==="worldbank.indicator")Object.assign(obj,{id:args.indicator,name:"Fixture indicator"});
  if(route==="worldbank.series")Object.assign(obj,{indicator:{id:args.indicator},country:{id:args.country},countryiso3code:"USA",date:"2024",value:null});
  if(route==="crossref.funder_works"){obj.DOI="10.1000/fixture";obj.funder=[{DOI:"10.13039/"+args.id}]}
  if(route.startsWith("ror.")){obj.id="https://ror.org/03yrm5c26";obj.status="active";obj.names=[{value:"California Digital Library"}]}
  if(route==="openlibrary.work"){obj.key="/works/"+args.id;obj.title="Catalog fixture"}
  if(route==="openlibrary.edition"){obj.key="/books/"+args.id;obj.title="Catalog fixture";obj.works=[{key:"/works/OL2W"}]}
  if(route==="govuk.content_metadata")Object.assign(obj,{base_path:"/"+args.slug,title:"Fixture page",document_type:"guide"});
  if(route.startsWith("nhtsa.")||route.startsWith("nhtsa_vpic.")){const observed=JSON.parse(await readFile("execution-bridge/p02w11-observed-projections.json"));obj=observed.find(x=>x.route===route).records[0]}
  if(route==="nws.zone_metadata")Object.assign(obj,{id:args.zone,name:"Fixture zone",type:"forecast"});
  if(route==="nws.zone_forecast")Object.assign(obj,{number:1,name:"Today",detailedForecast:"Fixture forecast"});
  if(route==="gbif.dataset_metadata")Object.assign(obj,{key:args.key,title:"Catalog fixture",type:"OCCURRENCE",publishingOrganizationKey:"00000000-0000-0000-0000-000000000001"});
  if(route==="openlibrary.work_editions")Object.assign(obj,{key:"/books/OL2M",title:"Catalog fixture",works:[{key:"/works/"+args.id}]});
  if(route==="openlibrary.author")Object.assign(obj,{key:"/authors/"+args.id,name:"Catalog fixture"});
  if(route==="zenodo.record")Object.assign(obj,{id:args.id,metadata:{title:"Fixture record"}});
  if(route==="gitlab.project")Object.assign(obj,{id:42,name:"Fixture project",path_with_namespace:args.id});
  if(route==="gitlab.branch")Object.assign(obj,{name:args.branch,commit:{id:"a".repeat(40),title:"Fixture"}});
  let leaf=s.kind==="list"?[obj]:obj,parts=s.pointer.split("/").slice(1).reverse();
  for(const part of parts){if(part==="1")leaf=[{},leaf];else leaf={[part]:leaf};}
  return new Response(JSON.stringify(leaf),{headers:{"content-type":s.accept}});
 };
 let r=await call({operation:"plan",route,arguments:args});assert.equal(r.status,"READY_TO_TEST",JSON.stringify(r));assert.equal(touched,0);pass++;
 r=await call({operation:"execute",route,arguments:args});assert.equal(r.status,"EXECUTED",JSON.stringify(r));assert.equal(invocations,1);pass++;
 const before=touched;
 r=await call({operation:"execute",route,arguments:{...args,token:"fake"}});assert.equal(r.status,"REFUSED");assert.equal(touched,before);pass++;
 r=await call({operation:"execute",route,arguments:args},false);assert.equal(r.status,"REFUSED");assert.equal(touched,before);pass++;
}
for(const [route,args] of [["huggingface.mcp_files",{operations:[{cmd:"cat",args:["hf://models/Qwen/Qwen3-0.6B/README.md"]}]}],["aws.read_docs",{requests:[{url:"https://evil.example/x"}]}],["registry.latest_server",{name:"https://evil.example"}],["pypi.project",{package:"../secret"}]]){const r=await call({operation:"plan",route,arguments:args});assert.equal(r.status,"REFUSED");pass++;}
globalThis.fetch=original;Date.now=realNow;
const list=await call({operation:"list"});assert.equal(list.routes.length,720);assert.equal(list.catalog.direct_public_mcp_route_count,60);assert.equal(list.catalog.direct_public_rest_route_count,163);pass++;
console.log("UNIVERSE FIXTURE",pass,"PASS");
const receipts=[];
if(process.env.POCKET_TEST_LIVE==="1"){
 const groups=new Map();
 for(const [route,args] of Object.entries(cases)){const key=mcp[route]?.provider??rest[route].origin;if(!groups.has(key))groups.set(key,[]);groups.get(key).push([route,args]);}
 async function run(group){for(const [route,args] of group){const r=await call({operation:"execute",route,arguments:args});receipts.push({route,status:r.status,detail:r.detail,hash:r.result_sha256,count:r.result?.returned_count,provider:r.result?.provider??r.result?.source_provider});console.log(route,r.status,r.detail??"");}}
 const g=[...groups.values()];for(let i=0;i<g.length;i+=2)await Promise.all(g.slice(i,i+2).map(run));
}
await writeFile("build-galaxy/universe-verification.json",JSON.stringify({fixture_controls:pass,live:receipts},null,2)+"\n");
