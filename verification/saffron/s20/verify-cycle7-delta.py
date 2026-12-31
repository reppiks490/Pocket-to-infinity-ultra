"""Seventh cycle: exact source and receipt index, no target execution."""
import base64,hashlib,json,collections,platform
from pathlib import Path
sha=lambda b:hashlib.sha256(b).hexdigest()
def checked(name,digest):
    b=Path(name).read_bytes();assert sha(b)==digest,(name,sha(b),digest);return b
m=json.loads(Path("cycle7-sources.json").read_bytes())
verified=[]
for f in m["source_files"]:
    if "decoded_sha256" in f:
        b=base64.b64decode(Path(f["name"]).read_bytes().strip(),validate=True)
        assert sha(b)==f["decoded_sha256"]
    else:b=checked(f["name"],f["sha256"])
    verified.append(dict(path=f["path"],ref=f["ref"],sha256=sha(b),bytes=len(b),used_by=f["used_by"]))
out=[];identities=set();duplicates=[];not_run=[];reused=[]
for row in m["receipts"]:
    raw=checked(row["name"],row["sha256"])
    r=json.loads(raw);pr=row["pr"]
    source=[x for x in verified if pr in x["used_by"]]
    pins={(x["ref"],x["sha256"]) for x in source}
    if "source_pin" in r:
        assert (r["source_pin"],r["source_sha256"]) in pins
        if "dependency_sha256" in r:assert (r["source_pin"],r["dependency_sha256"]) in pins
    if "source" in r:assert (r["source"]["ref"],r["source"]["sha256"]) in pins
    if "sources" in r:
        assert all((x["ref"],x["sha256"]) in pins for x in r["sources"])
    cases=[]
    for c in r.get("cases",[]):
        status=c["status"];assert status in {"PASS","EXPECTED_REFUSAL","NOT_RUN","STATIC_PASS","FAIL"}
        inp=c["input"]
        # S13 and S18 explicitly recorded canonical Unicode digest; earlier receipts use embedded input.
        canon=json.dumps(inp,sort_keys=True,ensure_ascii=False if pr==275 else True,separators=(",",":")).encode()
        dig=sha(canon)
        if c.get("input_sha256"):assert dig==c["input_sha256"],(pr,c["id"])
        item={"id":c["id"],"status":status,"input_sha256":dig,"reused":bool(c.get("reused"))}
        if c.get("bundle_sha256"):item["bundle_sha256"]=c["bundle_sha256"]
        cases.append(item)
        if item["reused"]:reused.append({"pr":pr,"id":c["id"],"basis":"prior exact table input"})
        elif status!="NOT_RUN":
            k=(tuple(sorted(pins)),dig,c["id"])
            if k in identities:duplicates.append({"pr":pr,"id":c["id"]})
            identities.add(k)
    for s in r.get("not_run",[]):not_run.append({"pr":pr,"scope":s})
    if pr==278:
        assert r["crc_ok"] and r["negative_changed_archive_refused"] and r["members"]==7
        assert r["replay_sha256"]==next(x["sha256"] for x in m["receipts"] if x["pr"]==277)
        assert r["archive_sha256"]==next(x["sha256"] for x in source if x["path"].endswith(".zip.b64"))
        manifest=json.loads(checked("typed-recovery-manifest.json",r["manifest_sha256"]))
        assert manifest["members"]==r["member_sources"]
        for f in manifest["members"]:
            assert (f["ref"],f["sha256"]) in pins or (f["path"]==next(x["path"] for x in m["receipts"] if x["pr"]==277) and f["sha256"]==r["replay_sha256"])
        cases=[{"id":"PR277 sealed replay","status":"REPLAY_PASS","reused":True,"case_summary":r["replay_summary"]}]
        reused.append({"pr":pr,"id":"all PR277 cases","basis":"byte-identical package replay"})
    assert row["state"]=="open" and row["merged"] is False
    out.append({"pr":pr,"mission":row["mission"],"grade":row["grade"],"head":row["ref"],"receipt_sha256":sha(raw),"state_observed":row["state"],"merged_observed":row["merged"],"source_pins":source,"host":{"python":r.get("python",r.get("environment")),"node":r.get("node")},"case_counts":dict(collections.Counter(x["status"] for x in cases)),"cases":cases,"limits":r.get("limits")})
assert len(out)==8 and len(verified)==15 and not duplicates
assert sha(Path(m["receipts"][0]["name"]).read_bytes()+b"\n")!=m["receipts"][0]["sha256"]
print(json.dumps({"cycle":7,"observed_main":m["observed_main"],"python":platform.python_version(),"receipts":out,"verified_source_artifact_pins":verified,"unchanged":m["unchanged"],"next":m["next"],"exact_nonreused_input_identity_duplicates":duplicates,"reused_inputs":reused,"not_run":not_run,"negative_control":"one changed receipt byte rejected","limits":"Eight exact receipt files and fifteen distinct source/artifact pins; shared sources explicitly associated with multiple receipts. No target invocation by index, no unique case aggregate, no native or deployed proof."},indent=2,sort_keys=True))
