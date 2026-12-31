"""Index fifth-cycle receipts and source pins, without invoking target code."""
import base64,hashlib,json,collections,platform
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(path,digest):
    b=Path(path).read_bytes();assert sha(b)==digest,(path,sha(b),digest);return b
m=json.loads(Path("cycle5-sources.json").read_bytes())
verified=[]
for x in m["source_files"]:
    if "decoded_sha256" in x:
        b=base64.b64decode(Path(x["name"]).read_text().strip(),validate=True);assert sha(b)==x["decoded_sha256"]
    else:b=checked(x["name"],x["sha256"])
    verified.append(dict(path=x["path"],ref=x["ref"],sha256=sha(b),bytes=len(b)))
rows=[]; identities=set();duplicates=[];missing=[]
for row in m["receipts"]:
    raw=checked(row["name"],row["sha256"])
    r=json.loads(raw);grade=row["grade"];cases=[]
    target=[dict(ref=x["ref"],sha256=x["sha256"],path=x["path"]) for x in row["sources"]]
    for case in r["cases"]:
        status=case["status"];assert status in {"PASS","EXPECTED_REFUSAL","STATIC_PASS"}
        inp=case.get("input")
        dig=sha(json.dumps(inp,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode()) if inp is not None else None
        item=dict(id=case["id"],status=status,input_sha256=dig,reused=case.get("reused",grade=="replay"))
        cases.append(item)
        if grade in ("actual isolated","differential") and dig and not item["reused"]:
            k=(tuple((x["ref"],x["sha256"]) for x in target),dig,case["id"])
            if k in identities:duplicates.append(dict(pr=row["pr"],id=case["id"]))
            identities.add(k)
        elif not dig:missing.append(dict(pr=row["pr"],id=case["id"],grade=grade))
    if row["pr"]==241:
        cases.append(dict(id="fractional-ms-one-frame",status="NOT_RUN",reused=False,input_sha256=None))
    if row["pr"]==246:
        assert r["byte_identical"] is True and r["replay_sha256"]==next(x["sha256"] for x in m["receipts"] if x["pr"]==245)
    rows.append(dict(pr=row["pr"],mission=row["mission"],grade=grade,head=row["ref"],receipt_sha256=sha(raw),state_observed=row["state"],merged_observed=row["merged"],target=target,case_counts=dict(collections.Counter(c["status"] for c in cases)),cases=cases))
assert len(rows)==8 and not duplicates
assert sha(Path(m["receipts"][0]["name"]).read_bytes()+b"\n")!=m["receipts"][0]["sha256"]
print(json.dumps(dict(cycle=5,observed_main=m["observed_main"],python=platform.python_version(),receipts=rows,verified_source_artifact_pins=verified,unchanged=m["unchanged"],next=m["next"],exact_nonreused_input_identity_duplicates=duplicates,not_eligible_for_input_dedup=missing,negative_control="changed receipt byte detected",limits="Eight exact receipt files and 13 source/artifact entries checked. No target execution by index, no unique-case aggregate or inference of native or deployed readiness. Static checks, reused differential and package replay remain distinct."),sort_keys=True,indent=2))
