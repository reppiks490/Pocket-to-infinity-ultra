"""Native v23 independent five-dimension CSV field benchmark."""
import pathlib,sys,json,subprocess,csv,io,hashlib
from fractions import Fraction as F
BASE=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
def call(n,a,m,refused=False):
 if m=="cli":
  p=subprocess.run(BASE+["call",n],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if refused:assert p.returncode!=0 and not p.stdout;return
  assert p.returncode==0,p.stderr;return json.loads(p.stdout)
 qs=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":n,"arguments":a}}]
 p=subprocess.run(BASE+["mcp"],input="".join(json.dumps(q)+"\n" for q in qs),capture_output=True,text=True,timeout=30,check=True)
 init,res=map(json.loads,p.stdout.splitlines());assert init["result"]["serverInfo"]["version"]=="23.0.0"
 if refused:assert res["error"]["code"]==-32602;return
 return json.loads(res["result"]["content"][0]["text"])
S="science.paired_unit_coverage";C="data.paired_unit_coverage_csv"
H="kind key value id before_state after_state before_exact after_exact before_decimal after_decimal delta_exact pair_state".split()
def typ(v):
 if v=="n:":return None
 if v.startswith("i:"):return int(v[2:])
 if v.startswith("s:"):return v[2:]
 raise AssertionError(v)
def q(v,u):return {"value":str(v),"unit":u}
configs=[("length","in","mm"),("mass","g","kg"),("duration","min","h"),("temperature_absolute","degF","degC"),("temperature_difference","dF","dC")]
results=[];pos=neg=fields=0
for m in ("cli","stdio"):
 allresults=[]
 for d,u,v in configs:
  pairs=[]
  for i in range(500):
   p={"id":f"R{i:03}","before":q(i%60+1,u),"after":q(i%31+2,v)}
   if i%10==0:del p["after"]
   if i%10==1:p["after"]=None
   if i%10==2:p["after"]=q("1","wrong")
   pairs.append(p)
  a={"dimension":d,"pairs":list(reversed(pairs))}
  r=call(S,a,m);x=call(C,a,m);pos+=1
  raw=x["csv"].encode("utf8");assert x["bytes"]==len(raw) and x["sha256"]==hashlib.sha256(raw).hexdigest()
  reader=csv.reader(io.StringIO(x["csv"],newline=""),strict=True);assert next(reader)==H
  actual=[dict(zip(H,map(typ,row))) for row in reader]
  assert len(actual)==527 and all(len(row)==12 for row in actual)
  def row(**kw):return{k:kw.get(k) for k in H}
  q0=r["summary"];meta={k:r[k] for k in ("schema","dimension","base_unit","delta_unit","source_sha256")}
  for k,v0 in q0.items():
   if k.endswith("_states"):meta.update({k.split("_")[0]+"."+s:count for s,count in v0.items()})
   else:meta[k]=v0
  meta["canonical_coverage_sha256"]=hashlib.sha256(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
  md={z["key"]:z["value"] for z in actual if z["kind"]=="meta"};assert md==meta
  assert actual[27:]==[row(kind="pair",**z) for z in r["rows"]]
  assert q0["comparable_fraction"]=="7/10" and len(x["csv"].splitlines())==528
  fields+=len(actual)*12;allresults.append(x)
  call(C,dict(a,pairs=pairs+[{"id":"X"}]),m,True);neg+=1
  call(C,dict(a,pairs=[{"id":"=bad"}]),m,True);neg+=1
 results.append(allresults)
assert results[0]==results[1]
print(json.dumps({"dimensions":5,"pairs_per_dimension":500,"typed_fields":fields,"csv_rows_per_dimension":527,"positive":pos,"refusals":neg,"exact_transport_parity":True}))
