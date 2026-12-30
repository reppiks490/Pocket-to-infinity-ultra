'use strict';
// Only fixed, public HTTPS services. Inputs can never set a host, headers or method.
// Never run catalog-supplied commands, resolve redirects or attach account credentials.
const Providers=(()=>{
  const routes=new Map();
  function requireThat(ok,message){if(!ok)throw Error(message)}
  const own=(o,k)=>Object.prototype.hasOwnProperty.call(o,k);
  const isRecord=o=>o!==null&&typeof o==='object'&&!Array.isArray(o);
  const esc=encodeURIComponent;
  const checkText=(v,limit=200)=>{
    requireThat(typeof v==='string'&&v.trim().length&&v.length<=limit&&!/[\x00-\x1f\x7f]/.test(v),'Enter between 1 and '+limit+' printable characters.');
    return v.trim();
  };
  function path(v,multiple=false){
    const a=checkText(v).split('/');
    requireThat((multiple||a.length===1)&&a.every(t=>t.length&&t!=='.'&&t!=='..'&&/^[\w@.:~+!$(),=-]+$/.test(t)),'Use a valid public identifier or version.');
    return a.map(esc).join('/');
  }
  const part=v=>path(v);
  const joined=v=>path(v,true).replaceAll('/','%2F');
  const num=v=>{
    requireThat(/^\d{1,14}$/.test(String(v))&&['number','string'].includes(typeof v),'Use a numeric ID.');
    return String(v);
  };
  function date(s){
    const d=Date.parse(s);
    requireThat(typeof s==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(s)&&Number.isFinite(d)&&new Date(d).toISOString().slice(0,10)===s,'Enter a date in YYYY-MM-DD format.');
    return s;
  }
  const query=(path,params)=>path+'?'+new URLSearchParams(params).toString();
  function service(name,base,definitions){
    const origin=new URL(base).origin;
    for(const [method,[fields,build,decode]] of Object.entries(definitions)){
      const keys=fields.split(' ').filter(Boolean);
      routes.set(name+'.'+method,{decode,construct(a){
        requireThat(isRecord(a)&&keys.length===Object.keys(a).length&&keys.every(k=>own(a,k)),'Use the fields in the query example.');
        if(own(a,'limit'))requireThat(Number.isInteger(a.limit)&&a.limit>0&&a.limit<=100,'Set the result limit between 1 and 100.');
        const url=new URL(base+build(a));
        requireThat(url.protocol==='https:'&&url.origin===origin&&!url.username&&!url.password&&!url.hash&&url.href.length<=2000,'Invalid query address.');
        return url.href;
      }});
    }
  }
  const repo=a=>{
    const id=path(a.repo,true);
    requireThat(id.split('/').length===2,'Enter a repository as owner/name.');
    return id;
  };
  const ghList=(suffix,select)=>['repo limit',a=>query(repo(a)+'/'+suffix,{per_page:a.limit}),select];
  service('github','https://api.github.com/repos/',{
    repository:['repo',repo,'githubRepo'],
    commit:['repo ref',a=>repo(a)+'/commits/'+joined(a.ref),'githubCommit'],
    pull_request:['repo number',a=>repo(a)+'/pulls/'+num(a.number),'ticket'],
    issue:['repo number',a=>repo(a)+'/issues/'+num(a.number),'ticket'],
    branches:ghList('branches','gitRefs'),tags:ghList('tags','gitRefs'),
    releases:ghList('releases','releases'),workflow_runs:ghList('actions/runs','runs'),
    check_runs:['repo ref limit',a=>query(repo(a)+'/commits/'+joined(a.ref)+'/check-runs',{per_page:a.limit}),'checks']
  });
  const hfSearch=collection=>['query limit',a=>query(collection,{search:checkText(a.query),limit:a.limit}),'hubSearch'];
  service('huggingface','https://huggingface.co/api/',{
    model:['model',a=>'models/'+path(a.model,true),'hubItem'],
    dataset:['dataset',a=>'datasets/'+path(a.dataset,true),'hubItem'],
    model_search:hfSearch('models'),dataset_search:hfSearch('datasets')
  });
  service('microsoft','https://learn.microsoft.com/api/',{
    search_docs:['query',a=>query('search',{search:checkText(a.query),locale:'en-us','$top':10}),'learn']
  });
  service('registry','https://registry.modelcontextprotocol.io/v0.1/servers',{
    search_servers:['query limit',a=>query('',{search:checkText(a.query),limit:a.limit}),'mcps'],
    latest_server:['name',a=>'/'+joined(a.name)+'/versions/latest','mcp']
  });
  const pypi=a=>part(a.package)+'/json';
  service('pypi','https://pypi.org/pypi/',{
    project:['package',pypi,'python'],
    version:['package version',a=>part(a.package)+'/'+part(a.version)+'/json','python'],
    index:['package',pypi,'pythonVersions']
  });
  const pkg=v=>{
    requireThat(/^(@[a-z0-9._-]+\/)?[a-z0-9][a-z0-9._-]*$/i.test(checkText(v)),'Enter a package name such as zod or @types/node.');
    return joined(v).replace(/^%40/,'@');
  };
  service('npm','https://registry.npmjs.org/',{
    latest:['package',a=>pkg(a.package)+'/latest','npm'],
    version:['package version',a=>pkg(a.package)+'/'+part(a.version),'npm'],
    dist_tags:['package',a=>pkg(a.package),'tags'],
    search:['query limit',a=>query('-/v1/search',{text:checkText(a.query),size:a.limit}),'npmSearch']
  });
  const doi=a=>{
    requireThat(/^10\.\d{4,9}\/\S+$/i.test(checkText(a.doi)),'Use a DOI such as 10.1038/nature12373.');
    return 'works/'+path(a.doi,true);
  };
  service('crossref','https://api.crossref.org/',{
    search:['query limit',a=>query('works',{query:checkText(a.query),rows:a.limit}),'papers'],
    work:['doi',doi,'paper'],agency:['doi',a=>doi(a)+'/agency','agency'],
    journal_works:['issn limit',a=>query('journals/'+part(a.issn)+'/works',{rows:a.limit}),'papers'],
    member:['id',a=>'members/'+num(a.id),'member']
  });
  const bank=(p,count=100)=>query(p,{format:'json',per_page:count});
  const wbList=path=>['',()=>bank(path),'bankList'];
  service('worldbank','https://api.worldbank.org/v2/',{
    country:['country',a=>bank('country/'+part(a.country),1),'country'],
    indicator:['indicator',a=>bank('indicator/'+part(a.indicator),1),'indicator'],
    series:['country indicator limit',a=>bank('country/'+part(a.country)+'/indicator/'+part(a.indicator),a.limit),'bankSeries'],
    sources:['limit',a=>bank('sources',a.limit),'bankList'],
    regions:wbList('region'),income_levels:wbList('incomelevel'),lending_types:wbList('lendingtype'),topics:wbList('topic')
  });
  const fiscal=(path,key)=>['limit',a=>query(path,{sort:'-record_date','page[size]':a.limit}),key];
  service('treasury','https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v2/accounting/od/',{
    public_debt:fiscal('debt_to_penny','debt'),average_interest:fiscal('avg_interest_rates','interest')
  });
  const species=a=>'species/'+num(a.key);
  const taxa=(method,key='taxa')=>['key',a=>query(species(a)+'/'+method,{limit:30}),key];
  service('gbif','https://api.gbif.org/v1/',{
    taxon:['key',species,'taxon'],taxon_match:['name',a=>query('species/match',{name:checkText(a.name)}),'taxon'],
    taxon_search:['query',a=>query('species/search',{q:checkText(a.query),limit:20}),'taxa'],
    children:taxa('children'),synonyms:taxa('synonyms'),vernacular:taxa('vernacularNames','common'),
    dataset_search:['query',a=>query('dataset/search',{q:checkText(a.query),limit:20}),'gbifData']
  });
  const pmc=method=>['source id',a=>query(part(a.source)+'/'+part(a.id)+'/'+method,{format:'json',pageSize:20}),'pmc'];
  service('europepmc','https://www.ebi.ac.uk/europepmc/webservices/rest/',{
    search:['query',a=>query('search',{query:checkText(a.query),format:'json',pageSize:20}),'pmc'],
    citations:pmc('citations'),references:pmc('references')
  });
  function quake(a,count){
    const starttime=date(a.start),endtime=date(a.end);
    requireThat(starttime<endtime,'Use a later end date.');
    return query(count?'count':'query',{format:'geojson',starttime,endtime,...(count?{}:{limit:100})});
  }
  service('usgs','https://earthquake.usgs.gov/fdsnws/event/1/',{
    earthquake_query:['start end',a=>quake(a,false),'quakes'],
    earthquake_count:['start end',a=>quake(a,true),'quakeCount'],
    earthquake_event:['id',a=>query('query',{format:'geojson',eventid:part(a.id)}),'quake']
  });
  service('rubygems','https://rubygems.org/api/',{
    package:['name',a=>'v1/gems/'+part(a.name)+'.json','ruby'],
    latest:['name',a=>'v1/gems/'+part(a.name)+'.json','gemLatest']
  });
  // RubyGems itself only allows browser reads of its latest metadata endpoint.
  // Google's public deps.dev index also publishes RubyGems version metadata.
  service('rubygems','https://api.deps.dev/v3/systems/rubygems/packages/',{
    versions:['name',a=>part(a.name),'dep'],
    version:['name version',a=>part(a.name)+'/versions/'+part(a.version),'depVersion']
  });
  const dep=a=>'systems/'+part(a.system)+'/packages/'+joined(a.name);
  const version=a=>dep(a)+'/versions/'+part(a.version);
  const project=a=>'projects/'+joined(a.project);
  service('depsdev','https://api.deps.dev/v3/',{
    package:['system name',dep,'dep'],version:['system name version',version,'depVersion'],
    requirements:['system name version',a=>version(a)+':requirements','requirements'],
    download_stats:['system name',a=>dep(a)+':downloadStats','depDownloads'],
    project:['project',project,'depProject'],project_versions:['project',a=>project(a)+':packageversions','depProjectVersions']
  });
  const gl=a=>joined(a.id);
  const glList=(path,key)=>['id',a=>query(gl(a)+'/repository/'+path,{per_page:20}),key];
  service('gitlab','https://gitlab.com/api/v4/projects/',{
    project:['id',gl,'gitlabProject'],
    project_search:['query',a=>query('',{search:checkText(a.query),per_page:20}),'gitlabSearch'],
    branches:glList('branches','gitRefs'),tags:glList('tags','gitRefs'),
    commits:glList('commits','commits'),tree:glList('tree','gitTree'),
    branch:['id branch',a=>gl(a)+'/repository/branches/'+joined(a.branch),'gitRef']
  });
  service('nasa','https://images-api.nasa.gov/',{
    image_search:['query',a=>query('search',{q:checkText(a.query),media_type:'image',page_size:16}),'images'],
    asset_manifest:['id',a=>'asset/'+part(a.id),'manifest'],
    metadata_location:['id',a=>'metadata/'+part(a.id),'location']
  });
  service('loc','https://www.loc.gov/',{
    collections:['',()=>query('collections/',{fo:'json',c:20}),'collections'],
    item:['id',a=>query('item/'+part(a.id)+'/',{fo:'json'}),'locItem']
  });

  // Reshape metadata into flat, composable records. Remote HTML, code, contact
  // addresses, scripts and arbitrary object keys never enter the result schema.
  const str=(v,n=160)=>typeof v==='string'?v.replace(/\s+/g,' ').trim().slice(0,n):'';
  const numeric=v=>(typeof v==='number'||typeof v==='string'&&v.trim())&&Number.isFinite(+v)?+v:null;
  const href=v=>{
    if(typeof v!=='string'||v.length>768||!v.startsWith('https://'))return '';
    try{const x=new URL(v);if(x.protocol==='https:'&&!x.username&&!x.password)return x.href}catch{}
    return '';
  };
  const record=x=>{
    const out={};
    for(const [key,val] of Object.entries(x)){
      if(val==null||val==='')continue;
      if(typeof val==='string')out[key]=str(val,key==='url'||key==='thumbnail'?768:240);
      else if(typeof val==='number'&&Number.isFinite(val)||typeof val==='boolean')out[key]=val;
    }
    return out;
  };
  const list=x=>{requireThat(Array.isArray(x),'The provider returned an unexpected list.');return x;};
  const table=(xs,fn,n=100)=>({rows:list(xs).slice(0,n).map((x,i)=>record(fn(x,i)))});
  const keyValue=x=>table(Object.entries(x),([name,value])=>({name,value}));
  const fields=(x,keys)=>record(Object.fromEntries(keys.split(' ').map(k=>[k,x?.[k]])));
  const gitRef=x=>record({name:x.name,commit:x.commit?.sha||x.commit?.id,protected:x.protected,url:href(x.web_url)});
  const commit=x=>record({revision:x.sha||x.id,title:str(x.title||x.commit?.message,100),date:x.committed_date||x.commit?.committer?.date,
     additions:x.stats?.additions,deletions:x.stats?.deletions,url:href(x.web_url||x.html_url)});
  const labProject=x=>record({project:x.path_with_namespace,stars:x.star_count,forks:x.forks_count,language:x.language,
     last_activity:x.last_activity_at,default_branch:x.default_branch,url:href(x.web_url)});
  const hub=(x,raw)=>record({id:x.id,downloads:x.downloads,likes:x.likes,task:x.pipeline_tag,library:x.library_name,
    updated:x.lastModified,revision:x.sha,url:'https://huggingface.co/'+(raw.includes('dataset')?'datasets/':'')+str(x.id).split('/').map(esc).join('/')});
  const mcp=x=>record({name:x.server?.name,version:x.server?.version,description:str(x.server?.description,130),
    url:href(x.server?.repository?.url||x.server?.websiteUrl)});
  const paper=x=>record({title:x.title?.[0]||x['short-title']?.[0]||x['container-title']?.[0],
    year:numeric(x.published?.['date-parts']?.[0]?.[0]),citations:numeric(x['is-referenced-by-count']),type:x.type,
    publisher:x.publisher,doi:x.DOI,url:href(x.URL)});
  const bankRows=d=>{
    if(d?.[0]?.message||!Array.isArray(d?.[1])||!d[1].length)throw Error('No records for this code. Check the country and indicator.');
    return d[1];
  };
  const taxon=x=>record({key:x.key??x.usageKey,name:x.scientificName||x.canonicalName,rank:x.rank,status:x.taxonomicStatus||x.status,
     family:x.family,genus:x.genus,kingdom:x.kingdom,match:x.matchType,confidence:x.confidence});
  const quakeRow=x=>record({time:Number.isFinite(x.properties?.time)?new Date(x.properties.time).toISOString():null,place:str(x.properties?.place,88),
    magnitude:numeric(x.properties?.mag),depth_km:numeric(x.geometry?.coordinates?.[2]),latitude:numeric(x.geometry?.coordinates?.[1]),
    longitude:numeric(x.geometry?.coordinates?.[0]),id:x.id});
  const gem=x=>record({name:x.name,version:x.version,downloads:numeric(x.downloads),version_downloads:numeric(x.version_downloads),
    platform:x.platform,released:x.version_created_at,url:href(x.project_uri)});
  const decoders={
    githubRepo:x=>record({repository:x.full_name,stars:x.stargazers_count,forks:x.forks_count,open_issues_and_prs:x.open_issues_count,
      language:x.language,license:x.license?.spdx_id,default_branch:x.default_branch,updated:x.updated_at,url:href(x.html_url)}),
    githubCommit:commit,
    ticket:x=>record({type:x.pull_request||x.head?'Pull request':'Issue',number:x.number,title:x.title,state:x.state,
      comments:x.comments,additions:x.additions,deletions:x.deletions,opened:x.created_at,updated:x.updated_at,url:href(x.html_url)}),
    gitRefs:x=>table(x,gitRef),gitRef,
    releases:x=>table(x,r=>({tag:r.tag_name,name:r.name,published:r.published_at,prerelease:r.prerelease,url:href(r.html_url)})),
    runs:x=>table(x.workflow_runs,r=>({name:r.name,number:r.run_number,branch:r.head_branch,status:r.status,result:r.conclusion,started:r.run_started_at,url:href(r.html_url)})),
    checks:x=>table(x.check_runs,r=>({name:r.name,status:r.status,result:r.conclusion,started:r.started_at,finished:r.completed_at,url:href(r.html_url)})),
    gitlabProject:labProject,gitlabSearch:x=>table(x,labProject),commits:x=>table(x,commit),
    gitTree:x=>table(x,r=>({name:r.name,type:r.type,path:r.path,revision:r.id})),
    hubItem:hub,hubSearch:(x,raw)=>table(x,r=>hub(r,raw)),
    learn:x=>table(x.results,r=>({title:r.title,updated:r.lastUpdatedDate,url:href(r.url)})),
    mcps:x=>table(x.servers,mcp),mcp,
    python:x=>record({name:x.info?.name,version:x.info?.version,python:x.info?.requires_python,summary:x.info?.summary,
      dependencies:x.info?.requires_dist?.length,files:x.urls?.length,release:x.urls?.[0]?.upload_time_iso_8601,url:href(x.info?.project_url)}),
    pythonVersions:x=>{
      const releases=Object.entries(x.releases||{}).map(([version,files])=>record({version,published:files[0]?.upload_time_iso_8601,
        files:files.length,bytes:files.reduce((n,f)=>n+(numeric(f.size)||0),0)})).sort((a,b)=>(b.published||'').localeCompare(a.published||''));
      return {name:x.info?.name,total:releases.length,rows:releases.slice(0,100)};
    },
    npm:x=>record({name:x.name,version:x.version,license:x.license,dependencies:Object.keys(x.dependencies||{}).length,
      files:x.dist?.fileCount,unpacked_bytes:x.dist?.unpackedSize,node:x.engines?.node,url:'https://www.npmjs.com/package/'+str(x.name).split('/').map(esc).join('/')}),
    tags:x=>keyValue(x['dist-tags']),
    npmSearch:x=>{
      const {rows}=table(x.objects,r=>({name:r.package?.name,version:r.package?.version,weekly_downloads:numeric(r.downloads?.weekly),
        monthly_downloads:numeric(r.downloads?.monthly),score:numeric(r.score?.final),url:href(r.package?.links?.npm)}));
      return {total:numeric(x.total),rows,downloads:rows.map(r=>r.weekly_downloads).filter(Number.isFinite)};
    },
    papers:x=>table(x.message?.items,paper),paper:x=>paper(x.message),
    agency:x=>record({doi:x.message?.DOI,agency:x.message?.agency?.label,id:x.message?.agency?.id}),
    member:x=>record({name:x.message?.['primary-name'],id:x.message?.id,works:x.message?.counts?.['total-dois'],prefix_count:x.message?.prefix?.length}),
    country:x=>{const r=bankRows(x)[0];return record({country:r.name,code:r.id,capital:r.capitalCity,region:r.region?.value,
      income:r.incomeLevel?.value,latitude:numeric(r.latitude),longitude:numeric(r.longitude)})},
    indicator:x=>{const r=bankRows(x)[0];return record({indicator:r.id,title:r.name,unit:r.unit,source:r.source?.value,definition:r.sourceNote})},
    bankList:x=>table(bankRows(x),r=>({id:r.id||r.code,name:r.value||r.name,code:r.code,updated:r.lastupdated})),
    bankSeries:x=>{
      const a=bankRows(x),{rows}=table(a,r=>({year:numeric(r.date),value:numeric(r.value)}));
      requireThat(a.every(r=>r.country?.id===a[0].country?.id&&r.indicator?.id===a[0].indicator?.id),'Use one country and one indicator at a time.');
      rows.sort((a,b)=>a.year-b.year);
      const paired=rows.filter(r=>Number.isFinite(r.value)&&Number.isFinite(r.year));
      return {country:str(a[0].country?.value),indicator:str(a[0].indicator?.value),rows,years:paired.map(r=>r.year),
        values:paired.map(r=>r.value),missing:rows.length-paired.length};
    },
    debt:x=>{
      const {rows}=table(x.data,r=>({date:r.record_date,total_usd:numeric(r.tot_pub_debt_out_amt),public_usd:numeric(r.debt_held_public_amt),
        intragovernmental_usd:numeric(r.intragov_hold_amt)}));
      rows.reverse();return {rows,values:rows.map(r=>r.total_usd).filter(Number.isFinite)};
    },
    interest:x=>table(x.data,r=>({date:r.record_date,security:r.security_desc,type:r.security_type_desc,rate_percent:numeric(r.avg_interest_rate_amt)})),
    taxon,taxa:x=>table(x.results,taxon),
    common:x=>table(x.results,r=>({name:r.vernacularName,language:r.language,country:r.country,source:r.source})),
    gbifData:x=>table(x.results,r=>({title:r.title,type:r.type,doi:r.doi,license:r.license,url:'https://www.gbif.org/dataset/'+esc(r.key)})),
    quakes:x=>{
      const {rows}=table(x.features,quakeRow);
      return {rows,magnitudes:rows.map(r=>r.magnitude).filter(Number.isFinite),depths:rows.map(r=>r.depth_km).filter(Number.isFinite),limit:100};
    },
    quakeCount:x=>record({count:numeric(x.count??x)}),quake:x=>({...quakeRow(x),url:href(x.properties?.url)}),
    ruby:gem,gemLatest:x=>fields(x,'name version'),

    pmc:x=>{
      const a=x.resultList?.result??x.citationList?.citation??x.referenceList?.reference??(x.hitCount===0?[]:null);
      return {total:numeric(x.hitCount),...table(a,r=>({id:r.id,title:r.title,journal:r.journalTitle||r.journalAbbreviation,
        year:numeric(r.pubYear),citations:numeric(r.citedByCount),doi:r.doi,url:r.source&&r.id?'https://europepmc.org/article/'+esc(r.source)+'/'+esc(r.id):''}))};
    },
    dep:x=>{
      const items=list(x.versions).slice().sort((a,b)=>(b.publishedAt||'').localeCompare(a.publishedAt||''));
      return {source:'deps.dev',...fields(x.packageKey,'system name'),total:items.length,...table(items,r=>({
        version:r.versionKey?.version,published:r.publishedAt,default:r.isDefault,deprecated:r.isDeprecated}))};
    },
    depVersion:x=>record({source:'deps.dev',...fields(x.versionKey,'system name version'),published:x.publishedAt,default:x.isDefault,deprecated:x.isDeprecated,
      license:x.licenses?.join(', ')}),
    requirements:x=>{
      const rows=[];
      function visit(value,kind,depth){
        if(depth>6||!value||rows.length>=100)return;
        if(Array.isArray(value)){
          for(const item of value){
            if(rows.length===100)break;
            if(typeof item==='string')rows.push(record({type:kind,requirement:item}));
            else if(isRecord(item)){
              const name=item.name||item.packageName||item.modulePath||item.path||item.artifactId;
              const requirement=item.requirement||item.version||item.versionRequirement||item.specifier;
              if(name||requirement)rows.push(record({type:kind,name,requirement}));else visit(item,kind,depth+1);
            }
          }
        }else if(isRecord(value)){
          for(const [k,v] of Object.entries(value))visit(v,k,depth+1);
        }
      }
      visit(x,'package',0);return {rows,limit:100};
    },
    depDownloads:x=>record({...fields(x.packageKey,'system name'),observed:x.observed,downloads_30_days:numeric(x.downloads30Days)}),
    depProject:x=>record({project:x.projectKey?.id,issues:x.openIssuesCount,stars:x.starsCount,forks:x.forksCount,license:x.license,url:href(x.homepage)}),
    depProjectVersions:x=>({total:list(x.versions).length,...table(x.versions,r=>({...fields(r.versionKey,'system name version'),relation:r.relationType}))}),
    images:x=>table(x.collection?.items,r=>{
      const item=r.data?.[0],id=item?.nasa_id;
      const thumb=href(r.links?.find(l=>l.rel==='preview')?.href);
      return {id,title:item?.title,date:item?.date_created,center:item?.center,
        url:id?'https://images.nasa.gov/details/'+esc(id):'',thumbnail:thumb.startsWith('https://images-assets.nasa.gov/')?thumb:''};
    }),
    manifest:x=>table(x.collection?.items,r=>({url:href(str(r.href,768).replace(/^http:\/\/images-assets\.nasa\.gov\//,'https://images-assets.nasa.gov/'))})),
    location:x=>({url:href(x.location)}),
    collections:x=>table(x.results,r=>({title:r.title,items:numeric(r.count),url:href(r.url)})),
    locItem:x=>record({title:x.item?.title,date:x.item?.date,url:href(x.item?.url),format:x.item?.original_format?.[0]})
  };
  // Bind identity-bearing public records to the exact reviewed request before projection.
  function validateRequestedRecord(name,args,input){
    const check=ok=>requireThat(ok,'The provider returned a record that does not match the requested identity.');
    const nonempty=x=>typeof x==='string'&&x.trim().length>0;
    const same=(x,y)=>typeof x==='string'&&typeof y==='string'&&x.toLowerCase()===y.toLowerCase();
    const githubPath=(value,suffix)=>{
      try{const u=new URL(value),expected='/'+args.repo.trim()+'/'+suffix;
        return u.origin==='https://github.com'&&!u.username&&!u.password&&!u.hash&&!u.search&&same(u.pathname,expected);
      }catch{return false}
    };
    if(name==='github.repository'){
      check(isRecord(input)&&same(input.full_name,args.repo.trim())&&input.private===false);
    }else if(name==='github.commit'){
      check(isRecord(input)&&typeof input.sha==='string'&&/^[a-f0-9]{40}$/i.test(input.sha)&&githubPath(input.html_url,'commit/'+input.sha));
      if(/^[a-f0-9]{40}$/i.test(args.ref))check(same(input.sha,args.ref));
    }else if(name==='github.pull_request'||name==='github.issue'){
      const pr=!!(input?.pull_request||input?.head);
      check(isRecord(input)&&Number.isSafeInteger(input.number)&&String(input.number)===String(args.number).replace(/^0+(?=\d)/,'')&&nonempty(input.title)&&['open','closed'].includes(input.state));
      if(name==='github.pull_request')check(pr);
      check(githubPath(input.html_url,(pr?'pull/':'issues/')+input.number));
    }else if(name==='worldbank.country'){
      const rs=bankRows(input),q=args.country.trim().toUpperCase();
      check(rs.length===1&&isRecord(rs[0])&&nonempty(rs[0].name)&&
        [rs[0].id,rs[0].iso2Code].some(v=>typeof v==='string'&&v.toUpperCase()===q));
    }else if(name==='worldbank.indicator'){
      const rs=bankRows(input);
      check(rs.length===1&&isRecord(rs[0])&&rs[0].id===args.indicator.trim()&&nonempty(rs[0].name));
    }else if(name==='worldbank.series'){
      const rs=bankRows(input),q=args.country.trim().toUpperCase();
      for(const r of rs)check(isRecord(r)&&isRecord(r.indicator)&&r.indicator.id===args.indicator.trim()&&isRecord(r.country)&&
        [r.country.id,r.countryiso3code].some(v=>typeof v==='string'&&v.toUpperCase()===q)&&
        nonempty(r.date)&&own(r,'value')&&(r.value===null||typeof r.value==='number'&&Number.isFinite(r.value)));
    }
  }
  function url(name,args) {
    const spec=routes.get(name);
    requireThat(spec,'This lookup needs a connected Pocket host.');
    return spec.construct(args);
  }
  function sample(name,args){
    if(typeof PROVIDER_SAMPLES==='undefined'||!routes.has(name))return null;
    const row=PROVIDER_SAMPLES.examples?.[name];
    if(!row)return null;
    try{return row.url===url(name,args)?JSON.parse(JSON.stringify(row.data)):null}catch{return null}
  }
  async function read(response){
    const cap=2*1024*1024,declared=Number(response.headers.get('content-length')||0);
    requireThat(declared<=cap,'The response is too large for this lookup.');
    const reader=response.body?.getReader();requireThat(reader,'The response is empty.');
    const decoder=new TextDecoder('utf-8',{fatal:true});let body='',bytes=0;
    try{for(;;){const chunk=await reader.read();if(chunk.done)break;bytes+=chunk.value.byteLength;requireThat(bytes<=cap,'The response is too large for this lookup.');body+=decoder.decode(chunk.value,{stream:true})}body+=decoder.decode()}
    finally{try{await reader.cancel()}catch{}}
    requireThat(body.trim(),'This query returned no data.');
    try{return JSON.parse(body)}catch{throw Error('The service did not return JSON. Try opening the source directly.')}
  }
  // Cache only successful public results for this tab. Match the whole validated URL.
  const recent=new Map();
  function recall(name,args){
    const key=name+' '+url(name,args);
    return recent.has(key)?structuredClone(recent.get(key)):null
  }
  async function run(name,args,{signal}={}){
    const endpoint=url(name,args),host=new URL(endpoint).hostname;
    const c=new AbortController(),abort=()=>c.abort();
    const timeout=setTimeout(abort,16000);
    signal?.addEventListener('abort',abort,{once:true});
    try{
      if(signal?.aborted)abort();
      const response=await fetch(endpoint,{method:'GET',credentials:'omit',referrerPolicy:'no-referrer',
        mode:'cors',redirect:'error',cache:'no-store',signal:c.signal});
      if(!response.ok){
        const reason=response.status===404?'No result for those inputs.':response.status===429?'Rate limit reached. Try again later.':
          response.status===403?'Access declined or rate limit reached.':response.status>=500?'The service is temporarily unavailable.':'Check the query fields.';
        throw Error(host+' · '+response.status+' · '+reason);
      }
      const input=await read(response);
      try{
        validateRequestedRecord(name,args,input);
        const result=decoders[routes.get(name).decode](input,name);
        requireThat(isRecord(result)&&Object.values(result).some(v=>v!==undefined&&v!==''&&v!==null),'The provider returned no matching record.');
        const key=name+' '+endpoint;
        recent.delete(key);recent.set(key,{output:structuredClone(result),at:new Date().toISOString()});
        if(recent.size>12)recent.delete(recent.keys().next().value);
        return result;
      }catch(e){
        if(e instanceof TypeError||e instanceof RangeError)throw Error('The service returned an unexpected format.');
        throw e;
      }
    }catch(e){
      if(signal?.aborted)throw new DOMException('Lookup cancelled.','AbortError');
      if(c.signal.aborted)throw Error(host+' took too long to respond. Try again later.');
      if(e instanceof TypeError)throw Error('Could not read '+host+'. Check your connection or open the source directly.');
      throw e;
    }finally{
      clearTimeout(timeout);
      signal?.removeEventListener('abort',abort);
    }
  }
  return Object.freeze({has:raw=>routes.has(raw),routes:Object.freeze(Array.from(routes.keys())),url,run,sample,recall,
    date:typeof PROVIDER_SAMPLES==='undefined'?'':PROVIDER_SAMPLES.date});
})();
