"""Bounded observed functional-dependency audit for literal typed scalar records."""
from collections import defaultdict,Counter

def valid(v):
 return v is None or type(v) is bool or (type(v) is int and abs(v)<=9007199254740991) or (type(v) is str and len(v)<=256 and not any(0xD800<=ord(c)<=0xDFFF for c in v))
def key(v):
 return (type(v).__name__,v)
def fields(v):
 if type(v) is not list or not 1<=len(v)<=8 or any(type(x) is not str or not x or len(x)>128 or not valid(x) for x in v) or len(set(v))!=len(v):raise ValueError("bounded distinct field names")
 return v
def evaluate(a):
 if type(a) is not dict or set(a)!={"records","determinant","dependent"}:raise ValueError("schema")
 d,e=fields(a["determinant"]),fields(a["dependent"])
 if set(d)&set(e):raise ValueError("disjoint field roles")
 rows=a["records"]
 if type(rows) is not list or len(rows)>256:raise ValueError("bounded rows")
 if any(type(r) is not dict or len(r)>32 or any(type(k) is not str or not k or len(k)>128 or not valid(k) or not valid(v) for k,v in r.items()) for r in rows):raise ValueError("bounded literal scalar records")
 if any(sum(len(v) for v in r.values() if type(v) is str)>4096 for r in rows):raise ValueError("row text bound")
 groups={};incomplete=[];eligible=0
 for i,r in enumerate(rows):
  missing_d=[k for k in d if k not in r];missing_e=[k for k in e if k not in r]
  if missing_d or missing_e:
   incomplete.append(dict(row=i,missing_determinant=missing_d,missing_dependent=missing_e));continue
  eligible+=1
  dk=tuple(key(r[k]) for k in d);ek=tuple(key(r[k]) for k in e)
  groups.setdefault(dk,{}).setdefault(ek,[]).append(i)
 out=[];total_pairs=0;conflict_pairs=0
 for variants in groups.values():
  members=sorted(i for v in variants.values() for i in v)
  n=len(members);pairs=n*(n-1)//2;same=sum(len(v)*(len(v)-1)//2 for v in variants.values())
  total_pairs+=pairs;conflict_pairs+=pairs-same
  # A single deterministic witness from two distinct dependent-value classes.
  first=[v[0] for v in variants.values()]
  out.append(dict(rows=members,dependent_classes=list(variants.values()),comparable_pairs=pairs,conflicting_pairs=pairs-same,witness=first[:2] if len(first)>1 else None))
 status="observed_conflict" if conflict_pairs else ("no_observed_conflict" if total_pairs else "no_comparable_pairs")
 return dict(rows=len(rows),eligible=eligible,incomplete=incomplete,groups=out,comparable_pairs=total_pairs,conflicting_pairs=conflict_pairs,status=status,scope="Observed supplied rows only; no inferred dependency, correction or missing-value imputation. Null is literal; absent fields are excluded.")
