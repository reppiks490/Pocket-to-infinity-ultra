"""Bounded literal sparse labeled pivot preview; collisions preserved, no aggregation."""
def scalar(v):return v is None or type(v) is bool or type(v) is int and abs(v)<=9007199254740991 or type(v) is str and len(v)<=256 and not any(0xD800<=ord(c)<=0xDFFF for c in v)
def label(v):return type(v) is str and 0<len(v)<=128 and scalar(v)
def evaluate(a):
 if type(a) is not dict or set(a)!={"records","row_field","column_field","value_field"}:raise ValueError("schema")
 rows=a["records"];rf,cf,vf=(a[k] for k in ("row_field","column_field","value_field"))
 if any(not label(x) for x in (rf,cf,vf)) or len({rf,cf,vf})!=3:raise ValueError("distinct fields")
 if type(rows) is not list or len(rows)>256 or any(type(r) is not dict or len(r)>32 or any(not label(k) or not scalar(v) for k,v in r.items()) or sum(len(v) for v in r.values() if type(v) is str)>4096 for r in rows):raise ValueError("bounded records")
 def key(r,f):return ("missing",None) if f not in r else (type(r[f]).__name__,r[f])
 def cell(k):t,v=k;return dict(state="missing" if t=="missing" else "null" if t=="NoneType" else "value",value=v)
 rid={};cid={};cells={}
 for i,r in enumerate(rows):
  x,y=key(r,rf),key(r,cf)
  if x not in rid:rid[x]=len(rid)
  if y not in cid:cid[y]=len(cid)
  if len(rid)>64 or len(cid)>64:raise ValueError("axis bound")
  k=(rid[x],cid[y]);cells.setdefault(k,[]).append(dict(source_index=i,**cell(key(r,vf))))
 return dict(row_axis=[cell(k) for k in rid],column_axis=[cell(k) for k in cid],cells=[dict(row=i,column=j,status="unique" if len(v)==1 else "collision",observations=v) for (i,j),v in sorted(cells.items())],source_rows=len(rows),unobserved_cell_count=len(rid)*len(cid)-len(cells),collision_cell_count=sum(len(x)>1 for x in cells.values()),scope="Sparse literal labeled pivot; no filling, aggregation, inferred values or external write.")
