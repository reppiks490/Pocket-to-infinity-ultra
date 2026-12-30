"""Deterministic, bounded analysis of caller-provided public metadata receipts.

This module does not fetch URLs, assert authenticity, or silently merge by title.
"""
import re
from datetime import datetime, timedelta
from calendar import monthrange
from urllib.parse import urlsplit
from pocket_executor import Route, Refused, fields, strval

DESCRIPTIONS={
 "research.identifiers":"Validate and canonicalize DOI, PMID, PMCID, ORCID, ISSN and ISBN-13 identifiers; checksums are not authenticity.",
 "research.bibliography_collision":"Find title collisions across distinct exact DOI identities; retain every source observation, never merge by title.",
 "research.publication_interval":"Evaluate partial publication dates as UTC intervals against an exact cutoff, preserving ambiguity.",
 "research.attestation_history":"Detect source observation conflicts and change/revert histories using exact timestamps and supplied SHA-256 digests.",
 "research.citation_coverage":"Measure resolution coverage of bibliography IDs against exact known IDs, retaining unresolved and duplicate mentions.",
 "research.citation_links":"Construct directed Europe PMC citation edges with exact source IDs and observed provenance.",
 "research.reconcile":"Reconcile Crossref and Europe PMC result envelopes by exact DOI; retain disagreements and provenance.",
 "research.query_plan":"Compose bounded literal searches for Crossref and Europe PMC without dispatching requests.",
 "research.cutoff":"Distinguish publication precision and observation-time eligibility relative to a strict UTC cutoff.",
 "research.revision_diff":"Compare normalized metadata for a single exact DOI from the same source; report changed fields."
}
DESCRIPTIONS.update({'research.citation_chronology': 'Audit citation publication chronology using exact identifiers and partial-date intervals, without authenticity claims.', 'research.source_agreement': 'Compare latest pre-cutoff digest observations per source label; expose conflicts without asserting source independence.', 'research.query_overlap': 'Compare exact identifier overlap and duplicate observations in two supplied search result snapshots.'})
DOI=re.compile(r"10\.[0-9]{4,9}/[a-z0-9._;()/:+%-]+",re.ASCII)
TERM=re.compile(r"[A-Za-z0-9][A-Za-z0-9 .-]{0,59}",re.ASCII)
TIME=re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
DATE=re.compile(r"[0-9]{4}(?:-[0-9]{2}(?:-[0-9]{2})?)?")
PROVIDERS={"api.crossref.org":"/works","www.ebi.ac.uk":"/europepmc/webservices/rest/"}
LIMIT=100
def ck(p,msg="Invalid or unsupported research input"):
 if not p: raise Refused(msg)
def safe_text(x,n=800):
 ck(isinstance(x,str) and len(x)<=n and not any(ord(c)<32 for c in x))
 return x.strip()
def normalize_doi(x):
 if x is None or x=="":return None
 x=safe_text(x,260).lower()
 if x.startswith("https://doi.org/"): x=x[16:]
 elif x.startswith("doi:"): x=x[4:]
 ck(bool(DOI.fullmatch(x)),"Invalid DOI")
 return x
def first(x):
 ck(isinstance(x,list) and len(x)<=10)
 return safe_text(x[0]) if x else ""
def norm(x):
 return re.sub(r"\s+"," ",x.strip().lower()).rstrip(".")
def year(x):
 if x in (None,""): return None
 if type(x) is int: ck(1000<=x<=9999); return x
 ck(isinstance(x,str) and re.fullmatch(r"[0-9]{4}",x))
 ck(1000<=int(x)<=9999)
 return int(x)
def count(x):
 if x is None:return None
 ck(type(x) is int and 0<=x<=2**53-1)
 return x
def parse_result(envelope):
 fields(envelope,("source_provider","source_url","records","returned_count"))
 p=envelope["source_provider"]; ck(isinstance(p,str) and p in PROVIDERS,"Unsupported source provider")
 u=safe_text(envelope["source_url"],2000)
 try: parsed=urlsplit(u)
 except ValueError: raise Refused("Invalid source URL") from None
 ck(parsed.scheme=="https" and parsed.netloc==p and not parsed.fragment and not parsed.username)
 ck((p=="api.crossref.org" and (parsed.path=="/works" or parsed.path.startswith("/works/"))) or (p=="www.ebi.ac.uk" and parsed.path.startswith(PROVIDERS[p])))
 records=envelope["records"]; rows=[records] if isinstance(records,dict) else records
 ck(isinstance(rows,list) and len(rows)<=LIMIT and type(envelope["returned_count"]) is int and len(rows)==envelope["returned_count"])
 out=[]
 for i,r in enumerate(rows):
  ck(isinstance(r,dict))
  if p=="api.crossref.org":
   doi=normalize_doi(r.get("DOI")); title=first(r.get("title",[])); journal=first(r.get("container-title",[]))
   published=r.get("published",{});ck(isinstance(published,dict))
   parts=published.get("date-parts",[]); ck(isinstance(parts,list))
   ys=parts[0] if parts else [];ck(isinstance(ys,list) and len(ys)<=3)
   y=year(ys[0]) if ys else None
   citations=count(r.get("is-referenced-by-count")); identity=doi
  else:
   doi=normalize_doi(r.get("doi"));title=safe_text(r.get("title",""));journal=safe_text(r.get("journalTitle",""));y=year(r.get("pubYear"));citations=count(r.get("citedByCount"))
   src=safe_text(r.get("source",""),20); ident=safe_text(r.get("id",""),100);identity=src+":"+ident if src and ident else None
  out.append({"doi":doi,"title":title,"journal":journal,"year":y,"citation_count":citations,"provider":p,"source_url":u,"provider_id":identity,"record_index":i})
 return out
