import base64,hashlib,io,json,platform,subprocess,tempfile,zipfile
from pathlib import Path
sha=lambda b:hashlib.sha256(b).hexdigest()
DIGEST="3d8c024488a1f90d3c80781f6446a72d8bc3217e7fd95a9875ea52147d4c8835"
M="e13488483d807362eccb412110ff0e271b614585fdc7153e16344d39956e0b5d"
EXPECTED="88d7d575e033d049fe62bd065488eb1fc0d43453c47f5741ca800531ef061935"
NAMES={"inert_table.py","recovery.mjs","prior-typed-csv.json","verify-typed-recovery.py","recovery-driver.mjs","typed-recovery-result.json","manifest.json"}
def check(b):
    if len(b)!=12201 or sha(b)!=DIGEST:raise ValueError("capsule checksum mismatch")
b=base64.b64decode(Path("typed-recovery.zip.b64").read_bytes().strip(),validate=True);check(b)
try:check(b[:-1]+bytes([b[-1]^1]))
except ValueError:negative=True
else:raise AssertionError("changed archive passed")
with zipfile.ZipFile(io.BytesIO(b)) as z:
    assert len(z.infolist())==len(NAMES) and set(z.namelist())==NAMES and z.testzip() is None
    raw=z.read("manifest.json");assert sha(raw)==M
    assert raw==Path("typed-recovery-manifest.json").read_bytes()
    m=json.loads(raw)
    assert {e["name"] for e in m["members"]}==NAMES-{"manifest.json"} and len(m["members"])==6
    with tempfile.TemporaryDirectory(prefix="saffron-reviewed-recovery-") as scratch:
        p=Path(scratch)
        for entry in m["members"]:
            name=entry["name"];data=z.read(name);assert sha(data)==entry["sha256"]
            (p/name).write_bytes(data)
        old=(p/"typed-recovery-result.json").read_bytes();assert sha(old)==EXPECTED
        r=subprocess.run(["python3","-B","verify-typed-recovery.py"],cwd=p,capture_output=True,check=True,timeout=45)
        assert r.stdout==old
        result=json.loads(r.stdout);assert result["summary"]=={"passed":6,"failed":0,"positive":4,"refusals":2}
print(json.dumps({"grade":"actual isolated package replay","source_pr":277,"archive":"typed-recovery.zip.b64","archive_bytes":len(b),"archive_sha256":sha(b),"manifest_sha256":M,"members":len(NAMES),"member_sources":m["members"],"crc_ok":True,"negative_changed_archive_refused":negative,"replay_sha256":sha(r.stdout),"replay_summary":result["summary"],"command":"python3 -B verify-typed-recovery-package.py > typed-recovery-package-result.json","python":platform.python_version(),"node":subprocess.check_output(["node","--version"],text=True).strip(),"not_run":["browser","spreadsheet application","deployment"],"reused":"all six PR277 cases; not new test count"},indent=2))
