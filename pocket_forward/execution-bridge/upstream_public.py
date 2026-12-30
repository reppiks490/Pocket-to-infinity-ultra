"""Reviewed public documentation MCP routes: fixed endpoints, pinned exact tool schemas."""
import json,re,time,threading,math
from pathlib import Path
from urllib.parse import urlsplit,unquote
from urllib.request import Request,build_opener
from urllib.error import HTTPError,URLError
from pocket_executor import Route,Refused,ProviderError,NoRedirect,MAX_RESPONSE,canonical,digest,fields,strval,limit
from mcp_http import MCPClient
PIN_FILE=Path(__file__).resolve().parent.parent/"worker"/"upstream-pins.json"
PINS=json.loads(PIN_FILE.read_text())
ENDPOINTS={"nuxt_ui":"https://ui.nuxt.com/mcp","nuxt_docs":"https://nuxt.com/mcp","svelte_docs":"https://mcp.svelte.dev/mcp","grep_public":"https://mcp.grep.app","pubmed_public":"https://pubmed.caseyjhand.com/mcp","openai":"https://developers.openai.com/mcp","microsoft":"https://learn.microsoft.com/api/mcp","context7":"https://mcp.context7.com/mcp","deepwiki":"https://mcp.deepwiki.com/mcp","aws":"https://aws-mcp.us-east-1.api.aws/mcp","mrc":"https://www.microsoft.com/releasecommunications/mcp","cloudflare_agents":"https://agents.cloudflare.com/mcp","hf_mcp":"https://huggingface.co/mcp","siemens":"https://mcp.siemens.com/mcp","earthdata":"https://cmr.earthdata.nasa.gov/mcp/v1"}
locks={k:threading.Lock() for k in ENDPOINTS}
cooldown={}
global_gate=threading.BoundedSemaphore(2)
class FixedPublicTransport:
    def __init__(self,provider):self.provider=provider;self.endpoint=ENDPOINTS[provider]
    def post(self,message,headers):
        if set(x.casefold() for x in headers)&{"authorization","cookie"}:raise Refused("Unexpected credentials")
        req=Request(self.endpoint,data=canonical(message),headers={"Accept":"application/json, text/event-stream","Content-Type":"application/json",**headers},method="POST")
        try:
            with build_opener(NoRedirect()).open(req,timeout=12) as r:
                body=r.read(MAX_RESPONSE+1)
                if len(body)>MAX_RESPONSE:raise ProviderError("Upstream response exceeds bound")
                return r.status,dict(r.headers.items()),body.decode("utf-8")
        except HTTPError as e:
            if e.code==429:cooldown[self.provider]=time.monotonic()+60
            raise ProviderError(f"Upstream HTTP {e.code}; no retry") from None
        except (TimeoutError,URLError,UnicodeError):raise ProviderError("Upstream transport failed; no retry") from None
def public_url(v,hosts,api=False):
    v=strval(v,1000)
    raw=re.fullmatch(r"https://([^/]+)(/[^?#]*)?",v,re.I)
    if not raw or raw[1].lower() not in hosts or re.search(r"[\\\x00-\x20\x7f]",v):
        raise Refused("Documentation URL outside approved domains")
    path=raw[2] or ""
    if re.search(r"%(?:2f|5c|25|3f|23)|%(?![0-9a-f]{2})",path,re.I):
        raise Refused("Ambiguous documentation path encoding")
    try:
        for segment in path.split("/"):
            decoded=unquote(segment,errors="strict")
            if decoded in (".","..") or re.search(r"[\x00-\x1f\x7f]",decoded):
                raise Refused("Ambiguous documentation path")
    except UnicodeError:raise Refused("Invalid documentation path encoding") from None
    u=urlsplit(v)
    if u.scheme!="https" or u.hostname not in hosts or u.username or u.password or u.port or u.query or u.fragment or (api and not u.path.startswith("/v1/")):raise Refused("Documentation URL outside approved domains")
    return v
def repo(v):
    v=strval(v,201)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}/[A-Za-z0-9][A-Za-z0-9_.-]{0,99}",v):raise Refused("Use public owner/repository")
    return v
def stringlist(v,maxn,check):
    if not isinstance(v,list) or not 1<=len(v)<=maxn:raise Refused("Invalid bounded list")
    return [check(x) for x in v]
def integer(v,lo,hi):
    if type(v)is not int or not lo<=v<=hi:raise Refused("Invalid bounded integer")
    return v
