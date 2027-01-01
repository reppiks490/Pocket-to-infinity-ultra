"""Versioned sparse interval output; exact nested counts and canonical raw JSON text."""
import json,sys
import sparse_interval,portable_enclosure
def evaluate(obj):
 r=sparse_interval.evaluate(obj)
 r["schema_version"]=2
 for row in r["items"]:
  if row["grid"] is not None:
   row["grid"]=portable_enclosure.evaluate({"bounds":row["result"]["bounds"],"places":r["places"]})
  for side in ("left","right"):
   k=side+"_raw"
   if k in row:row[k+"_json"]=json.dumps(row.pop(k),sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False)
 return r
if __name__=="__main__":
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError("input too long")
  print(json.dumps(evaluate(json.loads(b)),sort_keys=True,ensure_ascii=True,allow_nan=False))
 except (ValueError,UnicodeError,RecursionError) as e:print("invalid input:",e,file=sys.stderr);sys.exit(2)
