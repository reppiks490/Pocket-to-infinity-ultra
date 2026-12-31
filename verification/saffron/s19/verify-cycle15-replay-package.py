import base64,hashlib,io,json,subprocess,tempfile,zipfile
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
EXPECTED_MANIFEST="42aa6fc5fd1d05c9606939fc75ad58ccac77ce9329789c650ff95db275924e92"
EXPECTED_ARCHIVE="d4995565b000eacf2b267193c0f11ea3ebf29bad04ee5162bbd075634ea540ba"
JOBS=json.loads("[{\"id\":\"s03\",\"ver\":\"verify-sparse-observed-denominator.py\",\"res\":\"sparse-observed-denominator-result.json\",\"command\":\"python3\"},{\"id\":\"s06\",\"ver\":\"verify-shared-calendar-century.py\",\"res\":\"shared-calendar-century-result.json\",\"command\":\"python3\"},{\"id\":\"s08\",\"ver\":\"verify-shared-calendar-csv.py\",\"res\":\"shared-calendar-csv-result.json\",\"command\":\"python3\"},{\"id\":\"s17\",\"ver\":\"verify-title-wrap-correction.py\",\"res\":\"title-wrap-correction-result.json\",\"command\":\"python3\"},{\"id\":\"s18\",\"ver\":\"verify-calendar-node-oracle.mjs\",\"res\":\"calendar-node-oracle-result.json\",\"command\":\"node\"}]")
def verify(manifest_raw,archive):
    if sha(manifest_raw)!=EXPECTED_MANIFEST or sha(archive)!=EXPECTED_ARCHIVE:raise ValueError("digest mismatch")
    manifest=json.loads(manifest_raw)
    records=manifest["members"]
    names=[m["member"] for m in records]
    assert len(names)==len(set(names))==17
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        assert z.namelist()==names and z.testzip() is None
        with tempfile.TemporaryDirectory(prefix="saffron-cycle15-") as tmp:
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
    manifest=Path("cycle15-replay-manifest.json").read_bytes()
    archive=base64.b64decode(Path("cycle15-replay.zip.b64").read_bytes(),validate=True)
    result=verify(manifest,archive)
    try:verify(manifest,archive[:-1]+bytes([archive[-1]^1]))
    except ValueError:result["altered_archive_control"]="DETECTED"
    else:raise AssertionError("digest control")
    print(json.dumps(result,indent=2,sort_keys=True))