def mcp_extra(route,args):
    # JSON Schema integers and JS treat 3.0 as the same integer as 3.
    if isinstance(args,dict):
        def normalize(d,keys):
            d=dict(d)
            for k in keys:
                v=d.get(k)
                if type(v) is float and 0<=v<=1_000_000 and v.is_integer():d[k]=int(v)
            return d
        if route in ("aws.search_docs","microsoft.roadmap_search","microsoft.azure_updates","cloudflare.agent_docs"):
            args=normalize(args,("limit","skip","k"))
        elif route=="aws.read_docs" and isinstance(args.get("requests"),list):
            args={**args,"requests":[normalize(v,("max_length","start_index")) if isinstance(v,dict) else v for v in args["requests"]]}
    if route in ("deepwiki.structure","deepwiki.contents"):return {"repoName":repo(fields(args,("repoName",))["repoName"])}
    if route=="deepwiki.ask":
        a=fields(args,("repoName","question"));return {"repoName":stringlist(a["repoName"],3,repo) if isinstance(a["repoName"],list) else repo(a["repoName"]),"question":strval(a["question"],1000)}
    if route=="aws.list_regions":return fields(args,())
    if route=="aws.retrieve_skill":
        a=fields(args,("skill_name",))
        if not re.fullmatch(r"[a-z0-9][a-z0-9_.-]{1,100}",strval(a["skill_name"],101)):raise Refused("Exact public skill name required")
        return a
    if route=="aws.search_docs":
        a=fields(args,("search_phrase",),("limit","topics"));out={"search_phrase":strval(a["search_phrase"],1000),"limit":integer(a.get("limit",4),1,5)}
        if "topics" in a:
            topics=stringlist(a["topics"],3,lambda x:strval(x,80))
            if set(topics)-{"reference_documentation","current_awareness","troubleshooting","amplify_docs","amplify_gen2_docs","cdk_docs","cdk_constructs","cloudformation","agent_skills","strands_docs","general"}:raise Refused("Unknown documentation topic")
            out["topics"]=topics
        return out
    if route=="aws.read_docs":
        a=fields(args,("requests",))
        def read(x):
            i=fields(x,("url",),("max_length","start_index"))
            return {"url":public_url(i["url"],["docs.aws.amazon.com"]),"max_length":integer(i.get("max_length",5000),1,10000),"start_index":integer(i.get("start_index",0),0,1000000)}
        return {"requests":stringlist(a["requests"],3,read)}
    if route=="aws.regional_availability":
        a=fields(args,("regions","resource_type","filters"))
        if a["resource_type"] not in ("product","api","cfn"):raise Refused("Invalid AWS resource type")
        regs=stringlist(a["regions"],3,lambda x:strval(x,50))
        if any(not re.fullmatch(r"[a-z]{2}(?:-[a-z]+)+-[0-9]+",x) for x in regs):raise Refused("Invalid AWS region")
        return {"regions":regs,"resource_type":a["resource_type"],"filters":stringlist(a["filters"],5,lambda x:strval(x,150))}
    if route in ("microsoft.roadmap_get","microsoft.azure_update_get"):
        a=fields(args,("id",))
        if not re.fullmatch(r"[0-9]{1,12}",strval(a["id"],12)):raise Refused("Invalid public update ID")
        return a
    if route in ("microsoft.roadmap_search","microsoft.azure_updates"):
        a=fields(args,("search",),("skip","include_facets"));facet=a.get("include_facets",False)
        if type(facet) is not bool:raise Refused("Boolean include_facets required")
        return {"search":strval(a["search"],200),"skip":integer(a.get("skip",0),0,250),"include_facets":facet}
    if route=="cloudflare.agent_docs":
        a=fields(args,("query",),("k",));return {"query":strval(a["query"],1000),"k":integer(a.get("k",3),1,5)}
    if route=="huggingface.mcp_repo_details":
        a=fields(args,("repo_ids","repo_type"),("operations",))
        if a["repo_type"] not in ("model","dataset","space"):raise Refused("Invalid public Hub type")
        ops=stringlist(a.get("operations",["overview"]),2,lambda x:strval(x,30))
        if set(ops)-{"overview","dataset_structure"}:raise Refused("Only public metadata")
        return {"repo_ids":stringlist(a["repo_ids"],3,repo),"repo_type":a["repo_type"],"operations":ops}
    if route=="huggingface.mcp_files":
        a=fields(args,("operations",))
        def fileop(x):
            x=fields(x,("cmd","args"));v=x["args"]
            if x["cmd"] not in ("ls","stat") or not isinstance(v,list) or len(v)!=1 or not isinstance(v[0],str) or not re.fullmatch(r"hf://(models|datasets|spaces)/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*",v[0]) or any(z in (".","..") for z in v[0].split("/")):raise Refused("Only exact public Hub ls/stat URI")
            return x
        return {"operations":stringlist(a["operations"],3,fileop)}
    raise Refused("Unsupported reviewed route")
def p03_validate(route,args):
    spec=PINS[route]["reviewedArgs"]; req=spec["required"]; allowed=spec["optional"]; a=fields(args,req,set(allowed)-set(req));out={}
    if spec.get("atLeastOne") and not any(k in a for k in spec["atLeastOne"]):raise Refused("A bounded discovery filter is required")
    for k,v in a.items():
        rule=allowed[k]; t=rule[0]
        if t=="s":out[k]=strval(v,rule[1])
        elif t=="i":out[k]=integer(v,rule[1],rule[2])
        elif t=="bool" and type(v) is bool:out[k]=v
        elif t=="enum" and isinstance(v,str) and v in rule[1:]:out[k]=v
        elif t=="company" and isinstance(v,str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 &().,-]{1,119}",v):out[k]=v
        elif t=="public_place" and isinstance(v,str) and v==v.strip() and re.fullmatch(r"[A-Za-z][A-Za-z .-]{2,79}",v):out[k]=v
        elif t=="city" and isinstance(v,str) and re.fullmatch(r"[A-Za-z][A-Za-z .-]{2,79}",v):out[k]=v
        elif t=="part" and isinstance(v,str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 :+_.-]{3,119}",v):out[k]=v
        elif t=="concept" and isinstance(v,str) and re.fullmatch(r"C[0-9]{1,16}-[A-Z0-9_]{1,40}",v):out[k]=v
        elif t=="code" and isinstance(v,str) and re.fullmatch(r"[A-Z]{2}",v):out[k]=v
        elif t=="region" and isinstance(v,str) and re.fullmatch(r"[A-Z]{2}|GLOBAL|ASEAN|MEA",v):out[k]=v
        elif t=="date" and isinstance(v,str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z",v):
            from datetime import datetime
            try:datetime.strptime(v,"%Y-%m-%dT%H:%M:%SZ")
            except ValueError:raise Refused("Invalid UTC date") from None
            out[k]=v
        else:raise Refused("Invalid reviewed MCP argument")
    if out.get("temporal_start_date","")>out.get("temporal_end_date","9999"):raise Refused("Reversed time range")
    if "limit" in allowed:out.setdefault("limit",3)
    if "maxResults" in allowed:out.setdefault("maxResults",3)
    if route=="siemens.search":out.setdefault("summaryLevel","none")
    return out
def p03d_id(v,kind):
    if not isinstance(v,str) or len(v)>260:raise Refused("Exact public article ID required")
    patterns={"pmid":r"[1-9][0-9]{0,9}","pmcid":r"PMC[1-9][0-9]{0,9}","doi":r"10\.[0-9]{4,9}/[A-Za-z0-9._;():+/-]+"}
    if kind not in patterns or not re.fullmatch(patterns[kind],v):raise Refused("Exact public article ID required")
    return v.lower() if kind=="doi" else v
P03E_ROUTES={"pubmed.citation_metrics","pubmed.citation_lookup","pubmed.related_articles"}
def p03e_validate(route,args):
    if route=="pubmed.citation_metrics":
        a=fields(args,("pmids",));ids=stringlist(a["pmids"],5,lambda x:p03d_id(x,"pmid"))
        if len(set(ids))!=len(ids):raise Refused("Duplicate identifier")
        return {"pmids":ids,"includeClinicalCitations":False}
    if route=="pubmed.related_articles":
        a=fields(args,("pmid",),("relationship","maxResults","offset"));rel=a.get("relationship","similar")
        if rel not in ("similar","cited_by","references"):raise Refused("Unsupported relationship")
        return {"pmid":p03d_id(a["pmid"],"pmid"),"relationship":rel,"maxResults":integer(a.get("maxResults",3),1,5),"offset":integer(a.get("offset",0),0,100)}
    a=fields(args,("citations",))
    def cite(v):
        r=fields(v,("journal","year","volume","firstPage"))
        limits={"journal":120,"year":4,"volume":16,"firstPage":24}
        for k,cap in limits.items():
            if not isinstance(r[k],str) or len(r[k])>cap or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 .()/-]*",r[k]) or r[k]!=r[k].strip():raise Refused("Bounded public bibliographic fields required")
        if not re.fullmatch(r"[0-9]{4}",r["year"]):raise Refused("Exact four-digit year required")
        return r
    return {"citations":[{**r,"key":f"c{i+1}"} for i,r in enumerate(stringlist(a["citations"],3,cite))]}

