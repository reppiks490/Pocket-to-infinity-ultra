import json,hashlib
from pathlib import Path
r=Path(__file__).resolve().parent
old=(r/'v5.receipt.json').read_bytes();new=(r/'receipt.expected.json').read_bytes()
assert hashlib.sha256(old).hexdigest()=='5b3554aa00627c3f579deadbed37690aa3f935f6454a4c42f167623d9bc41dde'
a,b=json.loads(old),json.loads(new)
assert b['native_commit']=='d96e8ebdf084be8aaf87b2188ba7153c61dd2775'
assert b['counts']=={'failed':0,'fixed':16,'generated':128,'native_cli_invocations':170,'negative':26,'passed':170}
assert a['cases']==b['cases'] and len(b['cases'])==170 and all(c['passed'] for c in b['cases'])
assert len(b['source_pins'])==27
print(json.dumps({'status':'PASS','exact_v5_case_receipts':170,'positive':144,'refusals':26,'new_methods':0,'receipt_sha256':hashlib.sha256(new).hexdigest()},sort_keys=True,separators=(',',':')))
