import base64,hashlib,io,json,subprocess,tempfile,zipfile
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
EXPECTED_MANIFEST="a88a8df0d4b78288e5f7f8493254e144a7b6ff4e80347a2c42eb09518585631c"
EXPECTED_ARCHIVE="613f05b18643567778ef5880372826941820f3be4db660ee364515e9392af8a9"
JOBS=json.loads("[{\"id\":\"s03\",\"ver\":\"verify-gauge-missingness.py\",\"res\":\"gauge-missingness-result.json\",\"command\":\"python3\"},{\"id\":\"s06\",\"ver\":\"verify-date-claim-boundaries.py\",\"res\":\"date-claim-boundaries-result.json\",\"command\":\"python3\"},{\"id\":\"s07\",\"ver\":\"verify-gauge-offset-elapsed.py\",\"res\":\"gauge-offset-elapsed-result.json\",\"command\":\"python3\"},{\"id\":\"s09\",\"ver\":\"verify-partial-rename-schema.py\",\"res\":\"partial-rename-schema-result.json\",\"command\":\"python3\"},{\"id\":\"s10\",\"ver\":\"verify-utf8-paste-limits.py\",\"res\":\"utf8-paste-limits-result.json\",\"command\":\"python3\"},{\"id\":\"s11\",\"ver\":\"verify-claim-provenance.py\",\"res\":\"claim-provenance-result.json\",\"command\":\"python3\"},{\"id\":\"s15\",\"ver\":\"verify-silent-edit-day-limits.py\",\"res\":\"silent-edit-day-limits-result.json\",\"command\":\"python3\"},{\"id\":\"s17\",\"ver\":\"verify-title-reflow-candidate.py\",\"res\":\"title-reflow-candidate-result.json\",\"command\":\"python3\"},{\"id\":\"s18\",\"ver\":\"verify-offset-node-oracle.mjs\",\"res\":\"offset-node-oracle-result.json\",\"command\":\"node\"}]")
def verify(manifest_raw,archive):
    if sha(manifest_raw)!=EXPECTED_MANIFEST or sha(archive)!=EXPECTED_ARCHIVE:raise ValueError("digest mismatch")
    manifest=json.loads(manifest_raw)
    records=manifest["members"]
    names=[m["member"] for m in records]
    assert len(names)==len(set(names))==27
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        assert z.namelist()==names and z.testzip() is None
        with tempfile.TemporaryDirectory(prefix="saffron-cycle13-") as tmp:
            root=Path(tmp)
            for m in records:
                data=z.read(m["member"])
                assert sha(data)==m["sha256"]
                target=root/m["member"]
                assert target.resolve().is_relative_to(root.resolve())
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(data)
            results=[]
            for j in JOBS:
                cwd=root/j["id"]
                expected=(cwd/j["res"]).read_bytes()
                actual=subprocess.run([j["command"],j["ver"]],cwd=cwd,check=True,capture_output=True,timeout=15).stdout
                assert actual==expected,j["id"]
                results.append({"mission":j["id"],"prior_receipt_sha256":sha(expected),"replayed_receipt_sha256":sha(actual),"prior_case_labels":len(json.loads(actual)["cases"]),"status":"REPLAY_PASS"})
    return {"manifest_sha256":sha(manifest_raw),"archive_sha256":sha(archive),"archive_bytes":len(archive),"members":len(names),"replays":results,"scope":"fresh scratch direct reviewed functions, prior case labels only; no native or deployment"}
if __name__=="__main__":
    manifest=Path("cycle13-replay-manifest.json").read_bytes()
    archive=base64.b64decode(Path("cycle13-replay.zip.b64").read_bytes(),validate=True)
    result=verify(manifest,archive)
    try:verify(manifest,archive[:-1]+bytes([archive[-1]^1]))
    except ValueError:result["altered_archive_control"]="DETECTED"
    else:raise AssertionError("digest control")
    print(json.dumps(result,indent=2,sort_keys=True))
