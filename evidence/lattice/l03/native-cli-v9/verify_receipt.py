import hashlib,json
from pathlib import Path
r=Path(__file__).resolve().parent
old=(r/'v8.receipt.json').read_bytes();new=(r/'receipt.expected.json').read_bytes()
assert hashlib.sha256(old).hexdigest()=='ebce6ca9725ee1a0061714d789956041c124d166e6d21630a3ace74b51c13659'
a,b=json.loads(old),json.loads(new)
assert a['cases']==b['cases'] and a['counts']==b['counts'] and a['case_count']==b['case_count']==194
assert b['main']=='64cee0bbf864a68bc83098841e2e5c7b6b606d55'
assert b['counts']['valid']==164 and b['counts']['refused']==30
print(json.dumps({'status':'PASS','new_methods':0,'receipt_sha256':hashlib.sha256(new).hexdigest()},sort_keys=True,separators=(',',':')))
