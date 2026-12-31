import hashlib,json
from pathlib import Path
r=Path(__file__).resolve().parent
old=(r/'v7.receipt.json').read_bytes();new=(r/'receipt.expected.json').read_bytes()
assert hashlib.sha256(old).hexdigest()=='40192ab4d0546ed7eef54e89213c7ab7fe0f5df0588329978a91935015f74a95'
a,b=json.loads(old),json.loads(new)
assert a['cases']==b['cases'] and len(b['cases'])==157
assert a['refusal_request_sha256']==b['refusal_request_sha256'] and b['paired_refused']==16
assert a['both_1mib_boundary']==b['both_1mib_boundary']=={'above_cap_both_refused':True,'at_cap_passed':True}
assert b['main']=='db0b6da960390bb640a1d09b0a73bb60f70e61ae'
print(json.dumps({'status':'PASS','new_methods':0,'receipt_sha256':hashlib.sha256(new).hexdigest()},sort_keys=True,separators=(',',':')))
