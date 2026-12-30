const EXAMPLES = __EXAMPLES__;
const page = __PAGE__;
let galaxyData;
let galaxyJSONBytes;
function galaxySerializedBytes(data,groups){
  // Retain one bounded UTF-8 snapshot, not a large UTF-16 string plus a fresh
  // encoding per response. Never retain individual user queries.
  if(galaxyJSONBytes!==undefined)return galaxyJSONBytes;
  const value=new TextEncoder().encode(JSON.stringify(galaxyIndex(data,groups)));
  if(value.byteLength<=6*1024*1024)galaxyJSONBytes=value;
  return value;
}
function galaxySerialized(data,groups){return new TextDecoder().decode(galaxySerializedBytes(data,groups));}
function galaxyIndex(data,groups) {
 if(galaxyData) return galaxyData;
 const rows=[];
 const limit=(v,n=310)=>String(v||'').replace(/\s+/g,' ').trim().slice(0,n);
 const add=(k,name,description,origin,route,needs,license,source,revision,status)=>{
   const row=[k,name,limit(description),origin,route,needs,license,source,revision,status];
   while(row.length>2&&!row.at(-1))row.pop();
   rows.push(row);
 };
 for(const [route,desc] of Object.entries(EXEC_ROUTE_DESCRIPTIONS)){
   const source=UPSTREAM_PINS[route]?.endpoint||UNIVERSE_REST[route]?.origin;
   add(EXEC_EXTERNAL.has(route)?'remote':'local',route,desc,route.split('.')[0],EXAMPLES[route],null,null,source)
 }
 for(const [k,records] of Object.entries(groups)) for(const r of records){
   const name=r.display_name||r.name||r.id||r.repository||r.skill||r.source_path?.split('/').slice(-2).join('/')||r.path||'Archived entry';
   if(k==='tool') add(k,name,r.description?.split('\n')[0],r.toolset,r.namespace);
   else if(k==='skill')add(k,name,r.description||'Archived skill reference',r.repository||r.plugin||r.current_bundle||r.package||r.root||'Skill',r.path,null,null,null,r.sha256,r.status);
   else if(k==='plugin_lead')add(k,name,r.description,'Directory lead',r.id);
   else if(k==='plugin'||k==='mcp')add(k,name,r.description||r.parse_status||r.config?.type||'Configuration reference','Archive',r.source_path,null,null,null,r.file_sha256);
   else if(k==='repository')add(k,name,r.readme_summary?.overview||r.readme_summary?.title||r.archive_files+' archived files',r.collection,r.root_path,null,null,/^[\w.-]+\/[\w.-]+$/.test(name)?'https://github.com/'+name:null,r.acquisition_commit||r.head_recorded_on_windows);
   else if(k==='model')add(k,name,r.pipeline_tag+' · '+(r.library||'model card'),'Hugging Face','hf download '+name+' --revision '+r.revision,(r.gated?'Requires access approval on the Hub. ':'')+r.access_route,r.license,r.url+'/tree/'+r.revision,r.revision);
   else if(k==='ecosystem')add(k,name,r.capability_area,'GitHub',r.access_route,r.license_note,r.license_note||r.license_spdx,r.url+'/tree/'+r.head_commit,r.head_commit);
   else if(k==='workflow')add(k,name,r.status,r.source,r.current_route,r.skill_path||r.skill_paths?.join(', '),'MIT');
   else add(k,name,r.capability||r.description||r.status,r.domain||r.transport||r.version,r.access_route||r.command||r.install||r.local_route||r.commands?.join(' → ')||r.status,r.requirements,r.license,r.source_url||r.url||r.urls?.[0],r.revision||r.commit||r.version,r.verification||r.status)
 }
 galaxyData={edition:SERVER_INFO.version,counts:overview(data,groups).counts,fields:['kind','name','description','origin','route_or_input','requirements','license','url','revision','status'],rows};
 return galaxyData;
}
function galaxyOffline(data,groups){
 const snapshot=galaxySerialized(data,groups).replaceAll('<','\\u003c');
 return page.replace('<!--SNAPSHOT-->',()=>'<script id="snapshot" type="application/json">'+snapshot+'</script>');
}
function portableZip(data,groups){
 const [pre,post,size]=__DOWNLOAD__,i=decodeBase64(pre),j=decodeBase64(post);
 const html=new TextEncoder().encode(galaxyOffline(data,groups));
 if(html.byteLength!==size)throw Error("App size does not match release");
 const output=new Uint8Array(i.length+size+j.length);
 output.set(i);output.set(html,i.length);output.set(j,i.length+size);return output
}

// P16: resumable public archive transfers, especially for interrupted phone downloads.
// Only the digest is retained; P18's bounded catalogue cache is untouched.
let portableDigestPromise;
async function pocketZipResponse(request,data,groups){
 const common={"Content-Type":"application/zip","Content-Disposition":'attachment; filename="Pocket-to-Infinity-Galaxy-Plugin.zip"',"Cache-Control":"public, max-age=300","X-Content-Type-Options":"nosniff","Accept-Ranges":"bytes"};
 if(request.method!=="GET"&&request.method!=="HEAD")return new Response("GET or HEAD required",{status:405,headers:{"Allow":"GET, HEAD","Cache-Control":"no-store","X-Content-Type-Options":"nosniff"}});
 const bytes=portableZip(data,groups),length=bytes.byteLength;
 if(!portableDigestPromise)portableDigestPromise=execHash(bytes).catch(e=>{portableDigestPromise=undefined;throw e});
 const etag='"sha256-'+await portableDigestPromise+'"',headers={...common,ETag:etag};
 const inm=request.headers.get("If-None-Match");
 // Weak comparison suffices for cache revalidation, never for resuming bytes.
 if(inm&&inm.length<=1024&&(inm.trim()==="*"||inm.split(",").some(t=>t.trim().replace(/^W\//,"")===etag)))return new Response(null,{status:304,headers});
 if(request.method==="HEAD")return new Response(null,{headers:{...headers,"Content-Length":String(length)}});
 const range=request.headers.get("Range"),ifRange=request.headers.get("If-Range");
 // Unsupported multi-ranges/units or malformed input are ignored, not combined.
 const match=range&&range.length<=128&&(!ifRange||ifRange===etag)?/^bytes=(\d*)-(\d*)$/i.exec(range):null;
 if(match&&(match[1]||match[2])){
  const total=BigInt(length);let start,end;
  if(match[1]){
   start=BigInt(match[1]);end=match[2]?BigInt(match[2]):total-1n;
   if(end>=total)end=total-1n;
  }else{
   const suffix=BigInt(match[2]);start=suffix>=total?0n:total-suffix;end=total-1n;
  }
  if(total===0n||start>=total||start>end)return new Response(null,{status:416,headers:{...headers,"Content-Range":"bytes */"+length,"Content-Length":"0"}});
  const lo=Number(start),hi=Number(end);
  return new Response(bytes.subarray(lo,hi+1),{status:206,headers:{...headers,"Content-Range":'bytes '+lo+'-'+hi+'/'+length,"Content-Length":String(hi-lo+1)}});
 }
 return new Response(bytes,{headers:{...headers,"Content-Length":String(length)}});
}
