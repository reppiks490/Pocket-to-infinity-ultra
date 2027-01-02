"""Literal bibliography chronology comparison of supplied date intervals and references."""
from datetime import date
import re
def label(s):return type(s) is str and 1<=len(s)<=128 and not any(ord(c)<32 or 0xD800<=ord(c)<=0xDFFF for c in s)
def dt(s):
 if type(s) is not str or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",s):raise ValueError("ISO date")
 return date.fromisoformat(s)
def evaluate(a):
 if type(a) is not dict or set(a)!={"records"}:raise ValueError("schema")
 rows=a["records"]
 if type(rows) is not list or len(rows)>128:raise ValueError("bounded records")
 data={};edges=0
 for r in rows:
  if type(r) is not dict or set(r)!={"id","available_first","available_last","references"} or not label(r["id"]) or r["id"] in data or type(r["references"]) is not list or len(r["references"])>64 or any(not label(x) for x in r["references"]):raise ValueError("record")
  lo,hi=r["available_first"],r["available_last"]
  if (lo is None)!=(hi is None):raise ValueError("pair of bounds or both null")
  if lo is not None:
   lo,hi=dt(lo),dt(hi)
   if lo>hi:raise ValueError("reversed interval")
  refs=list(dict.fromkeys(r["references"]));edges+=len(refs)
  if edges>2048:raise ValueError("edge bound")
  data[r["id"]]=(lo,hi,refs)
 counts={k:0 for k in ("not_later_for_all","later_for_all","ambiguous","missing_target","unknown_interval")};out=[]
 for source,(lo,hi,refs) in data.items():
  for target in refs:
   if target not in data:status="missing_target"
   else:
    tl,th,_=data[target]
    if lo is None or tl is None:status="unknown_interval"
    elif source==target:status="not_later_for_all"
    elif th<=lo:status="not_later_for_all"
    elif tl>hi:status="later_for_all"
    else:status="ambiguous"
   counts[status]+=1;out.append(dict(source=source,target=target,status=status))
 return dict(record_count=len(data),edge_count=edges,counts=counts,edges=out,scope="Literal supplied availability intervals only; not an authenticity or misconduct finding, no external lookup.")
