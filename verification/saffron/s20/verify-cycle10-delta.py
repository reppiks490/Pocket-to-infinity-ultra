"""Tenth cycle exact evidence index; read-only audit of known source/result bytes."""
import base64,collections,hashlib,io,json,platform,zipfile
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def verify(name,digest):
    b=Path(name).read_bytes()
    assert sha(b)==digest,(name,sha(b),digest)
    return b
m=json.loads(Path("cycle10-sources.json").read_bytes())
verified=[];by_pin={}
for f in m["source_files"]:
    b=verify(f["name"],f["sha256"])
    pin=(f["ref"],f["path"],f["sha256"])
    by_pin[pin]=b
    row={**f,"bytes":len(b)}
    if "decoded_sha256" in f:
        raw=base64.b64decode(b.strip(),validate=True)
        assert sha(raw)==f["decoded_sha256"]
        row["decoded_bytes"]=len(raw)
    verified.append(row)
out=[];seen=set();duplicates=[];reused=[];not_run=[]
for row in m["receipts"]:
    raw=verify(row["name"],row["sha256"]);r=json.loads(raw);pr=row["pr"]
    pins=[x for x in verified if pr in x["used_by"]]
    pp={(x["ref"],x["path"],x["sha256"]) for x in pins}
    if "source_commit" in r:assert (r["source_commit"],r["source_path"],r["source_sha256"]) in pp
    for x in r.get("sources",r.get("member_sources",[])):
        assert (x["ref"],x["path"],x["sha256"]) in pp
    cases=[]
    for c in r.get("cases",[]):
        stat=c["status"];assert stat in ("pass","refused_as_expected")
        assert c["expected"]==c["actual"]
        dig=sha(json.dumps(c["input"],sort_keys=True,separators=(",",":")).encode())
        if "input_sha256" in c:assert dig==c["input_sha256"]
        if pr==315:assert c["python"]==c["node"] and c["reused"] and c["parity"]
        item=dict(id=c["id"],status="PASS" if stat=="pass" else "EXPECTED_REFUSAL",input_sha256=dig,reused=bool(c.get("reused")))
        cases.append(item)
        if item["reused"]:reused.append(dict(pr=pr,id=c["id"]))
        else:
            key=(r["source_commit"],dig,c["id"])
            if key in seen:duplicates.append(dict(pr=pr,id=c["id"]))
            seen.add(key)
    if pr==314:
        assert r["altered_archive_refused"] and r["new_unique_cases"]==0
        package=next(x for x in pins if "decoded_sha256" in x)
        archive=base64.b64decode(Path(package["name"]).read_bytes().strip(),validate=True)
        assert sha(archive)==r["archive_sha256"]==package["decoded_sha256"] and len(archive)==r["archive_bytes"]
        manifest=next(x for x in pins if x["path"].endswith("reconcile-manifest.json"))
        mf=json.loads(Path(manifest["name"]).read_bytes())
        assert mf["members"]==r["member_sources"]
        with zipfile.ZipFile(io.BytesIO(archive)) as z:
            assert z.namelist()==[x["name"] for x in mf["members"]] and z.testzip() is None
            for x in mf["members"]:
                assert z.read(x["name"])==by_pin[(x["ref"],x["path"],x["sha256"])]
        for replay in r["replays"]:
            assert replay["byte_identical"] and replay["reused"]
            prior=next(x for x in m["receipts"] if x["path"].endswith("/"+replay["receipt"]))
            assert prior["sha256"]==replay["sha256"]
            cases.append(dict(id=replay["receipt"],status="REPLAY_PASS",reused=True,case_labels=replay["cases"]))
            reused.append(dict(pr=pr,id=replay["receipt"]))
    assert not row["merged"] and row["state"]=="open"
    out.append(dict(pr=pr,mission=row["mission"],grade=row["grade"],head=row["ref"],receipt_sha256=sha(raw),state_observed=row["state"],merged_observed=row["merged"],source_pins=pins,host=r["runtime"],case_counts=dict(collections.Counter(x["status"] for x in cases)),cases=cases,limits=r["limitations"]))
assert len(out)==5 and len(verified)==17 and not duplicates
assert sha(Path(m["receipts"][0]["name"]).read_bytes()+b"\n")!=m["receipts"][0]["sha256"]
print(json.dumps(dict(cycle=10,observed_main=m["observed_main"],python=platform.python_version(),receipts=out,verified_source_artifact_pins=verified,unchanged=m["unchanged"],next=m["next"],exact_nonreused_input_identity_duplicates=duplicates,reused_inputs=reused,not_run=["native Pocket invocation","rendered mobile/browser accessibility","production deployment"],negative_control="changed receipt byte detected",limits="Five exact receipts and seventeen distinct source/artifact pins. S18 and S19 reused existing cases; no cumulative or unique-case aggregate. No target execution by index."),indent=2,sort_keys=True))
