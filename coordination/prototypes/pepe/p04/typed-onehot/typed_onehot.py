"""Literal categorical table encoding with explicit typed dictionary and no inference."""
def scalar(v):return v is None or type(v) is bool or type(v) is int and abs(v)<=9007199254740991 or type(v) is str and len(v)<=256 and not any(0xD800<=ord(c)<=0xDFFF for c in v)
def name(v):return type(v) is str and 1<=len(v)<=128 and scalar(v)
def ident(d):
 if type(d) is not dict or set(d)!={"state","value"}:raise ValueError("descriptor")
 s,v=d["state"],d["value"]
 if s=="missing" and v is None:return ("missing",None)
 if s=="null" and v is None:return ("null",None)
 if s=="value" and v is not None and scalar(v):return (type(v).__name__,v)
 raise ValueError("descriptor state")
def evaluate(a):
 if type(a) is not dict or set(a)!={"fields","records"}:raise ValueError("schema")
 fs,rs=a["fields"],a["records"]
 if type(fs) is not list or not 1<=len(fs)<=16 or type(rs) is not list or len(rs)>256:raise ValueError("bounds")
 maps={};cols=[]
 for f in fs:
  if type(f) is not dict or set(f)!={"name","categories"} or not name(f["name"]) or f["name"] in maps or type(f["categories"]) is not list or not 1<=len(f["categories"])<=32:raise ValueError("field")
  d={}
  for x in f["categories"]:
   k=ident(x)
   if k in d:raise ValueError("duplicate typed category")
   d[k]=len(cols);cols.append(dict(field=f["name"],**x))
  maps[f["name"]]=d
 if len(cols)>128:raise ValueError("column cap")
 matrix=[]
 for row in rs:
  if type(row) is not dict or len(row)>32 or any(not name(k) or not scalar(v) for k,v in row.items()):raise ValueError("records")
  bits=[0]*len(cols)
  for f,d in maps.items():
   k=("missing",None) if f not in row else ("null",None) if row[f] is None else (type(row[f]).__name__,row[f])
   if k not in d:raise ValueError("unlisted typed category")
   bits[d[k]]=1
  matrix.append(bits)
 return dict(columns=cols,matrix=matrix,source_rows=len(rs),scope="Explicit categorical encoding only; selected fields, exact typed dictionary; no inference, scoring or external write.")
