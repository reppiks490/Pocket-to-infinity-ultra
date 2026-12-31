"""Fifteen local, fixed productivity and arithmetic operations. No network or subprocess.
MCP stdio for authorized local clients; no capability installation or host access grants.
"""
import argparse, hashlib, json, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
PINS = {
 "rational_dot.py": "b305c0806021a2cdd4475d291d9ed995fb951d62b6ec14a6ffd93dc3b689b58b",
 "header_paths.py": "3d8a9b182db840bece2240f8c8b07a8a83847724746d896d8d59bd4dab0d9e3f",
 "schema_drift.py": "ca63076b3b09a6a0e0fe85d10c600b98fdab8ab2a2e96d3d9003de3be02bd4a9",
 "column_order.py": "2c0f0b943398fe84d2c56123bae88be3df39efab2dfdc8db8b965b2e7d0783e0",
 "glossary_index.py": "b2eaae8f0a17ec5579f503c392a3ba4ba58d18ec7820ac908dd6e406b1f8b879",
 "shot_cues.py": "72fce49ba328bf9b477de98b39ef724485dfc80dcf1863a16ee7e7e37af10510",
 "line_endings.py": "47816096b328703383d405cb406b8b85daffc8f379aabe5056165d21ed3645e0",
 "typed_transpose.py": "99ed9ab7bee9beec425af2255446cfb109b2d8c7527b6bd2c9ae6ba4d450708b",
 "milestone_variance.py": "3a62a3cec1f6092e6516c878a6820803adc842dde5fc1d4bfdbaae60dd34380f",
 "integer_apportion.py": "0ad2072b83270b16a2ae2fa481dcccf7b18cbd8dbd53cab4fa5c68da3626c9d4",
 "citation_order.py": "fb58e0197b76a52400425103018ed6f4f5a7d9b16274d6aa1d529128461441b6",
 "degree_days.py": "705e5a97e9581c885d9ba2f44b35ed8f142151c89d1a0723adeeb2ee4d2b16cb",
 "plain_pages.py": "26a6d7d8cc439fb61af884e40de259979eaaff0e88020770d06407c52ae8d94d",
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
from column_order import reorder
from glossary_index import index
from shot_cues import map_cues
from line_endings import split, restore
from typed_transpose import transpose
from milestone_variance import compare as milestone_variance
from integer_apportion import apportion
from citation_order import order as citation_order
from degree_days import compare as degree_days
from plain_pages import paginate
def split_lines(a):
 if set(a)!={"text"}:raise ValueError("Invalid line input")
 return split(a["text"])
def restore_lines(a):
 if set(a)!={"rows"}:raise ValueError("Invalid line rows")
 return restore(a["rows"])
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
scalar={"type":["string","number","boolean","null"]}
pos={"type":"integer","minimum":0,"maximum":63}
shot=obj({"id":{"type":"string","maxLength":64},"start_ms":{"type":"integer","minimum":0,"maximum":86400000},"end_ms":{"type":"integer","minimum":0,"maximum":86400000}})
cue=obj({**shot["properties"],"text":{"type":"string","maxLength":1024}})
line=obj({"text":{"type":"string","maxLength":65536},"ending":{"type":"string","enum":["CRLF","CR","LF","NEL","LS","PS","NONE"]}})
note=obj({"label":{"type":"string","maxLength":128},"text":{"type":"string","maxLength":8192}})
dim={"type":"integer","minimum":0,"maximum":128}
units={"type":"integer","minimum":0,"maximum":1000000000}
date={"type":["string","null"],"maxLength":10}
milestone=obj({"id":{"type":"string","maxLength":128},"baseline":date,"revised":date})
bibrecord=obj({"id":{"type":"string","maxLength":128},"title":{"type":"string","maxLength":512},"year":{"type":["integer","null"],"minimum":1,"maximum":9999}})
bibsection=obj({"label":{"type":"string","maxLength":128},"citations":array({"type":"string","maxLength":128},0,128)})
temp={"type":"integer","minimum":-100000,"maximum":100000}
day_record=obj({"date":{"type":"string","maxLength":10},"min_millicelsius":temp,"max_millicelsius":temp})
plain_section=obj({"heading":{"type":"string","maxLength":240},"lines":array({"type":"string","maxLength":240},1,512)})
OPS={
 "math.rational_dot_exact":(rational_dot,"Compute an exact bounded fraction dot product.",obj({"left":array(fraction,1,32),"right":array(fraction,1,32)})),
 "data.header_paths":(header_paths,"Preserve literal multi-row header paths and explicit horizontal carry.",obj({"headers":array(array(label,1,64),1,4),"policy":policy})),
 "data.restore_headers":(restore_headers,"Restore original headers from verified positional metadata.",obj({"policy":policy,"header_rows":{"type":"integer","minimum":1,"maximum":4},"column_count":{"type":"integer","minimum":1,"maximum":64},"columns":array(column,1,64)})),
 "data.observed_schema_drift":(compare_rows,"Compare two observed scalar-record snapshots, without emitting values.",obj({"before":array(row),"after":array(row)})),
 "data.reorder_columns":(reorder,"Reorder positional scalar table columns and return inverse order.",obj({"rows":array(array(scalar,1,64),0,256),"order":array(pos,1,64)})),
 "text.glossary_concordance":(index,"Index literal terms in supplied labeled notes.",obj({"notes":array(note,1,64),"terms":array({"type":"string","maxLength":64},1,64)})),
 "media.silent_shot_cues":(map_cues,"Map original silent cues to contiguous shot-local times.",obj({"shots":array(shot,1,128),"cues":array(cue,0,512)})),
 "text.split_line_endings":(split_lines,"Preserve original line endings and provide normalized LF preview.",obj({"text":{"type":"string","maxLength":65536}})),
 "text.restore_line_endings":(restore_lines,"Restore exact text from canonical line records.",obj({"rows":array(line,1,4096)})),
 "data.typed_transpose":(transpose,"Transpose a typed positional table preserving explicit dimensions.",obj({"row_count":dim,"column_count":dim,"rows":array(array(scalar,0,128),0,128)})),
 "project.milestone_variance":(milestone_variance,"Compare supplied baseline and revised calendar dates.",obj({"milestones":array(milestone,1,512)})),
 "math.integer_apportion":(apportion,"Allocate indivisible units using exact largest remainders.",obj({"units":units,"weights":array(units,1,128)})),
 "research.citation_order":(citation_order,"Number explicit caller-supplied citations by first occurrence.",obj({"records":array(bibrecord,1,256),"sections":array(bibsection,1,128)})),
 "science.degree_days":(degree_days,"Aggregate supplied daily min/max midpoint degree-days exactly.",obj({"base_millicelsius":temp,"days":array(day_record,1,366)})),
 "doc.plain_pages":(paginate,"Paginate supplied prewrapped plain text keeping headings with content.",obj({"lines_per_page":{"type":"integer","minimum":2,"maximum":120},"sections":array(plain_section,1,128)})),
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
   result={"protocolVersion":version,"capabilities":{"tools":{}},"serverInfo":{"name":"pocket-native-data","version":"3.0.0"}}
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
