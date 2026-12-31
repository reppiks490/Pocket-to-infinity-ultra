"""Verify sealed source-only v8 candidate review capsule; no native wrapper execution."""
import base64,hashlib,io,json,platform,subprocess,sys,tempfile,zipfile
from pathlib import Path
KNOWN=[{"name":"business_day_plan.py","ref":"985b44ab54d5df85b2e2cb5daa979f5ab4a6652f","path":"portable_pepe/p06/business_day_plan/business_day_plan.py","sha256":"7ae53b0ae490f05b843deb6023115f988a7e3138eac60c57d2eaf3163eae1940"},{"name":"literal_paste_preview.py","ref":"a058105b364942ce550926fa5be76cb1d4466f7e","path":"portable_pepe/p12/literal_paste_preview/literal_paste_preview.py","sha256":"fc8ee2ec525b1f6cd744a5701b8735536af39463fa60b808a1fc53345679dc22"},{"name":"logical_pages_html.py","ref":"21f7b5b450ee22be96581dc6aa7cf3e9d50664a1","path":"portable_pepe/p13/logical_pages_html/logical_pages_html.py","sha256":"796004edb282b33cee6aedd9c39c089aebc7c9a609d5af4ba53a51506d50c3c4"},{"name":"verify-business-gregorian.py","ref":"212ce6299173d6c835e137edceb93a34439be745","path":"verification/saffron/s06/verify-business-gregorian.py","sha256":"6530221b21e8c96fe2ac53ae4856cb2d17904dc2418b1a014bd841d71992c745"},{"name":"business-gregorian-result.json","ref":"212ce6299173d6c835e137edceb93a34439be745","path":"evidence/saffron/s06/business-gregorian-result.json","sha256":"c867bd771a0213e05485bf24414dee869dac6b2f9d799d75f547b9f6554bee2f"},{"name":"verify-paste-boundaries.py","ref":"df9d45b33525bd376246ba52e3ff543d7587bdc2","path":"verification/saffron/s09/verify-paste-boundaries.py","sha256":"fa443965062ce3da43e3eaea0583327205283a4c552dbda0f72f0d2a833e7533"},{"name":"paste-boundaries-result.json","ref":"df9d45b33525bd376246ba52e3ff543d7587bdc2","path":"evidence/saffron/s09/paste-boundaries-result.json","sha256":"eb431a3df00232b47a73abed171aa07a5a6bc0f9553bb2586bd2d7b3cbfdb5a3"},{"name":"verify-overlap-undo.py","ref":"6f94fe98f7f9e27f2db3e125eaf3d78c373ce999","path":"verification/saffron/s12/verify-overlap-undo.py","sha256":"b40e5ae2ee6c2f2dd74dd57a8e26ed6c4789e9871a217444ff914237839e8527"},{"name":"overlap-undo-result.json","ref":"6f94fe98f7f9e27f2db3e125eaf3d78c373ce999","path":"evidence/saffron/s12/overlap-undo-result.json","sha256":"6b19b859daa0ea4749d37c60b196d899de41254dde65d7d4b138452d9703b60a"},{"name":"verify-logical-reflow.py","ref":"425a768e4fa4bbeb45b82c9fb95e2c00a5ee0e12","path":"verification/saffron/s17/verify-logical-reflow.py","sha256":"37c95d429c7d9906621c406f681291ff90864f73e52c042eb08b07cbc7acd68a"},{"name":"logical-reflow-result.json","ref":"425a768e4fa4bbeb45b82c9fb95e2c00a5ee0e12","path":"evidence/saffron/s17/logical-reflow-result.json","sha256":"c626c38ecb7ac0f2f6731c9b5cbacd484abb62fb6af0c05bf32dcff5e0524b15"}]
RUNS=[("verify-business-gregorian.py","business-gregorian-result.json"),("verify-paste-boundaries.py","paste-boundaries-result.json"),("verify-overlap-undo.py","overlap-undo-result.json"),("verify-logical-reflow.py","logical-reflow-result.json")]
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
m=json.loads(Path("v8-review-manifest.json").read_text())
raw=base64.b64decode(Path("v8-review-replay.zip.b64").read_text().strip(),validate=True)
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
print(json.dumps(dict(grade="actual isolated",runtime=platform.python_version(),archive_sha256=digest(raw),archive_bytes=len(raw),member_sources=m["members"],replays=replays,altered_archive_refused=True,new_unique_cases=0,limitations="Reproduced prior direct-module synthetic receipts, including static-only reflow. No native wrapper, browser, calendar or spreadsheet actions, deployment or new case count."),sort_keys=True,indent=2))
