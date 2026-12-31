import copy,hashlib,json,subprocess,platform
from pathlib import Path
from portable_lattice.l06.strata.stratum_audit import run
sha=lambda b:hashlib.sha256(b).hexdigest()
canon=lambda x:json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode()
receipt=Path("prior-stratum.json").read_bytes();assert sha(receipt)=="a7c36f4f2690140f48dcc5915247c492423b3fd29b576a3257c3d0a41b726fef"
old=json.loads(receipt)
def py(raw):
    try:return {"ok":True,"value":run(raw)}
    except ValueError:return {"ok":False,"reason":"refusal"}
def js(raw):
    return json.loads(subprocess.run(["node","strata-driver.mjs"],input=raw,capture_output=True,check=True,timeout=10).stdout)
cases=[]
for c in old["cases"]:
    raw=canon(c["input"]);a=py(raw);b=js(raw)
    if c["status"]=="PASS":
        assert a["ok"] and b["ok"]
        projection=copy.deepcopy(a["value"])
        for s in projection["strata"]:
            for side in ["before","after"]:del s[side]["source_report_sha256"]
        assert projection==b["value"],c["id"]
        assert b["value"]["columns"][0]["metrics"]==c["expected"]
        assert b["value"]["conservation"]==c["conservation"]
        assert b["value"]["standardization_available"]==c["standardization_available"]
    else:assert a==b=={"ok":False,"reason":"refusal"}
    cases.append({"id":c["id"],"input":c["input"],"input_sha256":sha(raw),"expected":c["expected"],"python_actual":a,"javascript_actual":b,"actual":b,"status":c["status"],"reused":True})
wrong=copy.deepcopy(cases[0]["expected"]);wrong["observed"]["true_reversal"]=False
assert wrong!=cases[0]["javascript_actual"]["value"]["columns"][0]["metrics"]
files=["stratum_audit.mjs","portable_lattice/l06/strata/stratum_audit.py","portable_lattice/l06/missingness.py"]
paths=["portable_lattice/l06/js-strata/stratum_audit.mjs","portable_lattice/l06/strata/stratum_audit.py","portable_lattice/l06/missingness.py"]
sources=[{"path":p,"ref":"a4024b5a22f3b408e86e6ea65b172b8ba6fadd74","sha256":sha(Path(n).read_bytes())} for p,n in zip(paths,files)]
sources.append({"path":"evidence/saffron/s03/stratum-reversal-result.json","ref":"6bbedd9ef178f9800399fe78dc8eb6562ccc6511","sha256":sha(receipt)})
print(json.dumps({"grade":"actual isolated differential","sources":sources,"python":platform.python_version(),"node":subprocess.check_output(["node","--version"],text=True).strip(),"command":"python3 -B verify-strata-host-parity.py > strata-host-parity-result.json","cases":cases,"summary":{"passed":6,"failed":0,"positive":4,"refusals":2},"negative_control":"changed expected reversal detected","limits":"Exact projection after dropping Python-only source_report_sha256 fields. Six prior cases reused, no causal interpretation, source completeness, statistical significance, browser or deployment."},indent=2))
