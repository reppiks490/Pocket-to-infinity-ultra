"""Four local, fixed data-metadata and arithmetic operations. No network or subprocess.
MCP stdio for authorized local clients; no capability installation or host access grants.
"""
import argparse, hashlib, json, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
PINS = {
 "rational_dot.py": "b305c0806021a2cdd4475d291d9ed995fb951d62b6ec14a6ffd93dc3b689b58b",
 "header_paths.py": "3d8a9b182db840bece2240f8c8b07a8a83847724746d896d8d59bd4dab0d9e3f",
 "schema_drift.py": "ca63076b3b09a6a0e0fe85d10c600b98fdab8ab2a2e96d3d9003de3be02bd4a9",
}
MAX = 1_048_576
def verify_sources():
 for filename,digest in PINS.items():
  path=HERE/filename
  if path.is_symlink() or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
   raise ValueError("Reviewed source mismatch")
verify_sources()
sys.path.insert(0,str(HERE))
from rational_dot import rational_dot
from header_paths import header_paths,restore_headers
from schema_drift import compare
def compare_rows(a):
 if type(a) is not dict or set(a)!={"before","after"}:raise ValueError("Invalid comparison input")
 return compare(a["before"],a["after"])
def obj(properties):
 return {"type":"object","properties":properties,"required":list(properties),"additionalProperties":False}
def array(items,minimum=0,maximum=1000):
 return {"type":"array","items":items,"minItems":minimum,"maxItems":maximum}
label={"type":["string","null"],"maxLength":128}
policy={"type":"string","enum":["literal","carry_horizontal_missing"]}
fraction=array({"type":"string","maxLength":11},2,2)
column=obj({"id":{"type":"string"},"raw":array(label,1,4),"effective":array(label,1,4)})
row={"type":"object","maxProperties":128,"additionalProperties":{"type":["string","number","boolean","null"]}}
OPS={
 "math.rational_dot_exact":(rational_dot,"Compute an exact bounded fraction dot product.",obj({"left":array(fraction,1,32),"right":array(fraction,1,32)})),
 "data.header_paths":(header_paths,"Preserve literal multi-row header paths and explicit horizontal carry.",obj({"headers":array(array(label,1,64),1,4),"policy":policy})),
 "data.restore_headers":(restore_headers,"Restore original headers from verified positional metadata.",obj({"policy":policy,"header_rows":{"type":"integer","minimum":1,"maximum":4},"column_count":{"type":"integer","minimum":1,"maximum":64},"columns":array(column,1,64)})),
 "data.observed_schema_drift":(compare_rows,"Compare two observed scalar-record snapshots, without emitting values.",obj({"before":array(row),"after":array(row)})),
}
def descriptors():
 return [{"name":n,"description":d,"inputSchema":s} for n,(_,d,s) in OPS.items()]
def emit(obj):
 return json.dumps(obj,ensure_ascii=True,allow_nan=False,separators=(",",":"))
def loads(raw):
 if len(raw)>MAX:raise ValueError("Input too large")
 def unique(pairs):
  d={}
  for k,v in pairs:
   if k in d:raise ValueError("Duplicate field")
   d[k]=v
  return d
 def bad(_):raise ValueError("Invalid number")
 return json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_constant=bad)
def invoke(name,args):
 if type(name) is not str or name not in OPS or type(args) is not dict:raise ValueError("Unknown or invalid fixed local operation")
 return OPS[name][0](args)
def error(i,code,message):
 return {"jsonrpc":"2.0","id":i,"error":{"code":code,"message":message}}
def reply(q):
 if type(q) is not dict or q.get("jsonrpc")!="2.0" or type(q.get("method")) is not str:return error(None,-32600,"Invalid request")
 i=q.get("id")
 if "id" not in q:return None
 if type(i) not in (int,str):return error(None,-32600,"Invalid request id")
 p=q.get("params",{})
 if type(p) is not dict:return error(i,-32602,"Invalid parameters")
 try:
  method=q["method"]
  if method=="initialize":
   version=p.get("protocolVersion")
   if version not in ("2024-11-05","2025-03-26","2025-06-18","2025-11-25"):version="2025-11-25"
   result={"protocolVersion":version,"capabilities":{"tools":{}},"serverInfo":{"name":"pocket-native-data","version":"1.0.0"}}
  elif method=="ping":result={}
  elif method=="tools/list":result={"tools":descriptors()}
  elif method=="tools/call":
   if set(p)!={"name","arguments"}:raise ValueError("Expected name and arguments")
   result={"content":[{"type":"text","text":emit(invoke(p["name"],p["arguments"]))}],"isError":False}
  else:return error(i,-32601,"Unknown method")
  return {"jsonrpc":"2.0","id":i,"result":result}
 except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError):return error(i,-32602,"Invalid or refused operation")
def serve():
 while True:
  raw=sys.stdin.buffer.readline(MAX+1)
  if not raw:return
  if len(raw)>MAX:
   print(emit(error(None,-32600,"Input too large")),flush=True);return
  try:r=reply(loads(raw))
  except (ValueError,TypeError,UnicodeError,OverflowError,RecursionError):r=error(None,-32700,"Invalid JSON")
  if r is not None:print(emit(r),flush=True)
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("mode",choices=("list","call","mcp"))
 p.add_argument("name",nargs="?")
 a=p.parse_args()
 if a.mode=="list" and a.name is None:print(emit(descriptors()))
 elif a.mode=="mcp" and a.name is None:serve()
 elif a.mode=="call" and a.name is not None:print(emit(invoke(a.name,loads(sys.stdin.buffer.read(MAX+1)))))
 else:raise ValueError("Invalid invocation")
if __name__=="__main__":
 try:main()
 except (ValueError,TypeError,UnicodeError,OverflowError,RecursionError):raise SystemExit("Local data operation refused") from None
