"""Fresh-process native v20 benchmark: synthetic paired input quality."""
import pathlib,sys,subprocess,time,json,csv,io,hashlib
from fractions import Fraction
from collections import Counter
BASE=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))]
def invoke(name,a,mode,refuse=False):
 t=time.perf_counter()
 if mode=="CLI":
  p=subprocess.run(BASE+["call",name],text=True,input=json.dumps(a),capture_output=True,timeout=30)
  if refuse:assert p.returncode!=0 and not p.stdout;return None,round((time.perf_counter()-t)*1000,2)
  assert p.returncode==0,p.stderr;r=json.loads(p.stdout)
 else:
  q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
  p=subprocess.run(BASE+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),text=True,capture_output=True,timeout=30,check=True)
  i,o=map(json.loads,p.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="20.0.0"
  if refuse:assert o["error"]["code"]==-32602;return None,round((time.perf_counter()-t)*1000,2)
  r=json.loads(o["result"]["content"][0]["text"])
 return r,round((time.perf_counter()-t)*1000,2)
MISSING=object()
vals=[("0","valid"),("1e9","valid"),(MISSING,"missing_value"),(None,"reported_null"),("","empty"),(" \t","whitespace"),(False,"wrong_type"),("1.0000000000000001","precision_loss"),("1e10","out_of_range"),("🐸","malformed"),("x"*49,"too_long"),("0.125","valid")]
def side(start,stop,shift):
 rows=[];expected={}
 for i in range(start,stop):
  v,state=vals[(i+shift)%len(vals)];key=f"I{i:03}";r={"id":key}
  if v is not MISSING:r["value"]=v
  rows.append(r);expected[key]=(state,v)
 return rows,expected
a,ea=side(0,500,0);b,eb=side(250,750,1)
arg={"before":a,"after":b}
S="study.paired_run_admission";C="data.paired_run_admission_csv"
observed={};parity=[]
for mode in ("CLI","stdio"):
 r,ms=invoke(S,arg,mode);x,mc=invoke(C,arg,mode)
 for side0,expected in [("before",ea),("after",eb)]:
  counts=Counter(v[0] for v in expected.values());counts["not_supplied"]=750-len(expected)
  assert all(r["summary"][side0][k]==counts[k] for k in r["summary"][side0])
 eligible={k for k in ea.keys()&eb.keys() if ea[k][0]==eb[k][0]=="valid"}
 assert r["summary"]["union_ids"]==750 and r["summary"]["eligible_pairs"]==len(eligible) and r["summary"]["eligible_fraction"]==str(Fraction(len(eligible),750))
 raw=x["csv"].encode();assert x["bytes"]==len(raw) and x["sha256"]==hashlib.sha256(raw).hexdigest()
 csvrows=list(csv.DictReader(io.StringIO(x["csv"],newline=""),strict=True));actual={z["id"][2:]:z for z in csvrows if z["kind"]=="s:record"}
 assert len(actual)==750 and len(csvrows)==778
 for row in r["rows"]:
  k=row["id"];assert (k in eligible)==row["eligible"]
  for side0,expected in [("before",ea),("after",eb)]:
   state,val=expected.get(k,("not_supplied",MISSING));entry=row[side0];assert entry["state"]==state and actual[k][side0+"_state"]=="s:"+state
   if type(val) is str:
    digest=hashlib.sha256(val.encode()).hexdigest();assert entry["value_sha256"]==digest and entry["codepoints"]==len(val)
   else:assert entry["value_sha256"] is None and entry["codepoints"] is None
  assert actual[k]["eligible"]=="b:"+str(k in eligible).lower()
 for n in (S,C):
  invoke(n,{"before":[{"id":"bad","value":"🐸"*4097}],"after":[]},mode,True)
  invoke(n,{"before":[{"id":"a"},{"id":"a"}],"after":[]},mode,True)
 observed[mode]=[{"name":S,"elapsed_ms":ms,"result_bytes":len(json.dumps(r).encode())},{"name":C,"elapsed_ms":mc,"result_bytes":len(json.dumps(x).encode())}]
 parity.append((r,x))
assert parity[0]==parity[1]
print(json.dumps({"source":"a69a052c56a2da9a85c72471021450df5ee041dd","positive_calls":4,"expected_refusals":8,"union_ids":750,"eligible_pairs":len(eligible),"exact_parity":True,"observed":observed,"limits":"Synthetic inputs only, process start included; no model or installed-host performance claim."},indent=2))