def exact_time(x):
 ck(isinstance(x,str) and TIME.fullmatch(x),"Use exact UTC seconds")
 try: d=datetime.strptime(x,"%Y-%m-%dT%H:%M:%SZ")
 except ValueError:raise Refused("Invalid timestamp") from None
 ck(d.year>=1000);return x
def date_or_time(x):
 if isinstance(x,str) and TIME.fullmatch(x):return exact_time(x)
 ck(isinstance(x,str) and DATE.fullmatch(x) and int(x[:4])>=1000)
 try:
  datetime.strptime(x+("-01-01" if len(x)==4 else "-01" if len(x)==7 else ""),"%Y-%m-%d")
 except ValueError:raise Refused("Invalid publication date") from None
 return None
ID_TYPES=("doi","pmid","pmcid","orcid","issn","isbn13")
def exact_identifier(kind,value):
 ck(kind in ID_TYPES and isinstance(value,str) and 1<=len(value)<=260 and value==value.strip())
 if kind=="doi":
  value=normalize_doi(value);ck(value is not None and not re.search(r"%(?![0-9a-f]{2})",value),"Malformed percent escape")
 elif kind=="pmid": ck(bool(re.fullmatch(r"[1-9][0-9]{0,9}",value)))
 elif kind=="pmcid":
  value=value.upper();ck(bool(re.fullmatch(r"PMC[1-9][0-9]{0,9}",value)))
 elif kind=="orcid":
  ck(bool(re.fullmatch(r"[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{3}[0-9Xx]",value)))
  value=value.upper();d=value.replace("-","");total=0
  for c in d[:15]:total=(total+int(c))*2
  check=(12-total%11)%11;ck(d[-1]==("X" if check==10 else str(check)),"ORCID checksum mismatch")
 elif kind=="issn":
  value=value.upper();ck(bool(re.fullmatch(r"[0-9]{4}-[0-9]{3}[0-9X]",value)))
  d=value.replace("-","");ck((sum(int(c)*(8-i) for i,c in enumerate(d[:7]))+(10 if d[-1]=="X" else int(d[-1])))%11==0,"ISSN checksum mismatch")
 elif kind=="isbn13":
  ck(bool(re.fullmatch(r"97[89][0-9]{10}",value)))
  ck(sum(int(c)*(1 if i%2==0 else 3) for i,c in enumerate(value))%10==0,"ISBN-13 checksum mismatch")
 return kind+":"+value
def ident(obj):
 fields(obj,("kind","value"));ck(isinstance(obj["kind"],str))
 return exact_identifier(obj["kind"],obj["value"])
def rows(a,key,n=100,minn=1):
 r=a[key];ck(isinstance(r,list) and minn<=len(r)<=n);return r
def utc_bounds(x):
 exact=date_or_time(x)
 if exact:return exact,exact
 y=int(x[:4]);m=int(x[5:7]) if len(x)>=7 else 1;d=int(x[8:10]) if len(x)==10 else 1
 mm=m if len(x)>=7 else 12;dd=d if len(x)==10 else monthrange(y,mm)[1]
 return f"{y:04d}-{m:02d}-{d:02d}T00:00:00Z",f"{y:04d}-{mm:02d}-{dd:02d}T23:59:59Z"
def source_label(x):
 ck(isinstance(x,str) and bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}",x)),"Invalid source label")
 return x
