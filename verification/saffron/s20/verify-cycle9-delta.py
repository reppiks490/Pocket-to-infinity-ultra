"""Ninth-cycle exact pin and receipt index; no target execution."""
import base64,hashlib,json,collections,platform
from pathlib import Path
sha=lambda b:hashlib.sha256(b).hexdigest()
def verify(name,digest):
    b=Path(name).read_bytes();assert sha(b)==digest,(name,sha(b),digest);return b
m=json.loads(Path("cycle9-sources.json").read_bytes())
verified=[]
for f in m["source_files"]:
    if "decoded_sha256" in f:
        b=base64.b64decode(Path(f["name"]).read_bytes().strip(),validate=True);assert sha(b)==f["decoded_sha256"]
    else:b=verify(f["name"],f["sha256"])
    verified.append({"path":f["path"],"ref":f["ref"],"sha256":sha(b),"bytes":len(b),"used_by":f["used_by"]})
out=[];seen=set();duplicates=[];reused=[];not_run=[]
for row in m["receipts"]:
    raw=verify(row["name"],row["sha256"]);r=json.loads(raw);pr=row["pr"]
    sources=[x for x in verified if pr in x["used_by"]];pins={(x["ref"],x["path"],x["sha256"]) for x in sources}
    for x in ([r["source"]] if "source" in r else r.get("sources",r.get("member_sources",[]))):
        assert (x["ref"],x["path"],x["sha256"]) in pins
    cases=[]
    for c in r.get("cases",[]):
        status=c["status"];assert status in {"PASS","EXPECTED_REFUSAL","FAIL","NOT_RUN","STATIC_PASS"}
        dig=sha(json.dumps(c["input"],sort_keys=True,ensure_ascii=True,separators=(",",":")).encode())
        if "input_sha256" in c:assert dig==c["input_sha256"],(pr,c["id"])
        item={"id":c["id"],"status":status,"input_sha256":dig,"reused":bool(c.get("reused"))}
        cases.append(item)
        if item["reused"]:reused.append({"pr":pr,"id":c["id"]})
        elif status!="NOT_RUN":
            key=(tuple(sorted(pins)),dig,c["id"])
            if key in seen:duplicates.append({"pr":pr,"id":c["id"]})
            seen.add(key)
    for x in r.get("not_run",[]):not_run.append({"pr":pr,"scope":x})
    if pr==304:
        assert r["crc_ok"] and r["negative_changed_archive_refused"] and r["members"]==8
        assert r["replay_sha256"]==next(x["sha256"] for x in m["receipts"] if x["pr"]==303)
        assert r["source_head"]==next(x["ref"] for x in m["receipts"] if x["pr"]==303)
        assert r["archive_sha256"]==next(x["sha256"] for x in sources if x["path"].endswith(".zip.b64"))
        mf=json.loads(verify("wildcard-manifest.json",r["manifest_sha256"]));assert mf["members"]==r["member_sources"]
        cases=[{"id":"PR303 sealed replay","status":"REPLAY_PASS","reused":True,"case_summary":r["replay_summary"]}]
        reused.append({"pr":pr,"id":"all PR303 cases"})
    assert row["state"]=="open" and row["merged"] is False
    out.append({"pr":pr,"mission":row["mission"],"grade":row["grade"],"head":row["ref"],"receipt_sha256":sha(raw),"state_observed":row["state"],"merged_observed":row["merged"],"source_pins":sources,"host":{"python":r.get("python",r.get("environment")),"node":r.get("node")},"case_counts":dict(collections.Counter(x["status"] for x in cases)),"cases":cases,"limits":r.get("limits")})
assert len(out)==5 and len(verified)==13 and not duplicates
assert sha(Path(m["receipts"][0]["name"]).read_bytes()+b"\n")!=m["receipts"][0]["sha256"]
print(json.dumps({"cycle":9,"observed_main":m["observed_main"],"python":platform.python_version(),"receipts":out,"verified_source_artifact_pins":verified,"unchanged":m["unchanged"],"next":m["next"],"exact_nonreused_input_identity_duplicates":duplicates,"reused_inputs":reused,"not_run":not_run,"negative_control":"changed receipt byte detected","limits":"Five exact receipt files, thirteen distinct source/artifact pins; shared sources associated explicitly. Prior Unicode inputs and replay separately recorded, no unique-case aggregate. No invocation by index, no native browser or deployment."},indent=2,sort_keys=True))
