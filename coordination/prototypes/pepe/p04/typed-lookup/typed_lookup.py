"""Bounded literal typed many-to-one lookup preview; ambiguous rows are not joined."""
from collections import defaultdict
def scalar(v):
 return v is None or type(v) is bool or type(v) is int and abs(v)<=9007199254740991 or type(v) is str and len(v)<=256 and not any(0xD800<=ord(c)<=0xDFFF for c in v)
def label(s):return type(s) is str and bool(s) and len(s)<=128 and scalar(s)
def fields(v):
 if type(v) is not list or not 1<=len(v)<=8 or any(not label(x) for x in v) or len(set(v))!=len(v):raise ValueError("bounded distinct fields")
 return v
def records(rows):
 if type(rows) is not list or len(rows)>256 or any(type(r) is not dict or len(r)>32 or any(not label(k) or not scalar(v) for k,v in r.items()) or sum(len(v) for v in r.values() if type(v) is str)>4096 for r in rows):raise ValueError("bounded literal records")
 return rows
def evaluate(a):
 if type(a) is not dict or set(a)!={"left","right","left_keys","right_keys","right_fields","null_policy"}:raise ValueError("schema")
 l,r=records(a["left"]),records(a["right"]);lk,rk,p=fields(a["left_keys"]),fields(a["right_keys"]),fields(a["right_fields"])
 if len(lk)!=len(rk) or a["null_policy"] not in ("literal","never"):raise ValueError("key correspondence or null policy")
 def locate(row,fs):
  if any(k not in row for k in fs):return "missing_key",None
  if a["null_policy"]=="never" and any(row[k] is None for k in fs):return "null_key",None
  return "eligible",tuple((type(row[k]).__name__,row[k]) for k in fs)
 idx=defaultdict(list);right_excluded=[]
 for j,row in enumerate(r):
  s,k=locate(row,rk)
  if s!="eligible":right_excluded.append(dict(row=j,status=s))
  else:idx[k].append(j)
 out=[];used=set();counts={s:0 for s in ("matched","missing_key","null_key","unmatched","ambiguous")}
 for i,row in enumerate(l):
  status,k=locate(row,lk);matches=idx.get(k,[]) if status=="eligible" else []
  if status=="eligible":status="matched" if len(matches)==1 else "ambiguous" if matches else "unmatched"
  j=matches[0] if status=="matched" else None
  if j is not None:used.add(j)
  projection={f:r[j][f] for f in p if f in r[j]} if j is not None else None
  missing_projection=[f for f in p if f not in r[j]] if j is not None else None
  counts[status]+=1
  out.append(dict(left_index=i,left=dict(row),status=status,match_count=len(matches),right_index=j,right_projection=projection,missing_projection=missing_projection))
 return dict(left_rows=len(l),right_rows=len(r),counts=counts,rows=out,right_excluded=right_excluded,unjoined_right_indices=[j for j in range(len(r)) if j not in used],scope="Literal left lookup preview only. Missing and null distinct; no inferred mapping, duplicate choice or external write.")