def research_wave3(route,a):
 if route=="research.citation_chronology":
  fields(a,("citations",));result=[]
  for i,x in enumerate(rows(a,"citations")):
   fields(x,("citing","cited","citing_published","cited_published"))
   citing=ident(x["citing"]);cited=ident(x["cited"])
   ca=utc_bounds(x["citing_published"]) if x["citing_published"] is not None else None
   cb=utc_bounds(x["cited_published"]) if x["cited_published"] is not None else None
   if citing==cited:status="self_citation"
   elif ca is None or cb is None:status="missing_publication_date"
   elif cb[0]>ca[1]:status="cited_declared_after_citing"
   elif cb[1]<ca[0]:status="cited_declared_before_citing"
   else:status="overlapping_or_equal_publication_intervals"
   result.append({"index":i,"citing":citing,"cited":cited,"citing_interval":list(ca) if ca else None,"cited_interval":list(cb) if cb else None,"status":status})
  return {"citations":result,"evidence_scope":"declared_publication_dates_only_not_availability_or_citation_authenticity"}
 if route=="research.source_agreement":
  fields(a,("cutoff","observations"));cut=exact_time(a["cutoff"]);by_id={};future=[]
  for i,x in enumerate(rows(a,"observations")):
   fields(x,("identifier","source","observed_at","sha256"));key=ident(x["identifier"]);source=source_label(x["source"]);stamp=exact_time(x["observed_at"]);d=x["sha256"]
   ck(isinstance(d,str) and bool(re.fullmatch(r"[0-9a-f]{64}",d)))
   if stamp>cut:future.append(i);continue
   entries=by_id.setdefault(key,{}).setdefault(source,{})
   entries.setdefault(stamp,[]).append({"index":i,"sha256":d})
  out=[]
  for key,groups in sorted(by_id.items()):
   source_results=[];digests=set();conflict=False
   for src,times in sorted(groups.items()):
    latest=max(times);obs=times[latest];values=sorted({o["sha256"] for o in obs});digests.update(values)
    if len(values)>1:conflict=True
    source_results.append({"source":src,"latest_observed_at":latest,"digests":values,"indices":[o["index"] for o in obs],"earlier_observations":sum(len(v) for k,v in times.items() if k<latest)})
   status="conflicting_latest_observations" if conflict or len(digests)>1 else "matching_multiple_source_labels" if len(source_results)>1 else "single_source_label"
   out.append({"identifier":key,"status":status,"sources":source_results})
  return {"cutoff":cut,"works":out,"after_cutoff_indices":future,"evidence_scope":"caller_supplied_sources_digests_times_not_authenticated_or_independence_verified"}
 if route=="research.query_overlap":
  fields(a,("left","right"))
  def run(x):
   fields(x,("source","query_id","observed_at","identifiers"))
   source=source_label(x["source"]);qid=source_label(x["query_id"]);ts=exact_time(x["observed_at"]);ids=[ident(v) for v in rows(x,"identifiers",minn=0)]
   groups={}
   for i,k in enumerate(ids):groups.setdefault(k,[]).append(i)
   return {"source":source,"query_id":qid,"observed_at":ts,"mentions":len(ids),"unique":len(groups),"duplicates":[{"identifier":k,"indices":v} for k,v in sorted(groups.items()) if len(v)>1]},set(ids)
  l,ls=run(a["left"]);r,rs=run(a["right"])
  return {"left":l,"right":r,"intersection":sorted(ls&rs),"left_only":sorted(ls-rs),"right_only":sorted(rs-ls),"jaccard":{"numerator":len(ls&rs),"denominator":len(ls|rs)} if ls or rs else None,"evidence_scope":"observed_supplied_identifiers_only_not_recall_completeness_or_index_coverage"}
 raise Refused("Unknown research wave 3")

