import base64,hashlib,io,json,platform,subprocess,tempfile,zipfile
from pathlib import Path
sha=lambda b:hashlib.sha256(b).hexdigest()
DIGEST="028a14b0cadb3666ef83182fa92118b60c68e1fb84bcdb6ef46ec4a74be6bfb4"
M="f702f52b5c2ebbdb43197e6ebb0c23a098b0c5516ccedab0b21bea7fd166d170"
EXPECTED="2a27349828b9dc6ad8efb510a9bf9fce552e5524005f8bcca0648005b68bb40a"
NAMES=set(["wildcard.mjs","portable_lattice/l15/wildcard/wildcard_shape.py","portable_lattice/l15/nested_shape.py","prior-unicode-paths.json","verify-wildcard-host-parity.py","wildcard-driver.mjs","wildcard-host-parity-result.json","manifest.json"])
def check(b):
    if len(b)!=15288 or sha(b)!=DIGEST:raise ValueError("capsule checksum mismatch")
b=base64.b64decode(Path("wildcard-replay.zip.b64").read_bytes().strip(),validate=True);check(b)
try:check(b[:-1]+bytes([b[-1]^1]))
except ValueError:negative=True
else:raise AssertionError("changed archive passed")
with zipfile.ZipFile(io.BytesIO(b)) as z:
    assert len(z.infolist())==len(NAMES) and set(z.namelist())==NAMES and z.testzip() is None
    raw=z.read("manifest.json");assert sha(raw)==M and raw==Path("wildcard-manifest.json").read_bytes()
    m=json.loads(raw);assert {e["name"] for e in m["members"]}==NAMES-{"manifest.json"} and len(m["members"])==7
    with tempfile.TemporaryDirectory(prefix="saffron-reviewed-wildcard-") as scratch:
        p=Path(scratch)
        for f in m["members"]:
            data=z.read(f["name"]);assert sha(data)==f["sha256"]
            dest=p/f["name"];dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
        old=(p/"wildcard-host-parity-result.json").read_bytes();assert sha(old)==EXPECTED
        r=subprocess.run(["python3","-B","verify-wildcard-host-parity.py"],cwd=p,capture_output=True,check=True,timeout=45)
        assert r.stdout==old
        result=json.loads(r.stdout);assert result["summary"]=={"passed":5,"failed":0,"positive":3,"refusals":2}
print(json.dumps({"grade":"actual isolated package replay","source_pr":303,"source_head":"6fe010490e33f936b5f29df8104846d1ccb70225","archive_bytes":len(b),"archive_sha256":sha(b),"manifest_sha256":M,"members":len(NAMES),"member_sources":m["members"],"crc_ok":True,"negative_changed_archive_refused":negative,"replay_sha256":sha(r.stdout),"replay_summary":result["summary"],"command":"python3 -B verify-wildcard-package.py > wildcard-package-result.json","python":platform.python_version(),"node":subprocess.check_output(["node","--version"],text=True).strip(),"reused":"all five PR303 cases; not new test count","not_run":["browser","native/deployment"]},indent=2))