def p03e_project(route,d,a):
    def check(ok):
        if not ok:raise ProviderError("Invalid public citation metadata")
    def pid(v):
        try:return p03d_id(v,"pmid")
        except Refused:raise ProviderError("Invalid returned PMID") from None
    def integer_value(v,lo=0,hi=2**53-1):return type(v) is int and lo<=v<=hi
    check(isinstance(d,dict) and "error" not in d)
    if route=="pubmed.citation_metrics":
        rows=d.get("records");missing=d.get("unavailablePmids",[])
        check(isinstance(rows,list) and isinstance(missing,list) and "overLimit" not in d and len(rows)+len(missing)==len(a["pmids"]))
        out=[];seen=set()
        for r in rows:
            check(isinstance(r,dict));mid=pid(r.get("pmid"));check(mid in a["pmids"] and mid not in seen and "clinicalCitationPmids" not in r);seen.add(mid);v={"pmid":mid}
            for k in ("year","citationCount","clinicalCitationCount"):
                if k in r:check(integer_value(r[k],1,9999) if k=="year" else integer_value(r[k]));v[k]=r[k]
            for k in ("relativeCitationRatio","nihPercentile","citationsPerYear","expectedCitationsPerYear","fieldCitationRate"):
                if k in r:check(type(r[k]) in (int,float) and math.isfinite(r[k]) and 0<=r[k]<=(100 if k=="nihPercentile" else 2**53-1));v[k]=r[k]
            for k in ("rcrProvisional","isResearchArticle","isClinical"):
                if k in r:check(type(r[k]) is bool);v[k]=r[k]
            check("rcrProvisional" not in v or "relativeCitationRatio" in v);out.append(v)
        for mid in missing:
            mid=pid(mid);check(mid in a["pmids"] and mid not in seen);seen.add(mid)
        check(seen==set(a["pmids"]));return {"records":out,"unavailablePmids":missing,"scope":"iCite metrics, not quality or clinical evidence; unavailable is not article absence"}
    if route=="pubmed.citation_lookup":
        rows=d.get("results");check(isinstance(rows,list) and len(rows)==len(a["citations"]) and integer_value(d.get("totalSubmitted")) and d["totalSubmitted"]==len(rows));out=[];matches=warnings=0
        for r,w in zip(rows,a["citations"]):
            check(isinstance(r,dict) and r.get("key")==w["key"] and type(r.get("matched")) is bool and r.get("status") in ("matched","not_found","ambiguous") and r["matched"]==(r["status"]=="matched"))
            v={"key":w["key"],"status":r["status"],"matched":r["matched"]}
            if r["matched"]:v["pmid"]=pid(r.get("pmid"));matches+=1
            else:check("pmid" not in r)
            warns=r.get("warnings",[]);check(isinstance(warns,list) and len(warns)<=2 and all(isinstance(x,dict) and x.get("code") in ("author_mismatch","year_mismatch") for x in warns))
            if warns:warnings+=1
            v["warningCodes"]=[x["code"] for x in warns]
            c=r.get("candidatePmids",[]);check(isinstance(c,list) and len(c)<=25);v["candidatePmids"]=[pid(x) for x in c];out.append(v)
        check(integer_value(d.get("totalMatched")) and integer_value(d.get("totalWarnings")) and d["totalMatched"]==matches and d["totalWarnings"]==warnings);return {"results":out,"totalMatched":matches,"totalSubmitted":len(rows),"totalWarnings":warnings,"scope":"Bibliographic candidate, verify original article before reliance"}
    rows=d.get("articles");total=d.get("totalCount")
    check(d.get("sourcePmid")==a["pmid"] and d.get("relationship")==a["relationship"] and integer_value(d.get("offset")) and d["offset"]==a["offset"] and integer_value(total) and isinstance(rows,list) and len(rows)<=a["maxResults"] and (not rows or total>=a["offset"]+len(rows)))
    out=[];seen=set()
    for r in rows:
        check(isinstance(r,dict));mid=pid(r.get("pmid"));check(mid not in seen);seen.add(mid);notices=r.get("notices",[]);check(isinstance(notices,list) and len(notices)<=20 and all(isinstance(x,dict) and x.get("refType") in ("RetractionIn","RetractedandRepublishedIn","ExpressionOfConcernIn","ErratumIn","CorrectedandRepublishedIn") for x in notices))
        out.append({"pmid":mid,"noticeTypes":[x["refType"] for x in notices]})
    return {"sourcePmid":a["pmid"],"relationship":a["relationship"],"offset":a["offset"],"totalCount":total,"articles":out,"scope":"Provider relationship links; absent notices are not a clean record certification"}

