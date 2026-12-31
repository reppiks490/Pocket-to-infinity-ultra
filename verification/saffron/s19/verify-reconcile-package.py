"""Verify sealed known source-only reconciliation capsule; replay only fixed scripts."""
import base64,hashlib,io,json,platform,subprocess,sys,tempfile,zipfile
from pathlib import Path
KNOWN=[{"name":"reconcile.py","ref":"d96e8ebdf084be8aaf87b2188ba7153c61dd2775","path":"portable_pepe/native_data/reconcile.py","sha256":"d8cf3106af25f4ac0679811b8f1dc6e27e1823c78f5030e81cb1f6d5439886c8"},{"name":"verify-unit-partition.py","ref":"02956bd0b7c6c077291b957b171f9f30d03aeb20","path":"verification/saffron/s04/verify-unit-partition.py","sha256":"1099f090f6800fb3548d81e1057e193ca6bab26329efb7ce8984cb2df7bf8357"},{"name":"unit-partition-result.json","ref":"02956bd0b7c6c077291b957b171f9f30d03aeb20","path":"evidence/saffron/s04/unit-partition-result.json","sha256":"f24e3c968bcff64180f437dde3f6544cd813b3595a9a2630457adf5586bcaaac"},{"name":"verify-window-gregorian.py","ref":"29e78b13ed01d714addcfb3853c9c711fd3f572c","path":"verification/saffron/s06/verify-window-gregorian.py","sha256":"8b65869bbc907f855d8d7dc15eb9984dbabdab858ae0ecc8ed4b7916be9a1227"},{"name":"window-gregorian-result.json","ref":"29e78b13ed01d714addcfb3853c9c711fd3f572c","path":"evidence/saffron/s06/window-gregorian-result.json","sha256":"adf039b5f876b12390bdb0b2c61107226712cfa7cd841967685a7ba53bbe6ec3"},{"name":"verify-utc-fold-boundary.py","ref":"b33b8055802c39ba95ffe3b143d857e7edc942ce","path":"verification/saffron/s07/verify-utc-fold-boundary.py","sha256":"2839c3f5a9874087f7a45df297314f10fd3bfa99938a8f579efb5d94bd8016b8"},{"name":"utc-fold-boundary-result.json","ref":"b33b8055802c39ba95ffe3b143d857e7edc942ce","path":"evidence/saffron/s07/utc-fold-boundary-result.json","sha256":"ba86f5e2765e236042b7e36122c3c9308aa229f6f09d8d6395a823cbb21dbee7"}]
RUNS=[("verify-unit-partition.py","unit-partition-result.json"),("verify-window-gregorian.py","window-gregorian-result.json"),("verify-utc-fold-boundary.py","utc-fold-boundary-result.json")]
def digest(b):return hashlib.sha256(b).hexdigest()
def verify(raw,m):
    if digest(raw)!=m["archive_sha256"] or len(raw)!=m["archive_bytes"]:raise ValueError("archive_digest_mismatch")
    if [{k:v for k,v in x.items() if k!="bytes"} for x in m["members"]]!=KNOWN:raise ValueError("unexpected_manifest")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        if z.namelist()!=[x["name"] for x in KNOWN] or z.testzip() is not None:raise ValueError("bad_members")
        data={x["name"]:z.read(x["name"]) for x in KNOWN}
    for x in m["members"]:
        b=data[x["name"]]
        if len(b)!=x["bytes"] or digest(b)!=x["sha256"]:raise ValueError("member_digest_mismatch")
    return data
m=json.loads(Path("reconcile-manifest.json").read_text())
raw=base64.b64decode(Path("reconcile-replay.zip.b64").read_text().strip(),validate=True)
data=verify(raw,m)
try:verify(raw[:-1]+bytes([raw[-1]^1]),m)
except ValueError as e:assert str(e)=="archive_digest_mismatch"
else:raise AssertionError("altered archive not refused")
replays=[]
with tempfile.TemporaryDirectory() as d:
    for x in KNOWN:Path(d,x["name"]).write_bytes(data[x["name"]])
    for test,receipt in RUNS:
        p=subprocess.run([sys.executable,"-B",test],cwd=d,capture_output=True,timeout=20)
        assert p.returncode==0 and not p.stderr and p.stdout==data[receipt],(test,p.returncode,p.stderr)
        j=json.loads(p.stdout)
        replays.append(dict(verifier=test,receipt=receipt,cases=len(j["cases"]),reused=True,sha256=digest(p.stdout),byte_identical=True))
print(json.dumps(dict(grade="actual isolated",runtime=platform.python_version(),archive_sha256=digest(raw),archive_bytes=len(raw),member_sources=m["members"],replays=replays,altered_archive_refused=True,new_unique_cases=0,limitations="Reproduced previously pinned synthetic direct module checks; no native wrapper, deployment, source authenticity or case-count increase."),sort_keys=True,indent=2))