def research_extended(route,a):
 if route in {"research.citation_chronology","research.source_agreement","research.query_overlap"}:return research_wave3(route,a)
 if route=="research.identifiers":
  fields(a,("identifiers",));return {"canonical_ids":[ident(x) for x in rows(a,"identifiers")],"evidence_scope":"syntax_and_checksum_only"}
 if route=="research.bibliography_collision":
  fields(a,("results",));groups={};n=0
  for result in rows(a,"results",10):
   for row in parse_result(result):
    n+=1;ck(n<=LIMIT);key=norm(row["title"])
    if key:groups.setdefault(key,[]).append(row)
  collisions=[]
  for title,obs in groups.items():
   ids=list(dict.fromkeys(r["doi"] for r in obs if r["doi"]))
   if len(ids)>1:collisions.append({"normalized_title":title,"distinct_dois":ids,"observations":obs})
  return {"collisions":collisions,"records_examined":n,"identity_rule":"title_collision_is_not_identity","evidence_scope":"caller_supplied_metadata_not_authenticated"}
 if route=="research.publication_interval":
  fields(a,("cutoff","publications"));cut=exact_time(a["cutoff"]);out=[]
  for i,x in enumerate(rows(a,"publications")):
   lo,hi=utc_bounds(x);status="at_or_before_cutoff" if hi<=cut else "after_cutoff" if lo>cut else "straddles_cutoff"
   out.append({"index":i,"earliest":lo,"latest":hi,"status":status})
  return {"cutoff":cut,"intervals":out,"evidence_scope":"declared_date_precision_not_availability_proof"}
 if route=="research.attestation_history":
  fields(a,("observations",));groups={}
  for i,x in enumerate(rows(a,"observations")):
   fields(x,("identifier","source","observed_at","sha256"))
   key=ident(x["identifier"]);src=safe_text(x["source"],100)
   ck(bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}",src)))
   ts=exact_time(x["observed_at"]);dig=x["sha256"]
   ck(isinstance(dig,str) and bool(re.fullmatch(r"[0-9a-f]{64}",dig)))
   groups.setdefault((key,src),{}).setdefault(ts,[]).append({"sha256":dig,"index":i})
  histories=[]
  for (key,src),times in groups.items():
   timeline=[];previous=None;seen=set();reverts=conflicts=0
   for ts,obs in sorted(times.items()):
    ds=list(dict.fromkeys(x["sha256"] for x in obs))
    if len(ds)>1:status="conflict";conflicts+=1;previous=None
    else:
     d=ds[0]
     if previous==d:status="unchanged"
     elif d in seen:status="reappearance";reverts+=1
     elif previous is None:status="first_or_after_conflict"
     else:status="changed"
     seen.add(d);previous=d
    timeline.append({"observed_at":ts,"status":status,"observations":obs})
   histories.append({"identifier":key,"source":src,"ticks":timeline,"conflicts":conflicts,"reappearances":reverts})
  return {"histories":histories,"evidence_scope":"caller_supplied_digests_and_times_not_authenticated"}
 if route=="research.citation_coverage":
  fields(a,("bibliography","known"));known=set(ident(x) for x in rows(a,"known",minn=0));mentions=[ident(x) for x in rows(a,"bibliography")]
  groups={}
  for i,key in enumerate(mentions):groups.setdefault(key,[]).append(i)
  resolved=[{"identifier":key,"indices":ii} for key,ii in groups.items() if key in known]
  missing=[{"identifier":key,"indices":ii} for key,ii in groups.items() if key not in known]
  return {"resolved":resolved,"unresolved":missing,"unique_total":len(groups),"unique_resolved":len(resolved),"mentions_total":len(mentions),"mentions_resolved":sum(len(x["indices"]) for x in resolved),"evidence_scope":"exact_identifier_match_only_no_inference"}
 raise Refused("Unknown research extension")
EXTENDED={"research.citation_chronology","research.source_agreement","research.query_overlap","research.identifiers","research.bibliography_collision","research.publication_interval","research.attestation_history","research.citation_coverage"}
P08E={
 "research.receipt_binding":"Recompute reviewed scholarly route input and result hashes, verify source identity and supplied observation cutoff; no authenticity claim.",
 "research.identity_crosswalk":"Retain observed DOI/PMID links and conflicts without merging incompatible identities.",
 "research.citation_witness":"Deduplicate citation endpoint-row witnesses and distinguish reciprocal endpoint views, not independent sources."
}
DESCRIPTIONS.update(P08E)
RECEIPT_ROUTES={"crossref.work","europepmc.search","europepmc.references","europepmc.citations","datacite.doi"}
def prepare_binding(a):
 from universe_rest import PINS,validate,url_for
 from pocket_executor import canonical
 from urllib.parse import quote,quote_plus,urlencode
 fields(a,("cutoff","observations"));cut=exact_time(a["cutoff"]);out=[]
 def exact_json(v,d=0):
  ck(d<=24)
  if type(v) is dict:
   for k,x in v.items():ck(isinstance(k,str) and k.isascii());exact_json(x,d+1)
  elif type(v) is list:
   for x in v:exact_json(x,d+1)
  elif type(v) is int:ck(abs(v)<=2**53-1)
  else:ck(v is None or type(v) in (bool,str))
 for i,o in enumerate(rows(a,"observations",10)):
  fields(o,("route","arguments","result","input_sha256","result_sha256","observed_at"))
  route=o["route"];ck(isinstance(route,str) and route in RECEIPT_ROUTES)
  args=validate(route,o["arguments"]);s=PINS[route];r=o["result"];fields(r,("source_url","source_provider","records","returned_count"))
  # Accept only the exact reviewed Python or Worker serialization, not arbitrary equivalent URLs.
  expected=url_for(route,args)
  js_path=re.sub(r"\{([a-z_]+)\}",lambda m:quote(str(args[m[1]]),safe="~!*'()"),s["path"])
  q={k:args[v[1:]] if v.startswith("$") else v for k,v in s["query"].items()}
  js_query="&".join(quote_plus(str(k),safe="*").replace("~","%7E")+"="+quote_plus(str(v),safe="*").replace("~","%7E") for k,v in q.items())
  js=s["origin"]+js_path+("?" + js_query if q else "")
  ck(isinstance(r["source_url"],str) and r["source_url"] in (expected,js) and r["source_provider"]==urlsplit(expected).netloc)
  records=r["records"];rr=[records] if isinstance(records,dict) else records
  ck(isinstance(records,dict) if s["kind"]=="object" else isinstance(records,list))
  ck(type(r["returned_count"]) is int and r["returned_count"]==len(rr) and len(rr)<=args.get("limit",1))
  for row in rr:ck(isinstance(row,dict) and bool(row) and set(row)<=set(s["pick"]))
  if route in ("crossref.work","datacite.doi"):
   ck(exact_identifier("doi",records["DOI" if route=="crossref.work" else "doi"])==exact_identifier("doi",args["doi"]))
  for h in ("input_sha256","result_sha256"):ck(isinstance(o[h],str) and re.fullmatch(r"[0-9a-f]{64}",o[h]))
  for v in (args,r):exact_json(v);ck(len(canonical(v))<=131072)
  stamp=None if o["observed_at"] is None else exact_time(o["observed_at"])
  out.append((i,route,args,r,o["input_sha256"],o["result_sha256"],"unknown_observation_time" if stamp is None else "at_or_before_cutoff" if stamp<=cut else "after_cutoff"))
 return cut,out