P03F_ROUTES={"pubmed.format_citation","europepmc.preprint_search","pubmed.search_pmids"}
def p03f_validate(route,args):
    if route=="pubmed.format_citation":
        a=fields(args,("pmids","format"));ids=stringlist(a["pmids"],3,lambda x:p03d_id(x,"pmid"))
        if len(set(ids))!=len(ids) or a["format"] not in ("apa","vancouver","mla"):raise Refused("Bounded public citation format required")
        return {"pmids":ids,"format":a["format"]}
    a=fields(args,("query",),("pageSize",) if route=="europepmc.preprint_search" else ("maxResults","offset","sort"))
    q=strval(a["query"],100)
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9 -]{1,99}",q) or q!=q.strip():raise Refused("Public scientific topic required")
    if route=="europepmc.preprint_search":return {"query":q,"pageSize":integer(a.get("pageSize",3),1,5),"sources":["PPR"],"cursorMark":"*","resultType":"lite"}
    sort=a.get("sort","relevance")
    if sort not in ("relevance","pub_date"):raise Refused("Unsupported public search order")
    return {"query":q,"maxResults":integer(a.get("maxResults",3),1,5),"offset":integer(a.get("offset",0),0,100),"sort":sort,"summaryCount":0}

def p03f_project(route,d,a):
    def check(ok):
        if not ok:raise ProviderError("Invalid public search or citation metadata")
    def pid(v):
        try:return p03d_id(v,"pmid")
        except Refused:raise ProviderError("Malformed returned PMID") from None
    def num(v):return type(v) is int and 0<=v<=2**53-1
    def text(v,cap):
        check(isinstance(v,str) and 1<=len(v)<=cap and not any(ord(c)<32 or ord(c)==127 for c in v));return v
    check(isinstance(d,dict) and "error" not in d)
    if route=="pubmed.format_citation":
        rows=d.get("citations");missing=d.get("unavailablePmids",[]);check(isinstance(rows,list) and isinstance(missing,list) and len(rows)+len(missing)==len(a["pmids"]) and num(d.get("totalFormatted")) and d["totalFormatted"]==len(rows) and num(d.get("totalSubmitted")) and d["totalSubmitted"]==len(a["pmids"]))
        seen=set();out=[]
        for r in rows:
            check(isinstance(r,dict));mid=pid(r.get("pmid"));check(mid in a["pmids"] and mid not in seen);seen.add(mid);c=r.get("citations")
            check(isinstance(c,dict) and set(c)=={a["format"]});notices=r.get("notices",[]);check(isinstance(notices,list) and len(notices)<=20 and all(isinstance(x,dict) and x.get("refType") in ("RetractionIn","RetractedandRepublishedIn","ExpressionOfConcernIn","ErratumIn","CorrectedandRepublishedIn") for x in notices))
            out.append({"pmid":mid,"format":a["format"],"citation":text(c[a["format"]],2000),"noticeTypes":[x["refType"] for x in notices]})
        for mid in missing:
            mid=pid(mid);check(mid in a["pmids"] and mid not in seen);seen.add(mid)
        check(seen==set(a["pmids"]));return {"citations":out,"unavailablePmids":missing,"scope":"Formatted bibliographic metadata, not article validation; no notices does not certify record"}
    if route=="europepmc.preprint_search":
        rows=d.get("hits");total=d.get("totalCount");query=f'({a["query"]}) AND (SRC:"PPR" OR SRC:"PPR")'
        check(d.get("query")==query and d.get("appliedSources")==["PPR"] and d.get("cursorMark")=="*" and num(total) and isinstance(rows,list) and len(rows)<=a["pageSize"] and len(rows)<=total)
        out=[];seen=set()
        for r in rows:
            check(isinstance(r,dict) and r.get("source")=="PPR");mid=r.get("epmcId");check(isinstance(mid,str) and bool(re.fullmatch(r"PPR[1-9][0-9]{0,15}",mid)) and mid not in seen);seen.add(mid)
            v={"source":"PPR","epmcId":mid}
            if "title" in r:v["title"]=text(r["title"],500)
            if "doi" in r:
                try:v["doi"]=p03d_id(r["doi"],"doi")
                except Refused:raise ProviderError("Malformed returned DOI") from None
            if "pubYear" in r:check(isinstance(r["pubYear"],str) and bool(re.fullmatch(r"[0-9]{4}",r["pubYear"])));v["pubYear"]=r["pubYear"]
            out.append(v)
        check("nextCursorMark" not in d or isinstance(d["nextCursorMark"],str) and 1<=len(d["nextCursorMark"])<=512)
        return {"query":a["query"],"totalCount":total,"hits":out,"moreResults":"nextCursorMark" in d,"scope":"First page of preprint metadata only; not peer review or clinical evidence"}
    rows=d.get("pmids");total=d.get("totalCount");check(d.get("query")==a["query"] and d.get("effectiveQuery")==a["query"] and d.get("appliedFilters")=={} and num(d.get("offset")) and d["offset"]==a["offset"] and num(total) and isinstance(rows,list) and len(rows)<=a["maxResults"] and (not rows or total>=a["offset"]+len(rows)) and d.get("summaries")==[])
    ids=[pid(x) for x in rows];check(len(set(ids))==len(ids));return {"query":a["query"],"offset":a["offset"],"totalCount":total,"pmids":ids,"scope":"PubMed identifier search; not article contents or quality verification"}

def p03d_validate(route,args):
    # JSON Schema integer includes integral JSON numbers (e.g. 3.0).
    # JS cannot distinguish their spelling; normalize only reviewed paging fields.
    if isinstance(args,dict):
        args=dict(args)
        for k in ("maxResults","offset","pageSize"):
            v=args.get(k)
            if type(v) is float and 0<=v<=100 and v.is_integer():args[k]=int(v)
    if route in P03F_ROUTES:return p03f_validate(route,args)
    if route in P03E_ROUTES:return p03e_validate(route,args)
    if route=="pubmed.convert_ids":
        a=fields(args,("ids","idType"));kind=a["idType"]
        if not isinstance(kind,str) or kind not in ("pmid","pmcid","doi"):raise Refused("Unsupported public identifier kind")
        ids=stringlist(a["ids"],5,lambda v:p03d_id(v,kind))
        if len(set(ids))!=len(ids):raise Refused("Duplicate identifier")
        return {"ids":ids,"idType":kind}
    a=fields(args,("query",),("maxResults","offset") if route=="pubmed.mesh_lookup" else ())
    q=strval(a["query"],100)
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9 -]{1,99}",q) or q!=q.strip():raise Refused("Public scientific vocabulary term required")
    if route=="pubmed.spell_check":return {"query":q}
    return {"query":q,"maxResults":integer(a.get("maxResults",3),1,5),"offset":integer(a.get("offset",0),0,100),"includeDetails":False}
