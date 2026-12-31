import hashlib,json,platform,subprocess
from pathlib import Path
from rational_dot import rational_dot
p=Path(__file__).parent
def sha(n):return hashlib.sha256((p/n).read_bytes()).hexdigest()
prev=json.loads((p/"prior.json").read_bytes())
cases=[{"id":c["id"],"args":c["args"],"expected":c["expected"],"prior_input_reused":True} for c in prev["cases"]]
for id,num,den in [("trailing-newline-numerator","1\n","1"),("trailing-cr-denominator","1","1\r"),("unicode-digit-refusal","１","1"),("noncanonical-plus","+1","1")]:
 cases.append({"id":id,"args":{"left":[[num,den]],"right":[["1","1"]]},"expected":"refused","prior_input_reused":False})
js=json.loads(subprocess.check_output(["node",str(p/"run-rational.mjs")],input=json.dumps(cases).encode()))
rows=[]
for c,j in zip(cases,js,strict=True):
 try:py=rational_dot(c["args"])
 except ValueError:py="refused"
 exp=c["expected"];ok=py==j==exp
 rows.append(dict(**c,python=py,node=j,pass_=ok))
assert rows[2]["expected"]["numerator"]!="0"
result={"source_commit":"29d3c62e77c801692df01c6a90128938d8e7ed0e","js_commit":"9441eb1a54044537c8d5387a4b20f5c11d25911e","python":platform.python_version(),"node":subprocess.check_output(["node","--version"],text=True).strip(),"source_sha256":{n:sha(n) for n in ("rational_dot.py","rational-dot.mjs","prior.json","run-rational.mjs")},"cases":rows,"passed":sum(x["pass_"] for x in rows),"prior_cases_replayed":6,"scope":"Isolated Python/Node typed exact arithmetic, six prior cases replayed, four additional refusal probes; no unique counts, no registry/native proof."}
print(json.dumps(result,indent=2))
assert all(x["pass_"] for x in rows)
