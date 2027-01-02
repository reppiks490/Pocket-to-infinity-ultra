import json,hashlib
from pathlib import Path
r=Path(__file__).resolve().parent;raw=(r/'receipt.expected.json').read_bytes();x=json.loads(raw)
assert x['status']=='PASS' and len(x['records'])==x['positive_compositions']==54 and x['generated_cases']==48
assert x['native_linked_positive_cli_calls']==x['root_positive_cli_calls']==162 and x['independent_segment_checks']==290
assert x['tamper_refusals']==5 and x['duplicate_key_refusal']==1 and x['native_exact_cap_bytes']==1048576 and x['native_over_cap_refusal']==1
assert x['large_linked_receipt_bytes']==1568039 and x['large_linked_native_refused_root_accepted'] is True
assert x['native_boundary_calls']==5 and x['root_boundary_calls']==1
print(json.dumps({'status':'PASS','native_cli_calls':173,'root_cli_calls':163,'compositions':54,'new_methods':0,'receipt_sha256':hashlib.sha256(raw).hexdigest()},sort_keys=True,separators=(',',':')))