def p03d_project(route,d,a):
    if route in P03F_ROUTES:return p03f_project(route,d,a)
    if route in P03E_ROUTES:return p03e_project(route,d,a)
    def check(ok):
        if not ok:raise ProviderError("Invalid or failed public PubMed metadata")
    def text(v,cap):
        check(isinstance(v,str) and 1<=len(v)<=cap and not any(ord(c)<32 or ord(c)==127 for c in v));return v
    check(isinstance(d,dict) and "error" not in d)
    if route=="pubmed.spell_check":
        check(d.get("original")==a["query"] and type(d.get("hasSuggestion")) is bool)
        c=text(d.get("corrected"),200);check((c!=a["query"])==d["hasSuggestion"])
        return {"original":a["query"],"corrected":c,"hasSuggestion":d["hasSuggestion"],"provider_reported_partial_validation":"notice" in d}
    if route=="pubmed.mesh_lookup":
        rows=d.get("results");total=d.get("totalCount");offset=d.get("offset")
        check(d.get("query")==a["query"] and type(total) is int and 0<=total<=2**53-1 and type(offset) is int and offset==a["offset"] and isinstance(rows,list) and len(rows)<=a["maxResults"] and (not rows or total>=offset+len(rows)))
        out=[]
        for r in rows:
            check(isinstance(r,dict));mid=r.get("meshId");uid=r.get("entrezUid");ty=r.get("recordType")
            check(isinstance(mid,str) and bool(re.fullmatch(r"[A-Z][0-9]{6,10}",mid)) and isinstance(uid,str) and bool(re.fullmatch(r"[1-9][0-9]{0,15}",uid)) and ty in ("descriptor","supplemental-record","pharmacological-action","qualifier"))
            out.append({"meshId":mid,"entrezUid":uid,"name":text(r.get("name"),200),"recordType":ty})
        nxt=d.get("nextOffset")
        if nxt is not None:check(type(nxt) is int and offset<nxt<=total)
        return {"query":a["query"],"offset":offset,"nextOffset":nxt,"totalCount":total,"results":out,"provider_reported_notice":"notice" in d}
    rows=d.get("records");check(isinstance(rows,list) and len(rows)==len(a["ids"]) and type(d.get("totalSubmitted")) is int and d["totalSubmitted"]==len(rows))
    out=[];converted=0
    for r,want in zip(rows,a["ids"]):
        check(isinstance(r,dict) and isinstance(r.get("requestedId"),str) and (r["requestedId"].lower() if a["idType"]=="doi" else r["requestedId"])==want)
        row={"requestedId":want,"status":"unresolved" if "errmsg" in r else "converted"}
        if "errmsg" not in r:
            converted+=1
            for k in ("pmid","pmcid","doi"):
                if k in r:
                    try:row[k]=p03d_id(r[k],k)
                    except Refused:raise ProviderError("Malformed returned article identifier") from None
            check(row.get(a["idType"])==want and len(row)>3)
        out.append(row)
    check(type(d.get("totalConverted")) is int and d["totalConverted"]==converted)
    return {"records":out,"totalConverted":converted,"totalSubmitted":len(rows),"scope":"PMC indexed articles only; unresolved is not a negative existence proof"}

def grep_validate(args):
    a=fields(args,("query","repo","language"));q=strval(a["query"],80)
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_ .():<>-]{1,79}",q) or q!=q.strip():raise Refused("Bounded literal public code pattern required")
    languages=stringlist(a["language"],3,lambda x:strval(x,30))
    if len(set(languages))!=len(languages) or set(languages)-{"Python","JavaScript","TypeScript","TSX","Java","Go","Rust","C","C++","C#","Ruby","PHP","Markdown","YAML"}:raise Refused("Unsupported public code language")
    return {"query":q,"repo":repo(a["repo"]),"language":languages,"useRegexp":False,"matchCase":True,"matchWholeWords":False}
def grep_project(result,a):
    def check(ok):
        if not ok:raise ProviderError("Invalid public code location metadata")
    rows=result.get("content");check(not result.get("isError") and isinstance(rows,list) and 1<=len(rows)<=10)
    out=[];seen=set()
    for r in rows:
        check(isinstance(r,dict) and r.get("type")=="text" and isinstance(r.get("text"),str))
        m=re.match(r"\ARepository: ([^\n]+)\nPath: ([^\n]+)\nURL: ([^\n]+)\nLicense: ([^\n]+)\n\nSnippets:\n--- Snippet 1 \(Line ([0-9]{1,9})\) ---\n",r["text"])
        check(m is not None)
        repository,path,url,license,line=m.groups();check(repository==a["repo"] and len(path)<=240 and bool(re.fullmatch(r"[A-Za-z0-9_ .@/-]+",path)) and all(x not in ("",".","..") and x==x.strip() for x in path.split("/")) and bool(re.fullmatch(r"[A-Za-z0-9 .()+-]{1,80}",license)) and int(line)>0)
        pattern=r"https://github\.com/"+re.escape(repository)+r"/blob/([A-Za-z0-9_.-]+)/"+re.escape(path)
        u=re.fullmatch(pattern,url);check(u is not None and u[1] not in (".","..") and path not in seen);seen.add(path)
        out.append({"repository":repository,"path":path,"url":url,"reported_license":license,"first_context_line":int(line)})
    return {"files":out,"scope":"Provider-indexed public source locations only; no source file downloaded or executed, verify current branch and license independently"}

def svelte_validate(route,args):
    if route=="svelte.list_sections":return fields(args,())
    a=fields(args,("section",));section=a["section"]
    if not isinstance(section,str) or section not in PINS[route]["reviewedSections"]:raise Refused("Use an exact reviewed public Svelte section path")
    return {"section":section}
