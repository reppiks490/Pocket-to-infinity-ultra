import base64,hashlib,io,json,platform,subprocess,tempfile,zipfile
from pathlib import Path
sha=lambda b:hashlib.sha256(b).hexdigest()
DIGEST="6acdcb581af9224e44f511252f1bda1b37dfce01e95ecf03d5c8395fb1b10454"
M="16f807e1ba80c0656f17e454ed1d077804bd7a08e4a5d93f8492e6b2f8f602df"
EXPECTED="3c78ac40048c03163e4c08048b2d9b60d723134b9aa2aba016809019c7ad0f7e"
NAMES=set(["stratum_audit.mjs","portable_lattice/l06/strata/stratum_audit.py","portable_lattice/l06/missingness.py","prior-stratum.json","verify-strata-host-parity.py","strata-driver.mjs","strata-host-parity-result.json","manifest.json"])
def check(b):
    if len(b)!=17525 or sha(b)!=DIGEST:raise ValueError("capsule checksum mismatch")
b=base64.b64decode(Path("strata-replay.zip.b64").read_bytes().strip(),validate=True);check(b)
try:check(b[:-1]+bytes([b[-1]^1]))
except ValueError:negative=True
else:raise AssertionError("changed archive passed")
with zipfile.ZipFile(io.BytesIO(b)) as z:
    assert len(z.infolist())==len(NAMES) and set(z.namelist())==NAMES and z.testzip() is None
    raw=z.read("manifest.json");assert sha(raw)==M and raw==Path("strata-manifest.json").read_bytes()
    m=json.loads(raw);assert {e["name"] for e in m["members"]}==NAMES-{"manifest.json"} and len(m["members"])==7
    with tempfile.TemporaryDirectory(prefix="saffron-reviewed-strata-") as scratch:
        p=Path(scratch)
        for f in m["members"]:
            data=z.read(f["name"]);assert sha(data)==f["sha256"]
            dest=p/f["name"];dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
        old=(p/"strata-host-parity-result.json").read_bytes();assert sha(old)==EXPECTED
        r=subprocess.run(["python3","-B","verify-strata-host-parity.py"],cwd=p,capture_output=True,check=True,timeout=45)
        assert r.stdout==old
        result=json.loads(r.stdout);assert result["summary"]=={"passed":6,"failed":0,"positive":4,"refusals":2}
print(json.dumps({"grade":"actual isolated package replay","source_pr":292,"source_head":"27bf06722ac0c5ccff105f893f5d0ab085b629bb","archive_bytes":len(b),"archive_sha256":sha(b),"manifest_sha256":M,"members":len(NAMES),"member_sources":m["members"],"crc_ok":True,"negative_changed_archive_refused":negative,"replay_sha256":sha(r.stdout),"replay_summary":result["summary"],"command":"python3 -B verify-strata-package.py > strata-package-result.json","python":platform.python_version(),"node":subprocess.check_output(["node","--version"],text=True).strip(),"reused":"all six PR292 cases; not new test count","not_run":["browser","native/deployment"]},indent=2))
