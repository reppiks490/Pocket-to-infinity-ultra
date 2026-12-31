import base64,hashlib,io,json,platform,subprocess,sys,tempfile,zipfile
from pathlib import Path
p=Path(__file__).parent
def sha(b):return hashlib.sha256(b).hexdigest()
manifest_bytes=(p/"locale-manifest.json").read_bytes()
assert sha(manifest_bytes)=="6e4cafe0569db0f6db30d7876bf2bce47b23efc970ccf92504b0bb3a7ad028ed"
archive=base64.b64decode((p/"locale-replay.zip.b64").read_text().strip(),validate=True)
assert len(archive)==8534 and sha(archive)=="405bfe22eb6c3e32b44e326d5c22c9b0aae99ebd60278b544c1d25d56dff8edc"
expected={"locale_number_ops.py":"222420113320e4cb0332b12d820ed2b074e651faa8230a19b010d717e8697d47","locale.mjs":"1da473be617daff67535dd0beed36568aa216eaf479d61c40b2d90080d79cfe8","prior.json":"f90cf51b5142e646b6c0889c6d0f08118f1d0397717ceaee77447ea6d1f2474c","verify-locale-parity.py":"c457215109343054c60fa398eac22fe97037d846fad00d4de39d36842c26df6d","run-locale.mjs":"7bda11bcf0d1d139a64a502b9ca2970782269c11a75d64c818b3f96e68eae2ef","result.json":"3c9382b89f260118a7a43019817115457f06936607dee19b0f85cfc026519bba"}
with tempfile.TemporaryDirectory() as td:
 out=Path(td)
 with zipfile.ZipFile(io.BytesIO(archive)) as z:
  assert len(z.namelist())==len(expected)+1 and set(z.namelist())==set(expected)|{"manifest.json"}
  assert z.testzip() is None and z.read("manifest.json")==manifest_bytes
  for name,digest in expected.items():
   b=z.read(name);assert len(b)<100000 and sha(b)==digest
   (out/name).write_bytes(b)
  assert sha(z.read("locale.mjs")+b" ")!=expected["locale.mjs"]
 replay=subprocess.check_output([sys.executable,str(out/"verify-locale-parity.py")],cwd=out)
 assert replay==(out/"result.json").read_bytes()
 result=json.loads(replay)
 assert result["passed"]==16 and result["reused"]==12
 print(json.dumps({"zip_sha256":sha(archive),"zip_bytes":len(archive),"member_count":7,"declared_source_and_receipt_members":expected,"manifest_sha256":sha(manifest_bytes),"replay_sha256":sha(replay),"comparisons_replayed":16,"prior_input_reuses":12,"expected_refusals":4,"negative_control":"modified locale.mjs bytes do not match pinned SHA","python":platform.python_version(),"node":result["node"],"scope":"package extraction and byte-identical replay only; no new case count, browser or registry"},indent=2))
