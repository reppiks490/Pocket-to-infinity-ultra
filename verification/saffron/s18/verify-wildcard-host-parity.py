import copy,hashlib,json,platform,subprocess,unicodedata
from pathlib import Path
from portable_lattice.l15.wildcard.wildcard_shape import compare,decode
sha=lambda b:hashlib.sha256(b).hexdigest()
canon=lambda x:json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode()
prior=Path("prior-unicode-paths.json").read_bytes();assert sha(prior)=="dbafd3725b9dd3318b90cc044385b929dba5536ff0361a565aadad25e9fd0639"
def py(raw):
    try:return {"ok":True,"value":compare(**decode(raw))}
    except ValueError:return {"ok":False,"reason":"refused"}
def js(raw):
    return json.loads(subprocess.run(["node","wildcard-driver.mjs"],input=raw,capture_output=True,check=True,timeout=10).stdout)
def proj(o):
    return {k:v for k,v in o.items() if k not in ("schema","l15_source_sha256","positional_aggregate_verified")}
def extract(o,keys):
    out=[]
    for key in keys:
        p=[{"key":"items"},{"any_index":True},{"key":key}]
        r=next(x for x in o["paths"] if x["path"]==p)
        out.append({"key":key,"before":[r["before"]["occurrences"],r["before"]["documents_present"],r["before"]["types"]],"after":[r["after"]["occurrences"],r["after"]["documents_present"],r["after"]["types"]],"change":r["presence_change"]})
    return out
cases=[]
for c in json.loads(prior)["cases"]:
    raw=c["args"]["utf8"].encode() if "utf8" in c["args"] else canon(c["args"])
    a,b=py(raw),js(raw);expected=c["expected"]
    if expected=="refused":
        assert a==b=={"ok":False,"reason":"refused"};actual="refused";status="EXPECTED_REFUSAL";projected_sha=None
    else:
        assert a["ok"] and b["ok"] and proj(a["value"])==proj(b["value"]),c["id"]
        projected_sha=sha(canon(proj(a["value"])))
        actual=extract(b["value"],[x["key"] for x in expected]) if isinstance(expected,list) else "accepted"
        assert actual==expected;status="PASS"
    cases.append({"id":c["id"],"input":c["args"],"input_sha256":sha(canon(c["args"])),"exact_wire_sha256":sha(raw),"expected":expected,"actual":actual,"common_projection_sha256":projected_sha,"status":status,"reused":True})
keys=[r["key"] for r in cases[0]["actual"]];assert len(set(keys))>len(set(unicodedata.normalize("NFC",x) for x in keys))
print(json.dumps({"grade":"actual isolated differential","sources":[{"path":"portable_lattice/l15/js-wildcard/wildcard.mjs","ref":"5cef7fb899ad0765efb822a0e3f8c1c54a2f3ec8","sha256":sha(Path("wildcard.mjs").read_bytes())},{"path":"portable_lattice/l15/wildcard/wildcard_shape.py","ref":"ccdb5406ccb59adf057a08ba66aa5d405e586bcd","sha256":sha(Path("portable_lattice/l15/wildcard/wildcard_shape.py").read_bytes())},{"path":"portable_lattice/l15/nested_shape.py","ref":"ccdb5406ccb59adf057a08ba66aa5d405e586bcd","sha256":sha(Path("portable_lattice/l15/nested_shape.py").read_bytes())},{"path":"evidence/saffron/s10/unicode-paths-result.json","ref":"4c8a23aa45103036fae1c75f4dcf15ae3381c95c","sha256":sha(prior)}],"command":"python3 -B verify-wildcard-host-parity.py > wildcard-host-parity-result.json","python":platform.python_version(),"node":subprocess.check_output(["node","--version"],text=True).strip(),"unicode_version":unicodedata.unidata_version,"cases":cases,"summary":{"passed":5,"failed":0,"positive":3,"refusals":2},"negative_control":"NFC normalization would collapse distinct literal keys","limits":"Full common projection compared after excluding schema and Python-only pin/verification fields; five prior exact inputs reused, no new unique count, no visual bidi or native browser or deployment."},indent=2,ensure_ascii=False))
