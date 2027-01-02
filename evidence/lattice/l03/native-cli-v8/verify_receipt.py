import hashlib,json
from pathlib import Path
r=Path(__file__).resolve().parent
old=(r/'v7.receipt.json').read_bytes();new=(r/'receipt.expected.json').read_bytes()
assert hashlib.sha256(old).hexdigest()=='f73159a448e2528c798494f759aa45d91c17fbbf6a49e26d6b8a98a8ddd68f10'
a,b=json.loads(old),json.loads(new)
assert a['cases']==b['cases'] and a['counts']==b['counts'] and a['case_count']==b['case_count']==194
assert b['main']=='db0b6da960390bb640a1d09b0a73bb60f70e61ae'
assert b['counts']['valid']==164 and b['counts']['refused']==30
print(json.dumps({'status':'PASS','new_methods':0,'receipt_sha256':hashlib.sha256(new).hexdigest()},sort_keys=True,separators=(',',':')))
