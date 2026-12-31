"""Fixed reviewed S06→S08→S09 chain; carried digest is not authentication."""
import hashlib,json,subprocess,sys
from pathlib import Path
here=Path(__file__).resolve().parent
hashes={"coverage.py":"d476233348d4c4e22bbf628dd996d4a884751cba8e8a9da0412c630af6b5bc0d",
        "coverage_csv.py":"4de3fbb380b93dc8efb27ed762ff0064a803e5902c3f6607262f6f1450d63e60",
        "coverage_import.py":"b4676e9505881e87c060fb2d32f4a9fc516a2f6f971c3197d33531e1de18bf23",
        "example.json":"5406d9b5eeae684f152dbab950ad95a96f06359c0dbeee47e840b71dba0d9066"}
def sha(b):return hashlib.sha256(b).hexdigest()
for f,d in hashes.items():assert sha((here/f).read_bytes())==d
def call(file,raw):return subprocess.check_output([sys.executable,str(here/file)],input=raw)
original=(here/"example.json").read_bytes()
out=call("coverage.py",original)
csv=call("coverage_csv.py",out)
restored=call("coverage_import.py",csv)
assert out==restored
assert json.loads(restored)["input_sha256"]==sha(original)
assert sha(out)=="0f65a78f4b88f5fd16658ca6ccd224aa7307faefabc4955c509190091fdc9263"
assert sha(csv)=="64f2563c07d84a12def6f728d3275aa98d70cbef487183a0452d8c5b70cf1b89"
forged=csv.replace(sha(original).encode(),b"0"*64)
restored_forged=call("coverage_import.py",forged)
assert json.loads(restored_forged)["input_sha256"]=="0"*64
assert json.loads(restored_forged)["segments"]==json.loads(out)["segments"]
assert json.loads(restored_forged)["input_sha256"]!=sha(original)
print(json.dumps({"source_hashes":hashes,"actual_source_digest":sha(original),"receipt_sha256":sha(out),
 "csv_sha256":sha(csv),"restored_sha256":sha(restored),"clean_chain_exact":True,
 "altered_label_csv_sha256":sha(forged),"altered_label_structurally_parses":True,
 "altered_label_fails_original_hash_comparison":True,
 "grade":"actual isolated fixed CLI chain; source label is not authentication; no native host"},indent=2,sort_keys=True))