def research_wave5(route,a):
 if route=="research.receipt_binding":
  from pocket_executor import digest
  cut,items=prepare_binding(a);result=[]
  for i,route,args,r,ih,rh,relation in items:
   x,y=digest(args),digest(r);m,n=x==ih,y==rh
   result.append({"index":i,"route":route,"source_url":r["source_url"],"returned_count":r["returned_count"],"computed_input_sha256":x,"computed_result_sha256":y,"integrity":"both_match" if m and n else "both_mismatch" if not m and not n else "input_mismatch" if not m else "result_mismatch","time_relation":relation})
  return {"cutoff":cut,"observations":result,"authenticity_verified":False,"evidence_scope":"caller_supplied_hash_consistency_not_signature"}
 if route=="research.identity_crosswalk":
  fields(a,("results",));links={};anchors={};ds={};ps={};unlinked=[];total=0
  for n,e in enumerate(rows(a,"results",10)):
   if e["source_provider"]=="www.ebi.ac.uk":ck(urlsplit(e["source_url"]).path=="/europepmc/webservices/rest/search")
   for row in parse_result(e):
    total+=1;ck(total<=100)
    prov={"envelope_index":n,"record_index":row["record_index"],"source_url":row["source_url"]};doi=exact_identifier("doi",row["doi"]) if row["doi"] else None
    if row["provider"]=="api.crossref.org":
     if doi:anchors.setdefault(doi,[]).append(prov)
     else:unlinked.append({**prov,"reason":"missing_doi"})
    elif doi and row["provider_id"] and re.fullmatch(r"MED:[1-9][0-9]{0,9}",row["provider_id"]):
     pmid=exact_identifier("pmid",row["provider_id"][4:]);links.setdefault((doi,pmid),[]).append(prov);ds.setdefault(doi,set()).add(pmid);ps.setdefault(pmid,set()).add(doi)
    else:unlinked.append({**prov,"reason":"missing_doi_or_medline_id"})
  return {"links":[{"doi":d,"pmid":p,"conflicts":(["doi_to_multiple_pmids"] if len(ds[d])>1 else [])+(["pmid_to_multiple_dois"] if len(ps[p])>1 else []),"observations":links[(d,p)],"crossref_metadata_observations":anchors.get(d,[])} for d,p in sorted(links)],"crossref_only_dois":sorted(set(anchors)-set(ds)),"unlinked":unlinked,"identity_authenticated":False}
 if route=="research.citation_witness":
  got=compute("research.citation_links",a);edges=[]
  for e in got["edges"]:
   unique={(p["source_url"],p["record_index"]):p for p in e["provenance"]};views=sorted({urlsplit(p["source_url"]).path.rsplit("/",1)[-1] for p in unique.values()})
   edges.append({"citing":e["citing"],"cited":e["cited"],"status":"both_endpoint_views" if len(views)==2 else "one_endpoint_view","endpoint_views":views,"distinct_witnesses":len(unique),"duplicate_mentions":e["observations"]-len(unique),"witnesses":[unique[k] for k in sorted(unique)]})
  return {"edges":edges,"self_links":got["self_links"],"missing_ids":got["missing_ids"],"source_independence_verified":False}
 raise Refused("Unknown research route")

P08F={
 "research.retrieval_coverage":"Audit expected reviewed scholarly requests against supplied hash-consistent receipts and cutoff; missing, duplicate, conflict and unknown times remain distinct.",
 "research.citation_page_diff":"Compare two hash-consistent snapshots for the exact same citation query, preserving partial-page absence, reorder and duplicate identities without inferring retractions."
}
DESCRIPTIONS.update(P08F)
def prepare_coverage(a):
 from universe_rest import validate
 from pocket_executor import canonical
 fields(a,("cutoff","expected","observations"));cut=exact_time(a["cutoff"]);expected=[];seen=set();ids=set()
 for item in rows(a,"expected",10):
  fields(item,("id","route","arguments"));i=source_label(item["id"]);r=item["route"];ck(isinstance(r,str) and r in RECEIPT_ROUTES and i not in ids)
  args=validate(r,item["arguments"]);key=(r,canonical(args));ck(key not in seen,"Duplicate expected request")
  ids.add(i);seen.add(key);expected.append((i,r,args))
 obs=rows(a,"observations",10,0)
 if obs:prepare_binding({"cutoff":cut,"observations":obs})
 return cut,expected,obs
