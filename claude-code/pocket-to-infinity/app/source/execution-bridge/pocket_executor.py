"""Pocket to Infinity: isolated, deny-by-default execution bridge.
No accounts, secrets, shell commands, paid providers or trading routes are enabled.
"""
from __future__ import annotations
import argparse, hashlib, json, math, re, statistics, sys, time, uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import urlencode, quote, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError

POCKET = "https://pocket-to-infinity.orange-cake-1541.chatgpt.site"
GH = "https://api.github.com"
HF = "https://huggingface.co"
MAX_RESPONSE = 2_000_000
MAX_INPUT = 32_768

class Refused(ValueError): pass
class ProviderError(RuntimeError): pass
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ProviderError("redirect refused")

def canonical(v):
    return json.dumps(v, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()
def digest(v): return hashlib.sha256(canonical(v)).hexdigest()
def now(): return datetime.now(timezone.utc).isoformat()
def obj(v):
    if not isinstance(v, dict): raise Refused("arguments must be an object")
    return v
def fields(args, required, optional=()):
    a=obj(args)
    if set(a)-set(required)-set(optional): raise Refused("unexpected argument")
    if set(required)-set(a): raise Refused("missing required argument")
    if len(canonical(a))>MAX_INPUT: raise Refused("input too large")
    return a
def strval(v, maxlen=256):
    if not isinstance(v,str) or not v.strip() or len(v)>maxlen: raise Refused("invalid string")
    return v
def slug(v):
    v=strval(v,100)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*",v) or v in (".",".."):
        raise Refused("invalid repository component")
    return v
def pair(a, k="repo"):
    v=strval(a[k],201).split("/")
    if len(v)!=2: raise Refused("expected owner/name")
    return "/".join(slug(x) for x in v)
def limit(v, maximum=100):
    if type(v) is not int or not 1<=v<=maximum: raise Refused("invalid limit")
    return v
def chosen(d, keys): return {k:d[k] for k in keys if k in d}
def http_json(url, payload=None):
    parsed=urlsplit(url)
    if parsed.scheme!="https" or parsed.netloc not in (urlsplit(POCKET).netloc,"api.github.com","huggingface.co") or parsed.fragment or parsed.username:
        raise Refused("destination outside audited public endpoints")
    headers={"Accept":"application/json","User-Agent":"Pocket-Execution-Proof/0.1"}
    body=None
    if payload is not None: body=canonical(payload);headers["Content-Type"]="application/json"
    try:
        req=Request(url,data=body,headers=headers,method="POST" if body is not None else "GET")
        with build_opener(NoRedirect()).open(req,timeout=12) as response:
            if response.status != 200: raise ProviderError(f"HTTP {response.status}")
            if "json" not in response.headers.get("Content-Type","").lower(): raise ProviderError("non-JSON response")
            raw=response.read(MAX_RESPONSE+1)
            if len(raw)>MAX_RESPONSE: raise ProviderError("response too large")
        from security_boundary import parse_provider_json
        try:data=parse_provider_json(raw)
        except (TypeError,ValueError,UnicodeError):raise ProviderError("Invalid or excessive provider JSON; no retry") from None
        if isinstance(data,dict) and ("error" in data or data.get("isError") is True):
            raise ProviderError("provider returned error")
        return data
    except HTTPError as e: raise ProviderError(f"HTTP {e.code}; no retry") from None
    except (URLError,TimeoutError,json.JSONDecodeError) as e: raise ProviderError(type(e).__name__) from None

@dataclass(frozen=True)
class Route:
    description: str
    source: str
    kind: str
    handler: object
    validate: object
    provider_tool: str | None = None
    input_schema: dict | None = None

def noargs(a): return fields(a,())
def search_args(a):
    a=fields(a,("query",),("kind","limit"))
    q=strval(a["query"],512); k=a.get("kind","any")
    if k not in ("any","tool","skill","repository","plugin","mcp","ecosystem","model","space","dataset","workflow","adapter","frontier","recipe","plugin_lead"):
        raise Refused("unknown catalog kind")
    return {"operation":"search","query":q,"kind":k,"limit":limit(a.get("limit",10),20)}
def get_args(a):
    a=fields(a,("query",),("kind",))
    z=search_args({**a,"limit":1});z["operation"]="get";z.pop("limit");return z
def repo_args(a): return {"repo":pair(fields(a,("repo",)))}
def ref_args(a):
    a=fields(a,("repo","ref"));ref=strval(a["ref"],100)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*",ref):raise Refused("use a single branch name or SHA")
    return {"repo":pair(a),"ref":ref}
def pr_args(a):
    a=fields(a,("repo","number"));return {"repo":pair(a),"number":limit(a["number"],10_000_000)}
def model_args(a): return {"model":pair(fields(a,("model",)),"model")}
def dataset_args(a): return {"dataset":pair(fields(a,("dataset",)),"dataset")}
def nums(a):
    a=fields(a,("values",));v=a["values"]
    if not isinstance(v,list) or not 1<=len(v)<=1000 or any(type(x) not in (int,float) or not math.isfinite(x) or abs(x)>1e100 for x in v):raise Refused("invalid numeric sample")
    return {"values":v}
def hash_args(a):
    a=fields(a,("text",));v=a["text"]
    if not isinstance(v,str) or len(v)>16000:raise Refused("invalid text")
    return a
def pocket_result(d):
    if not isinstance(d,dict) or not isinstance(d.get("result"),dict):raise ProviderError("invalid Pocket envelope")
    r=d["result"]
    if "error" in r or r.get("isError") is True:raise ProviderError("Pocket lookup failed")
    return r
def matching_public_repo(d,repo):
    return (isinstance(d,dict) and type(d.get("full_name")) is str
            and d["full_name"].lower()==repo.lower() and d.get("private") is False)
def safe_repo(d,repo):
    if not matching_public_repo(d,repo):raise ProviderError("Repository identity missing, mismatched, or not verified public")
    return chosen(d,("full_name","private","default_branch","description","html_url","pushed_at","archived","license"))
def sha_value(v):
    return type(v) is str and re.fullmatch(r"[0-9a-f]{40}",v) is not None
def safe_pr(d,repo,number):
    if not isinstance(d,dict) or type(d.get("number")) is not int or d["number"]!=number:
        raise ProviderError("Pull request number missing or mismatched")
    head,base=d.get("head"),d.get("base")
    if not isinstance(head,dict) or not isinstance(base,dict) or not sha_value(head.get("sha")) or not sha_value(base.get("sha")):
        raise ProviderError("Incomplete pull request head/base revision")
    if not matching_public_repo(base.get("repo"),repo):raise ProviderError("Pull request base repository missing, mismatched, or not verified public")
    if d.get("state") not in ("open","closed") or type(d.get("merged")) is not bool or d["merged"] and d["state"]!="closed":
        raise ProviderError("Incomplete or inconsistent pull request state")
    if ("draft" in d and type(d["draft"]) is not bool) or ("mergeable" in d and d["mergeable"] is not None and type(d["mergeable"]) is not bool):
        raise ProviderError("Invalid optional pull request status fields")
    return {**chosen(d,("number","title","state","draft","merged","mergeable","html_url","updated_at")),"head":head["sha"],"base":base["sha"]}
def safe_commit(d,ref):
    if not isinstance(d,dict) or not sha_value(d.get("sha")):raise ProviderError("Missing commit digest")
    if re.fullmatch(r"[0-9a-fA-F]{40}",ref) and d["sha"]!=ref.lower():raise ProviderError("Returned commit does not match requested exact revision")
    commit=d.get("commit")
    if not isinstance(commit,dict) or not isinstance(commit.get("message"),str):raise ProviderError("Incomplete public commit metadata")
    return {"sha":d["sha"],"html_url":d.get("html_url"),"message":commit["message"][:4000]}
def safe_model(d,requested,model):
    if not isinstance(d,dict) or d.get("private") is not False:
        raise ProviderError("Hub metadata missing explicit public state")
    ids=[d[k] for k in ("id","modelId") if k in d]
    if not ids or not model and "id" not in d or any(type(v) is not str or v!=requested for v in ids):
        raise ProviderError("Hub metadata identity missing or mismatched")
    return chosen(d,("id","modelId","private","gated","pipeline_tag","library_name","sha","lastModified","tags","downloads","likes"))
def summarize(a):
    v=a["values"];return {"count":len(v),"minimum":min(v),"maximum":max(v),"mean":statistics.fmean(v),"median":statistics.median(v),"population_stddev":statistics.pstdev(v)}
ROUTES={
"pocket.overview":Route("Live Pocket registry counts",POCKET+"/api/overview","public_read",lambda a,http:http(POCKET+"/api/overview"),noargs),
"pocket.search":Route("Search Pocket's published records",POCKET+"/api/invoke","public_read",lambda a,http:pocket_result(http(POCKET+"/api/invoke",a)),search_args),
"pocket.get":Route("Retrieve exact published registry entry",POCKET+"/api/invoke","public_read",lambda a,http:pocket_result(http(POCKET+"/api/invoke",a)),get_args),
"github.repository":Route("Public GitHub repository metadata",GH,"public_read",lambda a,http:safe_repo(http(GH+"/repos/"+a["repo"]),a["repo"]),repo_args),
"github.commit":Route("Public GitHub commit or branch revision",GH,"public_read",lambda a,http:safe_commit(http(GH+"/repos/"+a["repo"]+"/commits/"+quote(a["ref"],safe="")),a["ref"]),ref_args),
"github.pull_request":Route("Public GitHub pull request state",GH,"public_read",lambda a,http:safe_pr(http(GH+"/repos/"+a["repo"]+"/pulls/"+str(a["number"])),a["repo"],a["number"]),pr_args),
"huggingface.model":Route("Public Hugging Face model metadata, not inference",HF,"public_read",lambda a,http:safe_model(http(HF+"/api/models/"+a["model"]),a["model"],True),model_args),
"huggingface.dataset":Route("Public Hugging Face dataset metadata, not its raw rows",HF,"public_read",lambda a,http:safe_model(http(HF+"/api/datasets/"+a["dataset"]),a["dataset"],False),dataset_args),
"math.summary":Route("Deterministic descriptive statistics","local Python standard library","local_compute",lambda a,http:summarize(a),nums),
"math.sha256":Route("SHA-256 of supplied UTF-8 text","local Python standard library","local_compute",lambda a,http:{"sha256":hashlib.sha256(a["text"].encode()).hexdigest(),"bytes":len(a["text"].encode())},hash_args),
}

# Owner-reviewed binding interface for additional existing native connectors; caller cannot supply arbitrary code or URLs.
class Executor:
    def __init__(self,http=http_json,approved_bindings=None):
        self.http=http; self.routes=dict(ROUTES)
        from analytics import routes as analytics_routes
        self.routes.update(analytics_routes())
        from public_routes import routes as public_routes
        self.routes.update(public_routes())
        from transforms import routes as transforms_routes
        self.routes.update(transforms_routes())
        from upstream_public import routes as upstream_routes
        self.routes.update(upstream_routes())
        from universe_rest import routes as universe_rest_routes
        self.routes.update(universe_rest_routes())
        from galaxy_compute import routes as galaxy_routes
        self.routes.update(galaxy_routes())
        from research_retrieval import routes as research_routes
        self.routes.update(research_routes())
        from developer_compute import routes as developer_routes
        self.routes.update(developer_routes())
        from structured_data import routes as structured_routes
        self.routes.update(structured_routes())
        from p11_graph import routes as p11_routes
        self.routes.update(p11_routes())
        from p11_graph2 import routes as p11_graph2_routes
        self.routes.update(p11_graph2_routes())
        from p11_graph3 import routes as p11_graph3_routes
        self.routes.update(p11_graph3_routes())
        from p11_graph4 import routes as p11_graph4_routes
        self.routes.update(p11_graph4_routes())
        from p11_graph5 import routes as p11_graph5_routes
        self.routes.update(p11_graph5_routes())
        from discovery import routes as discovery_routes
        self.routes.update(discovery_routes())
        from p11_graph6 import routes as p11_graph6_routes
        self.routes.update(p11_graph6_routes())
        from p11_graph7 import routes as p11_graph7_routes
        self.routes.update(p11_graph7_routes())
        from p11_graph8 import routes as p11_graph8_routes
        self.routes.update(p11_graph8_routes())
        from p11_graph9 import routes as p11_graph9_routes
        self.routes.update(p11_graph9_routes())
        from p11_graph10 import routes as p11_graph10_routes
        self.routes.update(p11_graph10_routes())
        from p11_graph11 import routes as p11_graph11_routes
        self.routes.update(p11_graph11_routes())
        from p11_graph12 import routes as p11_graph12_routes
        self.routes.update(p11_graph12_routes())
        from p11_graph13 import routes as p11_graph13_routes
        self.routes.update(p11_graph13_routes())
        from p11_graph14 import routes as p11_graph14_routes
        self.routes.update(p11_graph14_routes())
        from p11_graph15 import routes as p11_graph15_routes
        self.routes.update(p11_graph15_routes())
        from p11_graph16 import routes as p11_graph16_routes
        self.routes.update(p11_graph16_routes())
        from design_artifacts import routes as design_artifact_routes
        self.routes.update(design_artifact_routes())
        from register_docs import additional_routes as docs_routes
        from register_census import additional_routes as census_routes
        from register_table_tools import routes as table_routes
        from register_repo_w4 import routes as repo_w4_routes
        from register_w6_compute import routes as w6_routes
        from register_v31_language import routes as v31_language_routes
        from capability_kit import routes as v34_audit_routes
        for added in (docs_routes(),census_routes(),table_routes(),repo_w4_routes(),w6_routes(),v31_language_routes(),v34_audit_routes()):
            if set(added)&set(self.routes): raise RuntimeError("route collision")
            self.routes.update(added)
        from doc_retrieval import routes as c_docs_routes
        c_docs={k:v for k,v in c_docs_routes().items() if k in {"docs.measurements","docs.coverage","docs.verify_quotes"}}
        if set(c_docs)&set(self.routes):raise RuntimeError("route collision")
        self.routes.update(c_docs)
        from register_f_sheet_w38 import routes as f_sheet_routes
        f_sheet=f_sheet_routes()
        if set(f_sheet)&set(self.routes):raise RuntimeError("route collision")
        self.routes.update(f_sheet)
        from visualization_artifacts import routes as basic_viz
        from visualization_advanced import routes as advanced_viz
        c_viz={"viz.box_plot":basic_viz()["viz.box_plot"],**advanced_viz()}
        if set(c_viz)&set(self.routes):raise RuntimeError("route collision")
        self.routes.update(c_viz)
        from field_tools import routes as c_field_routes
        c_field=c_field_routes()
        if set(c_field)&set(self.routes):raise RuntimeError("route collision")
        self.routes.update(c_field)
        from raster_pack import routes as h_raster_routes
        h_raster=h_raster_routes()
        if set(h_raster)&set(self.routes):raise RuntimeError("route collision")
        self.routes.update(h_raster)


        self._bind_packaged_catalog()
        self._workflow_builtin_routes=dict(self.routes)
        for name,route in (approved_bindings or {}).items():
            if not re.fullmatch(r"[a-z][a-z0-9_.-]{2,80}",name) or name in self.routes or not isinstance(route,Route) or route.kind not in ("public_read","local_compute"):
                raise Refused("binding must be distinct and reviewed as no-cost public read or local compute")
            self.routes[name]=route
    def _bind_packaged_catalog(self):
        """Direct SDK/CLI imports from an extracted portable package stay offline.

        The development checkout retains its intentionally public Pocket routes.
        Recognize only the shipped source/ layout with a portable-root marker.
        A broken packaged catalog must not silently fall back to a public GET.
        Operator-provided --bundled-catalog remains an explicit override.
        """
        from pathlib import Path
        module=Path(__file__).resolve()
        source=module.parent.parent
        if module.parent.name!="execution-bridge" or source.name!="source":
            return
        root=source.parent
        if not any((root/name).is_file() for name in ("MCPLaunch.py","Launch.py","ROUTE-INVENTORY.json","Pocket-Galaxy.html")):
            return
        try:
            from offline_catalog import Catalog
            catalog=Catalog(source/"remote-registry.json.gz")
            if (not all(isinstance(catalog.data.get(k),str) and catalog.data[k].strip() for k in ("name","version"))
                    or not sum(catalog.counts.values())):
                raise Refused("Bundled registry metadata incomplete")
            self.routes.update(catalog.routes())
        except (ImportError,OSError,ValueError,TypeError,KeyError,AttributeError,RecursionError,OverflowError):
            # Keep every other legitimate local route available. The three
            # packaged catalog operations explicitly refuse before dispatch.
            def unavailable(*_):
                raise Refused("Bundled registry unavailable; extract or verify the complete portable archive. No public fallback.")
            self.routes.update({name:Route("Bundled registry unavailable","bundled registry unavailable",
                                           "local_compute",unavailable,unavailable)
                                for name in ("pocket.overview","pocket.search","pocket.get")})
    def list(self):
        return [{"route":n,"description":r.description,"source":r.source,"kind":r.kind,"state":"BOUND_NOT_YET_EXECUTED",**({"provider_tool":r.provider_tool} if r.provider_tool else {})} for n,r in sorted(self.routes.items())]
    def describe(self,name):
        if not isinstance(name,str) or name not in self.routes:return {"status":"UNBOUND"}
        r=self.routes[name]
        return {"status":"BOUND_ROUTE","route":name,"description":r.description,"source":r.source,"kind":r.kind,"provider_tool":r.provider_tool,"input_schema":json.loads(canonical(r.input_schema)) if r.input_schema is not None else None,"schema_sha256":digest(r.input_schema) if r.input_schema is not None else None}
    def list_page(self,query="",offset=0,limit=50):
        if not isinstance(query,str) or len(query)>256 or type(offset)is not int or not 0<=offset<=50000 or type(limit)is not int or not 1<=limit<=100:raise Refused("invalid bounded search or page")
        q=query.casefold()
        rows=[x for x in self.list() if q in (x["route"]+" "+x["description"]+" "+x["source"]+" "+x.get("provider_tool","")).casefold()]
        return {"routes":rows[offset:offset+limit],"total":len(rows),"offset":offset,"next_offset":offset+limit if offset+limit<len(rows) else None}
    def run(self,route,args,mode="plan"):
        ident=str(uuid.uuid4());started=now();t=time.monotonic();r=self.routes.get(route)
        base={"request_id":ident,"route":route,"started_at":started,"mode":mode,"attempted":False,"production_write_authorized":False,"paid_call_authorized":False,"trading_authorized":False}
        if not r:return {**base,"status":"UNBOUND","detail":"Catalog presence does not grant execution; connect and review a supported adapter."}
        try:
            if mode not in ("plan","execute"):raise Refused("invalid mode")
            a=r.validate(args);base.update({"input_sha256":digest(a),"source":r.source,"route_kind":r.kind})
            if mode=="plan":return {**base,"status":"READY_TO_TEST","detail":"Validated input; no provider call made."}
            base["attempted"]=True
            base["execution_permitted"]=True
            result=r.handler(a,self.http)
            if len(canonical(result))>MAX_RESPONSE:raise ProviderError("normalized output too large")
            return {**base,"status":"EXECUTED","evidence_grade":"local_compute" if r.kind=="local_compute" else "observed_public_read","finished_at":now(),"duration_ms":round((time.monotonic()-t)*1000),"result_sha256":digest(result),"result":result}
        except Refused as e:return {**base,"status":"REFUSED","detail":str(e)}
        except ProviderError as e:return {**base,"status":"PROVIDER_FAILED","detail":str(e)}
        except (ValueError,TypeError,OverflowError,KeyError,AttributeError):return {**base,"status":"REFUSED" if not base["attempted"] else "PROVIDER_FAILED","detail":"invalid input or provider result"}
        except Exception:return {**base,"status":"PROVIDER_FAILED","detail":"unexpected adapter error; no automatic retry"}

def main():
    p=argparse.ArgumentParser();p.add_argument("route",nargs="?");p.add_argument("--args",default="{}");p.add_argument("--execute",action="store_true")
    n=p.parse_args();e=Executor()
    print(json.dumps(e.list() if not n.route else e.run(n.route,json.loads(n.args),"execute" if n.execute else "plan"),indent=2))
if __name__=="__main__":main()
