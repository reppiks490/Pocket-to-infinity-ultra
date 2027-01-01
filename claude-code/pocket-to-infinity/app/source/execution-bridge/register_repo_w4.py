"""Reviewed public GitHub metadata endpoints; use existing bounded shared HTTP."""
from pocket_executor import Route, fields, pair, Refused, ProviderError, chosen, sha_value
from urllib.parse import quote
import re
ROOT="https://api.github.com/repos/"
DESC={"github.community_documents":"Public repository contributor documentation presence","github.languages":"Public repository language byte totals","github.topics":"Public repository topic labels","github.license_metadata":"Provider-reported repository license metadata","github.release_by_tag":"Exact public release metadata by tag"}
def validate(route,a):
 a=fields(a,("repo","tag") if route=="github.release_by_tag" else ("repo",))
 out={"repo":pair(a)}
 if route=="github.release_by_tag":
  if type(a["tag"]) is not str or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}",a["tag"]):raise Refused("tag")
  out["tag"]=a["tag"]
 return out
def execute(route,a,http):
 suffix={"github.community_documents":"community/profile","github.languages":"languages","github.topics":"topics","github.license_metadata":"license","github.release_by_tag":"releases/tags/"+quote(a.get("tag",""),safe="")}[route]
 d=http(ROOT+a["repo"]+"/"+suffix)
 if not isinstance(d,dict):raise ProviderError("Expected metadata object")
 if route=="github.community_documents":
  fs=d.get("files")
  if not isinstance(fs,dict):raise ProviderError("Community documentation metadata absent")
  repo=a["repo"].lower();owner=repo.split("/",1)[0];fields={}
  for k in ("readme","contributing","license","code_of_conduct_file"):
   x=fs.get(k)
   if x is None:fields[k]="not_reported";continue
   link=x.get("html_url") if isinstance(x,dict) else None
   if not isinstance(link,str):raise ProviderError("Community document identity absent")
   if link.lower().startswith("https://github.com/"+repo+"/blob/"):fields[k]="repository"
   elif link.lower().startswith("https://github.com/"+owner+"/.github/blob/"):fields[k]="owner_default"
   else:raise ProviderError("Community document identity mismatch")
  if "repository" not in fields.values():raise ProviderError("Repository document identity unverified")
  return {"repo":a["repo"],"documents":fields,"scope":"PROVIDER_REPORTED_CONTRIBUTOR_DOCUMENTATION_NOT_SECURITY_ASSESSMENT"}
 if route=="github.languages":
  if len(d)>200 or any(not isinstance(k,str) or not 1<=len(k)<=80 or type(v)is not int or not 0<=v<=2**53-1 for k,v in d.items()):raise ProviderError("Language schema")
  return {"bytes_by_language":dict(sorted(d.items()))}
 if route=="github.topics":
  n=d.get("names")
  if not isinstance(n,list) or len(n)>100 or any(type(v)is not str or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,49}",v) for v in n):raise ProviderError("Topic schema")
  return {"topics":sorted(set(n))}
 if not isinstance(d.get("url"),str) or not d["url"].lower().startswith((ROOT+a["repo"]+"/").lower()):raise ProviderError("Repository identity mismatch")
 if route=="github.license_metadata":
  l=d.get("license")
  if not isinstance(l,dict) or any(not isinstance(l.get(k),str) or not 1<=len(l[k].strip())<=200 for k in ("key","name","spdx_id")) or not isinstance(d.get("path"),str) or not 1<=len(d["path"])<=500 or not sha_value(d.get("sha")):raise ProviderError("License schema")
  return {"repo":a["repo"],"file":d.get("path"),"blob_sha":d["sha"],"license":chosen(l,("key","name","spdx_id")),"scope":"provider_reported_license_not_legal_review"}
 if d.get("tag_name")!=a["tag"] or d.get("draft") is not False or type(d.get("id"))is not int or not isinstance(d.get("published_at"),str):raise ProviderError("Release identity mismatch")
 return chosen(d,("id","tag_name","published_at","prerelease","immutable","html_url"))
def routes():
 result={}
 for route,desc in DESC.items():
  props={"repo":{"type":"string","pattern":"^[A-Za-z0-9][A-Za-z0-9_.-]{0,99}/[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$"}}
  if route=="github.release_by_tag":props["tag"]={"type":"string","pattern":"^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$"}
  result[route]=Route(desc,ROOT,"public_read",lambda a,http,r=route:execute(r,a,http),lambda a,r=route:validate(r,a),input_schema={"type":"object","properties":props,"required":list(props),"additionalProperties":False})
 return result