def prepare_page(a):
 fields(a,("previous","current"));obs=[a["previous"],a["current"]]
 _,items=prepare_binding({"cutoff":"9999-12-31T23:59:59Z","observations":obs})
 p,c=items;ck(p[1] in ("europepmc.references","europepmc.citations") and p[1]==c[1] and p[2]==c[2],"Exact same citation route and arguments required")
 for o in obs:
  for row in o["result"]["records"]:
   src,ident_=row.get("source"),row.get("id")
   if src is not None and ident_ is not None:ck(isinstance(src,str) and re.fullmatch(r"MED|PMC|PPR|AGR",src) and isinstance(ident_,str) and re.fullmatch(r"[A-Za-z0-9]{1,30}",ident_))
 return obs
def research_wave6(route,a):
 from pocket_executor import digest
 if route=="research.retrieval_coverage":
  cut,expected,obs=prepare_coverage(a)
  bound=research_wave5("research.receipt_binding",{"cutoff":cut,"observations":obs})["observations"] if obs else []
  index={(r,digest(args)):[] for _,r,args in expected};unexpected=[]
  for o in bound:
   key=(o["route"],o["computed_input_sha256"])
   if key not in index:unexpected.append(o["index"])
   else:index[key].append(o)
  requests=[]
  for i,r,args in expected:
   h=digest(args);all_=index[(r,h)];valid=[o for o in all_ if o["integrity"]=="both_match"];before=[o for o in valid if o["time_relation"]=="at_or_before_cutoff"];unknown=[o for o in valid if o["time_relation"]=="unknown_observation_time"];after=[o for o in valid if o["time_relation"]=="after_cutoff"];hashes={o["computed_result_sha256"] for o in valid};early={o["computed_result_sha256"] for o in before}
   status="conflicting_before_cutoff" if len(early)>1 else "matching_hash_before_cutoff" if before else "matching_hash_unknown_time" if unknown else "matching_hash_after_cutoff" if after else "hash_mismatch" if all_ else "missing"
   requests.append({"id":i,"route":r,"normalized_input_sha256":h,"status":status,"observation_indices":[o["index"] for o in all_],"hash_matching_count":len(valid),"before_cutoff_count":len(before),"unknown_time_count":len(unknown),"after_cutoff_count":len(after),"mismatch_count":len(all_)-len(valid),"distinct_matching_result_hashes":len(hashes),"duplicate_matching_observations":len(valid)-len(hashes),"conflicting_before_cutoff":len(early)>1})
  return {"cutoff":cut,"requests":requests,"unexpected_observation_indices":unexpected,"coverage":{"expected":len(requests),"hash_match":sum(x["hash_matching_count"]>0 for x in requests),"before_supplied_cutoff":sum(x["before_cutoff_count"]>0 for x in requests),"conflicting_before_cutoff":sum(x["conflicting_before_cutoff"] for x in requests)},"authenticity_verified":False,"evidence_scope":"caller_supplied_hash_consistency_not_proof_of_retrieval_or_availability"}
 if route=="research.citation_page_diff":
  obs=prepare_page(a);bound=research_wave5("research.receipt_binding",{"cutoff":"9999-12-31T23:59:59Z","observations":obs})["observations"];ck(all(x["integrity"]=="both_match" for x in bound),"Receipt hash mismatch")
  def page(o):
   groups={};order=[];unidentified=[]
   for i,row in enumerate(o["result"]["records"]):
    src,ident_=row.get("source"),row.get("id")
    if src is None or ident_ is None:unidentified.append(i);continue
    key=src+":"+ident_
    if key not in groups:groups[key]=[];order.append(key)
    groups[key].append(digest(row))
   return groups,order,unidentified
  p,po,pu=page(obs[0]);c,co,cu=page(obs[1]);shared=set(p)&set(c)
  t,u=(o["observed_at"] for o in obs);chronology="unknown_observation_time" if t is None or u is None else "ordered_supplied_observation_times" if t<u else "same_supplied_observation_time" if t==u else "reversed_supplied_observation_times"
  return {"route":obs[0]["route"],"normalized_input_sha256":bound[0]["computed_input_sha256"],"previous_result_sha256":bound[0]["computed_result_sha256"],"current_result_sha256":bound[1]["computed_result_sha256"],"same_result_hash":bound[0]["computed_result_sha256"]==bound[1]["computed_result_sha256"],"chronology":chronology,"only_previous_page":sorted(set(p)-set(c)),"only_current_page":sorted(set(c)-set(p)),"changed_shared_ids":sorted(k for k in shared if set(p[k])!=set(c[k])),"shared_order_changed":[k for k in po if k in shared]!=[k for k in co if k in shared],"previous_duplicate_mentions":sum(len(v)-1 for v in p.values()),"current_duplicate_mentions":sum(len(v)-1 for v in c.values()),"previous_conflicting_ids":sorted(k for k,v in p.items() if len(set(v))>1),"current_conflicting_ids":sorted(k for k,v in c.items() if len(set(v))>1),"previous_unidentified_indices":pu,"current_unidentified_indices":cu,"retraction_inferred":False,"evidence_scope":"caller_supplied_same_query_partial_pages"}
 raise Refused("Unknown research route")

