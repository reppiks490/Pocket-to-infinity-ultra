import json,hashlib
from pathlib import Path
r=Path(__file__).resolve().parent
old=(r/'v7.receipt.json').read_bytes();new=(r/'receipt.expected.json').read_bytes()
assert hashlib.sha256(old).hexdigest()=='c031ed85954ec95f569cf64eef02d0e9396dc20c6dd298d912013596d39c5579'
a,b=json.loads(old),json.loads(new)
assert b['native_commit']=='db0b6da960390bb640a1d09b0a73bb60f70e61ae'
assert b['counts']=={'failed':0,'fixed':16,'generated':128,'native_cli_invocations':170,'negative':26,'passed':170}
assert a['cases']==b['cases'] and len(b['cases'])==170 and all(c['passed'] for c in b['cases'])
assert len(b['source_pins'])==39
print(json.dumps({'status':'PASS','exact_v7_case_receipts':170,'positive':144,'refusals':26,'new_methods':0,'receipt_sha256':hashlib.sha256(new).hexdigest()},sort_keys=True,separators=(',',':')))
