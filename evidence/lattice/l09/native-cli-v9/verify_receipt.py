import hashlib,json
from pathlib import Path
r=Path(__file__).resolve().parent
old=(r/'v8.receipt.json').read_bytes();new=(r/'receipt.expected.json').read_bytes()
assert hashlib.sha256(old).hexdigest()=='b1ee3d80467c0afe4d5f8a6f5f12e0ebbb6da3c7f0e6e1e6df06d5124ab74e8b'
a,b=json.loads(old),json.loads(new)
assert a['cases']==b['cases'] and len(b['cases'])==157
assert a['refusal_request_sha256']==b['refusal_request_sha256'] and b['paired_refused']==16
assert a['both_1mib_boundary']==b['both_1mib_boundary']=={'above_cap_both_refused':True,'at_cap_passed':True}
assert b['main']=='64cee0bbf864a68bc83098841e2e5c7b6b606d55'
print(json.dumps({'status':'PASS','new_methods':0,'receipt_sha256':hashlib.sha256(new).hexdigest()},sort_keys=True,separators=(',',':')))