def compute(route,a):
 if route in P08F:return research_wave6(route,a)
 if route in P08E:return research_wave5(route,a)
 if route in EXTENDED:return research_extended(route,a)
 if route=="research.citation_links":
  fields(a,("results",));rs=a["results"];ck(isinstance(rs,list) and 1<=len(rs)<=10)
  edges={};self_links=missing=total=0
  for envelope in rs:
   fields(envelope,("source_provider","source_url","records","returned_count"))
   ck(envelope["source_provider"]=="www.ebi.ac.uk")
   u=safe_text(envelope["source_url"],2000)
   m=re.fullmatch(r"https://www\.ebi\.ac\.uk/europepmc/webservices/rest/(MED|PMC|PPR|AGR)/([A-Za-z0-9]{1,30})/(references|citations)(?:\?[^#]*)?",u)
   ck(bool(m),"Expected a Europe PMC references or citations result")
   seed=m[1]+":"+m[2];direction=m[3];rows=envelope["records"]
   ck(isinstance(rows,list) and type(envelope["returned_count"]) is int and envelope["returned_count"]==len(rows))
   total+=len(rows);ck(total<=LIMIT)
   for i,r in enumerate(rows):
    ck(isinstance(r,dict))
    src=r.get("source");ident=r.get("id")
    if src is None or ident is None:missing+=1;continue
    ck(isinstance(src,str) and re.fullmatch(r"MED|PMC|PPR|AGR",src) and isinstance(ident,str) and re.fullmatch(r"[A-Za-z0-9]{1,30}",ident))
    target=src+":"+ident
    if seed==target:self_links+=1;continue
    left,right=(seed,target) if direction=="references" else (target,seed)
    edge=edges.setdefault((left,right),{"citing":left,"cited":right,"observations":0,"provenance":[]})
    edge["observations"]+=1;edge["provenance"].append({"source_url":u,"record_index":i})
  return {"edges":list(edges.values()),"self_links":self_links,"missing_ids":missing,
          "evidence_scope":"caller_supplied_partial_pages_not_authenticated"}
 if route=="research.reconcile":
  fields(a,("results",));rs=a["results"];ck(isinstance(rs,list) and 1<=len(rs)<=10)
  groups={}
  for n,envelope in enumerate(rs):
   for row in parse_result(envelope):
    k=row["doi"] or f"unlinked:{n}:{row['record_index']}"
    groups.setdefault(k,[]).append(row)
  ck(sum(map(len,groups.values()))<=LIMIT)
  works=[]
  for k,obs in groups.items():
   diff=[]
   for field in ("title","journal","year"):
    values={norm(v[field]) if isinstance(v[field],str) else v[field] for v in obs if v[field] not in ("",None)}
    if len(values)>1:diff.append(field)
   works.append({"doi":obs[0]["doi"],"observation_count":len(obs),"observations":obs,"conflicts":diff,
                 "citation_counts":[v["citation_count"] for v in obs if v["citation_count"] is not None]})
  return {"works":works,"identity_rule":"exact_doi_only","citation_count_note":"provider scopes differ; never sum counts","evidence_scope":"caller_supplied_metadata_not_authenticated"}
 if route=="research.query_plan":
  fields(a,("terms","limit"));terms=a["terms"];n=a["limit"]
  ck(isinstance(terms,list) and 1<=len(terms)<=4 and type(n) is int and 1<=n<=20)
  ck(all(isinstance(t,str) and TERM.fullmatch(t) and t==t.strip() for t in terms))
  epmc=" AND ".join('TITLE_ABS:"'+t+'"' for t in terms)
  ck(len(epmc)<=250)
  return {"steps":[{"id":"crossref","route":"crossref.search","arguments":{"query":" ".join(terms),"limit":n}},
    {"id":"europepmc","route":"europepmc.search","arguments":{"query":epmc,"limit":n}},
    {"id":"reconcile","route":"research.reconcile","arguments":{"results":[{"$ref":"crossref","path":""},{"$ref":"europepmc","path":""}]}}],
    "note":"review plan before explicit dispatch; providers use different indexes"}
 if route=="research.cutoff":
  fields(a,("cutoff","observations"));co=exact_time(a["cutoff"]);obs=a["observations"]
  ck(isinstance(obs,list) and 1<=len(obs)<=LIMIT)
  assessed=[]
  for i,o in enumerate(obs):
   fields(o,("published_at","observed_at"))
   pub=date_or_time(o["published_at"]);seen=exact_time(o["observed_at"])
   lo,hi=utc_bounds(o["published_at"])
   # Partial calendar dates can prove an ordering only when the entire
   # interval is on the relevant side. Never promote them to exact times.
   if seen<lo:status="inconsistent_chronology"
   elif lo>co:status="published_after_cutoff"
   elif seen>co:status="not_observed_before_cutoff"
   elif pub is not None:status="before_cutoff_observed"
   elif hi<=seen:status="declared_interval_before_cutoff_observed"
   else:status="ambiguous_publication_precision"
   assessed.append({"index":i,"status":status,"publication_interval":[lo,hi],"publication_precision":"exact_utc_seconds" if pub is not None else "partial_calendar_date","observed_at":seen})
  return {"assessments":assessed,"evidence_scope":"caller_supplied_timestamps_not_authenticated","cutoff":co}
 if route=="research.revision_diff":
  fields(a,("previous","current"));a1=parse_result(a["previous"]);a2=parse_result(a["current"])
  ck(len(a1)==len(a2)==1 and a1[0]["doi"] and a1[0]["doi"]==a2[0]["doi"] and a1[0]["provider"]==a2[0]["provider"],"Exact same-provider DOI and single record required")
  old,new=a1[0],a2[0]
  changed=[f for f in ("title","journal","year","citation_count") if old[f]!=new[f]]
  return {"doi":old["doi"],"provider":old["provider"],"changed":changed,"previous":old,"current":new,
          "note":"metadata difference only; version time and true availability unproven"}
 raise Refused("Unknown research route")
