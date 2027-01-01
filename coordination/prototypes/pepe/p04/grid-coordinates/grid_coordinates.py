"""Reversible positional typed rectangular grid to coordinate-value rows, pure literal data."""
import json, math
def scalar(v):
 if v is None or type(v) is bool: return v
 if type(v) is int and abs(v)<=2**53-1:return v
 if type(v) is str and len(v)<=256 and not any(0xD800<=ord(x)<=0xDFFF for x in v):return v
 raise ValueError("bounded literal scalar (null, boolean, safe integer or Unicode string)")
def dims(r,c):
 if type(r) is not int or type(c) is not int or not 0<=r<=64 or not 0<=c<=64 or r*c>4096:raise ValueError("dimensions")
def evaluate(a):
 if type(a) is not dict or a.get("mode") not in ("long","wide"):raise ValueError("mode")
 if a["mode"]=="long":
  if set(a)!={"mode","rows","columns","grid"}:raise ValueError("schema")
  r,c=a["rows"],a["columns"];dims(r,c);g=a["grid"]
  if type(g) is not list or len(g)!=r or any(type(row) is not list or len(row)!=c for row in g):raise ValueError("rectangle")
  return {"rows":r,"columns":c,"cells":[{"row":i,"column":j,"value":scalar(v)} for i,row in enumerate(g) for j,v in enumerate(row)],"scope":"literal positional cells, no formulas or external file"}
 if set(a)!={"mode","rows","columns","cells"}:raise ValueError("schema")
 r,c=a["rows"],a["columns"];dims(r,c);cells=a["cells"]
 if type(cells) is not list or len(cells)!=r*c:raise ValueError("complete grid required")
 g=[[None]*c for _ in range(r)];seen=set()
 for x in cells:
  if type(x) is not dict or set(x)!={"row","column","value"}:raise ValueError("cell")
  i,j=x["row"],x["column"]
  if type(i) is not int or type(j) is not int or not 0<=i<r or not 0<=j<c or (i,j) in seen:raise ValueError("coordinate")
  seen.add((i,j));g[i][j]=scalar(x["value"])
 return {"rows":r,"columns":c,"grid":g,"scope":"literal positional cells, no formulas or external file"}

if __name__=="__main__":
 import sys,json
 try:
  raw=sys.stdin.read(65537)
  if len(raw)>65536:raise ValueError("input bound")
  def unique(items):
   out={}
   for k,v in items:
    if k in out:raise ValueError("duplicate key")
    out[k]=v
   return out
  print(json.dumps(evaluate(json.loads(raw,object_pairs_hook=unique)),ensure_ascii=True,sort_keys=True,allow_nan=False))
 except (ValueError,TypeError,RecursionError,OverflowError):raise SystemExit(2)
