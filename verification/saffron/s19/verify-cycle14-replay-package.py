import base64,hashlib,io,json,subprocess,tempfile,zipfile
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
EXPECTED_MANIFEST="573e8c1ed8918691cac9fdd88d0732d5f71cbe14701b39089be954d02c135ce6"
EXPECTED_ARCHIVE="fc92bb80075f56ce701bb221a27a3d60cd792074d5a568ff2af9afd3636c9c1b"
JOBS=json.loads("[{\"id\":\"s09\",\"ver\":\"verify-sparse-record-order.py\",\"res\":\"sparse-record-order-result.json\",\"command\":\"python3\"},{\"id\":\"s10\",\"ver\":\"verify-sparse-unicode-caps.py\",\"res\":\"sparse-unicode-caps-result.json\",\"command\":\"python3\"},{\"id\":\"s18\",\"ver\":\"verify-sparse-unicode-node.mjs\",\"res\":\"sparse-unicode-node-result.json\",\"command\":\"node\"}]")
def verify(manifest_raw,archive):
    if sha(manifest_raw)!=EXPECTED_MANIFEST or sha(archive)!=EXPECTED_ARCHIVE:raise ValueError("digest mismatch")
    manifest=json.loads(manifest_raw)
    records=manifest["members"]
    names=[m["member"] for m in records]
    assert len(names)==len(set(names))==9
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        assert z.namelist()==names and z.testzip() is None
        with tempfile.TemporaryDirectory(prefix="saffron-cycle14-") as tmp:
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
    manifest=Path("cycle14-replay-manifest.json").read_bytes()
    archive=base64.b64decode(Path("cycle14-replay.zip.b64").read_bytes(),validate=True)
    result=verify(manifest,archive)
    try:verify(manifest,archive[:-1]+bytes([archive[-1]^1]))
    except ValueError:result["altered_archive_control"]="DETECTED"
    else:raise AssertionError("digest control")
    print(json.dumps(result,indent=2,sort_keys=True))
