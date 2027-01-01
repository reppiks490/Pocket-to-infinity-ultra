"""Census ACS 1-year public documentation metadata only (no data queries)."""
import re,json,hashlib,datetime
from urllib.request import Request,build_opener,HTTPRedirectHandler
BASE="https://api.census.gov/data/"
MAX=1000000
class NoRedirect(HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs): raise ValueError("redirect refused")
def plan(op,a):
 if not isinstance(a,dict) or op not in {"group","variable","geography","group_index"}:raise ValueError("unknown route")
 keys={"year","group"} if op=="group" else {"year","variable"} if op=="variable" else {"year"} if op=="geography" else {"year","prefix"}
 if set(a)!=keys or type(a["year"]) is not int or not 2015<=a["year"]<=2025:raise ValueError("invalid field set or year")
 base=BASE+str(a["year"])+"/acs/acs1/"
 if op=="group":
  if not isinstance(a["group"],str) or not re.fullmatch(r"[BC][0-9]{5}[A-Z]?",a["group"]):raise ValueError("invalid group")
  return base+"groups/"+a["group"]+".json"
 if op=="variable":
  if not isinstance(a["variable"],str) or not re.fullmatch(r"[BC][0-9]{5}[A-Z]?_[0-9]{3}[A-Z]{1,2}",a["variable"]):raise ValueError("invalid variable")
  return base+"variables/"+a["variable"]+".json"
 if op=="group_index":
  if not isinstance(a["prefix"],str) or not re.fullmatch(r"[BC][0-9]{1,5}[A-Z]?",a["prefix"]):raise ValueError("invalid prefix")
  return base+"groups.json"
 return base+"geography.json"
def project(op,a,d):
 if not isinstance(d,dict):raise ValueError("unexpected JSON")
 if op=="variable":
  if d.get("name")!=a["variable"] or not all(isinstance(d.get(k),str) for k in ("label","concept","predicateType","group")):raise ValueError("variable identity mismatch")
  return {k:d[k] for k in ("name","label","concept","predicateType","group")}
 if op=="group":
  v=d.get("variables")
  if not isinstance(v,dict):raise ValueError("group metadata missing")
  rows=[{"name":k,**{f:x[f] for f in ("label","concept","predicateType","group") if f in x and isinstance(x[f],str)}} for k,x in sorted(v.items()) if isinstance(x,dict) and k.startswith(a["group"]+"_") and x.get("group")==a["group"] and isinstance(x.get("label"),str)]
  if not rows:raise ValueError("group identity mismatch")
  return {"group":a["group"],"matching_count":len(rows),"variables":rows[:50]}
 if op=="group_index":
  groups=d.get("groups")
  if not isinstance(groups,list):raise ValueError("group index missing")
  rows=[{k:x[k] for k in ("name","description","variables") if k in x and isinstance(x[k],str)} for x in groups if isinstance(x,dict) and isinstance(x.get("name"),str) and x["name"].startswith(a["prefix"])]
  return {"prefix":a["prefix"],"matching_count":len(rows),"groups":sorted(rows,key=lambda x:x["name"])[:50]}
 f=d.get("fips")
 if not isinstance(f,list) or not f:raise ValueError("geographies missing")
 rows=[{k:x[k] for k in ("name","geoLevelDisplay","referenceDate","requires","wildcard","optionalWithWCFor") if k in x} for x in f if isinstance(x,dict) and isinstance(x.get("name"),str)]
 if not rows:raise ValueError("geographies unavailable")
 return {"count":len(rows),"geographies":rows[:50]}
def execute(op,a):
 url=plan(op,a)
 with build_opener(NoRedirect()).open(Request(url,headers={"Accept":"application/json","User-Agent":"Pocket research/1.0"}),timeout=15) as f:raw=f.read(MAX+1)
 if len(raw)>MAX:raise ValueError("oversize response")
 return {"operation":op,"url":url,"sha256":hashlib.sha256(raw).hexdigest(),"retrieved_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"record":project(op,a,json.loads(raw))}
