import json,hashlib,platform,subprocess
from pathlib import Path
from locale_number_ops import OPERATIONS
p=Path(__file__).parent
def sha(name):return hashlib.sha256((p/name).read_bytes()).hexdigest()
prior=json.loads((p/'prior.json').read_text())
requests=[]
for old in prior["cases"]:
    a=old["args"]; routes=[["locale.decimal_format",a],["locale.decimal_parse",{"locale":a["locale"],"style":a["style"],"text":old["expected"]["formatted"]}]] if "value" in a else [["locale.byte_size",a]]
    requests.append({"id":old["id"],"routes":routes,"expected":old["expected"],"prior_input_reused":True})
for id,r,a in [
 ("invalid-de-group","locale.decimal_parse",{"text":"12.34,56","locale":"de-DE","style":"decimal"}),
 ("wrong-percent-space","locale.decimal_parse",{"text":"1,00 %","locale":"fr-FR","style":"percent"}),
 ("unsupported-byte-sign","locale.byte_size",{"bytes":"-1","locale":"en-US","system":"SI","places":0}),
 ("leading-zero-parse","locale.decimal_parse",{"text":"00","locale":"en-US","style":"decimal"})]:
    requests.append({"id":id,"routes":[[r,a]],"expected":{"error":"Invalid exact locale number"},"prior_input_reused":False})
def py(route,args):
    try:return OPERATIONS[route](args)
    except ValueError as e:return {"error":str(e)}
js=json.loads(subprocess.check_output(["node",str(p/"run-locale.mjs")],input=json.dumps(requests).encode()))
rows=[]
for req,j in zip(requests,js,strict=True):
    a=[py(*x) for x in req["routes"]];e=req["expected"]
    if "parsed" in e:projection={"formatted":a[0]["formatted"],"rounded_value":a[0]["rounded_value"],"parsed":a[1]["value"]}
    else:projection={k:a[0].get(k) for k in e}
    passed=a==j and e==projection
    rows.append(dict(**req,python=a,node=j,projection=projection,pass_=passed,outcome="expected refusal" if "error" in e else "comparison"))
# An intentionally rounded-down tie must disagree with the oracle.
negative=rows[0]["projection"]["rounded_value"]!="0"
assert negative
print(json.dumps(dict(source_commit="a95d82db1019157b0c17f49c13caba6b03be8b21",python=platform.python_version(),node=subprocess.check_output(["node","--version"],text=True).strip(),source_sha256={x:sha(x) for x in ("locale_number_ops.py","locale.mjs","prior.json","run-locale.mjs")},cases=rows,passed=sum(r["pass_"] for r in rows),reused=12,negative_control=negative,limits="Exact isolated functions only. 12 earlier fixture inputs are replays, four refusal requests new to this comparison; no registry, browser rendering or deployment."),indent=2))
assert all(r["pass_"] for r in rows)
