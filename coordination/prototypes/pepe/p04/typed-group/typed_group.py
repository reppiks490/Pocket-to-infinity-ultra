"""Bounded literal group partition; no aggregation inference or file access."""
def scalar(v):
 return v is None or type(v) is bool or type(v) is int and abs(v)<=9007199254740991 or type(v) is str and len(v)<=256 and not any(0xD800<=ord(c)<=0xDFFF for c in v)
def label(s):return type(s) is str and 0<len(s)<=128 and scalar(s)
def evaluate(a):
 if type(a) is not dict or set(a)!={"records","keys","summarize"}:raise ValueError("schema")
 rows,keys,fields=a["records"],a["keys"],a["summarize"]
 if type(rows) is not list or len(rows)>256 or any(type(r) is not dict or len(r)>32 or any(not label(k) or not scalar(v) for k,v in r.items()) or sum(len(v) for v in r.values() if type(v) is str)>4096 for r in rows):raise ValueError("bounded records")
 for f in (keys,fields):
  if type(f) is not list or not 1<=len(f)<=8 or any(not label(x) for x in f) or len(set(f))!=len(f):raise ValueError("bounded fields")
 groups={};assign=[]
 for i,r in enumerate(rows):
  key=tuple(("missing",None) if k not in r else (type(r[k]).__name__,r[k]) for k in keys)
  if key not in groups:groups[key]=dict(index=len(groups),key=[dict(field=k,state="missing" if t=="missing" else "null" if t=="NoneType" else "value",value=v) for k,(t,v) in zip(keys,key)],rows=[],summary={f:dict(missing=0,null=0,value=0) for f in fields})
  g=groups[key];g["rows"].append(i);assign.append(g["index"])
  for f in fields:g["summary"][f]["missing" if f not in r else "null" if r[f] is None else "value"]+=1
 return dict(row_count=len(rows),group_count=len(groups),groups=list(groups.values()),assignment=assign,scope="Exact first-appearance group partition and field presence counts; retains original row indices, no external write.")
