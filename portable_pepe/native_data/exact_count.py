"""Portable exact nonnegative count and optional interoperable number."""
import re
MAX_SAFE=2**53-1
MAX_COUNT=10**320-1
def encode(n):
 if type(n) is not int or not 0<=n<=MAX_COUNT:raise ValueError("count must be nonnegative integer, at most 320 digits")
 return {"exact":str(n),"safe_number":n if n<=MAX_SAFE else None}
def decode(row):
 if not isinstance(row,dict) or set(row)!={"exact","safe_number"}:raise ValueError("unexpected count schema")
 x=row["exact"];v=row["safe_number"]
 if not isinstance(x,str) or len(x)>320 or not re.fullmatch(r"0|[1-9][0-9]*",x):raise ValueError("noncanonical count")
 n=int(x);e=encode(n)["safe_number"]
 if (v is not None and type(v) is not int) or v!=e:raise ValueError("safe projection mismatch")
 return n
