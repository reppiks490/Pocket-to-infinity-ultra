"""Typed stable row sort preview with explicit missing/null placement and inverse."""
from functools import cmp_to_key
TYPES={"integer":int,"string":str,"boolean":bool}
def scalar(v):
 return v is None or type(v) is bool or type(v) is int and abs(v)<=9007199254740991 or type(v) is str and len(v)<=256 and not any(0xD800<=ord(c)<=0xDFFF for c in v)
def label(s):return type(s) is str and bool(s) and len(s)<=128 and scalar(s)
def evaluate(a):
 if type(a) is not dict or set(a)!={"records","keys"}:raise ValueError("schema")
 rows,keys=a["records"],a["keys"]
 if type(rows) is not list or len(rows)>256 or any(type(r) is not dict or len(r)>32 or any(not label(k) or not scalar(v) for k,v in r.items()) or sum(len(v) for v in r.values() if type(v) is str)>4096 for r in rows):raise ValueError("bounded literal records")
 if type(keys) is not list or not 1<=len(keys)<=8:raise ValueError("keys")
 for k in keys:
  if type(k) is not dict or set(k)!={"field","type","direction","state_order"} or not label(k["field"]) or type(k["type"]) is not str or k["type"] not in TYPES or k["direction"] not in ("asc","desc") or type(k["state_order"]) is not list or sorted(k["state_order"],key=str)!=["missing","null","value"]:raise ValueError("key policy")
  if any(k["field"] in r and r[k["field"]] is not None and type(r[k["field"]]) is not TYPES[k["type"]] for r in rows):raise ValueError("sort type mismatch")
 if len({k["field"] for k in keys})!=len(keys):raise ValueError("duplicate sort key")
 def state(r,f):return "missing" if f not in r else "null" if r[f] is None else "value"
 def cmp(i,j):
  x,y=rows[i],rows[j]
  for k in keys:
   f=k["field"];o=k["state_order"];a,b=state(x,f),state(y,f)
   if a!=b:return (o.index(a)>o.index(b))-(o.index(a)<o.index(b))
   if a=="value" and x[f]!=y[f]:
    v=(x[f]>y[f])-(x[f]<y[f]);return v if k["direction"]=="asc" else -v
  return 0
 order=sorted(range(len(rows)),key=cmp_to_key(cmp));inverse=[0]*len(order)
 for i,j in enumerate(order):inverse[j]=i
 return dict(row_count=len(rows),order=order,inverse=inverse,records=[rows[i] for i in order],scope="Stable literal row preview; explicit state order; Unicode codepoint order, no coercion or external spreadsheet action.")