def routes():
 schemas={
  "research.retrieval_coverage":{"cutoff":{"type":"string"},"expected":{"type":"array","minItems":1,"maxItems":10,"items":{"type":"object"}},"observations":{"type":"array","maxItems":10,"items":{"type":"object"}}},
  "research.citation_page_diff":{"previous":{"type":"object"},"current":{"type":"object"}},
  "research.receipt_binding":{"cutoff":{"type":"string"},"observations":{"type":"array","minItems":1,"maxItems":10,"items":{"type":"object"}}},
  **{k:{"results":{"type":"array","minItems":1,"maxItems":10,"items":{"type":"object"}}} for k in ("research.identity_crosswalk","research.citation_witness")},
  "research.citation_chronology":{"citations":{"type":"array","minItems":1,"maxItems":100,"items":{"type":"object"}}},
  "research.source_agreement":{"cutoff":{"type":"string"},"observations":{"type":"array","minItems":1,"maxItems":100,"items":{"type":"object"}}},
  "research.query_overlap":{"left":{"type":"object"},"right":{"type":"object"}},
  "research.identifiers":{"identifiers":{"type":"array","minItems":1,"maxItems":100,"items":{"type":"object"}}},
  "research.bibliography_collision":{"results":{"type":"array","minItems":1,"maxItems":10,"items":{"type":"object"}}},
  "research.publication_interval":{"cutoff":{"type":"string"},"publications":{"type":"array","minItems":1,"maxItems":100,"items":{"type":"string"}}},
  "research.attestation_history":{"observations":{"type":"array","minItems":1,"maxItems":100,"items":{"type":"object"}}},
  "research.citation_coverage":{"bibliography":{"type":"array","minItems":1,"maxItems":100,"items":{"type":"object"}},"known":{"type":"array","maxItems":100,"items":{"type":"object"}}},
  "research.citation_links":{"results":{"type":"array","minItems":1,"maxItems":10,"items":{"type":"object"}}},
  "research.reconcile":{"results":{"type":"array","minItems":1,"maxItems":10,"items":{"type":"object"}}},
  "research.query_plan":{"terms":{"type":"array","minItems":1,"maxItems":4,"items":{"type":"string","maxLength":60}},"limit":{"type":"integer","minimum":1,"maximum":20}},
  "research.cutoff":{"cutoff":{"type":"string"},"observations":{"type":"array","minItems":1,"maxItems":100,"items":{"type":"object"}}},
  "research.revision_diff":{"previous":{"type":"object"},"current":{"type":"object"}}
 }
 def validate(n,a):
  if n=="research.retrieval_coverage":prepare_coverage(a)
  elif n=="research.citation_page_diff":prepare_page(a)
  else:compute(n,a)
  return a
 return {n:Route(d,"Pocket P08 research algorithms","local_compute",lambda a,http,n=n:compute(n,a),lambda a,n=n:validate(n,a),input_schema={"type":"object","properties":schemas[n],"required":list(schemas[n]),"additionalProperties":False}) for n,d in DESCRIPTIONS.items()}