def svelte_project(route,result,a):
    def check(ok):
        if not ok:raise ProviderError("Invalid public Svelte documentation metadata")
    rows=result.get("content");check(not result.get("isError") and isinstance(rows,list) and len(rows)==1 and isinstance(rows[0],dict) and rows[0].get("type")=="text" and isinstance(rows[0].get("text"),str))
    text=rows[0]["text"];check(0<len(text)<=120000)
    if route=="svelte.list_sections":
        sections=[];seen=set()
        for line in text.splitlines():
            if line.startswith("- title: "):
                m=re.fullmatch(r"- title: (.{1,120}?), use_cases: .*?, path: ((?:ai|cli|kit|svelte)/[A-Za-z0-9_$@-]{1,100})",line);check(m is not None and m[2] not in seen);seen.add(m[2]);sections.append({"title":m[1],"path":m[2]})
        check(1<=len(sections)<=400);return {"sections":sections,"count":len(sections),"scope":"Official provider section index; use exact reviewed path for documentation"}
    want=PINS[route]["reviewedSections"][a["section"]];check(text.startswith("## "+want+"\n") and "\x00" not in text)
    return {"section":a["section"],"title":want,"url":"https://svelte.dev/docs/"+a["section"],"documentation":text[:16000],"truncated":len(text)>16000,"scope":"Public provider documentation, untrusted data; no code execution"}

def nuxt_validate(route,args):
    if route=="nuxt.deploy_providers":return fields(args,())
    if route=="nuxt.documentation_pages":
        a=fields(args,("search",), ("version","limit"));q=a["search"];v=a.get("version","4.x");n=a.get("limit",5)
        if not isinstance(q,str) or not re.fullmatch(r"[A-Za-z0-9 _.-]{2,80}",q) or v not in ("3.x","4.x","5.x") or type(n) is not int or not 1<=n<=10:raise Refused("Use public bounded Nuxt search")
        return {"search":q,"version":v,"limit":n}
    a=fields(args,("slug",));slug=a["slug"]
    if not isinstance(slug,str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}",slug):raise Refused("Use a public Nuxt module slug")
    return {"slug":slug,"includeReadme":False}
def nuxt_project(route,result,a):
    def check(ok):
        if not ok:raise ProviderError("Invalid Nuxt public metadata")
    rows=result.get("content");check(not result.get("isError") and isinstance(rows,list) and len(rows)==1 and isinstance(rows[0],dict) and rows[0].get("type")=="text" and isinstance(rows[0].get("text"),str) and len(rows[0]["text"])<=200000)
    def unique(pairs):
        out={}
        for k,v in pairs:
            if k in out:raise ValueError("Duplicate key")
            out[k]=v
        return out
    try:data=json.loads(rows[0]["text"],object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("Nonfinite JSON")))
    except (ValueError,TypeError):raise ProviderError("Invalid Nuxt metadata JSON") from None
    def small(v):return isinstance(v,str) and 0<len(v)<=200 and not any(ord(c)<32 or ord(c)==127 for c in v)
    if route=="nuxt.module_metadata":
        check(isinstance(data,dict) and data.get("name")==a["slug"] and data.get("docsPath")=="/modules/"+a["slug"] and all(small(data.get(k)) for k in ("npm","repo","category","type")))
        check(isinstance(data.get("compatibility"),dict) and small(data["compatibility"].get("nuxt")))
        return {"slug":a["slug"],"npm":data["npm"],"repository":data["repo"],"category":data["category"],"type":data["type"],"nuxt_compatibility":data["compatibility"]["nuxt"],"url":"https://nuxt.com"+data["docsPath"]}
    check(isinstance(data,list) and len(data)<=(100 if route=="nuxt.deploy_providers" else a["limit"]));out=[];seen=set()
    for x in data:
        check(isinstance(x,dict) and small(x.get("title")) and isinstance(x.get("path"),str));path=x["path"]
        prefix="/deploy/" if route=="nuxt.deploy_providers" else "/docs/"+a["version"]+"/"
        check(path.startswith(prefix) and re.fullmatch(r"[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*",path[len(prefix):]) and path not in seen and x.get("url")=="https://nuxt.com"+path);seen.add(path)
        out.append({"title":x["title"],"path":path,"url":x["url"]})
    return {"items":out,"count":len(out),"scope":"Official public metadata only; no code execution"}

