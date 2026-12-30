"""Additional fixed unauthenticated public metadata reads; no writes, downloads or inference."""
from urllib.parse import urlencode,quote
from pocket_executor import Route,Refused,ProviderError,GH,HF,fields,pair,limit,strval,ref_args,pr_args,chosen
DESCRIPTIONS={
"github.issue":"Public GitHub issue metadata","github.branches":"Public branch heads","github.tags":"Public tag heads","github.releases":"Public release metadata","github.workflow_runs":"Public GitHub Actions recent runs","github.check_runs":"Public checks for an exact ref","huggingface.model_search":"Public Hub model search","huggingface.dataset_search":"Public Hub dataset search"}
def validate(route,args):
    if route=="github.issue":return pr_args(args)
    if route.startswith("github."):
        if route=="github.check_runs":
            a=fields(args,("repo","ref"),("limit",));return {**ref_args({"repo":a["repo"],"ref":a["ref"]}),"limit":limit(a.get("limit",10),30)}
        a=fields(args,("repo",),("limit",));return {"repo":pair(a),"limit":limit(a.get("limit",10),30)}
    a=fields(args,("query",),("limit",));return {"query":strval(a["query"],100),"limit":limit(a.get("limit",10),30)}
def route_handler(route,a,http):
    if route=="github.issue":
        d=http(GH+"/repos/"+a["repo"]+"/issues/"+str(a["number"]))
        if not isinstance(d,dict) or d.get("number")!=a["number"]:raise ProviderError("issue identity mismatch")
        return chosen(d,("number","state","title","created_at","updated_at","closed_at","html_url"))
    if route.startswith("github."):
        suffix={"github.branches":"branches","github.tags":"tags","github.releases":"releases","github.workflow_runs":"actions/runs","github.check_runs":"commits/"+quote(a.get("ref",""),safe="")+"/check-runs"}[route]
        d=http(GH+"/repos/"+a["repo"]+"/"+suffix+"?"+urlencode({"per_page":a["limit"]}))
        if route in ("github.workflow_runs","github.check_runs"):
            d=d.get("workflow_runs" if route=="github.workflow_runs" else "check_runs") if isinstance(d,dict) else None
    else:
        d=http(HF+"/api/"+("models" if route=="huggingface.model_search" else "datasets")+"?"+urlencode({"search":a["query"],"limit":a["limit"]}))
    if not isinstance(d,list) or len(d)>a["limit"] or any(not isinstance(x,dict) for x in d):raise ProviderError("invalid bounded list")
    out=[]
    for x in d:
        if route in ("github.branches","github.tags"):
            sha=x.get("commit",{}).get("sha")
            if not isinstance(x.get("name"),str) or not valid_sha(sha):raise ProviderError("missing Git identity")
            out.append({"name":x["name"],"sha":sha,**chosen(x,("protected",))})
        elif route=="github.releases":
            if type(x.get("id")) is not int or not isinstance(x.get("tag_name"),str) or x.get("draft") is not False:raise ProviderError("non-public or malformed release")
            out.append(chosen(x,("id","tag_name","draft","prerelease","published_at","html_url","name")))
        elif route in ("github.workflow_runs","github.check_runs"):
            if type(x.get("id")) is not int or not valid_sha(x.get("head_sha")) or not isinstance(x.get("status"),str):raise ProviderError("missing run identity")
            out.append(chosen(x,("id","head_sha","status","conclusion","name","html_url","created_at","updated_at","completed_at")))
        else:
            if not isinstance(x.get("id"),str) or x.get("private") is True:raise ProviderError("non-public or malformed Hub item")
            out.append(chosen(x,("id","private","pipeline_tag","downloads","likes","gated","lastModified","sha")))
    return out
def valid_sha(x):
    import re
    return isinstance(x,str) and bool(re.fullmatch("[0-9a-f]{40}",x))
def routes():
    return {r:Route(d,GH if r.startswith("github.") else HF,"public_read",lambda a,http,r=r:route_handler(r,a,http),lambda a,r=r:validate(r,a)) for r,d in DESCRIPTIONS.items()}
