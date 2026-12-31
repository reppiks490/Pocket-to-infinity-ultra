import base64,hashlib,io,json,platform,subprocess,sys,tempfile,zipfile
from pathlib import Path
p=Path(__file__).parent
def sha(b):return hashlib.sha256(b).hexdigest()
manifest=(p/"rational-manifest.json").read_bytes()
assert sha(manifest)=="7c904293550a34471ae4321cddd0d1ac8347d93d5d0ff4420ecb090e1dc1f82e"
archive=base64.b64decode((p/"rational-replay.zip.b64").read_text().strip(),validate=True)
assert len(archive)==6109 and sha(archive)=="ac9d01a3ec87704da995b5a06cf1852db5d4e5898c4799a6cab3ac97847e82b3"
expected={"rational_dot.py":"b305c0806021a2cdd4475d291d9ed995fb951d62b6ec14a6ffd93dc3b689b58b","rational-dot.mjs":"c06d2e5a0697a7038f2f617568a325a7911db6e4a40fade47be28f958df55635","prior.json":"0f5e8812881286ac4a064af034f49d5e79eba4a95cdc8bf62ba786833e6a27a7","verify-rational-differential.py":"0a9f03aad2fc665f4e7b7d53015dbca9415317180f679a6df06400e4fc48dc56","run-rational.mjs":"704513317b24301ed391faf9a5d93ba0e426ca593b2b647f80612f856549fbe8","result.json":"4c739312811c4f160baa7b3b2ec27bb799e315328d279b324cf92391b5a770da"}
with tempfile.TemporaryDirectory() as td:
 out=Path(td)
 with zipfile.ZipFile(io.BytesIO(archive)) as z:
  assert len(z.namelist())==len(expected)+1 and set(z.namelist())==set(expected)|{"rational-manifest.json"}
  assert z.testzip() is None and z.read("rational-manifest.json")==manifest
  for name,digest in expected.items():
   b=z.read(name);assert len(b)<100000 and sha(b)==digest
   (out/name).write_bytes(b)
  assert sha(z.read("rational-dot.mjs")+b" ")!=expected["rational-dot.mjs"]
 replay=subprocess.check_output([sys.executable,"-B",str(out/"verify-rational-differential.py")],cwd=out)
 assert replay==(out/"result.json").read_bytes()
 r=json.loads(replay);assert r["passed"]==10 and r["prior_cases_replayed"]==6
 print(json.dumps({"zip_sha256":sha(archive),"zip_bytes":len(archive),"member_count":7,"source_and_receipt_members":expected,"manifest_sha256":sha(manifest),"replay_sha256":sha(replay),"comparisons_replayed":10,"prior_input_reuses":6,"expected_refusals":7,"negative_control":"changed source SHA rejected","python":platform.python_version(),"node":r["node"],"scope":"Exact extraction/replay, no new cases or registry/native claims."},indent=2))
