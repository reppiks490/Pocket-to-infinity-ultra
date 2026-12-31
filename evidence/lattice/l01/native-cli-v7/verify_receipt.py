import json,hashlib
from pathlib import Path
r=Path(__file__).resolve().parent
old=(r/'v6.receipt.json').read_bytes();new=(r/'receipt.expected.json').read_bytes()
assert hashlib.sha256(old).hexdigest()=='615e2f2cebaaa53debc2e10414ee6bdb043ab32e8809d3dd7d7b0187257b173b'
a,b=json.loads(old),json.loads(new)
assert b['native_commit']=='61f4d7647e95531742b02afe20cd54f161b6f595'
assert b['counts']=={'failed':0,'fixed':16,'generated':128,'native_cli_invocations':170,'negative':26,'passed':170}
assert a['cases']==b['cases'] and len(b['cases'])==170 and all(c['passed'] for c in b['cases'])
assert len(b['source_pins'])==30
print(json.dumps({'status':'PASS','exact_v6_case_receipts':170,'positive':144,'refusals':26,'new_methods':0,'receipt_sha256':hashlib.sha256(new).hexdigest()},sort_keys=True,separators=(',',':')))
