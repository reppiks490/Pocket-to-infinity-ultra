import json,hashlib
from pathlib import Path
r=Path(__file__).resolve().parent
old=(r/'v4.receipt.json').read_bytes();new=(r/'receipt.expected.json').read_bytes()
assert hashlib.sha256(old).hexdigest()=='393acdc2e5aeda1e8a02e44623b168de6726bbf633845b3708301cf0cb299e18'
a,b=json.loads(old),json.loads(new)
assert b['native_commit']=='daaab1b702d461363525f704d2b4dc624ab259f4'
assert b['counts']=={'failed':0,'fixed':16,'generated':128,'native_cli_invocations':170,'negative':26,'passed':170}
assert a['cases']==b['cases'] and len(b['cases'])==170 and all(c['passed'] for c in b['cases'])
assert len(b['source_pins'])==25
print(json.dumps({'status':'PASS','exact_v4_case_receipts':170,'positive':144,'refusals':26,'new_methods':0,'receipt_sha256':hashlib.sha256(new).hexdigest()},sort_keys=True,separators=(',',':')))
