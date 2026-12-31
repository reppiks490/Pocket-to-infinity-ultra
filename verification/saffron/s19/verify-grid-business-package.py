"""Verify sealed known source-only grid and workday capsule; replay fixed verifiers."""
import base64,hashlib,io,json,platform,subprocess,sys,tempfile,zipfile
from pathlib import Path
KNOWN=[{"name":"grid.mjs","ref":"f1d2ecd402756de938c3914cee85b8e93fc385f4","path":"portable_lattice/l03/js-coverage/grid.mjs","sha256":"ab9e1237c82a6174c35e2f9aefdf6b8547f296195a529ddc22a5501832b7da0f"},{"name":"grid_coverage.py","ref":"61f4d7647e95531742b02afe20cd54f161b6f595","path":"portable_pepe/native_data/grid_coverage.py","sha256":"eaabd97615949c59808ada2d2c5e8a46a05a9d7432e96376df65b6c9d4696868"},{"name":"prior.json","ref":"16781f773a26c2ed6c518f8124fc8920e26a12bc","path":"evidence/saffron/s07/grid-fold-result.json","sha256":"38eb99185ca31ba9a2253d567c21b23a5fa49e4f94ba170667ac80ad6261995f"},{"name":"grid-fold-driver.mjs","ref":"d73abf74da2fedde8b0382c08be83aad6eb5b948","path":"verification/saffron/s18/grid-fold-driver.mjs","sha256":"319b73ea4d27ae90c1c37d1450f6c11309f221731e90e76be53d8f33db856925"},{"name":"verify-grid-fold-parity.py","ref":"d73abf74da2fedde8b0382c08be83aad6eb5b948","path":"verification/saffron/s18/verify-grid-fold-parity.py","sha256":"123fad12d12e898ba1c1474f2894d36ffe3922095a5573ad12efe253f20a776f"},{"name":"grid-fold-parity-result.json","ref":"d73abf74da2fedde8b0382c08be83aad6eb5b948","path":"evidence/saffron/s18/grid-fold-parity-result.json","sha256":"cf80af3380371a7e4c31b393b483781ffc55d6cd913a9021e250d18ba98e48a5"},{"name":"business_day_plan.py","ref":"985b44ab54d5df85b2e2cb5daa979f5ab4a6652f","path":"portable_pepe/p06/business_day_plan/business_day_plan.py","sha256":"7ae53b0ae490f05b843deb6023115f988a7e3138eac60c57d2eaf3163eae1940"},{"name":"verify-business-csv.py","ref":"a8668b7ee1211a734a127d4679698adb2d5d8bf9","path":"verification/saffron/s08/verify-business-csv.py","sha256":"72e3e9607477a2b7bcc1da7fd3c14c8b32e1434b9d00fba3a8cbf28e7a516a35"},{"name":"business-csv-result.json","ref":"a8668b7ee1211a734a127d4679698adb2d5d8bf9","path":"evidence/saffron/s08/business-csv-result.json","sha256":"9c27315373e98724f5e2168e2b92e6a4823a3cec1688cc367ce75b13206d8409"},{"name":"verify-business-schema.py","ref":"69a922583af18b8890a545710730f571804ff26b","path":"verification/saffron/s09/verify-business-schema.py","sha256":"7dbf8f7a965e96845e0ae0a8ec8eb8bb33a6b917305031523c2f58e24023b229"},{"name":"business-schema-result.json","ref":"69a922583af18b8890a545710730f571804ff26b","path":"evidence/saffron/s09/business-schema-result.json","sha256":"61a921cc501f0cf16e472d94ec8fcfa23d0bf4d3a3cb1e4c0eb80a852d4df41b"}]
RUNS=[("verify-grid-fold-parity.py","grid-fold-parity-result.json"),("verify-business-csv.py","business-csv-result.json"),("verify-business-schema.py","business-schema-result.json")]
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
m=json.loads(Path("grid-business-manifest.json").read_text())
raw=base64.b64decode(Path("grid-business-replay.zip.b64").read_text().strip(),validate=True)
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
print(json.dumps(dict(grade="actual isolated",runtime=platform.python_version(),archive_sha256=digest(raw),archive_bytes=len(raw),member_sources=m["members"],replays=replays,altered_archive_refused=True,new_unique_cases=0,limitations="Reproduced existing synthetic Python and Node results. No native registry, browser, actual scheduling, source authenticity, deployment or new unique case count."),sort_keys=True,indent=2))
