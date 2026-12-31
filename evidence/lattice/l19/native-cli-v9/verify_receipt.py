import hashlib,json
from pathlib import Path
r=Path(__file__).resolve().parent
old=(r/'v8.receipt.json').read_bytes();new=(r/'receipt.expected.json').read_bytes()
assert hashlib.sha256(old).hexdigest()=='64f1386bfc6db03a692494e7d4ba7a10661d43450505e1167eb008bc053fe4b6'
a,b=json.loads(old),json.loads(new)
assert old==new and a==b
assert b['positive_compositions']==54 and b['tamper_refusals']==5 and b['duplicate_key_refusal']==1
assert b['large_linked_native_refused_root_accepted'] is True
print(json.dumps({'status':'PASS','new_methods':0,'receipt_sha256':hashlib.sha256(new).hexdigest()},sort_keys=True,separators=(',',':')))
