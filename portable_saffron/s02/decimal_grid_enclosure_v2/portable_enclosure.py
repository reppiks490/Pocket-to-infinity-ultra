"""Versioned exact decimal enclosure with lossless count transport."""
import json,sys
import enclosure
from exact_count import encode
def evaluate(o):
 r=enclosure.evaluate(o)
 r["grid_points"]=encode(r["grid_points"])
 r["schema_version"]=2
 return r
if __name__=="__main__":
 try:
  b=sys.stdin.buffer.read(4097)
  if len(b)>4096:raise ValueError("input too long")
  print(json.dumps(evaluate(json.loads(b)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print("invalid input:",e,file=sys.stderr);sys.exit(2)
