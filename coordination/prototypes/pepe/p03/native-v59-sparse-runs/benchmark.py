"""Independent fresh-process benchmark for fixed v59 sparse rational runs."""
import json,sys,subprocess,pathlib,itertools,random,hashlib
from fractions import Fraction
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
name="math.abstract_sparse_rational_runs"
rng=random.Random(5903)
tokens=["0","-0","1","2/2","0.5","1/2","-3/7","999999999999","1/999999999999"]
states=[{},{"value":None},{"value":" "},{"value":True},{"value":-7},{"value":"not numeric"}]
cases=[
 [{"value":tokens[i%len(tokens)]} for i in range(256)],
 [{"value":"2/2" if i%2 else "1"} for i in range(256)],
 [states[i%len(states)] for i in range(256)],
 [({"value":"2/2"} if i%4 else {}) for i in range(256)],
 [rng.choice(states+[{"value":v} for v in tokens]) for i in range(256)],
 [{"value":"999999999999" if i%3 else "1/999999999999"} for i in range(256)]]
def expected(rows):
 flags=[];seq=[]
 for j,r in enumerate(rows):
  if not r:flag,val="absent",None
  elif r["value"] is None:flag,val="null",None
  elif r["value"]==" ":flag,val="blank",None
  elif r["value"] in tokens:flag,val="observed",str(Fraction(r["value"]))
  else:flag,val="invalid",None
  flags.append(flag);seq.append(val)
 runs=[];offset=0
 for v,group in itertools.groupby(seq):
  k=len(list(group))
  if v is not None:runs.append({"start":offset,"end":offset+k,"length":k,"value":v})
  offset+=k
 known=[(a,b) for a,b in zip(seq,seq[1:]) if a is not None and b is not None]
 count=flags.count("observed");n=len(rows);full=count==n
 return {"positions":n,"records":[{"index":j,"present":bool(r),"raw":r.get("value"),"state":flags[j],"value":seq[j]} for j,r in enumerate(rows)],"counts":{s:flags.count(s) for s in ["absent","null","blank","invalid","observed"]},"observed_count":count,"coverage":str(Fraction(count,n)),"observed_runs":runs,"observed_run_count":len(runs) if count else None,"longest_observed_run":max((r["length"] for r in runs),default=None),"declared_adjacent_edges":n-1,"known_adjacent_edges":len(known),"adjacent_coverage":str(Fraction(len(known),n-1)),"known_transitions":sum(a!=b for a,b in known) if known else None,"full_transition_count":sum(a!=b for a,b in known) if full else None,"full_run_count":len(runs) if full else None,"full_run_fraction":str(Fraction(len(runs),n)) if full else None,"complete":full}
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="59.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
def fields(x):
 if isinstance(x,dict):return sum(fields(y) for y in x.values())
 if isinstance(x,list):return sum(fields(y) for y in x)
 return 1
positive=negative=checks=0;receipts=[]
for mode in ("cli","stdio"):
 result=[]
 for rows in cases:
  x=expected(rows);z=call({"positions":rows},mode);assert {k:z[k] for k in x}==x
  checks+=fields(x);positive+=1;result.append(z)
 for a in ({"positions":[{}]*257},{"positions":[{"value":[]}]},{"positions":[{"value":{"a":1}}]},{"positions":[{"value":"a"*65}]},{"positions":[{"value":9007199254740992}]},{"positions":[{"value":0.5}]}):
  call(a,mode,True);negative+=1
 receipts.append(result)
assert receipts[0]==receipts[1]
print(json.dumps(dict(positive=positive,expected_refusals=negative,independent_field_checks=checks,records_per_case=256,sha256=hashlib.sha256(json.dumps(receipts[0],sort_keys=True,separators=(",",":")).encode()).hexdigest(),local_only=True,installed_host=False),sort_keys=True))