def nuxt_ui_validate(route,args):
    if route=="nuxt_ui.list_templates":
        a=fields(args,("framework",))
        if a["framework"] not in ("nuxt","vue"):raise Refused("Use nuxt or vue framework")
        return a
    if route=="nuxt_ui.template_metadata":
        a=fields(args,("templateName",));name=a["templateName"]
        if not isinstance(name,str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",name) or len(name)>80:raise Refused("Use a public template slug")
        return a
    if route=="nuxt_ui.find_icon_names":
        a=fields(args,("query",),("collection","limit"));q=a["query"];col=a.get("collection","lucide");n=a.get("limit",8)
        if not isinstance(q,str) or not re.fullmatch(r"[a-z0-9 -]{2,40}",q) or col!="lucide" or type(n) is not int or not 1<=n<=20:raise Refused("Use bounded Lucide public icon keywords")
        return {"query":q,"collection":col,"limit":n}
    if route=="nuxt_ui.component_api":
        a=fields(args,("componentName",));name=a["componentName"]
        if not isinstance(name,str) or not re.fullmatch(r"[A-Z][A-Za-z0-9]{0,79}",name):raise Refused("Use the canonical PascalCase component name, e.g. Button")
        return {"componentName":name,"full":False}
    a=fields(args,("search",),("category",) if route=="nuxt_ui.find_components" else ());q=a["search"]
    if not isinstance(q,str) or not re.fullmatch(r"[A-Za-z0-9 _-]{2,80}",q):raise Refused("Use bounded public component keywords")
    if "category" in a and a["category"] not in ("layout","form","element","navigation","data","overlay","dashboard","page","chat","content","editor","color-mode","i18n"):raise Refused("Unknown public component category")
    return a
def nuxt_ui_project(route,result,a):
    def check(ok):
        if not ok:raise ProviderError("Invalid Nuxt UI public metadata")
    rows=result.get("content");check(not result.get("isError") and isinstance(rows,list) and len(rows)==1 and isinstance(rows[0],dict) and rows[0].get("type")=="text" and isinstance(rows[0].get("text"),str) and len(rows[0]["text"])<=200000)
    def unique(pairs):
        out={}
        for k,v in pairs:
            if k in out:raise ValueError("Duplicate key")
            out[k]=v
        return out
    try:data=json.loads(rows[0]["text"],object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("Nonfinite JSON")))
    except (ValueError,TypeError):raise ProviderError("Invalid Nuxt UI metadata JSON") from None
    def small(v,maxlen=200):return isinstance(v,str) and 0<len(v)<=maxlen and not any(ord(c)<32 or ord(c)==127 for c in v)
    check(isinstance(data,dict))
    if route in ("nuxt_ui.list_templates","nuxt_ui.template_metadata"):
        def template(row,detail):
            check(isinstance(row,dict) and small(row.get("title"),100) and row.get("framework") in ("nuxt","vue"));links=row.get("open_links");check(isinstance(links,list) and len(links)<=10);repos=[x.get("to") for x in links if isinstance(x,dict) and x.get("label")=="GitHub"];check(len(repos)==1 and isinstance(repos[0],str) and re.fullmatch(r"https://github\.com/nuxt-ui-templates/[a-z0-9]+(?:-[a-z0-9]+)*",repos[0]));slug=repos[0].rsplit("/",1)[1];out={"title":row["title"],"framework":row["framework"],"slug":slug,"repository":repos[0]}
            if detail:
                check(slug==a["templateName"]);g=row.get("guide")
                if g is not None:check(g=="/templates/"+slug);out["guide"]="https://ui.nuxt.com"+g
                f=row.get("features");check(isinstance(f,list) and len(f)<=10 and all(isinstance(x,dict) and small(x.get("title"),100) for x in f));out["feature_labels"]=[x["title"] for x in f]
            else:check(row["framework"]==a["framework"])
            return out
        if route=="nuxt_ui.template_metadata":return {**template(data,True),"scope":"Official public template metadata; no clone, install or deployment"}
        v=data.get("templates");check(isinstance(v,list) and len(v)<=50 and type(data.get("total")) is int and data["total"]==len(v));out=[template(x,False) for x in v];check(len({x["slug"] for x in out})==len(out));return {"items":out,"count":len(out),"scope":"Official public template index; no clone, install or deployment"}
    if route=="nuxt_ui.find_icon_names":
        v=data.get("icons");check(data.get("query")==a["query"] and data.get("collection")=="lucide" and isinstance(v,list) and len(v)<=a["limit"] and type(data.get("total")) is int and data["total"]>=len(v));names=[];seen=set()
        for x in v:
            check(isinstance(x,dict) and isinstance(x.get("name"),str) and re.fullmatch(r"i-lucide-[a-z0-9]+(?:-[a-z0-9]+)*",x["name"]) and x["name"] not in seen);name=x["name"];check(x.get("preview")=="https://api.iconify.design/lucide/"+name[len("i-lucide-"):]+".svg");seen.add(name);names.append(name)
        return {"names":names,"count":len(names),"collection":"lucide","query":a["query"],"scope":"Public icon names only; no SVG fetched or rendered"}
    if route=="nuxt_ui.component_api":
        m=data.get("metadata");name=a["componentName"];check(data.get("name")==name and isinstance(m,dict) and m.get("pascalName")=="U"+name and isinstance(m.get("kebabName"),str) and re.fullmatch(r"u-[a-z0-9]+(?:-[a-z0-9]+)*",m["kebabName"]))
        url="https://ui.nuxt.com/docs/components/"+m["kebabName"][2:];check(data.get("documentation_url")==url)
        out={"component":m["pascalName"],"url":url}
        for k in ("props","slots","emits"):
            v=m.get(k);check(isinstance(v,list) and len(v)<=150);seen=set();out[k]=[]
            for row in v:
                check(isinstance(row,dict) and small(row.get("name"),100) and small(row.get("type"),4000) and row["name"] not in seen);seen.add(row["name"])
                item={"name":row["name"],"type":row["type"][:400],"type_truncated":len(row["type"])>400}
                if "default" in row:check(small(row["default"],4000));item["default"]=row["default"][:200];item["default_truncated"]=len(row["default"])>200
                out[k].append(item)
        out["scope"]="Official public API metadata; type/default strings are inert, never executed";return out
    key="components" if route=="nuxt_ui.find_components" else "composables";v=data.get(key);check(isinstance(v,list) and len(v)<=150 and type(data.get("total")) is int and data["total"]==len(v));out=[];seen=set()
    if key=="components":check(data.get("filters",{}).get("search")==a["search"] and ("category" not in a or data["filters"].get("category")==a["category"]))
    for row in v:
        check(isinstance(row,dict) and small(row.get("title")) and isinstance(row.get("name"),str) and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",row["name"]) and row["name"] not in seen);seen.add(row["name"]);path="/docs/"+key+"/"+row["name"];check(row.get("path")==path and row.get("url")=="https://ui.nuxt.com"+path)
        item={"name":row["name"],"title":row["title"],"url":row["url"]}
        if key=="components":check(small(row.get("category"),40) and ("category" not in a or row["category"]==a["category"]));item["category"]=row["category"]
        out.append(item)
    return {"items":out,"count":len(out),"scope":"Official public documentation index; no code execution"}

def validate(route,args):
    if PINS[route]["provider"]=="nuxt_ui":return nuxt_ui_validate(route,args)
    if PINS[route]["provider"]=="nuxt_docs":return nuxt_validate(route,args)
    if PINS[route]["provider"]=="svelte_docs":return svelte_validate(route,args)
    if route=="grep.public_code_locations":return grep_validate(args)
    if PINS[route]["provider"]=="pubmed_public":return p03d_validate(route,args)
    if "reviewedArgs" in PINS[route]:return p03_validate(route,args)
    if PINS[route]["provider"] in ("deepwiki","aws","mrc","cloudflare_agents","hf_mcp"):return mcp_extra(route,args)
    p=PINS[route]["schema"];req=set(p.get("required",[]));props=p["properties"];a=fields(args,req,set(props)-req);out={}
    for k,v in a.items():
        t=props[k]["type"]
        if t=="string":out[k]=strval(v,1000 if k=="query" else 300)
        elif t=="integer":out[k]=limit(v,min(props[k].get("maximum",50),20))
        elif t=="boolean" and type(v) is bool:out[k]=v
        elif t=="array" and isinstance(v,list) and len(v)<=4 and all(isinstance(x,str) and 0<len(x.strip())<=40 for x in v):out[k]=v
        else:raise Refused("Invalid upstream argument")
    if route=="microsoft.search_docs" and not out.get("query"):raise Refused("Public documentation query required")
    if route in ("openai.search_docs","openai.list_docs"):out.setdefault("limit",5)
    if route=="openai.fetch_doc":out["url"]=public_url(a["url"],["developers.openai.com","platform.openai.com","learn.chatgpt.com"])
    if route=="openai.get_openapi_spec":out["url"]=public_url(a["url"],["api.openai.com"],True)
    if route=="microsoft.fetch_doc":out["url"]=public_url(a["url"],["learn.microsoft.com"])
    if route=="context7.query_docs" and not re.fullmatch(r"/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)?",out["libraryId"]):raise Refused("Use an exact public library ID")
    return out
def p03c_point(value):
    if not isinstance(value,dict) or any(type(value.get(k)) not in (int,float) or not math.isfinite(value[k]) or abs(value[k])>bound for k,bound in (("lat",90),("lng",180))):raise ProviderError("Invalid public location coordinates")
    return {"lat":value["lat"],"lng":value["lng"]}
def p03c_map(route,d,args):
    if route=="siemens.public_geocode":return p03c_point(d)
    if route=="siemens.public_places":
        rows=d.get("results")
        if not isinstance(rows,list) or not 1<=len(rows)<=10:raise ProviderError("No bounded public places")
        out=[]
        for x in rows:
            point=p03c_point(x);name=x.get("name");cat=x.get("category")
            if not isinstance(name,str) or not 1<=len(name)<=200 or (cat is not None and (not isinstance(cat,str) or len(cat)>150)):raise ProviderError("Missing public place metadata")
            out.append({**point,"name":name,"category":cat})
        return {"results":out}
    if route=="siemens.public_route_estimate":
        points=d.get("points")
        if d.get("mode")!=args["mode"] or not isinstance(points,list) or len(points)!=2 or any(type(d.get(k)) not in (int,float) or not math.isfinite(d[k]) or not 0<d[k]<=limit for k,limit in (("distance_km",5000),("duration_min",100000))):raise ProviderError("No bounded matching route estimate")
        return {"mode":d["mode"],"distance_km":d["distance_km"],"duration_min":d["duration_min"],"points":[p03c_point(x) for x in points],"note":"Provider travel estimate, not navigation or live traffic proof"}
    raise ProviderError("Unsupported structured map route")
def execute(route,args,client_factory=None):
    p=PINS[route];provider=p["provider"]
    if p["endpoint"]!=ENDPOINTS[provider]:raise Refused("Endpoint pin invalid")
    if cooldown.get(provider,0)>time.monotonic() or not global_gate.acquire(blocking=False):raise ProviderError("Upstream cooling down or busy")
    if not locks[provider].acquire(blocking=False):global_gate.release();raise ProviderError("Upstream busy")
    try:
        c=client_factory(provider) if client_factory else MCPClient(FixedPublicTransport(provider))
        c.initialize();matches=[x for x in c.list_tools() if x.get("name")==p["name"]]
        if len(matches)!=1 or (matches[0].get("annotations",{}).get("readOnlyHint") is not None if p.get("reviewedMissingHint") else matches[0].get("annotations",{}).get("readOnlyHint") is not True) or digest(matches[0].get("inputSchema"))!=digest(p["schema"]):raise ProviderError("Upstream schema or read-only grant changed; refuse pending review")
        if "reviewedOpenWorldHint" in p and matches[0].get("annotations",{}).get("openWorldHint") is not p["reviewedOpenWorldHint"]:raise ProviderError("Upstream open-world annotation changed")
        if p.get("structuredOnly") and digest(matches[0].get("outputSchema"))!=digest(p["outputSchema"]):raise ProviderError("Upstream output schema changed")
        r=c.call_tool(p["name"],args);content=r.get("content")
        if provider=="nuxt_ui":content=[{"type":"text","text":canonical(nuxt_ui_project(route,r,args)).decode("utf-8")}]
        if provider=="nuxt_docs":content=[{"type":"text","text":canonical(nuxt_project(route,r,args)).decode("utf-8")}]
        if provider=="svelte_docs":content=[{"type":"text","text":canonical(svelte_project(route,r,args)).decode("utf-8")}]
        if provider=="grep_public":content=[{"type":"text","text":canonical(grep_project(r,args)).decode("utf-8")}]
        if p.get("structuredOnly"):
            d=r.get("structuredContent")
            if r.get("isError") or not isinstance(d,dict):raise ProviderError("Missing reviewed structured metadata")
            if provider=="pubmed_public":d=p03d_project(route,d,args)
            elif route.startswith("siemens.public_"):d=p03c_map(route,d,args)
            elif route=="siemens.datasheet":
                if d.get("hasTechnicalData") is not True or type(d.get("propertyCount")) is not int or not d["propertyCount"] or not isinstance(d.get("sections"),list) or not d["sections"] or d.get("articleNumber","").upper()!=args["articleNumber"].upper():raise ProviderError("No matching technical data")
            elif type(d.get("total")) is not int or not isinstance(d.get("partners"),list) or not d["partners"] or len(d["partners"])>args["limit"]:raise ProviderError("No bounded partner results")
            content=[{"type":"text","text":canonical(d).decode("utf-8") if isinstance(canonical(d),bytes) else canonical(d)}]
        if r.get("isError") or not isinstance(content,list) or any(x.get("type")!="text" or not isinstance(x.get("text"),str) for x in content):raise ProviderError("Unsupported upstream content")
        if provider=="earthdata":
            try:
                from security_boundary import parse_provider_json
                decoded=[parse_provider_json(x["text"].encode("utf-8",errors="strict")) for x in content]
                if not decoded or any(not isinstance(x,dict) or x.get("status")!="success" for x in decoded):raise ValueError
            except (ValueError,TypeError):raise ProviderError("Earthdata discovery failed or returned invalid content") from None
        return {"provider":provider,"upstream_tool":p["name"],"schema_sha256":digest(p["schema"]),"content":[{"type":"text","text":x["text"][:120000],**({"truncated":True,"original_chars":len(x["text"])} if len(x["text"])>120000 else {})} for x in content]}
    finally:locks[provider].release();global_gate.release()
def routes():
    return {name:Route("Direct public MCP: "+p["name"],p["endpoint"],"public_read",lambda a,http,n=name:execute(n,a),lambda a,n=name:validate(n,a),p["name"],p.get("publicInputSchema",p["schema"])) for name,p in PINS.items()}
