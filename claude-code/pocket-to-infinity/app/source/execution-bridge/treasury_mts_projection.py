"""Bounded historical MTS table 1 public rows, preserving source amount strings."""
import json,re,datetime,urllib.request,urllib.parse
ROOT="https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/mts/mts_table_1"
KEYS=["record_date","classification_id","parent_id","classification_desc","current_month_gross_rcpt_amt","current_month_gross_outly_amt","current_month_dfct_sur_amt","record_type_cd","print_order_nbr"]
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*a,**k):raise ValueError("redirect refused")
def plan(a):
 if type(a)is not dict or set(a)!={"date","limit"} or type(a["limit"])is not int or not 1<=a["limit"]<=20:raise ValueError("fields")
 v=a["date"]
 if type(v)is not str or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",v) or not "1980-10-31"<=v<datetime.datetime.now(datetime.timezone.utc).date().isoformat():raise ValueError("date")
 try:datetime.date.fromisoformat(v)
 except ValueError:raise ValueError("calendar date")
 return ROOT+"?"+urllib.parse.urlencode({"filter":"record_date:eq:"+v,"fields":",".join(KEYS),"sort":"print_order_nbr,classification_id","page[size]":a["limit"]})
def project(a,d):
 if type(d)is not dict or not isinstance(d.get("data"),list) or not isinstance(d.get("meta"),dict):raise ValueError("schema")
 rows=d["data"];meta=d["meta"];total=meta.get("total-count")
 if len(rows)>a["limit"] or type(total)is not int or total<len(rows):raise ValueError("count")
 seen=set();out=[]
 for r in rows:
  if not isinstance(r,dict) or not set(KEYS)<=set(r) or r["record_date"]!=a["date"] or type(r["classification_id"])is not str or r["classification_id"] in seen or not re.fullmatch(r"[0-9]+",r["classification_id"]):raise ValueError("identity")
  seen.add(r["classification_id"])
  for k in KEYS[4:7]:
   if type(r[k])is not str or not re.fullmatch(r"null|-?[0-9]{1,20}(?:\.[0-9]{1,8})?",r[k]):raise ValueError("amount string")
  if any(type(r[k])is not str or len(r[k])>300 for k in KEYS):raise ValueError("metadata field")
  out.append({k:r[k] for k in KEYS})
 return {"records":out,"record_date":a["date"],"returned_count":len(out),"total_count":total,"complete":len(out)==total,"amount_scope":"RAW_PROVIDER_DECIMAL_STRINGS_NOT_DISPLAY_SCALE_OR_MARKET_DATA"}
