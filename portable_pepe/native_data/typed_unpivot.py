"""Restore only the selected literal fields of a bounded sparse pivot."""
def scalar(v):return v is None or type(v) is bool or type(v) is int and abs(v)<=9007199254740991 or type(v) is str and len(v)<=256 and not any(0xD800<=ord(c)<=0xDFFF for c in v)
def label(v):return type(v) is str and 0<len(v)<=128 and scalar(v)
def identity(d):
 if type(d) is not dict or set(d)!={"state","value"}:raise ValueError("descriptor schema")
 s,v=d["state"],d["value"]
 if s=="missing" and v is None:return ("missing",None)
 if s=="null" and v is None:return ("NoneType",None)
 if s=="value" and v is not None and scalar(v):return (type(v).__name__,v)
 raise ValueError("descriptor")
def evaluate(a):
 if type(a) is not dict or set(a)!={"row_axis","column_axis","cells","source_rows","row_field","column_field","value_field"}:raise ValueError("schema")
 rf,cf,vf=(a[k] for k in ("row_field","column_field","value_field"));n=a["source_rows"]
 if any(not label(v) for v in (rf,cf,vf)) or len({rf,cf,vf})!=3 or type(n) is not int or not 0<=n<=256:raise ValueError("fields/count")
 axes=[]
 for k in ("row_axis","column_axis"):
  v=a[k]
  if type(v) is not list or len(v)>64:raise ValueError("axis")
  xs=list(map(identity,v))
  if len(set(xs))!=len(xs):raise ValueError("duplicate axis")
  axes.append(xs)
 x,y=axes;cells=a["cells"]
 if type(cells) is not list or len(cells)>256:raise ValueError("cells")
 out=[None]*n;seen=set();usedx=set();usedy=set()
 for c in cells:
  if type(c) is not dict or set(c)!={"row","column","status","observations"}:raise ValueError("cell")
  i,j=c["row"],c["column"];obs=c["observations"]
  if type(i) is not int or type(j) is not int or not 0<=i<len(x) or not 0<=j<len(y) or (i,j) in seen or type(obs) is not list or not 1<=len(obs)<=n or c["status"]!=("unique" if len(obs)==1 else "collision"):raise ValueError("cell integrity")
  seen.add((i,j));usedx.add(i);usedy.add(j)
  for o in obs:
   if type(o) is not dict or set(o)!={"source_index","state","value"}:raise ValueError("observation")
   k=o["source_index"]
   if type(k) is not int or not 0<=k<n or out[k] is not None:raise ValueError("source index uniqueness")
   v=identity({f:o[f] for f in ("state","value")});out[k]={field:z[1] for field,z in zip((rf,cf,vf),(x[i],y[j],v)) if z[0]!="missing"}
 if any(v is None for v in out) or len(usedx)!=len(x) or len(usedy)!=len(y):raise ValueError("incomplete pivot")
 return dict(records=out,source_rows=n,scope="Restores only selected literal pivot fields in source order; no reconstruction of other fields or external write.")
