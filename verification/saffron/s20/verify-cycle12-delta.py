"""Twelfth-cycle exact evidence index, no target execution."""
import base64,collections,hashlib,io,json,platform,zipfile
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def stable(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"))
def verify(name,digest):
    b=Path(name).read_bytes()
    assert sha(b)==digest,(name,sha(b),digest)
    return b
m=json.loads(Path("cycle12-sources.json").read_bytes())
verified=[];by_pin={}
for f in m["source_files"]:
    b=verify(f["name"],f["sha256"])
    pin=(f["ref"],f["path"],f["sha256"]);by_pin[pin]=b
    row={**f,"bytes":len(b)}
    if "decoded_sha256" in f:
        raw=base64.b64decode(b.strip(),validate=True)
        assert sha(raw)==f["decoded_sha256"];row["decoded_bytes"]=len(raw)
    verified.append(row)
mirrors=[]
for x in verified:
    if x["ref"]==m["observed_main"] and x["path"].startswith("portable_pepe/native_data/"):
        y=next(y for y in verified if y["ref"]!=x["ref"] and y["path"].split("/")[-1]==x["path"].split("/")[-1] and y["sha256"]==x["sha256"])
        assert by_pin[(x["ref"],x["path"],x["sha256"])]==by_pin[(y["ref"],y["path"],y["sha256"])]
        mirrors.append(dict(merged=x["path"],merged_ref=x["ref"],reviewed=y["path"],reviewed_ref=y["ref"],sha256=x["sha256"],exact_bytes=True,grade="source-only"))
assert len(mirrors)==3
out=[];seen=set();duplicates=[];reused=[]
for row in m["receipts"]:
    raw=verify(row["name"],row["sha256"]);r=json.loads(raw);pr=row["pr"]
    pins=[x for x in verified if pr in x["used_by"]]
    pp={(x["ref"],x["path"],x["sha256"]) for x in pins}
    if "source_commit" in r:assert (r["source_commit"],r["source_path"],r["source_sha256"]) in pp
    for x in r.get("member_sources",[]):
        assert (x["ref"],x["path"],x["sha256"]) in pp
    cases=[]
    for c in r.get("cases",[]):
        stat=c["status"];assert stat in ("pass","refused_as_expected")
        assert stable(c["expected"])==stable(c["actual"])
        dig=sha(stable(c["input"]).encode())
        item=dict(id=c["id"],status="PASS" if stat=="pass" else "EXPECTED_REFUSAL",input_sha256=dig,reused=bool(c.get("reused")))
        cases.append(item)
        key=(r["source_commit"],dig,c["id"])
        if key in seen:duplicates.append(dict(pr=pr,id=c["id"]))
        seen.add(key)
    if pr==339:
        assert [x["viewport_css_px"] for x in r["matrix"]]==[320,375,768] and all(x["rendered_status"]=="not_run" for x in r["matrix"])
    if pr==341:
        assert r["altered_archive_refused"] and r["new_unique_cases"]==0
        package=next(x for x in pins if "decoded_sha256" in x)
        archive=base64.b64decode(Path(package["name"]).read_bytes().strip(),validate=True)
        assert sha(archive)==r["archive_sha256"]==package["decoded_sha256"] and len(archive)==r["archive_bytes"]
        mf=json.loads(Path(next(x for x in pins if x["path"].endswith("v8-review-manifest.json"))["name"]).read_bytes())
        assert mf["members"]==r["member_sources"]
        with zipfile.ZipFile(io.BytesIO(archive)) as z:
            assert z.namelist()==[x["name"] for x in mf["members"]] and z.testzip() is None
            for x in mf["members"]:assert z.read(x["name"])==by_pin[(x["ref"],x["path"],x["sha256"])]
        for replay in r["replays"]:
            assert replay["byte_identical"] and replay["reused"]
            prior=next(x for x in m["receipts"] if x["path"].endswith("/"+replay["receipt"]))
            assert prior["sha256"]==replay["sha256"]
            cases.append(dict(id=replay["receipt"],status="REPLAY_PASS",reused=True,case_labels=replay["cases"]))
            reused.append(dict(pr=pr,id=replay["receipt"]))
    assert row["state"]=="open" and not row["merged"]
    out.append(dict(pr=pr,mission=row["mission"],grade=row["grade"],head=row["ref"],receipt_sha256=sha(raw),state_observed=row["state"],merged_observed=row["merged"],source_pins=pins,host=r["runtime"],case_counts=dict(collections.Counter(x["status"] for x in cases)),cases=cases,limits=r["limitations"]))
assert len(out)==5 and len(verified)==18 and not duplicates
assert sha(Path(m["receipts"][0]["name"]).read_bytes()+b"\n")!=m["receipts"][0]["sha256"]
print(json.dumps(dict(cycle=12,observed_main=m["observed_main"],python=platform.python_version(),receipts=out,verified_source_artifact_pins=verified,merged_source_mirrors=mirrors,unchanged=m["unchanged"],next=m["next"],exact_nonreused_input_identity_duplicates=duplicates,reused_inputs=reused,not_run=["native Pocket invocation","actual mobile rendering at 320/375/768","actual calendar or spreadsheet state changes","production deployment"],negative_control="changed receipt byte detected",limits="Five exact receipts and 18 distinct source/artifact pins; mirrors verified as bytes only. Four sealed replays reuse prior cases. No cumulative unique-case count or target execution by index."),indent=2,sort_keys=True))
